from django.db import models
from django.conf import settings


class Notification(models.Model):
    """A notification for a user."""

    TYPE_INFO = 'info'
    TYPE_SUCCESS = 'success'
    TYPE_WARNING = 'warning'
    TYPE_ERROR = 'error'

    TYPE_CHOICES = [
        (TYPE_INFO, 'Info'),
        (TYPE_SUCCESS, 'Success'),
        (TYPE_WARNING, 'Warning'),
        (TYPE_ERROR, 'Error'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default=TYPE_INFO)
    link = models.CharField(max_length=200, blank=True, help_text='Optional URL to link to')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'

    def __str__(self):
        return f'{self.user.email} — {self.title}'

    @property
    def icon(self):
        return {
            self.TYPE_INFO: 'fas fa-info-circle',
            self.TYPE_SUCCESS: 'fas fa-check-circle',
            self.TYPE_WARNING: 'fas fa-exclamation-triangle',
            self.TYPE_ERROR: 'fas fa-times-circle',
        }.get(self.type, 'fas fa-info-circle')

    @property
    def badge_class(self):
        return {
            self.TYPE_INFO: 'bg-info text-dark',
            self.TYPE_SUCCESS: 'bg-success',
            self.TYPE_WARNING: 'bg-warning text-dark',
            self.TYPE_ERROR: 'bg-danger',
        }.get(self.type, 'bg-info text-dark')


def create_notification(user, title, message, type=Notification.TYPE_INFO, link=''):
    """Helper to create a notification."""
    return Notification.objects.create(
        user=user,
        title=title,
        message=message,
        type=type,
        link=link,
    )