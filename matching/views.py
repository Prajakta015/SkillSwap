from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

from skills.models import SkillListing
from messaging.models import Connection
from .models import SkillPreference, AvailabilitySlot, MatchRecommendation, MatchFeedback
from .matching_engine import MatchingEngine, generate_recommendations_for_student, get_stored_recommendations, record_feedback, dismiss_recommendation
from .forms import SkillPreferenceForm, AvailabilitySlotForm

User = get_user_model()


# ---------- Main Matching Dashboard ----------

@login_required
def matching_dashboard(request):
    """Main matching dashboard with recommendations."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can access the skill matching dashboard.')
        return redirect('skills:marketplace')

    # Generate fresh recommendations
    recommendations = generate_recommendations_for_student(request.user, limit=30, save=True)

    # Categorize recommendations
    can_teach_you = []
    can_learn_from_you = []
    similar_interests = []
    complementary = []
    recently_active = []

    for rec in recommendations:
        reason = rec['reason']
        if reason == 'can_teach_you':
            can_teach_you.append(rec)
        elif reason == 'can_learn_from_you':
            can_learn_from_you.append(rec)
        elif reason == 'similar_interests':
            similar_interests.append(rec)
        elif reason == 'complementary':
            complementary.append(rec)
        elif reason == 'recently_active':
            recently_active.append(rec)

    # Get stored recommendations (for "Recommended for you" tab)
    stored = get_stored_recommendations(request.user, limit=10)

    # Get recently active students (logged in within last 7 days)
    recently_active_students = User.objects.filter(
        role='student', is_email_verified=True, is_active=True,
        last_login__gte=timezone.now() - timedelta(days=7),
    ).exclude(id=request.user.id).exclude(
        id__in=Connection.objects.filter(
            Q(from_student=request.user) | Q(to_student=request.user),
            status='accepted',
        ).values_list('from_student_id', flat=True)
    ).exclude(
        id__in=Connection.objects.filter(
            Q(from_student=request.user) | Q(to_student=request.user),
            status='accepted',
        ).values_list('to_student_id', flat=True)
    )[:8]

    # Get student's skill preferences for context
    teach_prefs = SkillPreference.objects.filter(student=request.user, type='teach', is_active=True)
    learn_prefs = SkillPreference.objects.filter(student=request.user, type='learn', is_active=True)

    # Get availability
    availability = AvailabilitySlot.objects.filter(student=request.user, is_active=True)

    context = {
        'recommendations': recommendations[:10],
        'can_teach_you': can_teach_you[:5],
        'can_learn_from_you': can_learn_from_you[:5],
        'similar_interests': similar_interests[:5],
        'complementary': complementary[:5],
        'recently_active': recently_active,
        'stored_recommendations': stored,
        'teach_prefs': teach_prefs,
        'learn_prefs': learn_prefs,
        'availability': availability,
        'total_recommendations': len(recommendations),
    }

    return render(request, 'matching/dashboard.html', context)


# ---------- Skill Preferences ----------

@login_required
def skill_preferences(request):
    """Manage skill preferences (teach/learn)."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage skill preferences.')
        return redirect('skills:marketplace')

    teach_prefs = SkillPreference.objects.filter(student=request.user, type='teach', is_active=True)
    learn_prefs = SkillPreference.objects.filter(student=request.user, type='learn', is_active=True)

    if request.method == 'POST':
        form_type = request.POST.get('form_type')
        if form_type == 'add_pref':
            form = SkillPreferenceForm(request.POST)
            if form.is_valid():
                pref = form.save(commit=False)
                pref.student = request.user
                pref.save()
                messages.success(request, f'Skill preference added: {pref.skill_name}')
                return redirect('matching:skill_preferences')
        elif form_type == 'delete_pref':
            pref_id = request.POST.get('pref_id')
            pref = get_object_or_404(SkillPreference, id=pref_id, student=request.user)
            pref.is_active = False
            pref.save()
            messages.success(request, 'Skill preference removed.')
            return redirect('matching:skill_preferences')
    else:
        form = SkillPreferenceForm()

    return render(request, 'matching/skill_preferences.html', {
        'form': form,
        'teach_prefs': teach_prefs,
        'learn_prefs': learn_prefs,
    })


# ---------- Availability ----------

@login_required
def availability_settings(request):
    """Manage availability slots."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage availability.')
        return redirect('skills:marketplace')

    slots = AvailabilitySlot.objects.filter(student=request.user, is_active=True)

    if request.method == 'POST':
        form = AvailabilitySlotForm(request.POST)
        if form.is_valid():
            slot = form.save(commit=False)
            slot.student = request.user
            slot.save()
            messages.success(request, 'Availability slot added.')
            return redirect('matching:availability_settings')
    else:
        form = AvailabilitySlotForm()

    return render(request, 'matching/availability_settings.html', {
        'form': form,
        'slots': slots,
    })


@login_required
def delete_availability(request, slot_id):
    """Delete an availability slot."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can manage availability.')
        return redirect('skills:marketplace')

    slot = get_object_or_404(AvailabilitySlot, id=slot_id, student=request.user)
    if request.method == 'POST':
        slot.is_active = False
        slot.save()
        messages.success(request, 'Availability slot removed.')
    return redirect('matching:availability_settings')


# ---------- Recommendation Detail ----------

@login_required
def recommendation_detail(request, rec_id):
    """View details of a recommended student."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view recommendations.')
        return redirect('skills:marketplace')

    recommendation = get_object_or_404(
        MatchRecommendation,
        id=rec_id,
        from_student=request.user,
        is_dismissed=False,
    )

    to_student = recommendation.to_student

    # Get the other student's listings
    teach_listings = SkillListing.objects.filter(
        student=to_student, type='teach', is_active=True
    ).select_related('skill')
    learn_listings = SkillListing.objects.filter(
        student=to_student, type='learn', is_active=True
    ).select_related('skill')

    # Check if already connected
    already_connected = Connection.objects.filter(
        Q(from_student=request.user, to_student=to_student) |
        Q(from_student=to_student, to_student=request.user),
        status='accepted',
    ).exists()

    pending_request = Connection.objects.filter(
        Q(from_student=request.user, to_student=to_student) |
        Q(from_student=to_student, to_student=request.user),
        status='pending',
    ).first()

    # Mark as viewed
    if not recommendation.is_viewed:
        recommendation.is_viewed = True
        recommendation.save()

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'connect':
            if not already_connected and not pending_request:
                Connection.objects.create(
                    from_student=request.user,
                    to_student=to_student,
                    status='pending',
                )
                messages.success(request, f'Connection request sent to {to_student.full_name or to_student.email}.')
                return redirect('matching:recommendation_detail', rec_id=rec_id)
            elif pending_request:
                messages.info(request, 'Connection request already pending.')
            else:
                messages.info(request, 'You are already connected.')
        elif action == 'dismiss':
            recommendation.is_dismissed = True
            recommendation.save()
            messages.success(request, 'Recommendation dismissed.')
            return redirect('matching:matching_dashboard')
        elif action == 'feedback':
            feedback_type = request.POST.get('feedback_type')
            if feedback_type in ['positive', 'negative', 'connected']:
                record_feedback(rec_id, request.user, feedback_type)
                messages.success(request, 'Feedback recorded.')
                return redirect('matching:recommendation_detail', rec_id=rec_id)

    return render(request, 'matching/recommendation_detail.html', {
        'recommendation': recommendation,
        'to_student': to_student,
        'teach_listings': teach_listings,
        'learn_listings': learn_listings,
        'already_connected': already_connected,
        'pending_request': pending_request,
    })


# ---------- Feedback ----------

@login_required
def recommendation_feedback(request, rec_id, feedback_type):
    """Record feedback on a recommendation."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can give feedback.')
        return redirect('skills:marketplace')

    if feedback_type not in ['positive', 'negative', 'connected']:
        messages.error(request, 'Invalid feedback type.')
        return redirect('matching:matching_dashboard')

    record_feedback(rec_id, request.user, feedback_type)
    messages.success(request, 'Thank you for your feedback!')
    return redirect('matching:recommendation_detail', rec_id=rec_id)


# ---------- Dismiss ----------

@login_required
def dismiss_recommendation_view(request, rec_id):
    """Dismiss a recommendation."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can dismiss recommendations.')
        return redirect('skills:marketplace')

    dismiss_recommendation(rec_id, request.user)
    messages.success(request, 'Recommendation dismissed.')
    return redirect('matching:matching_dashboard')


# ---------- Regenerate ----------

@login_required
def regenerate_recommendations(request):
    """Regenerate recommendations for the student."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can regenerate recommendations.')
        return redirect('skills:marketplace')

    generate_recommendations_for_student(request.user, limit=30, save=True)
    messages.success(request, 'Recommendations regenerated successfully.')
    return redirect('matching:matching_dashboard')