from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, F
from django.db import transaction
from django.contrib.admin.views.decorators import staff_member_required
from django.utils import timezone
from .models import Challenge, ChallengeSubmission
from .forms import ChallengeForm, ChallengeSubmissionForm
from django.contrib.auth import get_user_model

User = get_user_model()


def challenge_list(request):
    """Public list of active challenges."""
    challenges = Challenge.objects.all().order_by('-created_at')

    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter:
        challenges = challenges.filter(status=status_filter)

    # Show only active by default for non-staff
    if not request.user.is_authenticated or request.user.role not in ['admin', 'company']:
        challenges = challenges.filter(status='active')

    paginator = Paginator(challenges, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'challenges/challenge_list.html', {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'status_choices': Challenge.STATUS_CHOICES,
    })


def challenge_detail(request, pk):
    """View a single challenge."""
    challenge = get_object_or_404(Challenge, pk=pk)
    user_submission = None

    if request.user.is_authenticated and request.user.role == 'student':
        user_submission = ChallengeSubmission.objects.filter(
            challenge=challenge, student=request.user
        ).first()

    submissions = challenge.submissions.all().select_related('student').order_by('-submitted_at')

    return render(request, 'challenges/challenge_detail.html', {
        'challenge': challenge,
        'user_submission': user_submission,
        'submissions': submissions,
    })


@login_required
def create_challenge(request):
    """Create a new challenge (admin/company only)."""
    if request.user.role not in ['admin', 'company']:
        messages.error(request, 'Only admins and companies can create challenges.')
        return redirect('challenges:challenge_list')

    if request.method == 'POST':
        form = ChallengeForm(request.POST)
        if form.is_valid():
            challenge = form.save(commit=False)
            challenge.created_by = request.user
            challenge.save()
            messages.success(request, 'Challenge created successfully.')
            return redirect('challenges:challenge_detail', pk=challenge.id)
    else:
        form = ChallengeForm()

    return render(request, 'challenges/create_challenge.html', {'form': form})


@login_required
def edit_challenge(request, pk):
    """Edit a challenge."""
    challenge = get_object_or_404(Challenge, pk=pk)

    if request.user not in [challenge.created_by] and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to edit this challenge.')
        return redirect('challenges:challenge_detail', pk=challenge.id)

    if request.method == 'POST':
        form = ChallengeForm(request.POST, instance=challenge)
        if form.is_valid():
            form.save()
            messages.success(request, 'Challenge updated successfully.')
            return redirect('challenges:challenge_detail', pk=challenge.id)
    else:
        form = ChallengeForm(instance=challenge)

    return render(request, 'challenges/create_challenge.html', {
        'form': form,
        'challenge': challenge,
        'action': 'Edit',
    })


@login_required
def submit_challenge(request, pk):
    """Submit to a challenge."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can submit to challenges.')
        return redirect('challenges:challenge_list')

    challenge = get_object_or_404(Challenge, pk=pk)

    if not challenge.is_active:
        messages.error(request, 'This challenge is not currently active.')
        return redirect('challenges:challenge_detail', pk=challenge.id)

    # Check if already submitted
    if ChallengeSubmission.objects.filter(challenge=challenge, student=request.user).exists():
        messages.info(request, 'You have already submitted to this challenge.')
        return redirect('challenges:challenge_detail', pk=challenge.id)

    if request.method == 'POST':
        form = ChallengeSubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.challenge = challenge
            submission.student = request.user
            submission.save()
            messages.success(request, 'Challenge submission submitted successfully.')
            return redirect('challenges:challenge_detail', pk=challenge.id)
    else:
        form = ChallengeSubmissionForm()

    return render(request, 'challenges/submit_challenge.html', {
        'form': form,
        'challenge': challenge,
    })


@login_required
def my_submissions(request):
    """View current student's challenge submissions."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view submissions.')
        return redirect('challenges:challenge_list')

    submissions = request.user.challenge_submissions.all().select_related('challenge').order_by('-submitted_at')
    paginator = Paginator(submissions, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'challenges/my_submissions.html', {'page_obj': page_obj})


@staff_member_required
def admin_challenges(request):
    """Admin view: list all challenges."""
    challenges = Challenge.objects.all().select_related('created_by').order_by('-created_at')
    paginator = Paginator(challenges, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'challenges/admin_challenges.html', {
        'page_obj': page_obj,
    })


@staff_member_required
def review_submission(request, submission_id, action):
    """Admin review of a challenge submission."""
    submission = get_object_or_404(ChallengeSubmission, pk=submission_id)

    if action == 'accept':
        with transaction.atomic():
            # Re-fetch submission with lock to prevent concurrent modifications
            submission = ChallengeSubmission.objects.select_for_update().get(pk=submission_id)
            
            # Check if already processed to prevent duplicate rewards
            if submission.status != ChallengeSubmission.STATUS_PENDING:
                messages.error(request, 'This submission has already been processed.')
                return redirect('challenges:challenge_detail', pk=submission.challenge.id)
            
            submission.status = ChallengeSubmission.STATUS_ACCEPTED
            submission.reward_awarded = submission.challenge.reward_credits

            # Award credits to student atomically
            student = submission.student
            User.objects.filter(pk=student.pk).update(
                credits_balance=F('credits_balance') + submission.reward_awarded
            )
            student.refresh_from_db()

            from exchanges.models import CreditTransaction
            CreditTransaction.objects.create(
                student=student,
                amount=submission.reward_awarded,
                type=CreditTransaction.TYPE_EARNED,
                reference=f'Challenge: {submission.challenge.title}',
                description=f'Reward for accepted challenge submission.',
            )

            submission.reviewed_by = request.user
            submission.reviewed_at = timezone.now()
            submission.save()
            messages.success(request, f'Submission accepted. {submission.reward_awarded} credits awarded.')
    elif action == 'reject':
        with transaction.atomic():
            submission = ChallengeSubmission.objects.select_for_update().get(pk=submission_id)
            if submission.status != ChallengeSubmission.STATUS_PENDING:
                messages.error(request, 'This submission has already been processed.')
                return redirect('challenges:admin_challenges')
            
            submission.status = ChallengeSubmission.STATUS_REJECTED
            submission.reviewed_by = request.user
            submission.reviewed_at = timezone.now()
            submission.save()
            messages.success(request, 'Submission rejected.')
    else:
        messages.error(request, 'Invalid action.')
        return redirect('challenges:admin_challenges')

    return redirect('challenges:challenge_detail', pk=submission.challenge.id)