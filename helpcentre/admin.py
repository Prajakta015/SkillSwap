from django.contrib import admin
from .models import (
    FAQ, FAQCategory,
    KnowledgeBaseArticle, KnowledgeBaseCategory,
    SupportTicket, SupportTicketReply,
)


@admin.register(FAQCategory)
class FAQCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'order', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'description')
    ordering = ('order', 'name')
    list_editable = ('order', 'is_active')


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ('question', 'category', 'is_featured', 'is_active', 'order', 'updated_at')
    list_filter = ('is_featured', 'is_active', 'category', 'updated_at')
    search_fields = ('question', 'answer')
    ordering = ('order', 'question')
    list_editable = ('is_featured', 'is_active', 'order')


@admin.register(KnowledgeBaseCategory)
class KnowledgeBaseCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'order', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'description')
    ordering = ('order', 'name')
    list_editable = ('order', 'is_active')


@admin.register(KnowledgeBaseArticle)
class KnowledgeBaseArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'is_featured', 'is_published', 'view_count', 'created_at')
    list_filter = ('is_featured', 'is_published', 'category', 'created_at')
    search_fields = ('title', 'content', 'summary')
    ordering = ('-is_featured', '-view_count', 'title')
    list_editable = ('is_featured', 'is_published')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ('id', 'subject', 'user', 'category', 'status', 'created_at', 'resolved_at')
    list_filter = ('status', 'category', 'created_at')
    search_fields = ('subject', 'description', 'user__email', 'user__full_name')
    ordering = ('-created_at',)
    list_editable = ('status',)
    readonly_fields = ('created_at', 'updated_at', 'resolved_at')


@admin.register(SupportTicketReply)
class SupportTicketReplyAdmin(admin.ModelAdmin):
    list_display = ('ticket', 'user', 'is_admin_reply', 'created_at')
    list_filter = ('is_admin_reply', 'created_at')
    search_fields = ('message', 'user__email', 'ticket__subject')
    ordering = ('-created_at',)