from django.db import models
from django.conf import settings
from django.utils import timezone


class Challenge(models.Model):
    """A challenge or bug bounty with a credit reward for students."""

    STATUS_ACTIVE = 'active'
    STATUS_ENDED = 'ended'
    STATUS_DRAFT = 'draft'

    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_ENDED, 'Ended'),
        (STATUS_DRAFT, 'Draft'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField()
    reward_credits = models.PositiveIntegerField(help_text='Credits awarded to the winner')
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='challenges_created',
        limit_choices_to={'role__in': ['admin', 'company']},
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Challenge'
        verbose_name_plural = 'Challenges'

    def __str__(self):
        return self.title

    @property
    def is_active(self):
        now = timezone.now()
        return (
            self.status == self.STATUS_ACTIVE
            and self.start_date <= now <= self.end_date
        )

    @property
    def has_ended(self):
        return timezone.now() > self.end_date or self.status == self.STATUS_ENDED


class ChallengeSubmission(models.Model):
    """A student's submission to a challenge."""

    STATUS_PENDING = 'pending'
    STATUS_ACCEPTED = 'accepted'
    STATUS_REJECTED = 'rejected'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_ACCEPTED, 'Accepted'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name='submissions',
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='challenge_submissions',
        limit_choices_to={'role': 'student'},
    )
    submission_file = models.FileField(upload_to='challenge_submissions/')
    description = models.TextField(blank=True, help_text='Describe your submission')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default=STATUS_PENDING)
    reward_awarded = models.PositiveIntegerField(default=0, help_text='Credits awarded (if accepted)')
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='submissions_reviewed',
    )

    class Meta:
        ordering = ['-submitted_at']
        unique_together = ('challenge', 'student')
        verbose_name = 'Challenge Submission'
        verbose_name_plural = 'Challenge Submissions'

    def __str__(self):
        return f'{self.student.email} — {self.challenge.title} ({self.status})'