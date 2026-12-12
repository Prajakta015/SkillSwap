from django.db import models
from django.conf import settings
from django.utils import timezone
from django.urls import reverse
from datetime import date, timedelta


class AchievementBadge(models.Model):
    """Definition of an achievement badge that students can earn."""

    BADGE_BRONZE = 'bronze'
    BADGE_SILVER = 'silver'
    BADGE_GOLD = 'gold'
    BADGE_PLATINUM = 'platinum'

    BADGE_TIER_CHOICES = [
        (BADGE_BRONZE, 'Bronze'),
        (BADGE_SILVER, 'Silver'),
        (BADGE_GOLD, 'Gold'),
        (BADGE_PLATINUM, 'Platinum'),
    ]

    CATEGORY_LEARNING = 'learning'
    CATEGORY_TEACHING = 'teaching'
    CATEGORY_COMMUNITY = 'community'
    CATEGORY_CHALLENGE = 'challenge'
    CATEGORY_PORTFOLIO = 'portfolio'

    CATEGORY_CHOICES = [
        (CATEGORY_LEARNING, 'Learning'),
        (CATEGORY_TEACHING, 'Teaching'),
        (CATEGORY_COMMUNITY, 'Community'),
        (CATEGORY_CHALLENGE, 'Challenge'),
        (CATEGORY_PORTFOLIO, 'Portfolio'),
    ]

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    tier = models.CharField(max_length=20, choices=BADGE_TIER_CHOICES, default=BADGE_BRONZE)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    icon = models.CharField(max_length=50, default='fa-badge', help_text='Font Awesome icon class')
    color = models.CharField(max_length=20, default='#2563eb', help_text='Badge color hex code')
    criteria = models.TextField(help_text='Human-readable criteria for earning this badge')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['tier', 'name']
        verbose_name = 'Achievement Badge'
        verbose_name_plural = 'Achievement Badges'

    def __str__(self):
        return f'{self.name} ({self.get_tier_display()})'

    def get_absolute_url(self):
        return reverse('gamification:badge_detail', kwargs={'slug': self.slug})


class UserBadge(models.Model):
    """A badge earned by a student."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='badges',
        limit_choices_to={'role': 'student'},
    )
    badge = models.ForeignKey(
        AchievementBadge,
        on_delete=models.CASCADE,
        related_name='earned_by',
    )
    earned_at = models.DateTimeField(auto_now_add=True)
    reason = models.TextField(blank=True, help_text='Why this badge was earned')

    class Meta:
        ordering = ['-earned_at']
        unique_together = ('user', 'badge')
        verbose_name = 'User Badge'
        verbose_name_plural = 'User Badges'

    def __str__(self):
        return f'{self.user.email} — {self.badge.name}'


class LearningStreak(models.Model):
    """Tracks a student's learning streak (consecutive days of learning)."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='learning_streaks',
        limit_choices_to={'role': 'student'},
    )
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    last_activity_date = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-current_streak']
        verbose_name = 'Learning Streak'
        verbose_name_plural = 'Learning Streaks'

    def __str__(self):
        return f'{self.student.email} — {self.current_streak} day streak'


class TeachingStreak(models.Model):
    """Tracks a student's teaching streak (consecutive days of teaching)."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='teaching_streaks',
        limit_choices_to={'role': 'student'},
    )
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    last_activity_date = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-current_streak']
        verbose_name = 'Teaching Streak'
        verbose_name_plural = 'Teaching Streaks'

    def __str__(self):
        return f'{self.student.email} — {self.current_streak} day teaching streak'


class ContributionLevel(models.Model):
    """Tracks a student's contribution level based on activities."""

    student = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='contribution_level',
        limit_choices_to={'role': 'student'},
    )
    total_points = models.PositiveIntegerField(default=0)
    level = models.PositiveIntegerField(default=1)
    level_name = models.CharField(max_length=100, default='Beginner')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-total_points']
        verbose_name = 'Contribution Level'
        verbose_name_plural = 'Contribution Levels'

    def __str__(self):
        return f'{self.student.email} — Level {self.level} ({self.level_name})'

    @property
    def progress_to_next_level(self):
        """Calculate progress percentage to next level."""
        points_for_current = (self.level - 1) * 100
        points_for_next = self.level * 100
        progress = ((self.total_points - points_for_current) / (points_for_next - points_for_current)) * 100
        return min(max(progress, 0), 100)


class MonthlyLeaderboard(models.Model):
    """Monthly leaderboard entries for students."""

    MONTH_CHOICES = [
        (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
        (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
        (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='leaderboard_entries',
        limit_choices_to={'role': 'student'},
    )
    month = models.PositiveIntegerField(choices=MONTH_CHOICES)
    year = models.PositiveIntegerField()
    points = models.PositiveIntegerField(default=0)
    sessions_taught = models.PositiveIntegerField(default=0)
    sessions_learned = models.PositiveIntegerField(default=0)
    reviews_given = models.PositiveIntegerField(default=0)
    rank = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-points']
        unique_together = ('student', 'month', 'year')
        verbose_name = 'Monthly Leaderboard Entry'
        verbose_name_plural = 'Monthly Leaderboard Entries'

    def __str__(self):
        return f'{self.student.email} — {self.get_month_display()} {self.year} (Rank #{self.rank})'


class ChallengeParticipation(models.Model):
    """Tracks a student's challenge participation and results."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='challenge_participations',
        limit_choices_to={'role': 'student'},
    )
    challenge = models.ForeignKey(
        'challenges.Challenge',
        on_delete=models.CASCADE,
        related_name='participations',
    )
    submitted = models.BooleanField(default=False)
    accepted = models.BooleanField(default=False)
    points_earned = models.PositiveIntegerField(default=0)
    participated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-participated_at']
        unique_together = ('student', 'challenge')
        verbose_name = 'Challenge Participation'
        verbose_name_plural = 'Challenge Participations'

    def __str__(self):
        return f'{self.student.email} — {self.challenge.title}'


class VerifiedSkillAchievement(models.Model):
    """Tracks when a student gets a skill verified."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='verified_skill_achievements',
        limit_choices_to={'role': 'student'},
    )
    skill_name = models.CharField(max_length=100)
    verified_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-verified_at']
        verbose_name = 'Verified Skill Achievement'
        verbose_name_plural = 'Verified Skill Achievements'

    def __str__(self):
        return f'{self.student.email} — {self.skill_name} verified'