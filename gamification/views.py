from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.http import JsonResponse
from datetime import date, timedelta

from .models import (
    AchievementBadge, UserBadge,
    LearningStreak, TeachingStreak,
    ContributionLevel, MonthlyLeaderboard,
    ChallengeParticipation, VerifiedSkillAchievement,
)
from .service import GamificationService
from exchanges.models import ExchangeRequest, Session, Review, CreditTransaction
from skills.models import SkillListing, SkillVerification
from challenges.models import ChallengeSubmission

User = get_user_model()


# ---------- Gamification Dashboard ----------

@login_required
def gamification_dashboard(request):
    """Main gamification dashboard with badges, streaks, levels, and leaderboards."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can access the gamification dashboard.')
        return redirect('skills:marketplace')

    # Get user badges
    user_badges = UserBadge.objects.filter(user=request.user).select_related('badge').order_by('-earned_at')

    # Get streaks
    try:
        learning_streak = LearningStreak.objects.get(student=request.user)
    except LearningStreak.DoesNotExist:
        learning_streak = None

    try:
        teaching_streak = TeachingStreak.objects.get(student=request.user)
    except TeachingStreak.DoesNotExist:
        teaching_streak = None

    # Get contribution level
    try:
        contribution = ContributionLevel.objects.get(student=request.user)
    except ContributionLevel.DoesNotExist:
        contribution = None

    # Get current month leaderboard
    now = timezone.now()
    try:
        leaderboard_entry = MonthlyLeaderboard.objects.get(
            student=request.user, month=now.month, year=now.year
        )
    except MonthlyLeaderboard.DoesNotExist:
        leaderboard_entry = None

    # Get top 10 leaderboard for current month
    top_leaderboard = MonthlyLeaderboard.objects.filter(
        month=now.month, year=now.year
    ).select_related('student').order_by('rank')[:10]

    # Get verified skills
    verified_skills = VerifiedSkillAchievement.objects.filter(student=request.user).order_by('-verified_at')[:10]

    # Get challenge participations
    challenge_participations = ChallengeParticipation.objects.filter(
        student=request.user
    ).select_related('challenge').order_by('-participated_at')[:10]

    # Get available badges not yet earned
    earned_badge_ids = user_badges.values_list('badge_id', flat=True)
    available_badges = AchievementBadge.objects.filter(is_active=True).exclude(id__in=earned_badge_ids)

    context = {
        'user_badges': user_badges,
        'learning_streak': learning_streak,
        'teaching_streak': teaching_streak,
        'contribution': contribution,
        'leaderboard_entry': leaderboard_entry,
        'top_leaderboard': top_leaderboard,
        'verified_skills': verified_skills,
        'challenge_participations': challenge_participations,
        'available_badges': available_badges,
        'total_badges_earned': user_badges.count(),
        'total_badges_available': AchievementBadge.objects.filter(is_active=True).count(),
    }

    return render(request, 'gamification/dashboard.html', context)


# ---------- Badges ----------

@login_required
def badge_list(request):
    """List all available badges."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view badges.')
        return redirect('skills:marketplace')

    badges = AchievementBadge.objects.filter(is_active=True).order_by('tier', 'name')
    earned_badge_ids = UserBadge.objects.filter(user=request.user).values_list('badge_id', flat=True)

    for badge in badges:
        badge.is_earned = badge.id in earned_badge_ids

    return render(request, 'gamification/badge_list.html', {
        'badges': badges,
    })


@login_required
def badge_detail(request, slug):
    """View details of a specific badge."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view badge details.')
        return redirect('skills:marketplace')

    badge = get_object_or_404(AchievementBadge, slug=slug, is_active=True)
    is_earned = UserBadge.objects.filter(user=request.user, badge=badge).exists()
    user_badge = UserBadge.objects.filter(user=request.user, badge=badge).first()

    # Get other students who have earned this badge
    other_earners = UserBadge.objects.filter(badge=badge).select_related('user').order_by('earned_at')[:10]

    return render(request, 'gamification/badge_detail.html', {
        'badge': badge,
        'is_earned': is_earned,
        'user_badge': user_badge,
        'other_earners': other_earners,
    })


@login_required
def my_badges(request):
    """View all badges earned by the student."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view their badges.')
        return redirect('skills:marketplace')

    user_badges = UserBadge.objects.filter(user=request.user).select_related('badge').order_by('-earned_at')

    return render(request, 'gamification/my_badges.html', {
        'user_badges': user_badges,
    })


# ---------- Streaks ----------

@login_required
def streak_details(request):
    """View detailed streak information."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view streak details.')
        return redirect('skills:marketplace')

    try:
        learning_streak = LearningStreak.objects.get(student=request.user)
    except LearningStreak.DoesNotExist:
        learning_streak = None

    try:
        teaching_streak = TeachingStreak.objects.get(student=request.user)
    except TeachingStreak.DoesNotExist:
        teaching_streak = None

    return render(request, 'gamification/streak_details.html', {
        'learning_streak': learning_streak,
        'teaching_streak': teaching_streak,
    })


# ---------- Leaderboard ----------

@login_required
def leaderboard(request):
    """View the monthly leaderboard."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view the leaderboard.')
        return redirect('skills:marketplace')

    now = timezone.now()
    month = int(request.GET.get('month', now.month))
    year = int(request.GET.get('year', now.year))

    leaderboard = MonthlyLeaderboard.objects.filter(
        month=month, year=year
    ).select_related('student').order_by('rank')

    paginator = Paginator(leaderboard, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Get all months/years for filter
    months = range(1, 13)
    years = range(2024, now.year + 1)

    return render(request, 'gamification/leaderboard.html', {
        'page_obj': page_obj,
        'month': month,
        'year': year,
        'months': months,
        'years': years,
    })


# ---------- Contribution ----------

@login_required
def contribution_details(request):
    """View contribution level details."""
    if request.user.role != 'student':
        messages.error(request, 'Only students can view contribution details.')
        return redirect('skills:marketplace')

    try:
        contribution = ContributionLevel.objects.get(student=request.user)
    except ContributionLevel.DoesNotExist:
        contribution = None

    # Calculate activity breakdown
    sessions_taught = Session.objects.filter(
        exchange__teacher=request.user, status='completed'
    ).count()
    sessions_learned = Session.objects.filter(
        exchange__learner=request.user, status='completed'
    ).count()
    reviews_given = Review.objects.filter(reviewer=request.user).count()
    listings_created = SkillListing.objects.filter(student=request.user, is_active=True).count()
    verifications = SkillVerification.objects.filter(student=request.user, status='verified').count()
    challenges_accepted = ChallengeParticipation.objects.filter(
        student=request.user, accepted=True
    ).count()

    context = {
        'contribution': contribution,
        'sessions_taught': sessions_taught,
        'sessions_learned': sessions_learned,
        'reviews_given': reviews_given,
        'listings_created': listings_created,
        'verifications': verifications,
        'challenges_accepted': challenges_accepted,
    }

    return render(request, 'gamification/contribution_details.html', context)


# ---------- Admin ----------

@staff_member_required
def admin_badges(request):
    """Admin view: manage badges."""
    badges = AchievementBadge.objects.all().order_by('tier', 'name')
    return render(request, 'gamification/admin_badges.html', {
        'badges': badges,
    })


@staff_member_required
def admin_leaderboard(request):
    """Admin view: manage leaderboards."""
    now = timezone.now()
    month = int(request.GET.get('month', now.month))
    year = int(request.GET.get('year', now.year))

    leaderboard = MonthlyLeaderboard.objects.filter(
        month=month, year=year
    ).select_related('student').order_by('rank')

    paginator = Paginator(leaderboard, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    months = range(1, 13)
    years = range(2024, now.year + 1)

    return render(request, 'gamification/admin_leaderboard.html', {
        'page_obj': page_obj,
        'month': month,
        'year': year,
        'months': months,
        'years': years,
    })


# ---------- AJAX ----------

@login_required
def check_new_badges(request):
    """AJAX endpoint to check for new badges."""
    if request.user.role != 'student':
        return JsonResponse({'error': 'Only students'}, status=403)

    awards = GamificationService.check_and_award_badges(request.user)
    return JsonResponse({'new_badges': awards, 'count': len(awards)})