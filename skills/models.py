from django.db import models
from django.conf import settings
from django.utils import timezone
from skillswap.file_validators import validate_skill_evidence_file


class Skill(models.Model):
    """A skill that can be taught or learned (e.g., Python, Guitar, Public Speaking)."""

    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Skill'
        verbose_name_plural = 'Skills'

    def __str__(self):
        return self.name


class SkillListing(models.Model):
    """A student's offer to teach or learn a skill."""

    TYPE_TEACH = 'teach'
    TYPE_LEARN = 'learn'

    TYPE_CHOICES = [
        (TYPE_TEACH, 'Teach'),
        (TYPE_LEARN, 'Learn'),
    ]

    LEVEL_BEGINNER = 'beginner'
    LEVEL_INTERMEDIATE = 'intermediate'
    LEVEL_ADVANCED = 'advanced'

    LEVEL_CHOICES = [
        (LEVEL_BEGINNER, 'Beginner'),
        (LEVEL_INTERMEDIATE, 'Intermediate'),
        (LEVEL_ADVANCED, 'Advanced'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='skill_listings',
        limit_choices_to={'role': 'student'},
    )
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='listings')
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    description = models.TextField()
    experience_level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default=LEVEL_BEGINNER)
    credits_per_hour = models.PositiveIntegerField(default=10, help_text='Credits charged per hour (for teaching)')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Skill Listing'
        verbose_name_plural = 'Skill Listings'

    def __str__(self):
        return f'{self.student.full_name or self.student.email} — {self.title}'

    @property
    def is_teaching(self):
        return self.type == self.TYPE_TEACH

    @property
    def is_learning(self):
        return self.type == self.TYPE_LEARN


class SkillVerification(models.Model):
    """Evidence-based verification of a student's skill."""

    STATUS_PENDING = 'pending'
    STATUS_VERIFIED = 'verified'
    STATUS_REJECTED = 'rejected'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_VERIFIED, 'Verified'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='skill_verifications',
        limit_choices_to={'role': 'student'},
    )
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='verifications')
    evidence_file = models.FileField(
        upload_to='skill_evidence/',
        validators=[validate_skill_evidence_file],
    )
    description = models.TextField(blank=True, help_text='Describe your experience with this skill')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    reviewer_notes = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-submitted_at']
        unique_together = ('student', 'skill')

    def __str__(self):
        return f'{self.student.email} — {self.skill.name} ({self.status})'