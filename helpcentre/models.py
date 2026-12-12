from django.db import models
from django.conf import settings
from django.utils import timezone
from django.urls import reverse


class FAQCategory(models.Model):
    """Categories for FAQ items."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'FAQ Category'
        verbose_name_plural = 'FAQ Categories'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('helpcentre:faq_category', kwargs={'slug': self.slug})


class FAQ(models.Model):
    """Frequently Asked Questions."""

    category = models.ForeignKey(
        FAQCategory,
        on_delete=models.CASCADE,
        related_name='faqs',
        limit_choices_to={'is_active': True},
    )
    question = models.CharField(max_length=300)
    answer = models.TextField()
    is_featured = models.BooleanField(default=False, help_text='Show on homepage/featured section')
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'question']
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'

    def __str__(self):
        return self.question


class KnowledgeBaseCategory(models.Model):
    """Categories for knowledge base articles."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, default='fa-file-alt', help_text='Font Awesome icon class')
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Knowledge Base Category'
        verbose_name_plural = 'Knowledge Base Categories'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('helpcentre:kb_category', kwargs={'slug': self.slug})


class KnowledgeBaseArticle(models.Model):
    """Knowledge base help articles."""

    category = models.ForeignKey(
        KnowledgeBaseCategory,
        on_delete=models.CASCADE,
        related_name='articles',
        limit_choices_to={'is_active': True},
    )
    title = models.CharField(max_length=300)
    slug = models.SlugField(unique=True)
    content = models.TextField(help_text='HTML content for the article')
    summary = models.TextField(blank=True, help_text='Short summary for listings')
    is_featured = models.BooleanField(default=False)
    view_count = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_featured', '-view_count', 'title']
        verbose_name = 'Knowledge Base Article'
        verbose_name_plural = 'Knowledge Base Articles'

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('helpcentre:kb_article', kwargs={'slug': self.slug})


class SupportTicket(models.Model):
    """Support tickets submitted by users."""

    STATUS_OPEN = 'open'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_AWAITING_USER = 'awaiting_user'
    STATUS_RESOLVED = 'resolved'
    STATUS_CLOSED = 'closed'

    STATUS_CHOICES = [
        (STATUS_OPEN, 'Open'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_AWAITING_USER, 'Awaiting User Response'),
        (STATUS_RESOLVED, 'Resolved'),
        (STATUS_CLOSED, 'Closed'),
    ]

    CATEGORY_GENERAL = 'general'
    CATEGORY_TECHNICAL = 'technical'
    CATEGORY_BILLING = 'billing'
    CATEGORY_ACCOUNT = 'account'
    CATEGORY_SAFETY = 'safety'
    CATEGORY_OTHER = 'other'

    CATEGORY_CHOICES = [
        (CATEGORY_GENERAL, 'General Inquiry'),
        (CATEGORY_TECHNICAL, 'Technical Issue'),
        (CATEGORY_BILLING, 'Billing / Credits'),
        (CATEGORY_ACCOUNT, 'Account Settings'),
        (CATEGORY_SAFETY, 'Safety / Abuse'),
        (CATEGORY_OTHER, 'Other'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='support_tickets',
    )
    subject = models.CharField(max_length=300)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default=CATEGORY_GENERAL)
    description = models.TextField()
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default=STATUS_OPEN)
    admin_response = models.TextField(blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_tickets',
        limit_choices_to={'role__in': ['admin', 'company']},
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Support Ticket'
        verbose_name_plural = 'Support Tickets'

    def __str__(self):
        return f'#{self.id} — {self.subject}'

    @property
    def status_badge_class(self):
        return {
            self.STATUS_OPEN: 'bg-warning text-dark',
            self.STATUS_IN_PROGRESS: 'bg-info text-dark',
            self.STATUS_AWAITING_USER: 'bg-secondary',
            self.STATUS_RESOLVED: 'bg-success',
            self.STATUS_CLOSED: 'bg-danger',
        }.get(self.status, 'bg-secondary')


class SupportTicketReply(models.Model):
    """Replies to support tickets."""

    ticket = models.ForeignKey(
        SupportTicket,
        on_delete=models.CASCADE,
        related_name='replies',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ticket_replies',
    )
    message = models.TextField()
    is_admin_reply = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        verbose_name = 'Support Ticket Reply'
        verbose_name_plural = 'Support Ticket Replies'

    def __str__(self):
        return f'Reply to #{self.ticket.id} by {self.user.email}'