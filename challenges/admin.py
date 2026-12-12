from django.contrib import admin
from .models import Challenge, ChallengeSubmission


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ('title', 'reward_credits', 'status', 'start_date', 'end_date', 'created_by')
    list_filter = ('status', 'start_date', 'end_date', 'created_at')
    search_fields = ('title', 'description', 'created_by__email')
    ordering = ('-created_at',)
    list_editable = ('status',)


@admin.register(ChallengeSubmission)
class ChallengeSubmissionAdmin(admin.ModelAdmin):
    list_display = ('challenge', 'student', 'status', 'reward_awarded', 'submitted_at')
    list_filter = ('status', 'submitted_at')
    search_fields = ('challenge__title', 'student__email', 'student__full_name')
    ordering = ('-submitted_at',)
    list_editable = ('status', 'reward_awarded')