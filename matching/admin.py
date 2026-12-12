from django.contrib import admin
from .models import SkillPreference, AvailabilitySlot, MatchRecommendation, MatchFeedback


@admin.register(SkillPreference)
class SkillPreferenceAdmin(admin.ModelAdmin):
    list_display = ('student', 'skill_name', 'type', 'proficiency_level', 'is_active', 'created_at')
    list_filter = ('type', 'proficiency_level', 'is_active', 'created_at')
    search_fields = ('student__email', 'student__full_name', 'skill_name')
    ordering = ('-created_at',)
    list_editable = ('is_active',)


@admin.register(AvailabilitySlot)
class AvailabilitySlotAdmin(admin.ModelAdmin):
    list_display = ('student', 'day_of_week', 'start_time', 'end_time', 'is_active', 'created_at')
    list_filter = ('day_of_week', 'is_active', 'created_at')
    search_fields = ('student__email', 'student__full_name')
    ordering = ('student', 'day_of_week', 'start_time')
    list_editable = ('is_active',)


@admin.register(MatchRecommendation)
class MatchRecommendationAdmin(admin.ModelAdmin):
    list_display = ('from_student', 'to_student', 'reason', 'match_score', 'is_viewed', 'is_dismissed', 'created_at')
    list_filter = ('reason', 'is_viewed', 'is_dismissed', 'created_at')
    search_fields = ('from_student__email', 'from_student__full_name', 'to_student__email', 'to_student__full_name', 'skill_match')
    ordering = ('-match_score', '-created_at')
    list_editable = ('is_viewed', 'is_dismissed')
    readonly_fields = ('created_at',)


@admin.register(MatchFeedback)
class MatchFeedbackAdmin(admin.ModelAdmin):
    list_display = ('recommendation', 'student', 'feedback_type', 'created_at')
    list_filter = ('feedback_type', 'created_at')
    search_fields = ('recommendation__from_student__email', 'recommendation__to_student__email', 'student__email')
    ordering = ('-created_at',)