from django.contrib import admin
from .models import (
    VibeProject, VibeProjectCategory, VibeTeamMember,
    VibeResource, VibeProgressUpdate, VibeReport,
)


@admin.register(VibeProjectCategory)
class VibeProjectCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'description')
    ordering = ('name',)
    list_editable = ('is_active',)


@admin.register(VibeProject)
class VibeProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'creator', 'category', 'status', 'is_active', 'created_at')
    list_filter = ('status', 'is_active', 'category', 'created_at')
    search_fields = ('title', 'description', 'creator__email', 'creator__full_name', 'required_skills')
    ordering = ('-created_at',)
    list_editable = ('status', 'is_active')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(VibeTeamMember)
class VibeTeamMemberAdmin(admin.ModelAdmin):
    list_display = ('project', 'user', 'role', 'joined_at', 'is_active')
    list_filter = ('role', 'is_active', 'joined_at')
    search_fields = ('project__title', 'user__email', 'user__full_name')
    ordering = ('-joined_at',)
    list_editable = ('is_active',)


@admin.register(VibeResource)
class VibeResourceAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'resource_type', 'created_by', 'created_at')
    list_filter = ('resource_type', 'created_at')
    search_fields = ('title', 'project__title', 'created_by__email')
    ordering = ('-created_at',)


@admin.register(VibeProgressUpdate)
class VibeProgressUpdateAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'created_by', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('title', 'project__title', 'content', 'created_by__email')
    ordering = ('-created_at',)


@admin.register(VibeReport)
class VibeReportAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'reporter', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('title', 'description', 'project__title', 'reporter__email')
    ordering = ('-created_at',)
    list_editable = ('status',)
    readonly_fields = ('created_at', 'updated_at')