from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta


class UserSettings(models.Model):
    """User notification, privacy, and profile visibility settings."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='settings',
    )

    # Notification preferences
    email_notifications = models.BooleanField(default=True, help_text='Receive email notifications')
    push_notifications = models.BooleanField(default=True, help_text='Receive push notifications')
    marketing_emails = models.BooleanField(default=False, help_text='Receive marketing/promotional emails')
    session_reminders = models.BooleanField(default=True, help_text='Receive reminders for upcoming sessions')
    review_requests = models.BooleanField(default=True, help_text='Receive requests to review completed sessions')
    connection_requests = models.BooleanField(default=True, help_text='Receive notifications for new connection requests')
    complaint_updates = models.BooleanField(default=True, help_text='Receive updates on complaints you filed')

    # Profile visibility
    profile_visible_to = models.CharField(
        max_length=20,
        choices=[
            ('everyone', 'Everyone'),
            ('connections_only', 'Connections Only'),
            ('private', 'Private (Me Only)'),
        ],
        default='everyone',
        help_text='Who can view your profile',
    )
    show_email = models.BooleanField(default=False, help_text='Show your email on your profile')
    show_college = models.BooleanField(default=True, help_text='Show your college on your profile')
    show_course = models.BooleanField(default=True, help_text='Show your course on your profile')
    show_year = models.BooleanField(default=True, help_text='Show your year on your profile')
    show_credits = models.BooleanField(default=True, help_text='Show your credit balance on your profile')

    # Privacy
    allow_search = models.BooleanField(default=True, help_text='Allow others to find you via search')
    allow_messages = models.BooleanField(default=True, help_text='Allow others to send you messages')
    allow_connection_requests = models.BooleanField(default=True, help_text='Allow others to send connection requests')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User Settings'
        verbose_name_plural = 'User Settings'

    def __str__(self):
        return f'Settings for {self.user.email}'


class DeletedAccount(models.Model):
    """Record of deleted accounts for graceful deletion with grace period."""

    user_email = models.EmailField()
    user_full_name = models.CharField(max_length=100, blank=True)
    user_college = models.CharField(max_length=200, blank=True)
    user_role = models.CharField(max_length=20, blank=True)

    deletion_reason = models.TextField(blank=True, help_text='Reason provided by user for deletion')
    scheduled_deletion_date = models.DateTimeField(help_text='When the account will be permanently deleted')
    grace_period_days = models.PositiveIntegerField(default=7, help_text='Grace period in days before permanent deletion')

    is_permanently_deleted = models.BooleanField(default=False)
    permanently_deleted_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Deleted Account'
        verbose_name_plural = 'Deleted Accounts'

    def __str__(self):
        return f'Deleted account: {self.user_email}'

    @property
    def is_in_grace_period(self):
        return not self.is_permanently_deleted and timezone.now() < self.scheduled_deletion_date

    @property
    def days_remaining(self):
        if self.is_permanently_deleted:
            return 0
        delta = self.scheduled_deletion_date - timezone.now()
        return max(0, delta.days)


class DataExportRequest(models.Model):
    """User data export/download requests."""

    STATUS_PENDING = 'pending'
    STATUS_PROCESSING = 'processing'
    STATUS_COMPLETED = 'completed'
    STATUS_FAILED = 'failed'
    STATUS_EXPIRED = 'expired'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_FAILED, 'Failed'),
        (STATUS_EXPIRED, 'Expired'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='data_exports',
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    download_url = models.URLField(blank=True, help_text='URL to download the exported data')
    expires_at = models.DateTimeField(null=True, blank=True, help_text='When the download link expires')
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Data Export Request'
        verbose_name_plural = 'Data Export Requests'

    def __str__(self):
        return f'Data export for {self.user.email} ({self.status})'


class ConnectedAccount(models.Model):
    """Third-party connected accounts (e.g., Google, GitHub, LinkedIn)."""

    PROVIDER_GOOGLE = 'google'
    PROVIDER_GITHUB = 'github'
    PROVIDER_LINKEDIN = 'linkedin'
    PROVIDER_MICROSOFT = 'microsoft'

    PROVIDER_CHOICES = [
        (PROVIDER_GOOGLE, 'Google'),
        (PROVIDER_GITHUB, 'GitHub'),
        (PROVIDER_LINKEDIN, 'LinkedIn'),
        (PROVIDER_MICROSOFT, 'Microsoft'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='connected_accounts',
    )
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    provider_user_id = models.CharField(max_length=200, help_text='Unique ID from the provider')
    provider_email = models.EmailField(blank=True, help_text='Email from the provider')
    connected_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-connected_at']
        unique_together = ('user', 'provider')
        verbose_name = 'Connected Account'
        verbose_name_plural = 'Connected Accounts'

    def __str__(self):
        return f'{self.user.email} — {self.provider}'