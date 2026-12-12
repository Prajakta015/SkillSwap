from django.db import models
from django.conf import settings
from django.utils import timezone


class ExchangeRequest(models.Model):
    """A request from a learner to a teacher for a skill exchange."""

    STATUS_PENDING = 'pending'
    STATUS_ACCEPTED = 'accepted'
    STATUS_REJECTED = 'rejected'
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_ACCEPTED, 'Accepted'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    learner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exchange_requests_sent',
        limit_choices_to={'role': 'student'},
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exchange_requests_received',
        limit_choices_to={'role': 'student'},
    )
    listing = models.ForeignKey(
        'skills.SkillListing',
        on_delete=models.CASCADE,
        related_name='exchange_requests',
    )
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default=STATUS_PENDING)
    credits = models.PositiveIntegerField(default=0, help_text='Credits to be paid to teacher')
    message = models.TextField(blank=True, help_text='Optional message from learner')
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Exchange Request'
        verbose_name_plural = 'Exchange Requests'

    def __str__(self):
        return f'{self.learner.email} → {self.teacher.email} ({self.listing.title})'

    def can_be_responded_to(self):
        return self.status == self.STATUS_PENDING


class Session(models.Model):
    """A scheduled session between learner and teacher after an exchange is accepted."""

    STATUS_SCHEDULED = 'scheduled'
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (STATUS_SCHEDULED, 'Scheduled'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    exchange = models.OneToOneField(
        ExchangeRequest,
        on_delete=models.CASCADE,
        related_name='session',
    )
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=60, help_text='Session duration in minutes')
    google_meet_link = models.URLField(blank=True)
    google_meet_event_id = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default=STATUS_SCHEDULED)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-scheduled_at']
        verbose_name = 'Session'
        verbose_name_plural = 'Sessions'

    def __str__(self):
        return f'Session: {self.exchange.listing.title} — {self.scheduled_at.strftime("%b %d, %Y %H:%M")}'


class CreditTransaction(models.Model):
    """A credit transaction for a student."""

    TYPE_EARNED = 'earned'
    TYPE_SPENT = 'spent'

    TYPE_CHOICES = [
        (TYPE_EARNED, 'Earned'),
        (TYPE_SPENT, 'Spent'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='credit_transactions',
    )
    amount = models.PositiveIntegerField()
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    reference = models.CharField(max_length=200, help_text='What this transaction is for')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Credit Transaction'
        verbose_name_plural = 'Credit Transactions'
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'reference', 'type'],
                name='unique_credit_transaction'
            )
        ]

    def __str__(self):
        return f'{self.student.email} — {self.type} {self.amount} credits'


class Review(models.Model):
    """A rating and review left by one student for another after a completed session."""

    session = models.OneToOneField(
        Session,
        on_delete=models.CASCADE,
        related_name='review',
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reviews_given',
        limit_choices_to={'role': 'student'},
    )
    rated_student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reviews_received',
        limit_choices_to={'role': 'student'},
    )
    rating = models.PositiveSmallIntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Review'
        verbose_name_plural = 'Reviews'

    def __str__(self):
        return f'{self.reviewer.email} → {self.rated_student.email} ({self.rating}★)'