from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import date, timedelta
from gamification.models import (
    AchievementBadge, UserBadge,
    LearningStreak, TeachingStreak,
    ContributionLevel, MonthlyLeaderboard,
    ChallengeParticipation, VerifiedSkillAchievement,
)
from gamification.service import GamificationService

User = get_user_model()


class AchievementBadgeModelTests(TestCase):
    """Test AchievementBadge model functionality."""

    def setUp(self):
        self.badge = AchievementBadge.objects.create(
            name='Test Badge',
            slug='test-badge',
            description='A test badge',
            tier='bronze',
            category='learning',
            icon='fa-badge',
            color='#2563eb',
            criteria='Test criteria',
            is_active=True,
        )

    def test_create_badge(self):
        """Test creating a badge."""
        self.assertEqual(self.badge.name, 'Test Badge')
        self.assertEqual(self.badge.slug, 'test-badge')
        self.assertEqual(self.badge.tier, 'bronze')
        self.assertEqual(self.badge.category, 'learning')
        self.assertTrue(self.badge.is_active)

    def test_badge_str(self):
        """Test string representation."""
        expected = 'Test Badge (Bronze)'
        self.assertEqual(str(self.badge), expected)

    def test_badge_tier_choices(self):
        """Test all tier choices."""
        for tier, label in AchievementBadge.BADGE_TIER_CHOICES:
            badge = AchievementBadge.objects.create(
                name=f'{label} Badge',
                slug=f'{tier}-badge',
                description='Test',
                tier=tier,
                category='learning',
            )
            self.assertEqual(badge.tier, tier)

    def test_badge_category_choices(self):
        """Test all category choices."""
        for category, label in AchievementBadge.CATEGORY_CHOICES:
            badge = AchievementBadge.objects.create(
                name=f'{label} Badge',
                slug=f'{category}-badge',
                description='Test',
                category=category,
            )
            self.assertEqual(badge.category, category)

    def test_badge_ordering(self):
        """Test badges ordered by tier then name."""
        # Create badges fresh for this test (not using setUp badge)
        AchievementBadge.objects.filter(slug__in=['a-badge', 'b-badge', 'c-badge']).delete()
        AchievementBadge.objects.create(name='A Badge', slug='a-badge', tier='silver', category='learning')
        AchievementBadge.objects.create(name='B Badge', slug='b-badge', tier='bronze', category='learning')
        AchievementBadge.objects.create(name='C Badge', slug='c-badge', tier='bronze', category='teaching')

        badges = list(AchievementBadge.objects.filter(slug__in=['a-badge', 'b-badge', 'c-badge']))
        self.assertEqual(badges[0].name, 'B Badge')  # bronze first
        self.assertEqual(badges[1].name, 'C Badge')  # bronze second
        self.assertEqual(badges[2].name, 'A Badge')  # silver


class UserBadgeModelTests(TestCase):
    """Test UserBadge model functionality."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        self.badge = AchievementBadge.objects.create(
            name='Test Badge',
            slug='test-badge',
            description='A test badge',
            tier='bronze',
            category='learning',
        )

    def test_create_user_badge(self):
        """Test creating a user badge."""
        user_badge = UserBadge.objects.create(
            user=self.student,
            badge=self.badge,
            reason='Test reason',
        )
        self.assertEqual(user_badge.user, self.student)
        self.assertEqual(user_badge.badge, self.badge)
        self.assertEqual(user_badge.reason, 'Test reason')

    def test_user_badge_str(self):
        """Test string representation."""
        user_badge = UserBadge.objects.create(user=self.student, badge=self.badge)
        expected = f'{self.student.email} — {self.badge.name}'
        self.assertEqual(str(user_badge), expected)

    def test_unique_together_user_badge(self):
        """Test user can only earn a badge once."""
        UserBadge.objects.create(user=self.student, badge=self.badge)
        with self.assertRaises(Exception):
            UserBadge.objects.create(user=self.student, badge=self.badge)

    def test_ordering(self):
        """Test user badges ordered by earned_at descending."""
        user_badge1 = UserBadge.objects.create(user=self.student, badge=self.badge)
        import time
        time.sleep(0.01)
        badge2 = AchievementBadge.objects.create(name='Badge 2', slug='badge-2', tier='silver', category='learning')
        user_badge2 = UserBadge.objects.create(user=self.student, badge=badge2)

        user_badges = list(UserBadge.objects.filter(user=self.student))
        self.assertEqual(user_badges[0], user_badge2)
        self.assertEqual(user_badges[1], user_badge1)


class LearningStreakModelTests(TestCase):
    """Test LearningStreak model functionality."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )

    def test_create_learning_streak(self):
        """Test creating a learning streak."""
        streak = LearningStreak.objects.create(
            student=self.student,
            current_streak=5,
            longest_streak=10,
            last_activity_date=date.today(),
        )
        self.assertEqual(streak.current_streak, 5)
        self.assertEqual(streak.longest_streak, 10)

    def test_learning_streak_str(self):
        """Test string representation."""
        streak = LearningStreak.objects.create(student=self.student, current_streak=7)
        expected = f'{self.student.email} — 7 day streak'
        self.assertEqual(str(streak), expected)

    def test_ordering(self):
        """Test streaks ordered by current_streak descending."""
        LearningStreak.objects.create(student=self.student, current_streak=5)
        student2 = User.objects.create_user(email='s2@example.com', password='test', role='student')
        LearningStreak.objects.create(student=student2, current_streak=10)

        streaks = list(LearningStreak.objects.all())
        self.assertEqual(streaks[0].current_streak, 10)
        self.assertEqual(streaks[1].current_streak, 5)


class TeachingStreakModelTests(TestCase):
    """Test TeachingStreak model functionality."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )

    def test_create_teaching_streak(self):
        """Test creating a teaching streak."""
        streak = TeachingStreak.objects.create(
            student=self.student,
            current_streak=3,
            longest_streak=5,
            last_activity_date=date.today(),
        )
        self.assertEqual(streak.current_streak, 3)
        self.assertEqual(streak.longest_streak, 5)

    def test_teaching_streak_str(self):
        """Test string representation."""
        streak = TeachingStreak.objects.create(student=self.student, current_streak=4)
        expected = f'{self.student.email} — 4 day teaching streak'
        self.assertEqual(str(streak), expected)


class ContributionLevelModelTests(TestCase):
    """Test ContributionLevel model functionality."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )

    def test_create_contribution_level(self):
        """Test creating a contribution level."""
        level = ContributionLevel.objects.create(
            student=self.student,
            total_points=150,
            level=2,
            level_name='Intermediate',
        )
        self.assertEqual(level.total_points, 150)
        self.assertEqual(level.level, 2)
        self.assertEqual(level.level_name, 'Intermediate')

    def test_contribution_level_str(self):
        """Test string representation."""
        level = ContributionLevel.objects.create(student=self.student, level=3, level_name='Advanced')
        expected = f'{self.student.email} — Level 3 (Advanced)'
        self.assertEqual(str(level), expected)

    def test_progress_to_next_level(self):
        """Test progress_to_next_level property."""
        level = ContributionLevel.objects.create(student=self.student, total_points=150, level=2)
        # Level 2: points_for_current = 100, points_for_next = 200
        # progress = ((150 - 100) / (200 - 100)) * 100 = 50%
        self.assertEqual(level.progress_to_next_level, 50.0)

    def test_progress_to_next_level_max(self):
        """Test progress_to_next_level caps at 100%."""
        level = ContributionLevel.objects.create(student=self.student, total_points=250, level=2)
        # Level 2: points_for_current = 100, points_for_next = 200
        # progress = ((250 - 100) / 100) * 100 = 150% -> capped at 100%
        self.assertEqual(level.progress_to_next_level, 100.0)

    def test_progress_to_next_level_min(self):
        """Test progress_to_next_level minimum is 0%."""
        level = ContributionLevel.objects.create(student=self.student, total_points=50, level=1)
        # Level 1: points_for_current = 0, points_for_next = 100
        # progress = ((50 - 0) / 100) * 100 = 50%
        self.assertEqual(level.progress_to_next_level, 50.0)

    def test_ordering(self):
        """Test contribution levels ordered by total_points descending."""
        ContributionLevel.objects.create(student=self.student, total_points=100)
        student2 = User.objects.create_user(email='s2@example.com', password='test', role='student')
        ContributionLevel.objects.create(student=student2, total_points=200)

        levels = list(ContributionLevel.objects.all())
        self.assertEqual(levels[0].total_points, 200)
        self.assertEqual(levels[1].total_points, 100)


class MonthlyLeaderboardModelTests(TestCase):
    """Test MonthlyLeaderboard model functionality."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )

    def test_create_leaderboard_entry(self):
        """Test creating a leaderboard entry."""
        entry = MonthlyLeaderboard.objects.create(
            student=self.student,
            month=12,
            year=2024,
            points=100,
            sessions_taught=5,
            sessions_learned=10,
            reviews_given=3,
            rank=1,
        )
        self.assertEqual(entry.points, 100)
        self.assertEqual(entry.rank, 1)

    def test_leaderboard_str(self):
        """Test string representation."""
        entry = MonthlyLeaderboard.objects.create(
            student=self.student, month=1, year=2024, rank=1
        )
        expected = f'{self.student.email} — January 2024 (Rank #1)'
        self.assertEqual(str(entry), expected)

    def test_unique_together_student_month_year(self):
        """Test unique constraint on student, month, year."""
        MonthlyLeaderboard.objects.create(student=self.student, month=1, year=2024)
        with self.assertRaises(Exception):
            MonthlyLeaderboard.objects.create(student=self.student, month=1, year=2024)

    def test_ordering(self):
        """Test leaderboard ordered by points descending."""
        MonthlyLeaderboard.objects.create(student=self.student, month=1, year=2024, points=50)
        student2 = User.objects.create_user(email='s2@example.com', password='test', role='student')
        MonthlyLeaderboard.objects.create(student=student2, month=1, year=2024, points=100)

        entries = list(MonthlyLeaderboard.objects.all())
        self.assertEqual(entries[0].points, 100)
        self.assertEqual(entries[1].points, 50)


class ChallengeParticipationModelTests(TestCase):
    """Test ChallengeParticipation model functionality."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        from challenges.models import Challenge
        admin_user = User.objects.create_user(
            email='admin@example.com', password='testpass123', role='admin'
        )
        self.challenge = Challenge.objects.create(
            title='Test Challenge',
            description='Test',
            reward_credits=100,
            start_date=timezone.now() - timedelta(days=1),
            end_date=timezone.now() + timedelta(days=10),
            status='active',
            created_by=admin_user,
        )

    def test_create_challenge_participation(self):
        """Test creating a challenge participation."""
        participation = ChallengeParticipation.objects.create(
            student=self.student,
            challenge=self.challenge,
            submitted=True,
            accepted=True,
            points_earned=100,
        )
        self.assertTrue(participation.submitted)
        self.assertTrue(participation.accepted)
        self.assertEqual(participation.points_earned, 100)

    def test_challenge_participation_str(self):
        """Test string representation."""
        participation = ChallengeParticipation.objects.create(
            student=self.student, challenge=self.challenge
        )
        expected = f'{self.student.email} — {self.challenge.title}'
        self.assertEqual(str(participation), expected)

    def test_unique_together_student_challenge(self):
        """Test unique constraint on student, challenge."""
        ChallengeParticipation.objects.create(student=self.student, challenge=self.challenge)
        with self.assertRaises(Exception):
            ChallengeParticipation.objects.create(student=self.student, challenge=self.challenge)


class VerifiedSkillAchievementModelTests(TestCase):
    """Test VerifiedSkillAchievement model functionality."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )

    def test_create_verified_skill_achievement(self):
        """Test creating a verified skill achievement."""
        achievement = VerifiedSkillAchievement.objects.create(
            student=self.student,
            skill_name='Python',
        )
        self.assertEqual(achievement.skill_name, 'Python')

    def test_verified_skill_achievement_str(self):
        """Test string representation."""
        achievement = VerifiedSkillAchievement.objects.create(
            student=self.student, skill_name='Django'
        )
        expected = f'{self.student.email} — Django verified'
        self.assertEqual(str(achievement), expected)

    def test_ordering(self):
        """Test achievements ordered by verified_at descending."""
        VerifiedSkillAchievement.objects.create(student=self.student, skill_name='Python')
        import time
        time.sleep(0.01)
        VerifiedSkillAchievement.objects.create(student=self.student, skill_name='Django')

        achievements = list(VerifiedSkillAchievement.objects.filter(student=self.student))
        self.assertEqual(achievements[0].skill_name, 'Django')
        self.assertEqual(achievements[1].skill_name, 'Python')


class GamificationServiceTests(TestCase):
    """Test GamificationService functionality."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        self.teacher = User.objects.create_user(
            email='teacher@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        self.admin_user = User.objects.create_user(
            email='admin@example.com',
            password='testpass123',
            role='admin',
            is_staff=True,
            is_email_verified=True,
        )
        from skills.models import Skill
        self.skill = Skill.objects.create(name='Python', category='Programming')
        from skills.models import SkillListing
        self.listing = SkillListing.objects.create(
            student=self.teacher,
            skill=self.skill,
            title='Python Tutoring',
            type='teach',
            is_active=True,
            experience_level='intermediate',
            credits_per_hour=10,
        )

    def test_award_badge(self):
        """Test awarding a badge."""
        badge = AchievementBadge.objects.create(
            name='Test Badge',
            slug='test-badge',
            description='Test',
            tier='bronze',
            category='learning',
        )

        result = GamificationService.award_badge(self.student, 'test-badge', 'Test reason')
        self.assertTrue(result)

        user_badge = UserBadge.objects.get(user=self.student, badge=badge)
        self.assertEqual(user_badge.reason, 'Test reason')

    def test_award_badge_already_earned(self):
        """Test awarding already earned badge returns False."""
        badge = AchievementBadge.objects.create(
            name='Test Badge',
            slug='test-badge',
            description='Test',
            tier='bronze',
            category='learning',
        )
        UserBadge.objects.create(user=self.student, badge=badge)

        result = GamificationService.award_badge(self.student, 'test-badge')
        self.assertFalse(result)

    def test_award_badge_not_found(self):
        """Test awarding non-existent badge returns False."""
        result = GamificationService.award_badge(self.student, 'non-existent')
        self.assertFalse(result)

    def test_update_learning_streak_first_day(self):
        """Test learning streak on first day."""
        streak = GamificationService.update_learning_streak(self.student)
        self.assertEqual(streak, 1)

        streak_obj = LearningStreak.objects.get(student=self.student)
        self.assertEqual(streak_obj.current_streak, 1)
        self.assertEqual(streak_obj.longest_streak, 1)
        self.assertEqual(streak_obj.last_activity_date, date.today())

    def test_update_learning_streak_consecutive_day(self):
        """Test learning streak on consecutive day."""
        LearningStreak.objects.create(
            student=self.student,
            current_streak=3,
            longest_streak=5,
            last_activity_date=date.today() - timedelta(days=1),
        )

        streak = GamificationService.update_learning_streak(self.student)
        self.assertEqual(streak, 4)

        streak_obj = LearningStreak.objects.get(student=self.student)
        self.assertEqual(streak_obj.current_streak, 4)
        self.assertEqual(streak_obj.longest_streak, 5)

    def test_update_learning_streak_broken_streak(self):
        """Test learning streak when streak is broken."""
        LearningStreak.objects.create(
            student=self.student,
            current_streak=5,
            longest_streak=10,
            last_activity_date=date.today() - timedelta(days=5),
        )

        streak = GamificationService.update_learning_streak(self.student)
        self.assertEqual(streak, 1)

        streak_obj = LearningStreak.objects.get(student=self.student)
        self.assertEqual(streak_obj.current_streak, 1)
        self.assertEqual(streak_obj.longest_streak, 10)

    def test_update_learning_streak_same_day(self):
        """Test learning streak when already updated today."""
        LearningStreak.objects.create(
            student=self.student,
            current_streak=3,
            longest_streak=5,
            last_activity_date=date.today(),
        )

        streak = GamificationService.update_learning_streak(self.student)
        self.assertEqual(streak, 3)  # No change

        streak_obj = LearningStreak.objects.get(student=self.student)
        self.assertEqual(streak_obj.current_streak, 3)

    def test_update_teaching_streak(self):
        """Test teaching streak update (mirrors learning streak)."""
        TeachingStreak.objects.create(
            student=self.teacher,
            current_streak=2,
            longest_streak=3,
            last_activity_date=date.today() - timedelta(days=1),
        )

        streak = GamificationService.update_teaching_streak(self.teacher)
        self.assertEqual(streak, 3)

    def test_update_contribution_level(self):
        """Test contribution level update."""
        from exchanges.models import Session, ExchangeRequest, Review
        from skills.models import SkillListing, SkillVerification
        from challenges.models import Challenge
        from gamification.models import ChallengeParticipation

        # Create a session where student is the teacher (sessions_taught)
        teaching_listing = SkillListing.objects.create(
            student=self.student, skill=self.skill, title='Python Teaching', type='teach', 
            is_active=True, experience_level='intermediate', credits_per_hour=10,
        )
        teaching_exchange = ExchangeRequest.objects.create(
            learner=self.teacher, teacher=self.student, listing=teaching_listing,
            status='accepted', credits=10,
        )
        Session.objects.create(exchange=teaching_exchange, status='completed', scheduled_at=timezone.now())

        # Create a session where student is the learner (sessions_learned)
        learning_listing = SkillListing.objects.create(
            student=self.teacher, skill=self.skill, title='Python Learning', type='teach', 
            is_active=True, experience_level='intermediate', credits_per_hour=10,
        )
        learning_exchange = ExchangeRequest.objects.create(
            learner=self.student, teacher=self.teacher, listing=learning_listing,
            status='accepted', credits=10,
        )
        Session.objects.create(exchange=learning_exchange, status='completed', scheduled_at=timezone.now())

        # Create a review given by student - need a new exchange for the review session
        review_listing = SkillListing.objects.create(
            student=self.teacher, skill=self.skill, title='Python Review', type='teach', 
            is_active=True, experience_level='intermediate', credits_per_hour=10,
        )
        review_exchange = ExchangeRequest.objects.create(
            learner=self.student, teacher=self.teacher, listing=review_listing,
            status='accepted', credits=10,
        )
        review_session = Session.objects.create(exchange=review_exchange, status='completed', scheduled_at=timezone.now())
        Review.objects.create(session=review_session, reviewer=self.student, rated_student=self.teacher, rating=5, comment='Good')

        SkillListing.objects.create(student=self.student, skill=self.skill, title='Python', type='teach', is_active=True)
        SkillVerification.objects.create(student=self.student, skill=self.skill, status='verified')

        admin = User.objects.create_user(email='admin2@example.com', password='test', role='admin')
        challenge = Challenge.objects.create(
            title='Challenge', description='Test', reward_credits=50,
            start_date=timezone.now() - timedelta(days=1),
            end_date=timezone.now() + timedelta(days=10),
            status='active', created_by=admin,
        )
        ChallengeParticipation.objects.create(
            challenge=challenge, student=self.student, accepted=True
        )

        level = GamificationService.update_contribution_level(self.student)

        # Calculate expected points:
        # 1 session taught * 10 = 10
        # 2 sessions learned * 5 = 10 (learning + review session)
        # 1 review given * 2 = 2
        # 2 listings created * 5 = 10 (original 'Python' + teaching_listing)
        # 1 verification * 10 = 10
        # 1 challenge accepted * 15 = 15
        # Total = 57
        self.assertEqual(level.total_points, 57)
        self.assertEqual(level.level, 1)  # 47 // 100 + 1 = 1
        self.assertEqual(level.level_name, 'Beginner')

    def test_update_monthly_leaderboard(self):
        """Test monthly leaderboard update."""
        from exchanges.models import Session, ExchangeRequest, Review
        from skills.models import SkillListing, SkillVerification

        exchange = ExchangeRequest.objects.create(
            learner=self.student, teacher=self.teacher, listing=self.listing,
            status='accepted', credits=10,
        )
        session = Session.objects.create(exchange=exchange, status='completed', scheduled_at=timezone.now())
        Review.objects.create(session=session, reviewer=self.student, rated_student=self.teacher, rating=5, comment='Good')

        leaderboard = GamificationService.update_monthly_leaderboard(self.student)
        self.assertEqual(leaderboard.sessions_learned, 1)
        self.assertEqual(leaderboard.reviews_given, 1)
        self.assertEqual(leaderboard.points, 7)  # 1*5 + 1*2 = 7

    def test_update_leaderboard_ranks(self):
        """Test leaderboard rank updates."""
        student2 = User.objects.create_user(email='s2@example.com', password='test', role='student')
        MonthlyLeaderboard.objects.create(student=self.student, month=1, year=2024, points=50)
        MonthlyLeaderboard.objects.create(student=student2, month=1, year=2024, points=100)

        GamificationService.update_leaderboard_ranks(month=1, year=2024)

        entries = MonthlyLeaderboard.objects.filter(month=1, year=2024).order_by('rank')
        self.assertEqual(entries[0].student, student2)  # Higher points = rank 1
        self.assertEqual(entries[0].rank, 1)
        self.assertEqual(entries[1].student, self.student)
        self.assertEqual(entries[1].rank, 2)

    def test_record_challenge_participation(self):
        """Test recording challenge participation."""
        from challenges.models import Challenge
        admin = User.objects.create_user(email='admin3@example.com', password='test', role='admin')
        challenge = Challenge.objects.create(
            title='Test Challenge', description='Test', reward_credits=100,
            start_date=timezone.now() - timedelta(days=1),
            end_date=timezone.now() + timedelta(days=10),
            status='active', created_by=admin,
        )

        participation = GamificationService.record_challenge_participation(
            self.student, challenge, submitted=True, accepted=True, points_earned=100
        )
        self.assertTrue(participation.submitted)
        self.assertTrue(participation.accepted)
        self.assertEqual(participation.points_earned, 100)

    def test_record_verified_skill(self):
        """Test recording verified skill achievement."""
        created = GamificationService.record_verified_skill(self.student, 'Python')
        self.assertTrue(created)

        achievement = VerifiedSkillAchievement.objects.get(student=self.student)
        self.assertEqual(achievement.skill_name, 'Python')

    def test_check_and_award_badges_first_skill_shared(self):
        """Test checking badges for first skill shared."""
        from skills.models import SkillListing
        SkillListing.objects.create(student=self.student, skill=self.skill, title='Python', type='teach', is_active=True)

        badge = AchievementBadge.objects.create(
            name='First Skill Shared', slug='first-skill-shared', description='Test',
            tier='bronze', category='teaching',
        )

        awards = GamificationService.check_and_award_badges(self.student)
        self.assertIn('first-skill-shared', awards)

    def test_check_and_award_badges_first_session_completed(self):
        """Test checking badges for first session completed."""
        from exchanges.models import Session, ExchangeRequest
        exchange = ExchangeRequest.objects.create(
            learner=self.student, teacher=self.teacher, listing=self.listing,
            status='accepted', credits=10,
        )
        Session.objects.create(exchange=exchange, status='completed', scheduled_at=timezone.now())

        badge = AchievementBadge.objects.create(
            name='First Session', slug='first-session-completed', description='Test',
            tier='bronze', category='learning',
        )

        awards = GamificationService.check_and_award_badges(self.student)
        self.assertIn('first-session-completed', awards)

    def test_check_and_award_badges_community_helper(self):
        """Test checking badges for community helper (5+ reviews)."""
        from exchanges.models import Session, ExchangeRequest, Review
        from skills.models import SkillListing
        
        # Create 5 different exchanges and sessions to create 5 reviews
        for i in range(5):
            listing = SkillListing.objects.create(
                student=self.teacher, skill=self.skill, title=f'Python {i}', type='teach', 
                is_active=True, experience_level='intermediate', credits_per_hour=10,
            )
            exchange = ExchangeRequest.objects.create(
                learner=self.student, teacher=self.teacher, listing=listing,
                status='accepted', credits=10,
            )
            session = Session.objects.create(exchange=exchange, status='completed', scheduled_at=timezone.now())
            Review.objects.create(session=session, reviewer=self.student, rated_student=self.teacher, rating=5, comment=f'Review {i}')

        badge = AchievementBadge.objects.create(
            name='Community Helper', slug='community-helper', description='Test',
            tier='silver', category='community',
        )

        awards = GamificationService.check_and_award_badges(self.student)
        self.assertIn('community-helper', awards)

    def test_check_and_award_badges_consistent_learner(self):
        """Test checking badges for consistent learner (7+ day streak)."""
        LearningStreak.objects.create(
            student=self.student, current_streak=7, longest_streak=7,
            last_activity_date=date.today(),
        )

        badge = AchievementBadge.objects.create(
            name='Consistent Learner', slug='consistent-learner', description='Test',
            tier='gold', category='learning',
        )

        awards = GamificationService.check_and_award_badges(self.student)
        self.assertIn('consistent-learner', awards)

    def test_check_and_award_badges_top_mentor(self):
        """Test checking badges for top mentor (10+ sessions taught)."""
        from exchanges.models import Session, ExchangeRequest
        from skills.models import SkillListing
        
        # Create 10 different exchange requests where student is the teacher
        for i in range(10):
            # Student is teaching, so they are the teacher in the exchange
            listing = SkillListing.objects.create(
                student=self.student, skill=self.skill, title=f'Python {i}', type='teach', 
                is_active=True, experience_level='intermediate', credits_per_hour=10,
            )
            exchange = ExchangeRequest.objects.create(
                learner=self.teacher, teacher=self.student, listing=listing,
                status='accepted', credits=10,
            )
            Session.objects.create(exchange=exchange, status='completed', scheduled_at=timezone.now())

        badge = AchievementBadge.objects.create(
            name='Top Mentor', slug='top-mentor', description='Test',
            tier='gold', category='teaching',
        )

        awards = GamificationService.check_and_award_badges(self.student)
        self.assertIn('top-mentor', awards)

    def test_check_and_award_badges_project_builder(self):
        """Test checking badges for project builder."""
        from portfolios.models import Project, ProjectCategory
        category = ProjectCategory.objects.create(name='Web', slug='web')
        Project.objects.create(student=self.student, title='Project 1', description='Test', category=category)

        badge = AchievementBadge.objects.create(
            name='Project Builder', slug='project-builder', description='Test',
            tier='silver', category='portfolio',
        )

        awards = GamificationService.check_and_award_badges(self.student)
        self.assertIn('project-builder', awards)

    def test_check_and_award_badges_verified_skill(self):
        """Test checking badges for verified skill."""
        from skills.models import SkillVerification
        SkillVerification.objects.create(student=self.student, skill=self.skill, status='verified')

        badge = AchievementBadge.objects.create(
            name='Verified Skill', slug='verified-skill', description='Test',
            tier='silver', category='learning',
        )

        awards = GamificationService.check_and_award_badges(self.student)
        self.assertIn('verified-skill', awards)


class GamificationViewTests(TestCase):
    """Test Gamification views."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        self.student2 = User.objects.create_user(
            email='student2@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        self.admin_user = User.objects.create_user(
            email='admin@example.com',
            password='testpass123',
            role='admin',
            is_staff=True,
            is_email_verified=True,
        )
        from skills.models import Skill
        self.skill = Skill.objects.create(name='Python', category='Programming')

    def test_gamification_dashboard_requires_student(self):
        """Test dashboard requires student role."""
        self.client.login(email='admin@example.com', password='testpass123')
        response = self.client.get('/gamification/')
        self.assertEqual(response.status_code, 302)

    def test_gamification_dashboard(self):
        """Test gamification dashboard view."""
        badge = AchievementBadge.objects.create(
            name='Test Badge', slug='test-badge', description='Test',
            tier='bronze', category='learning', is_active=True,
        )
        # Award the badge to the student so it appears on dashboard
        UserBadge.objects.create(user=self.student, badge=badge)
        LearningStreak.objects.create(student=self.student, current_streak=5, longest_streak=10)
        ContributionLevel.objects.create(student=self.student, total_points=150, level=2, level_name='Intermediate')

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/gamification/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Gamification Dashboard')
        self.assertContains(response, 'Test Badge')

    def test_badge_list(self):
        """Test badge list view."""
        AchievementBadge.objects.create(
            name='Badge 1', slug='badge-1', description='Test',
            tier='bronze', category='learning', is_active=True,
        )
        badge2 = AchievementBadge.objects.create(
            name='Badge 2', slug='badge-2', description='Test',
            tier='silver', category='teaching', is_active=True,
        )
        UserBadge.objects.create(user=self.student, badge=badge2)

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/gamification/badges/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Badge 1')
        self.assertContains(response, 'Badge 2')

    def test_badge_detail(self):
        """Test badge detail view."""
        badge = AchievementBadge.objects.create(
            name='Test Badge', slug='test-badge', description='Test criteria',
            tier='bronze', category='learning', is_active=True,
        )
        UserBadge.objects.create(user=self.student, badge=badge, reason='Earned it!')

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/gamification/badges/test-badge/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Badge')
        self.assertContains(response, 'Earned it!')

    def test_my_badges(self):
        """Test my badges view."""
        badge = AchievementBadge.objects.create(
            name='My Badge', slug='my-badge', description='Test',
            tier='bronze', category='learning', is_active=True,
        )
        UserBadge.objects.create(user=self.student, badge=badge)

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/gamification/my-badges/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'My Badge')

    def test_streak_details(self):
        """Test streak details view."""
        LearningStreak.objects.create(student=self.student, current_streak=5, longest_streak=10)
        TeachingStreak.objects.create(student=self.student, current_streak=3, longest_streak=5)

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/gamification/streaks/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Learning Streak')
        self.assertContains(response, 'Teaching Streak')

    def test_leaderboard(self):
        """Test leaderboard view."""
        MonthlyLeaderboard.objects.create(student=self.student, month=1, year=2024, points=100, rank=1)
        MonthlyLeaderboard.objects.create(student=self.student2, month=1, year=2024, points=50, rank=2)

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/gamification/leaderboard/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Monthly Leaderboard')

    def test_contribution_details(self):
        """Test contribution details view."""
        ContributionLevel.objects.create(student=self.student, total_points=150, level=2, level_name='Intermediate')

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/gamification/contribution/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Contribution Level')

    def test_admin_badges_requires_staff(self):
        """Test admin badges requires staff."""
        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/gamification/admin/badges/')
        self.assertEqual(response.status_code, 302)

    def test_admin_badges(self):
        """Test admin badges view."""
        AchievementBadge.objects.create(name='Badge 1', slug='badge-1', description='Test', tier='bronze', category='learning')
        AchievementBadge.objects.create(name='Badge 2', slug='badge-2', description='Test', tier='silver', category='teaching')

        self.client.login(email='admin@example.com', password='testpass123')
        response = self.client.get('/gamification/admin/badges/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Badge 1')
        self.assertContains(response, 'Badge 2')

    def test_admin_leaderboard(self):
        """Test admin leaderboard view."""
        MonthlyLeaderboard.objects.create(student=self.student, month=1, year=2024, points=100, rank=1)

        self.client.login(email='admin@example.com', password='testpass123')
        response = self.client.get('/gamification/admin/leaderboard/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Leaderboard Management')

    def test_check_new_badges_ajax(self):
        """Test check new badges AJAX endpoint."""
        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/gamification/check-badges/', HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(response.status_code, 200)
        self.assertIn('new_badges', response.json())