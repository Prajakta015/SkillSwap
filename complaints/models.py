from django.db import models
from django.conf import settings
from django.utils import timezone
from skillswap.file_validators import validate_complaint_evidence_file


class Complaint(models.Model):
    """A complaint reported by a student about another student or platform issue."""

    STATUS_PENDING = 'pending'
    STATUS_REVIEWED = 'reviewed'
    STATUS_RESOLVED = 'resolved'
    STATUS_REJECTED = 'rejected'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_REVIEWED, 'Reviewed'),
        (STATUS_RESOLVED, 'Resolved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    CATEGORY_HARASSMENT = 'harassment'
    CATEGORY_SCAM = 'scam'
    CATEGORY_INAPPROPRIATE_CONTENT = 'inappropriate_content'
    CATEGORY_FAKE_PROFILE = 'fake_profile'
    CATEGORY_PAYMENT_ISSUE = 'payment_issue'
    CATEGORY_OTHER = 'other'

    CATEGORY_CHOICES = [
        (CATEGORY_HARASSMENT, 'Harassment'),
        (CATEGORY_SCAM, 'Scam / Fraud'),
        (CATEGORY_INAPPROPRIATE_CONTENT, 'Inappropriate Content'),
        (CATEGORY_FAKE_PROFILE, 'Fake Profile'),
        (CATEGORY_PAYMENT_ISSUE, 'Payment / Credit Issue'),
        (CATEGORY_OTHER, 'Other'),
    ]

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='complaints_reported',
        limit_choices_to={'role': 'student'},
    )
    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='complaints_received',
        limit_choices_to={'role': 'student'},
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default=CATEGORY_OTHER)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default=STATUS_PENDING)
    admin_response = models.TextField(blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='complaints_resolved',
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Complaint'
        verbose_name_plural = 'Complaints'

    def __str__(self):
        return f'{self.title} — {self.get_status_display()}'

    @property
    def is_pending(self):
        return self.status == self.STATUS_PENDING


class ComplaintEvidence(models.Model):
    """Evidence files (screenshots, documents) attached to a complaint."""

    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        related_name='evidence_files',
    )
    file = models.FileField(
        upload_to='complaint_evidence/',
        validators=[validate_complaint_evidence_file],
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Complaint Evidence'
        verbose_name_plural = 'Complaint Evidence Files'

    def __str__(self):
        return f'Evidence for Complaint #{self.complaint.id}'