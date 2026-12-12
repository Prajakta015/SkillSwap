from django.contrib import admin
from .models import (
    SavedProfile, SavedSkill, RecentlyViewedProfile,
    PlatformAnnouncement, CompanyOpportunityInvitation,
    BlockedUser, ProfileCompletionScore,
)


@admin.register(SavedProfile)
class SavedProfileAdmin(admin.ModelAdmin):
    list_display = ('student', 'saved_student', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('student__email', 'saved_student__email')
    ordering = ('-created_at',)


@admin.register(SavedSkill)
class SavedSkillAdmin(admin.ModelAdmin):
    list_display = ('student', 'listing', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('student__email', 'listing__title')
    ordering = ('-created_at',)


@admin.register(RecentlyViewedProfile)
class RecentlyViewedProfileAdmin(admin.ModelAdmin):
    list_display = ('student', 'viewed_student', 'viewed_at')
    list_filter = ('viewed_at',)
    search_fields = ('student__email', 'viewed_student__email')
    ordering = ('-viewed_at',)


@admin.register(PlatformAnnouncement)
class PlatformAnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'announcement_type', 'target_roles', 'is_active', 'starts_at', 'expires_at', 'created_by')
    list_filter = ('announcement_type', 'is_active', 'starts_at', 'expires_at')
    search_fields = ('title', 'content', 'created_by__email')
    ordering = ('-created_at',)


@admin.register(CompanyOpportunityInvitation)
class CompanyOpportunityInvitationAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'student', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('title', 'company__email', 'student__email')
    ordering = ('-created_at',)
    list_editable = ('status',)


@admin.register(BlockedUser)
class BlockedUserAdmin(admin.ModelAdmin):
    list_display = ('blocker', 'blocked_user', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('blocker__email', 'blocked_user__email', 'reason')
    ordering = ('-created_at',)


@admin.register(ProfileCompletionScore)
class ProfileCompletionScoreAdmin(admin.ModelAdmin):
    list_display = ('student', 'score', 'updated_at')
    list_filter = ('score', 'updated_at')
    search_fields = ('student__email', 'student__full_name')
    ordering = ('-score',)