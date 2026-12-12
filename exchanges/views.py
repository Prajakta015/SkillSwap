from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Avg, F
from django.core.paginator import Paginator
from django.utils import timezone
from django.contrib.auth import get_user_model
from skills.models import SkillListing
from .models import ExchangeRequest, Session, CreditTransaction, Review
from .forms import ExchangeRequestForm, SessionForm, ReviewForm

User = get_user_model()


@login_required
def request_exchange(request, listing_id):
    """Create an exchange request for a skill listing."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can request exchanges.')
        return redirect('skills:marketplace')

    listing = get_object_or_404(SkillListing, pk=listing_id, is_active=True)

    # Cannot request your own listing
    if listing.student == request.user:
        messages.error(request, 'You cannot request an exchange for your own listing.')
        return redirect('skills:listing_detail', pk=listing.id)

    # Check if a pending request already exists
    existing = ExchangeRequest.objects.filter(
        learner=request.user,
        listing=listing,
        status=ExchangeRequest.STATUS_PENDING,
    ).first()
    if existing:
        messages.info(request, 'You already have a pending request for this listing.')
        return redirect('exchanges:my_requests')

    if request.method == 'POST':
        form = ExchangeRequestForm(request.POST, listing=listing, learner=request.user)
        if form.is_valid():
            exchange = form.save(commit=False)
            exchange.learner = request.user
            exchange.teacher = listing.student
            exchange.credits = listing.credits_per_hour

            # Atomic credit deduction and transaction recording
            with transaction.atomic():
                # Re-check credits balance atomically
                user = User.objects.select_for_update().get(pk=request.user.pk)
                if user.credits_balance < exchange.credits:
                    messages.error(request, 'You do not have enough credits to request this exchange.')
                    return redirect('skills:marketplace')

                # Deduct credits atomically
                User.objects.filter(pk=request.user.pk).update(
                    credits_balance=F('credits_balance') - exchange.credits
                )
                user.refresh_from_db()

                # Create exchange request
                exchange.save()

                # Record credit transaction
                CreditTransaction.objects.create(
                    student=request.user,
                    amount=exchange.credits,
                    type=CreditTransaction.TYPE_SPENT,
                    reference=f'Exchange request: {listing.title}',
                    description=f'Credits held for exchange with {listing.student.full_name or listing.student.email}.',
                )

            messages.success(
                request,
                f'Exchange request sent to {listing.student.full_name or listing.student.email}. '
                f'{exchange.credits} credits have been reserved.'
            )
            return redirect('exchanges:my_requests')
    else:
        form = ExchangeRequestForm(listing=listing, learner=request.user)

    return render(request, 'exchanges/request_exchange.html', {
        'form': form,
        'listing': listing,
    })


@login_required
def my_requests(request):
    """View exchange requests sent and received by the current user."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view exchange requests.')
        return redirect('skills:marketplace')

    sent = request.user.exchange_requests_sent.all().select_related('listing', 'teacher').order_by('-created_at')
    received = request.user.exchange_requests_received.all().select_related('listing', 'learner').order_by('-created_at')

    context = {
        'sent_requests': sent,
        'received_requests': received,
    }
    return render(request, 'exchanges/my_requests.html', context)


@login_required
def respond_to_request(request, pk, action):
    """Accept or reject an exchange request."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can respond to exchange requests.')
        return redirect('skills:marketplace')

    exchange = get_object_or_404(ExchangeRequest, pk=pk, teacher=request.user)

    if not exchange.can_be_responded_to():
        messages.error(request, 'This request has already been responded to.')
        return redirect('exchanges:my_requests')

    if action == 'accept':
        if request.user.credits_balance < exchange.credits:
            messages.error(request, 'You do not have enough credits to accept this request.')
            return redirect('exchanges:my_requests')

        with transaction.atomic():
            # Re-fetch exchange with lock to prevent concurrent modifications
            exchange = ExchangeRequest.objects.select_for_update().get(pk=exchange.pk)
            if not exchange.can_be_responded_to():
                messages.error(request, 'This request has already been responded to.')
                return redirect('exchanges:my_requests')

            exchange.status = ExchangeRequest.STATUS_ACCEPTED
            exchange.responded_at = timezone.now()
            exchange.save()

            # Deduct credits from teacher (they will earn them back after session completes)
            # Actually, the learner already had credits deducted when requesting.
            # The teacher gets the credits when the session is completed.
            # For now, we just mark as accepted.
            messages.success(request, f'You accepted the exchange request from {exchange.learner.full_name or exchange.learner.email}.')
    elif action == 'reject':
        # Refund the learner's credits
        with transaction.atomic():
            exchange = ExchangeRequest.objects.select_for_update().get(pk=exchange.pk)
            if not exchange.can_be_responded_to():
                messages.error(request, 'This request has already been responded to.')
                return redirect('exchanges:my_requests')

            learner = exchange.learner
            # Refund credits atomically
            User.objects.filter(pk=learner.pk).update(
                credits_balance=F('credits_balance') + exchange.credits
            )
            learner.refresh_from_db()

            CreditTransaction.objects.create(
                student=learner,
                amount=exchange.credits,
                type=CreditTransaction.TYPE_EARNED,
                reference=f'Refund: {exchange.listing.title}',
                description=f'Credits refunded after {request.user.full_name or request.user.email} declined the exchange.',
            )

            exchange.status = ExchangeRequest.STATUS_REJECTED
            exchange.responded_at = timezone.now()
            exchange.save()

        messages.success(request, f'You declined the exchange request. {exchange.credits} credits refunded to the learner.')
    else:
        messages.error(request, 'Invalid action.')
        return redirect('exchanges:my_requests')

    return redirect('exchanges:my_requests')


@login_required
def schedule_session(request, exchange_id):
    """Schedule a session for an accepted exchange."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can schedule sessions.')
        return redirect('skills:marketplace')

    exchange = get_object_or_404(ExchangeRequest, pk=exchange_id)

    # Only learner or teacher can schedule
    if request.user not in [exchange.learner, exchange.teacher]:
        messages.error(request, 'You are not part of this exchange.')
        return redirect('exchanges:my_requests')

    if exchange.status != ExchangeRequest.STATUS_ACCEPTED:
        messages.error(request, 'You can only schedule a session for an accepted exchange.')
        return redirect('exchanges:my_requests')

    # Check if session already exists
    if hasattr(exchange, 'session'):
        messages.info(request, 'A session has already been scheduled for this exchange.')
        return redirect('exchanges:my_requests')

    if request.method == 'POST':
        form = SessionForm(request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            session.exchange = exchange
            session.save()
            messages.success(request, 'Session scheduled successfully.')
            return redirect('exchanges:my_requests')
    else:
        form = SessionForm()

    return render(request, 'exchanges/schedule_session.html', {
        'form': form,
        'exchange': exchange,
    })


@login_required
def my_sessions(request):
    """View sessions for the current user."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view sessions.')
        return redirect('skills:marketplace')

    sessions = Session.objects.filter(
        Q(exchange__learner=request.user) | Q(exchange__teacher=request.user)
    ).select_related('exchange__listing', 'exchange__learner', 'exchange__teacher').order_by('-scheduled_at')

    return render(request, 'exchanges/my_sessions.html', {'sessions': sessions})


@login_required
def credit_history(request):
    """View credit transaction history."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view credit history.')
        return redirect('skills:marketplace')

    transactions = request.user.credit_transactions.all().order_by('-created_at')
    paginator = Paginator(transactions, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'exchanges/credit_history.html', {
        'page_obj': page_obj,
    })


@login_required
def leave_review(request, session_id):
    """Leave a review for a completed session."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can leave reviews.')
        return redirect('skills:marketplace')

    session = get_object_or_404(Session, pk=session_id)

    # Only the learner or teacher can review, and only if the session is completed
    if request.user not in [session.exchange.learner, session.exchange.teacher]:
        messages.error(request, 'You are not part of this session.')
        return redirect('exchanges:my_sessions')

    if session.status != Session.STATUS_COMPLETED:
        messages.error(request, 'You can only review a completed session.')
        return redirect('exchanges:my_sessions')

    # Prevent duplicate reviews
    if hasattr(session, 'review'):
        messages.info(request, 'You have already reviewed this session.')
        return redirect('exchanges:my_sessions')

    # Determine who is being rated (the other person in the session)
    rated_student = session.exchange.teacher if request.user == session.exchange.learner else session.exchange.learner

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.session = session
            review.reviewer = request.user
            review.rated_student = rated_student
            review.save()
            messages.success(request, 'Thank you for your review!')
            return redirect('exchanges:my_sessions')
    else:
        form = ReviewForm()

    return render(request, 'exchanges/leave_review.html', {
        'form': form,
        'session': session,
        'rated_student': rated_student,
    })


@login_required
def my_reviews_given(request):
    """Reviews given by the current user."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view reviews.')
        return redirect('skills:marketplace')

    reviews = request.user.reviews_given.all().select_related('rated_student', 'session').order_by('-created_at')
    return render(request, 'exchanges/my_reviews_given.html', {'reviews': reviews})


@login_required
def my_reviews_received(request):
    """Reviews received by the current user."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view reviews.')
        return redirect('skills:marketplace')

    reviews = request.user.reviews_received.all().select_related('reviewer', 'session').order_by('-created_at')
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg']
    return render(request, 'exchanges/my_reviews_received.html', {
        'reviews': reviews,
        'avg_rating': avg_rating,
    })


@login_required
def student_profile(request, student_id):
    """View a public student profile with their ratings and projects."""
    from django.contrib.auth import get_user_model
    User = get_user_model()

    student = get_object_or_404(User, pk=student_id, role='student')
    reviews = student.reviews_received.all().select_related('reviewer').order_by('-created_at')
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg']
    listings = student.skill_listings.filter(is_active=True).select_related('skill').order_by('-created_at')

    # Get projects visible to the current user
    from portfolios.models import Project
    all_projects = student.projects.all().select_related('category')
    visible_projects = [p for p in all_projects if p.can_view(request.user)]

    return render(request, 'exchanges/student_profile.html', {
        'profile_student': student,
        'reviews': reviews,
        'avg_rating': avg_rating,
        'listings': listings,
        'projects': visible_projects,
    })