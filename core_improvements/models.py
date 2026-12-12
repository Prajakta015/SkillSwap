from django.db import models
from django.conf import settings
from django.utils import timezone
from django.urls import reverse

User = settings.AUTH_USER_MODEL


class SavedProfile(models.Model):
    """A student's saved profiles of other students."""

    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='saved_profiles',
        limit_choices_to={'role': 'student'},
    )
    saved_student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='saved_by',
        limit_choices_to={'role': 'student'},
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('student', 'saved_student')
        verbose_name = 'Saved Profile'
        verbose_name_plural = 'Saved Profiles'

    def __str__(self):
        return f'{self.student.email} saved {self.saved_student.email}'


class SavedSkill(models.Model):
    """A student's saved skill listings."""

    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='saved_skills',
        limit_choices_to={'role': 'student'},
    )
    listing = models.ForeignKey(
        'skills.SkillListing',
        on_delete=models.CASCADE,
        related_name='saved_by',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('student', 'listing')
        verbose_name = 'Saved Skill'
        verbose_name_plural = 'Saved Skills'

    def __str__(self):
        return f'{self.student.email} saved {self.listing.title}'


class RecentlyViewedProfile(models.Model):
    """Tracks profiles recently viewed by a student."""

    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='recently_viewed_profiles',
        limit_choices_to={'role': 'student'},
    )
    viewed_student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='viewed_by',
        limit_choices_to={'role': 'student'},
    )
    viewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-viewed_at']
        unique_together = ('student', 'viewed_student')
        verbose_name = 'Recently Viewed Profile'
        verbose_name_plural = 'Recently Viewed Profiles'

    def __str__(self):
        return f'{self.student.email} viewed {self.viewed_student.email}'


class PlatformAnnouncement(models.Model):
    """Platform-wide announcements shown to users."""

    title = models.CharField(max_length=200)
    content = models.TextField()
    announcement_type = models.CharField(
        max_length=20,
        choices=[
            ('info', 'Info'),
            ('success', 'Success'),
            ('warning', 'Warning'),
            ('danger', 'Danger'),
        ],
        default='info',
    )
    target_roles = models.CharField(
        max_length=50,
        default='all',
        help_text='Comma-separated roles: student, company, admin, or all',
    )
    is_active = models.BooleanField(default=True)
    starts_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='announcements_created',
        limit_choices_to={'role__in': ['admin', 'company']},
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Platform Announcement'
        verbose_name_plural = 'Platform Announcements'

    def __str__(self):
        return self.title

    def is_visible_to(self, user):
        """Check if this announcement is visible to a given user."""
        if not self.is_active:
            return False
        now = timezone.now()
        if self.starts_at and now < self.starts_at:
            return False
        if self.expires_at and now > self.expires_at:
            return False
        if self.target_roles == 'all':
            return True
        user_roles = [user.role] if hasattr(user, 'role') else []
        return any(r in self.target_roles.split(',') for r in user_roles)


class ProfileCompletionScore(models.Model):
    """Tracks a student's profile completion percentage."""

    student = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile_completion',
        limit_choices_to={'role': 'student'},
    )
    score = models.PositiveIntegerField(default=0, help_text='Completion percentage 0-100')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Profile Completion Score'
        verbose_name_plural = 'Profile Completion Scores'

    def __str__(self):
        return f'{self.student.email} - {self.score}%'

    @staticmethod
    def calculate_for_student(student):
        """Calculate profile completion score based on filled fields."""
        score = 0
        total = 100

        # Basic info (40 points)
        if student.full_name:
            score += 10
        if student.college:
            score += 10
        if student.course:
            score += 10
        if student.year:
            score += 5
        if student.phone:
            score += 5

        # Profile details (30 points)
        if student.bio:
            score += 10
        if student.avatar:
            score += 10
        if student.is_email_verified:
            score += 10

        # Skills and listings (30 points)
        from skills.models import SkillListing, SkillVerification
        if SkillListing.objects.filter(student=student, is_active=True).exists():
            score += 15
        if SkillVerification.objects.filter(student=student, status='verified').exists():
            score += 15

        score = min(score, 100)

        score_obj, created = ProfileCompletionScore.objects.update_or_create(
            student=student,
            defaults={'score': score},
        )
        return score_obj


class OnboardingTutorialState(models.Model):
    """Tracks a student's onboarding tutorial progress."""

    student = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='onboarding_state',
        limit_choices_to={'role': 'student'},
    )
    current_step = models.PositiveIntegerField(default=0, help_text='Current step index')
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Onboarding Tutorial State'
        verbose_name_plural = 'Onboarding Tutorial States'

    def __str__(self):
        return f'{self.student.email} - Step {self.current_step}'


class CompanyOpportunityInvitation(models.Model):
    """Companies can invite students to opportunities."""

    STATUS_PENDING = 'pending'
    STATUS_ACCEPTED = 'accepted'
    STATUS_DECLINED = 'declined'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_ACCEPTED, 'Accepted'),
        (STATUS_DECLINED, 'Declined'),
    ]

    company = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='opportunity_invitations_sent',
        limit_choices_to={'role': 'company'},
    )
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='opportunity_invitations_received',
        limit_choices_to={'role': 'student'},
    )
    title = models.CharField(max_length=200, help_text='Opportunity title')
    description = models.TextField(help_text='Opportunity description')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Company Opportunity Invitation'
        verbose_name_plural = 'Company Opportunity Invitations'

    def __str__(self):
        return f'{self.company.email} invited {self.student.email} - {self.title}'


class BlockedUser(models.Model):
    """Students can block other users."""

    blocker = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='blocked_users',
        limit_choices_to={'role': 'student'},
    )
    blocked_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='blocked_by',
        limit_choices_to={'role': 'student'},
    )
    created_at = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('blocker', 'blocked_user')
        verbose_name = 'Blocked User'
        verbose_name_plural = 'Blocked Users'

    def __str__(self):
        return f'{self.blocker.email} blocked {self.blocked_user.email}'