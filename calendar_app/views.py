from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.utils import timezone
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST
from django.contrib.auth import get_user_model
from datetime import date, time, datetime, timedelta

from .models import (
    WeeklyAvailability, BlockedDate, CalendarEvent,
    SessionReminder, SessionConflict,
)
from .forms import WeeklyAvailabilityForm, BlockedDateForm, CalendarEventForm
from exchanges.models import ExchangeRequest, Session

User = get_user_model()


# ---------- Availability Settings ----------

@login_required
def availability_settings(request):
    """View and manage weekly availability."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage availability.')
        return redirect('skills:marketplace')

    availability = WeeklyAvailability.objects.filter(student=request.user, is_active=True).order_by('day_of_week', 'start_time')

    if request.method == 'POST':
        form = WeeklyAvailabilityForm(request.POST, student=request.user)
        if form.is_valid():
            availability_slot = form.save(commit=False)
            availability_slot.student = request.user
            availability_slot.save()
            messages.success(request, 'Availability added successfully.')
            return redirect('calendar_app:availability_settings')
    else:
        form = WeeklyAvailabilityForm(student=request.user)

    # Group by day of week for display
    days = {}
    for i in range(7):
        days[i] = {
            'name': dict(WeeklyAvailability.DAY_CHOICES)[i],
            'slots': availability.filter(day_of_week=i),
        }

    return render(request, 'calendar_app/availability_settings.html', {
        'form': form,
        'days': days,
    })


@login_required
def delete_availability(request, slot_id):
    """Delete a weekly availability slot."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage availability.')
        return redirect('skills:marketplace')

    slot = get_object_or_404(WeeklyAvailability, id=slot_id, student=request.user)
    if request.method == 'POST':
        slot.is_active = False
        slot.save()
        messages.success(request, 'Availability slot removed.')
    return redirect('calendar_app:availability_settings')


# ---------- Blocked Dates ----------

@login_required
def blocked_dates(request):
    """View and manage blocked dates."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage blocked dates.')
        return redirect('skills:marketplace')

    blocked = BlockedDate.objects.filter(student=request.user).order_by('date')

    if request.method == 'POST':
        form = BlockedDateForm(request.POST, student=request.user)
        if form.is_valid():
            blocked_date = form.save(commit=False)
            blocked_date.student = request.user
            blocked_date.save()
            messages.success(request, 'Blocked date added successfully.')
            return redirect('calendar_app:blocked_dates')
    else:
        form = BlockedDateForm(student=request.user)

    return render(request, 'calendar_app/blocked_dates.html', {
        'form': form,
        'blocked': blocked,
    })


@login_required
def delete_blocked_date(request, date_id):
    """Delete a blocked date."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage blocked dates.')
        return redirect('skills:marketplace')

    blocked = get_object_or_404(BlockedDate, id=date_id, student=request.user)
    if request.method == 'POST':
        blocked.delete()
        messages.success(request, 'Blocked date removed.')
    return redirect('calendar_app:blocked_dates')


# ---------- Calendar View ----------

@login_required
def calendar_view(request):
    """View calendar events (month/week view)."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view calendar.')
        return redirect('skills:marketplace')

    # Get date range
    today = timezone.now().date()
    start_date = request.GET.get('start')
    end_date = request.GET.get('end')

    if start_date:
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
    else:
        start_date = today

    if end_date:
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    else:
        end_date = start_date + timedelta(days=30)

    # Get events in range
    events = CalendarEvent.objects.filter(
        student=request.user,
        start_datetime__date__gte=start_date,
        start_datetime__date__lte=end_date,
    ).select_related('exchange', 'session').order_by('start_datetime')

    # Get blocked dates in range
    blocked = BlockedDate.objects.filter(
        student=request.user,
        date__gte=start_date,
        date__lte=end_date,
    )

    # Get sessions in range
    sessions = Session.objects.filter(
        Q(exchange__learner=request.user) | Q(exchange__teacher=request.user),
        scheduled_at__date__gte=start_date,
        scheduled_at__date__lte=end_date,
    ).select_related('exchange__listing', 'exchange__learner', 'exchange__teacher')

    # Get availability for the date range
    availability = WeeklyAvailability.objects.filter(student=request.user, is_active=True)

    # Build calendar events JSON for FullCalendar
    calendar_events = []

    for event in events:
        calendar_events.append({
            'id': f'event-{event.id}',
            'title': event.title,
            'start': event.start_datetime.isoformat(),
            'end': event.end_datetime.isoformat(),
            'allDay': event.is_all_day,
            'color': '#2563eb' if event.event_type == 'session' else '#64748b',
            'url': f'/calendar/event/{event.id}/',
            'extendedProps': {
                'type': event.event_type,
                'description': event.description,
                'location': event.location,
            },
        })

    for b in blocked:
        calendar_events.append({
            'id': f'blocked-{b.id}',
            'title': f'Blocked: {b.get_reason_display()}',
            'start': b.date.isoformat(),
            'end': (b.date + timedelta(days=1)).isoformat(),
            'allDay': b.is_all_day,
            'color': '#ef4444',
            'extendedProps': {
                'type': 'blocked',
                'reason': b.get_reason_display(),
                'notes': b.notes,
            },
        })

    for s in sessions:
        calendar_events.append({
            'id': f'session-{s.id}',
            'title': f'Session: {s.exchange.listing.title}',
            'start': s.scheduled_at.isoformat(),
            'end': (s.scheduled_at + timedelta(minutes=s.duration_minutes)).isoformat(),
            'allDay': False,
            'color': '#10b981' if s.status == 'completed' else '#f59e0b',
            'url': f'/exchanges/session/{s.id}/',
            'extendedProps': {
                'type': 'session',
                'status': s.status,
                'partner': s.exchange.learner.email if s.exchange.teacher == request.user else s.exchange.teacher.email,
            },
        })

    return render(request, 'calendar_app/calendar_view.html', {
        'events': calendar_events,
        'start_date': start_date,
        'end_date': end_date,
    })


@login_required
def calendar_events_api(request):
    """JSON API for calendar events (for FullCalendar)."""
    if request.user.role != 'student':
        return JsonResponse({'error': 'Only students'}, status=403)

    start = request.GET.get('start')
    end = request.GET.get('end')

    if start:
        start = datetime.strptime(start, '%Y-%m-%d').date()
    else:
        start = timezone.now().date()

    if end:
        end = datetime.strptime(end, '%Y-%m-%d').date()
    else:
        end = start + timedelta(days=30)

    events = CalendarEvent.objects.filter(
        student=request.user,
        start_datetime__date__gte=start,
        start_datetime__date__lte=end,
    )

    blocked = BlockedDate.objects.filter(
        student=request.user,
        date__gte=start,
        date__lte=end,
    )

    sessions = Session.objects.filter(
        Q(exchange__learner=request.user) | Q(exchange__teacher=request.user),
        scheduled_at__date__gte=start,
        scheduled_at__date__lte=end,
    )

    calendar_events = []

    for event in events:
        calendar_events.append({
            'id': f'event-{event.id}',
            'title': event.title,
            'start': event.start_datetime.isoformat(),
            'end': event.end_datetime.isoformat(),
            'allDay': event.is_all_day,
            'color': '#2563eb' if event.event_type == 'session' else '#64748b',
            'extendedProps': {
                'type': event.event_type,
                'description': event.description,
                'location': event.location,
            },
        })

    for b in blocked:
        calendar_events.append({
            'id': f'blocked-{b.id}',
            'title': f'Blocked: {b.get_reason_display()}',
            'start': b.date.isoformat(),
            'end': (b.date + timedelta(days=1)).isoformat(),
            'allDay': b.is_all_day,
            'color': '#ef4444',
        })

    for s in sessions:
        calendar_events.append({
            'id': f'session-{s.id}',
            'title': f'Session: {s.exchange.listing.title}',
            'start': s.scheduled_at.isoformat(),
            'end': (s.scheduled_at + timedelta(minutes=s.duration_minutes)).isoformat(),
            'allDay': False,
            'color': '#10b981' if s.status == 'completed' else '#f59e0b',
        })

    return JsonResponse(calendar_events, safe=False)


# ---------- Create Calendar Event ----------

@login_required
def create_calendar_event(request):
    """Create a calendar event."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can create calendar events.')
        return redirect('skills:marketplace')

    if request.method == 'POST':
        form = CalendarEventForm(request.POST, student=request.user)
        if form.is_valid():
            event = form.save(commit=False)
            event.student = request.user
            event.save()
            messages.success(request, 'Calendar event created successfully.')
            return redirect('calendar_app:calendar_view')
    else:
        form = CalendarEventForm(student=request.user)

    return render(request, 'calendar_app/create_calendar_event.html', {
        'form': form,
    })


# ---------- Check Conflicts ----------

@login_required
def check_conflicts(request):
    """Check for scheduling conflicts for a proposed session time."""
    if request.user.role != 'student':
        return JsonResponse({'error': 'Only students'}, status=403)

    start_str = request.GET.get('start')
    end_str = request.GET.get('end')

    if not start_str or not end_str:
        return JsonResponse({'error': 'Missing start or end time'}, status=400)

    start_dt = datetime.strptime(start_str, '%Y-%m-%dT%H:%M')
    end_dt = datetime.strptime(end_str, '%Y-%m-%dT%H:%M')

    # Make timezone aware
    start_dt = timezone.make_aware(start_dt)
    end_dt = timezone.make_aware(end_dt)

    conflicts = []

    # Check against existing calendar events
    conflicting_events = CalendarEvent.objects.filter(
        student=request.user,
        start_datetime__lt=end_dt,
        end_datetime__gt=start_dt,
    ).exclude(event_type='reminder')

    for event in conflicting_events:
        conflicts.append({
            'type': 'calendar_event',
            'title': event.title,
            'start': event.start_datetime.isoformat(),
            'end': event.end_datetime.isoformat(),
            'description': event.description,
        })

    # Check against blocked dates
    start_date = start_dt.date()
    end_date = (end_dt - timedelta(minutes=1)).date()

    blocked = BlockedDate.objects.filter(
        student=request.user,
        date__gte=start_date,
        date__lte=end_date,
    )

    for b in blocked:
        conflicts.append({
            'type': 'blocked_date',
            'title': f'Blocked: {b.get_reason_display()}',
            'start': b.date.isoformat(),
            'end': (b.date + timedelta(days=1)).isoformat(),
            'reason': b.get_reason_display(),
            'notes': b.notes,
        })

    # Check against existing sessions
    conflicting_sessions = Session.objects.filter(
        Q(exchange__learner=request.user) | Q(exchange__teacher=request.user),
        scheduled_at__lt=end_dt,
        scheduled_at__gte=start_dt - timedelta(minutes=session.duration_minutes if 'session' in locals() else 60),
    )

    for s in conflicting_sessions:
        conflicts.append({
            'type': 'session',
            'title': f'Session: {s.exchange.listing.title}',
            'start': s.scheduled_at.isoformat(),
            'end': (s.scheduled_at + timedelta(minutes=s.duration_minutes)).isoformat(),
            'status': s.status,
        })

    # Check against weekly availability
    day_of_week = start_dt.weekday()
    availability = WeeklyAvailability.objects.filter(
        student=request.user,
        day_of_week=day_of_week,
        is_active=True,
    )

    in_availability = False
    for a in availability:
        if a.start_time <= start_dt.time() and a.end_time >= end_dt.time():
            in_availability = True
            break

    if not in_availability:
        conflicts.append({
            'type': 'outside_availability',
            'title': 'Outside Availability',
            'start': start_dt.isoformat(),
            'end': end_dt.isoformat(),
            'description': 'This time is outside your available hours.',
        })

    return JsonResponse({
        'has_conflicts': len(conflicts) > 0,
        'conflicts': conflicts,
    })


# ---------- Create Session from Availability ----------

@login_required
def create_session_from_availability(request):
    """Create a session from available time."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can create sessions.')
        return redirect('skills:marketplace')

    if request.method == 'POST':
        listing_id = request.POST.get('listing_id')
        start_datetime = request.POST.get('start_datetime')
        duration_minutes = request.POST.get('duration_minutes', 60)
        google_meet_link = request.POST.get('google_meet_link', '')

        try:
            listing = SkillListing.objects.get(id=listing_id, is_active=True)
        except SkillListing.DoesNotExist:
            messages.error(request, 'Invalid skill listing.')
            return redirect('skills:marketplace')

        start_dt = timezone.make_aware(datetime.strptime(start_datetime, '%Y-%m-%dT%H:%M'))

        # Check if learner or teacher
        if listing.student == request.user:
            # User is the teacher, creating session for a learner
            # Need learner info
            learner_id = request.POST.get('learner_id')
            try:
                learner = User.objects.get(id=learner_id, role='student')
            except User.DoesNotExist:
                messages.error(request, 'Invalid learner.')
                return redirect('skills:marketplace')

            # Check if exchange request exists and is accepted
            exchange = ExchangeRequest.objects.filter(
                learner=learner, teacher=request.user, listing=listing,
                status='accepted'
            ).first()

            if not exchange:
                messages.error(request, 'No accepted exchange request found for this learner.')
                return redirect('skills:marketplace')

        else:
            # User is the learner
            exchange = ExchangeRequest.objects.filter(
                learner=request.user, teacher=listing.student, listing=listing,
                status='accepted'
            ).first()

            if not exchange:
                messages.error(request, 'No accepted exchange request found.')
                return redirect('skills:marketplace')

        # Check for conflicts
        end_dt = start_dt + timedelta(minutes=int(duration_minutes))

        # Check against existing sessions
        conflicting = Session.objects.filter(
            Q(exchange__learner=request.user) | Q(exchange__teacher=request.user),
            scheduled_at__lt=end_dt,
            scheduled_at__gte=start_dt - timedelta(minutes=int(duration_minutes)),
        ).exists()

        if conflicting:
            messages.error(request, 'You already have a session at this time.')
            return redirect('calendar_app:calendar_view')

        # Create session
        session = Session.objects.create(
            exchange=exchange,
            scheduled_at=start_dt,
            duration_minutes=int(duration_minutes),
            google_meet_link=google_meet_link,
            status='scheduled',
        )

        # Create calendar event
        CalendarEvent.objects.create(
            student=request.user,
            title=f'Session: {listing.title}',
            description=f'Skill exchange session with {exchange.learner.email if request.user == exchange.teacher else exchange.teacher.email}',
            event_type='session',
            start_datetime=start_dt,
            end_datetime=end_dt,
            location=google_meet_link,
            exchange=exchange,
            session=session,
        )

        # Also create calendar event for the other student
        other_student = exchange.teacher if request.user == exchange.learner else exchange.learner
        CalendarEvent.objects.create(
            student=other_student,
            title=f'Session: {listing.title}',
            description=f'Skill exchange session with {request.user.full_name or request.user.email}',
            event_type='session',
            start_datetime=start_dt,
            end_datetime=end_dt,
            location=google_meet_link,
            exchange=exchange,
            session=session,
        )

        # Create reminders
        for reminder_type in ['24h', '1h', '30m']:
            SessionReminder.objects.create(
                student=request.user,
                session=session,
                reminder_type=reminder_type,
            )
            SessionReminder.objects.create(
                student=other_student,
                session=session,
                reminder_type=reminder_type,
            )

        messages.success(request, 'Session scheduled successfully.')
        return redirect('calendar_app:calendar_view')

    # GET - show form to create session
    listing_id = request.GET.get('listing_id')
    if listing_id:
        try:
            listing = SkillListing.objects.get(id=listing_id, is_active=True)
        except SkillListing.DoesNotExist:
            messages.error(request, 'Invalid skill listing.')
            return redirect('skills:marketplace')

        # Check if exchange is accepted
        if listing.student == request.user:
            # Teacher view - show learners who have accepted
            exchanges = ExchangeRequest.objects.filter(
                teacher=request.user, listing=listing, status='accepted'
            ).select_related('learner')
            learners = [e.learner for e in exchanges]
        else:
            # Learner view
            exchanges = ExchangeRequest.objects.filter(
                learner=request.user, teacher=listing.student, listing=listing,
                status='accepted'
            )
            learners = [request.user] if exchanges.exists() else []

        return render(request, 'calendar_app/create_session_from_availability.html', {
            'listing': listing,
            'learners': learners,
        })

    messages.error(request, 'No listing specified.')
    return redirect('skills:marketplace')


# ---------- Session Reminders ----------

@login_required
def session_reminders(request):
    """View session reminders."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view reminders.')
        return redirect('skills:marketplace')

    reminders = SessionReminder.objects.filter(student=request.user).select_related('session').order_by('-created_at')

    return render(request, 'calendar_app/session_reminders.html', {
        'reminders': reminders,
    })


@login_required
@require_POST
def mark_reminder_sent(request, reminder_id):
    """Mark a reminder as sent."""
    if request.user.role != 'student':
        return JsonResponse({'error': 'Only students'}, status=403)

    reminder = get_object_or_404(SessionReminder, id=reminder_id, student=request.user)
    reminder.sent = True
    reminder.sent_at = timezone.now()
    reminder.save()

    return JsonResponse({'success': True})


# ---------- Admin Views ----------

@staff_member_required
def admin_calendar(request):
    """Admin view: view all calendar events."""
    events = CalendarEvent.objects.all().select_related('student').order_by('-start_datetime')[:50]
    return render(request, 'calendar_app/admin_calendar.html', {
        'events': events,
    })


@staff_member_required
def admin_conflicts(request):
    """Admin view: view session conflicts."""
    conflicts = SessionConflict.objects.filter(resolved=False).select_related('student', 'session').order_by('-created_at')
    return render(request, 'calendar_app/admin_conflicts.html', {
        'conflicts': conflicts,
    })