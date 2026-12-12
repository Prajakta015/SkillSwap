"""
Gamification Service

Handles badge awarding, streak tracking, contribution points, and leaderboard
updates based on actual student activity. All logic is transparent and
triggered by real events in the system.
"""

from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import date, timedelta
from django.db import models
from django.db.models import Count, Sum, Q

from .models import (
    AchievementBadge, UserBadge,
    LearningStreak, TeachingStreak,
    ContributionLevel, MonthlyLeaderboard,
    ChallengeParticipation, VerifiedSkillAchievement,
)
from exchanges.models import ExchangeRequest, Session, Review, CreditTransaction
from skills.models import SkillListing, SkillVerification
from challenges.models import ChallengeSubmission
from messaging.models import Connection, Message

User = get_user_model()


class GamificationService:
    """Central service for all gamification logic."""

    @staticmethod
    def award_badge(student, badge_slug, reason=''):
        """Award a badge to a student if they don't already have it."""
        try:
            badge = AchievementBadge.objects.get(slug=badge_slug, is_active=True)
        except AchievementBadge.DoesNotExist:
            return False

        badge_obj, created = UserBadge.objects.get_or_create(
            user=student,
            badge=badge,
            defaults={'reason': reason},
        )
        return created

    @staticmethod
    def check_and_award_badges(student):
        """Check all badge criteria and award any new badges."""
        awards = []

        # First Skill Shared - student has at least one active teach listing
        teach_count = SkillListing.objects.filter(student=student, type='teach', is_active=True).count()
        if teach_count >= 1:
            if GamificationService.award_badge(student, 'first-skill-shared',
                                               f'Shared first skill: teaching {teach_count} skill(s)'):
                awards.append('first-skill-shared')

        # First Session Completed - student has at least one completed session
        completed_sessions = Session.objects.filter(
            models.Q(exchange__learner=student) | models.Q(exchange__teacher=student),
            status='completed'
        ).count()
        if completed_sessions >= 1:
            if GamificationService.award_badge(student, 'first-session-completed',
                                               f'Completed {completed_sessions} session(s)'):
                awards.append('first-session-completed')

        # Community Helper - student has given at least 5 reviews
        reviews_given = Review.objects.filter(reviewer=student).count()
        if reviews_given >= 5:
            if GamificationService.award_badge(student, 'community-helper',
                                               f'Given {reviews_given} review(s)'):
                awards.append('community-helper')

        # Consistent Learner - student has learning streak of 7+ days
        try:
            streak = LearningStreak.objects.get(student=student)
            if streak.current_streak >= 7:
                if GamificationService.award_badge(student, 'consistent-learner',
                                                   f'{streak.current_streak} day learning streak'):
                    awards.append('consistent-learner')
        except LearningStreak.DoesNotExist:
            pass

        # Top Mentor - student has taught at least 10 sessions
        sessions_taught = Session.objects.filter(
            exchange__teacher=student, status='completed'
        ).count()
        if sessions_taught >= 10:
            if GamificationService.award_badge(student, 'top-mentor',
                                               f'Taught {sessions_taught} session(s)'):
                awards.append('top-mentor')

        # Project Builder - student has at least one project
        from portfolios.models import Project
        project_count = Project.objects.filter(student=student).count()
        if project_count >= 1:
            if GamificationService.award_badge(student, 'project-builder',
                                               f'Created {project_count} project(s)'):
                awards.append('project-builder')

        # Verified Skill - student has at least one verified skill
        verified_count = SkillVerification.objects.filter(
            student=student, status='verified'
        ).count()
        if verified_count >= 1:
            if GamificationService.award_badge(student, 'verified-skill',
                                               f'{verified_count} skill(s) verified'):
                awards.append('verified-skill')

        return awards

    @staticmethod
    def update_learning_streak(student):
        """Update learning streak when a student completes a learning session."""
        streak, created = LearningStreak.objects.get_or_create(student=student)

        today = date.today()
        if streak.last_activity_date:
            delta = (today - streak.last_activity_date).days
            if delta == 1:
                # Consecutive day
                streak.current_streak += 1
            elif delta > 1:
                # Streak broken
                streak.current_streak = 1
            # delta == 0 means already updated today
        else:
            streak.current_streak = 1

        streak.last_activity_date = today
        if streak.current_streak > streak.longest_streak:
            streak.longest_streak = streak.current_streak
        streak.save()

        return streak.current_streak

    @staticmethod
    def update_teaching_streak(student):
        """Update teaching streak when a student completes a teaching session."""
        streak, created = TeachingStreak.objects.get_or_create(student=student)

        today = date.today()
        if streak.last_activity_date:
            delta = (today - streak.last_activity_date).days
            if delta == 1:
                streak.current_streak += 1
            elif delta > 1:
                streak.current_streak = 1
        else:
            streak.current_streak = 1

        streak.last_activity_date = today
        if streak.current_streak > streak.longest_streak:
            streak.longest_streak = streak.current_streak
        streak.save()

        return streak.current_streak

    @staticmethod
    def update_contribution_level(student):
        """Update contribution level and points based on student activity."""
        level, created = ContributionLevel.objects.get_or_create(student=student)

        # Calculate points from various activities
        sessions_taught = Session.objects.filter(
            exchange__teacher=student, status='completed'
        ).count()
        sessions_learned = Session.objects.filter(
            exchange__learner=student, status='completed'
        ).count()
        reviews_given = Review.objects.filter(reviewer=student).count()
        listings_created = SkillListing.objects.filter(student=student, is_active=True).count()
        verifications = SkillVerification.objects.filter(student=student, status='verified').count()
        challenges_accepted = ChallengeParticipation.objects.filter(
            student=student, accepted=True
        ).count()

        # Calculate total points
        total_points = (
            sessions_taught * 10 +
            sessions_learned * 5 +
            reviews_given * 2 +
            listings_created * 5 +
            verifications * 10 +
            challenges_accepted * 15
        )

        level.total_points = total_points
        level.level = max(1, total_points // 100 + 1)

        # Set level name
        if level.level >= 10:
            level.level_name = 'Grand Master'
        elif level.level >= 7:
            level.level_name = 'Expert'
        elif level.level >= 5:
            level.level_name = 'Advanced'
        elif level.level >= 3:
            level.level_name = 'Intermediate'
        else:
            level.level_name = 'Beginner'

        level.save()
        return level

    @staticmethod
    def update_monthly_leaderboard(student, month=None, year=None):
        """Update monthly leaderboard entry for a student."""
        if month is None:
            month = timezone.now().month
        if year is None:
            year = timezone.now().year

        # Calculate points for the month
        month_start = date(year, month, 1)
        if month == 12:
            month_end = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            month_end = date(year, month + 1, 1) - timedelta(days=1)

        sessions_taught = Session.objects.filter(
            exchange__teacher=student, status='completed',
            updated_at__date__gte=month_start, updated_at__date__lte=month_end
        ).count()
        sessions_learned = Session.objects.filter(
            exchange__learner=student, status='completed',
            updated_at__date__gte=month_start, updated_at__date__lte=month_end
        ).count()
        reviews_given = Review.objects.filter(
            reviewer=student, created_at__date__gte=month_start,
            created_at__date__lte=month_end
        ).count()

        points = sessions_taught * 10 + sessions_learned * 5 + reviews_given * 2

        leaderboard, created = MonthlyLeaderboard.objects.update_or_create(
            student=student, month=month, year=year,
            defaults={
                'points': points,
                'sessions_taught': sessions_taught,
                'sessions_learned': sessions_learned,
                'reviews_given': reviews_given,
            }
        )
        return leaderboard

    @staticmethod
    def update_leaderboard_ranks(month=None, year=None):
        """Update ranks for all students in the monthly leaderboard."""
        if month is None:
            month = timezone.now().month
        if year is None:
            year = timezone.now().year

        entries = MonthlyLeaderboard.objects.filter(month=month, year=year).order_by('-points')
        for rank, entry in enumerate(entries, 1):
            entry.rank = rank
            entry.save(update_fields=['rank'])

    @staticmethod
    def record_challenge_participation(student, challenge, submitted=False, accepted=False, points_earned=0):
        """Record a student's challenge participation."""
        participation, created = ChallengeParticipation.objects.update_or_create(
            student=student, challenge=challenge,
            defaults={
                'submitted': submitted,
                'accepted': accepted,
                'points_earned': points_earned,
            }
        )
        return participation

    @staticmethod
    def record_verified_skill(student, skill_name):
        """Record a verified skill achievement."""
        achievement, created = VerifiedSkillAchievement.objects.get_or_create(
            student=student, skill_name=skill_name,
        )
        return created

    @staticmethod
    def process_session_completion(session):
        """Process all gamification updates when a session is completed."""
        if session.status != 'completed':
            return

        learner = session.exchange.learner
        teacher = session.exchange.teacher

        # Update streaks
        GamificationService.update_learning_streak(learner)
        GamificationService.update_teaching_streak(teacher)

        # Update contribution levels
        GamificationService.update_contribution_level(learner)
        GamificationService.update_contribution_level(teacher)

        # Update monthly leaderboard
        GamificationService.update_monthly_leaderboard(learner)
        GamificationService.update_monthly_leaderboard(teacher)
        GamificationService.update_leaderboard_ranks()

        # Check and award badges
        GamificationService.check_and_award_badges(learner)
        GamificationService.check_and_award_badges(teacher)

    @staticmethod
    def process_listing_created(listing):
        """Process gamification when a skill listing is created."""
        if listing.student.role != 'student':
            return
        GamificationService.update_contribution_level(listing.student)
        GamificationService.check_and_award_badges(listing.student)

    @staticmethod
    def process_verification_approved(verification):
        """Process gamification when a skill verification is approved."""
        if verification.student.role != 'student':
            return
        GamificationService.update_contribution_level(verification.student)
        GamificationService.record_verified_skill(verification.student, verification.skill.name)
        GamificationService.check_and_award_badges(verification.student)

    @staticmethod
    def process_challenge_accepted(submission):
        """Process gamification when a challenge submission is accepted."""
        if submission.student.role != 'student':
            return
        GamificationService.record_challenge_participation(
            submission.student, submission.challenge,
            submitted=True, accepted=True, points_earned=submission.reward_awarded
        )
        GamificationService.update_contribution_level(submission.student)
        GamificationService.check_and_award_badges(submission.student)