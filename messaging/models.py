from django.db import models
from django.conf import settings


class Connection(models.Model):
    """A connection between two students (like a friend/follow relationship)."""

    STATUS_PENDING = 'pending'
    STATUS_ACCEPTED = 'accepted'
    STATUS_BLOCKED = 'blocked'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_ACCEPTED, 'Accepted'),
        (STATUS_BLOCKED, 'Blocked'),
    ]

    from_student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='connections_sent',
        limit_choices_to={'role': 'student'},
    )
    to_student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='connections_received',
        limit_choices_to={'role': 'student'},
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('from_student', 'to_student')
        verbose_name = 'Connection'
        verbose_name_plural = 'Connections'

    def __str__(self):
        return f'{self.from_student.email} → {self.to_student.email} ({self.status})'


class Message(models.Model):
    """A direct message sent between two connected students."""

    connection = models.ForeignKey(
        Connection,
        on_delete=models.CASCADE,
        related_name='messages',
        limit_choices_to={'status': 'accepted'},
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='messages_sent',
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Message'
        verbose_name_plural = 'Messages'

    def __str__(self):
        return f'{self.sender.email}: {self.content[:30]}'