from django.db import models
from django.conf import settings
from django.utils import timezone
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.utils.text import slugify
import os


def validate_image_file(value):
    """Validate that an uploaded file is a safe image type."""
    allowed_extensions = ['jpg', 'jpeg', 'png', 'webp']
    ext = os.path.splitext(value.name)[1].lower().lstrip('.')
    if ext not in allowed_extensions:
        raise ValidationError(
            f'Unsupported file type: .{ext}. Allowed types: {", ".join(allowed_extensions)}.'
        )
    max_size = 5 * 1024 * 1024  # 5 MB
    if value.size > max_size:
        raise ValidationError(
            f'File size must not exceed 5 MB. Your file is {value.size / (1024 * 1024):.1f} MB.'
        )


def validate_url(value):
    """Validate URL starts with http:// or https://."""
    if value and not value.startswith(('http://', 'https://')):
        raise ValidationError('Please enter a valid URL starting with http:// or https://')
    return value


class VibeProjectCategory(models.Model):
    """Categories for Vibe Coding projects."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Vibe Project Category'
        verbose_name_plural = 'Vibe Project Categories'

    def __str__(self):
        return self.name


class VibeProject(models.Model):
    """A Vibe Coding project idea - AI-assisted collaborative coding."""

    STATUS_IDEA = 'idea'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_COMPLETED = 'completed'
    STATUS_ON_HOLD = 'on_hold'

    STATUS_CHOICES = [
        (STATUS_IDEA, 'Idea'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_ON_HOLD, 'On Hold'),
    ]

    CATEGORY_WEB = 'web'
    CATEGORY_MOBILE = 'mobile'
    CATEGORY_AI = 'ai'
    CATEGORY_DATA = 'data'
    CATEGORY_GAME = 'game'
    CATEGORY_TOOL = 'tool'
    CATEGORY_OTHER = 'other'

    PROJECT_CATEGORY_CHOICES = [
        (CATEGORY_WEB, 'Web Development'),
        (CATEGORY_MOBILE, 'Mobile Development'),
        (CATEGORY_AI, 'AI / Machine Learning'),
        (CATEGORY_DATA, 'Data Science'),
        (CATEGORY_GAME, 'Game Development'),
        (CATEGORY_TOOL, 'Developer Tool'),
        (CATEGORY_OTHER, 'Other'),
    ]

    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='vibe_projects_created',
        limit_choices_to={'role': 'student'},
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200)
    description = models.TextField(help_text='Describe your project idea')
    category = models.ForeignKey(
        VibeProjectCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='vibe_projects',
    )
    required_skills = models.TextField(
        blank=True,
        help_text='Comma-separated skills needed (e.g., Python, React, Figma)',
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_IDEA)
    github_link = models.URLField(blank=True, validators=[validate_url], help_text='GitHub repository URL')
    demo_link = models.URLField(blank=True, validators=[validate_url], help_text='Live demo URL')
    screenshot = models.ImageField(
        upload_to='vibecoding_screenshots/',
        validators=[validate_image_file],
        blank=True,
        null=True,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while VibeProject.objects.filter(creator=self.creator, slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('creator', 'slug')
        verbose_name = 'Vibe Project'
        verbose_name_plural = 'Vibe Projects'

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('vibecoding:project_detail', kwargs={'slug': self.slug})

    @property
    def skills_list(self):
        """Return required skills as a list."""
        if self.required_skills:
            return [s.strip() for s in self.required_skills.split(',') if s.strip()]
        return []

    @property
    def member_count(self):
        return self.team_members.filter(is_active=True).count()


class VibeTeamMember(models.Model):
    """Team members collaborating on a Vibe Coding project."""

    ROLE_LEAD = 'lead'
    ROLE_MEMBER = 'member'

    ROLE_CHOICES = [
        (ROLE_LEAD, 'Project Lead'),
        (ROLE_MEMBER, 'Member'),
    ]

    project = models.ForeignKey(
        VibeProject,
        on_delete=models.CASCADE,
        related_name='team_members',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='vibe_team_memberships',
        limit_choices_to={'role': 'student'},
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('project', 'user')
        verbose_name = 'Vibe Team Member'
        verbose_name_plural = 'Vibe Team Members'

    def __str__(self):
        return f'{self.user.email} — {self.project.title}'


class VibeResource(models.Model):
    """Shared AI prompts, tutorials, tools, and resources for a project."""

    RESOURCE_PROMPT = 'prompt'
    RESOURCE_TUTORIAL = 'tutorial'
    RESOURCE_TOOL = 'tool'
    RESOURCE_ARTICLE = 'article'
    RESOURCE_VIDEO = 'video'

    RESOURCE_TYPE_CHOICES = [
        (RESOURCE_PROMPT, 'AI Prompt'),
        (RESOURCE_TUTORIAL, 'Tutorial'),
        (RESOURCE_TOOL, 'Tool'),
        (RESOURCE_ARTICLE, 'Article'),
        (RESOURCE_VIDEO, 'Video'),
    ]

    project = models.ForeignKey(
        VibeProject,
        on_delete=models.CASCADE,
        related_name='resources',
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    url = models.URLField(validators=[validate_url])
    resource_type = models.CharField(max_length=20, choices=RESOURCE_TYPE_CHOICES, default=RESOURCE_PROMPT)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='vibe_resources_created',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Vibe Resource'
        verbose_name_plural = 'Vibe Resources'

    def __str__(self):
        return self.title


class VibeProgressUpdate(models.Model):
    """Progress updates for a Vibe Coding project."""

    project = models.ForeignKey(
        VibeProject,
        on_delete=models.CASCADE,
        related_name='progress_updates',
    )
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='vibe_progress_updates',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Vibe Progress Update'
        verbose_name_plural = 'Vibe Progress Updates'

    def __str__(self):
        return self.title


class VibeReport(models.Model):
    """Complaint/report for a Vibe Coding project."""

    STATUS_OPEN = 'open'
    STATUS_REVIEWED = 'reviewed'
    STATUS_RESOLVED = 'resolved'
    STATUS_REJECTED = 'rejected'

    STATUS_CHOICES = [
        (STATUS_OPEN, 'Open'),
        (STATUS_REVIEWED, 'Reviewed'),
        (STATUS_RESOLVED, 'Resolved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    project = models.ForeignKey(
        VibeProject,
        on_delete=models.CASCADE,
        related_name='reports',
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='vibe_reports_made',
        limit_choices_to={'role': 'student'},
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    admin_response = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Vibe Report'
        verbose_name_plural = 'Vibe Reports'

    def __str__(self):
        return f'Report: {self.title}'