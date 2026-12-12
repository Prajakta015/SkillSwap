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


class ProjectCategory(models.Model):
    """Categories for projects."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Project Category'
        verbose_name_plural = 'Project Categories'

    def __str__(self):
        return self.name


class Project(models.Model):
    """A student project portfolio item."""

    VISIBILITY_PUBLIC = 'public'
    VISIBILITY_CONNECTIONS = 'connections'
    VISIBILITY_PRIVATE = 'private'

    VISIBILITY_CHOICES = [
        (VISIBILITY_PUBLIC, 'Public'),
        (VISIBILITY_CONNECTIONS, 'Connections Only'),
        (VISIBILITY_PRIVATE, 'Private (Me Only)'),
    ]

    CATEGORY_WEB = 'web'
    CATEGORY_MOBILE = 'mobile'
    CATEGORY_DATA = 'data'
    CATEGORY_AI = 'ai'
    CATEGORY_HARDWARE = 'hardware'
    CATEGORY_DESIGN = 'design'
    CATEGORY_OTHER = 'other'

    PROJECT_CATEGORY_CHOICES = [
        (CATEGORY_WEB, 'Web Development'),
        (CATEGORY_MOBILE, 'Mobile Development'),
        (CATEGORY_DATA, 'Data Science'),
        (CATEGORY_AI, 'AI / Machine Learning'),
        (CATEGORY_HARDWARE, 'Hardware / IoT'),
        (CATEGORY_DESIGN, 'Design / UI-UX'),
        (CATEGORY_OTHER, 'Other'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='projects',
        limit_choices_to={'role': 'student'},
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200)
    description = models.TextField()
    thumbnail = models.ImageField(
        upload_to='project_thumbnails/',
        validators=[validate_image_file],
        blank=True,
        null=True,
    )
    github_link = models.URLField(blank=True, help_text='GitHub repository URL')
    live_demo_link = models.URLField(blank=True, help_text='Live demonstration URL')
    technologies_used = models.TextField(
        blank=True,
        help_text='Comma-separated list of technologies (e.g., Python, React, Django)',
    )
    category = models.ForeignKey(
        ProjectCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='projects',
    )
    completion_date = models.DateField(null=True, blank=True)
    personal_contribution = models.TextField(
        blank=True,
        help_text='Describe your personal contribution to this project',
    )
    is_featured = models.BooleanField(default=False, help_text='Feature on profile page')
    visibility = models.CharField(
        max_length=20,
        choices=VISIBILITY_CHOICES,
        default=VISIBILITY_PUBLIC,
        help_text='Who can view this project',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while Project.objects.filter(student=self.student, slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    class Meta:
        ordering = ['-is_featured', '-created_at']
        unique_together = ('student', 'slug')
        verbose_name = 'Project'
        verbose_name_plural = 'Projects'

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('portfolios:project_detail', kwargs={'username': self.student.email, 'slug': self.slug})

    @property
    def technologies_list(self):
        """Return technologies as a list."""
        if self.technologies_used:
            return [t.strip() for t in self.technologies_used.split(',') if t.strip()]
        return []

    def can_view(self, user):
        """Check if a user can view this project."""
        if self.visibility == self.VISIBILITY_PUBLIC:
            return True
        if self.visibility == self.VISIBILITY_PRIVATE:
            return user == self.student
        if self.visibility == self.VISIBILITY_CONNECTIONS:
            if user == self.student:
                return True
            from messaging.models import Connection
            return Connection.objects.filter(
                models.Q(from_student=self.student, to_student=user) |
                models.Q(from_student=user, to_student=self.student),
                status='accepted',
            ).exists()
        return False