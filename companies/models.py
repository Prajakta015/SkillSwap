from django.db import models
from django.conf import settings


class Company(models.Model):
    """Company account for discovering and shortlisting verified student talent."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='company_profile',
        limit_choices_to={'role': 'company'},
    )
    company_name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    website = models.URLField(blank=True)
    industry = models.CharField(max_length=100, blank=True)
    location = models.CharField(max_length=200, blank=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['company_name']
        verbose_name = 'Company'
        verbose_name_plural = 'Companies'

    def __str__(self):
        return self.company_name


class Shortlist(models.Model):
    """A company shortlisting a verified student for potential hiring."""

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='shortlists',
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='shortlisted_by',
        limit_choices_to={'role': 'student'},
    )
    notes = models.TextField(blank=True, help_text='Notes about this student')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('company', 'student')
        verbose_name = 'Shortlist'
        verbose_name_plural = 'Shortlists'

    def __str__(self):
        return f'{self.company.company_name} → {self.student.full_name or self.student.email}'