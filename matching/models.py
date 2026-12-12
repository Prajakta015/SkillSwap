from django.db import models
from django.conf import settings
from django.utils import timezone
from django.urls import reverse
from datetime import time


class SkillPreference(models.Model):
    """A student's preference to teach or learn a specific skill."""

    LEVEL_BEGINNER = 'beginner'
    LEVEL_INTERMEDIATE = 'intermediate'
    LEVEL_ADVANCED = 'advanced'

    LEVEL_CHOICES = [
        (LEVEL_BEGINNER, 'Beginner'),
        (LEVEL_INTERMEDIATE, 'Intermediate'),
        (LEVEL_ADVANCED, 'Advanced'),
    ]

    TYPE_TEACH = 'teach'
    TYPE_LEARN = 'learn'

    TYPE_CHOICES = [
        (TYPE_TEACH, 'Teach'),
        (TYPE_LEARN, 'Learn'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='skill_preferences',
        limit_choices_to={'role': 'student'},
    )
    skill_name = models.CharField(max_length=100, help_text='Name of the skill')
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    proficiency_level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default=LEVEL_BEGINNER)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('student', 'skill_name', 'type')
        verbose_name = 'Skill Preference'
        verbose_name_plural = 'Skill Preferences'

    def __str__(self):
        return f'{self.student.email} — {self.get_type_display()} {self.skill_name}'


class AvailabilitySlot(models.Model):
    """A student's availability for skill exchange sessions."""

    DAY_MONDAY = 'mon'
    DAY_TUESDAY = 'tue'
    DAY_WEDNESDAY = 'wed'
    DAY_THURSDAY = 'thu'
    DAY_FRIDAY = 'fri'
    DAY_SATURDAY = 'sat'
    DAY_SUNDAY = 'sun'

    DAY_CHOICES = [
        (DAY_MONDAY, 'Monday'),
        (DAY_TUESDAY, 'Tuesday'),
        (DAY_WEDNESDAY, 'Wednesday'),
        (DAY_THURSDAY, 'Thursday'),
        (DAY_FRIDAY, 'Friday'),
        (DAY_SATURDAY, 'Saturday'),
        (DAY_SUNDAY, 'Sunday'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='availability_slots',
        limit_choices_to={'role': 'student'},
    )
    day_of_week = models.CharField(max_length=3, choices=DAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['day_of_week', 'start_time']
        unique_together = ('student', 'day_of_week', 'start_time')
        verbose_name = 'Availability Slot'
        verbose_name_plural = 'Availability Slots'

    def __str__(self):
        return f'{self.student.email} — {self.get_day_of_week_display()} {self.start_time}-{self.end_time}'


class MatchRecommendation(models.Model):
    """A recommended skill exchange match between two students."""

    REASON_COMPLEMENTARY = 'complementary'
    REASON_SIMILAR_INTERESTS = 'similar_interests'
    REASON_CAN_TEACH_YOU = 'can_teach_you'
    REASON_CAN_LEARN_FROM_YOU = 'can_learn_from_you'
    REASON_RECENTLY_ACTIVE = 'recently_active'

    REASON_CHOICES = [
        (REASON_COMPLEMENTARY, 'Complementary Skills'),
        (REASON_SIMILAR_INTERESTS, 'Similar Interests'),
        (REASON_CAN_TEACH_YOU, 'Can Teach You'),
        (REASON_CAN_LEARN_FROM_YOU, 'Can Learn From You'),
        (REASON_RECENTLY_ACTIVE, 'Recently Active'),
    ]

    from_student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='recommendations_sent',
        limit_choices_to={'role': 'student'},
    )
    to_student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='recommendations_received',
        limit_choices_to={'role': 'student'},
    )
    reason = models.CharField(max_length=30, choices=REASON_CHOICES)
    explanation = models.TextField(help_text='Human-readable explanation of why this match was suggested')
    match_score = models.PositiveIntegerField(default=0, help_text='Match score from 0-100')
    skill_match = models.CharField(max_length=200, blank=True, help_text='The skill that drives this match')
    is_viewed = models.BooleanField(default=False)
    is_dismissed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-match_score', '-created_at']
        unique_together = ('from_student', 'to_student', 'reason')
        verbose_name = 'Match Recommendation'
        verbose_name_plural = 'Match Recommendations'

    def __str__(self):
        return f'{self.from_student.email} → {self.to_student.email} ({self.get_reason_display()})'


class MatchFeedback(models.Model):
    """User feedback on a match recommendation."""

    FEEDBACK_POSITIVE = 'positive'
    FEEDBACK_NEGATIVE = 'negative'
    FEEDBACK_CONNECTED = 'connected'

    FEEDBACK_CHOICES = [
        (FEEDBACK_POSITIVE, 'Positive'),
        (FEEDBACK_NEGATIVE, 'Negative'),
        (FEEDBACK_CONNECTED, 'Connected'),
    ]

    recommendation = models.ForeignKey(
        MatchRecommendation,
        on_delete=models.CASCADE,
        related_name='feedback',
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='match_feedback',
        limit_choices_to={'role': 'student'},
    )
    feedback_type = models.CharField(max_length=20, choices=FEEDBACK_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('recommendation', 'student')
        verbose_name = 'Match Feedback'
        verbose_name_plural = 'Match Feedback'

    def __str__(self):
        return f'{self.student.email} — {self.get_feedback_type_display()} on #{self.recommendation.id}'