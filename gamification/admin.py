from django.contrib import admin
from .models import (
    AchievementBadge, UserBadge,
    LearningStreak, TeachingStreak,
    ContributionLevel, MonthlyLeaderboard,
    ChallengeParticipation, VerifiedSkillAchievement,
)


@admin.register(AchievementBadge)
class AchievementBadgeAdmin(admin.ModelAdmin):
    list_display = ('name', 'tier', 'category', 'is_active', 'created_at')
    list_filter = ('tier', 'category', 'is_active', 'created_at')
    search_fields = ('name', 'description', 'criteria')
    ordering = ('tier', 'name')
    list_editable = ('is_active',)


@admin.register(UserBadge)
class UserBadgeAdmin(admin.ModelAdmin):
    list_display = ('user', 'badge', 'earned_at')
    list_filter = ('badge__tier', 'badge__category', 'earned_at')
    search_fields = ('user__email', 'user__full_name', 'badge__name')
    ordering = ('-earned_at',)


@admin.register(LearningStreak)
class LearningStreakAdmin(admin.ModelAdmin):
    list_display = ('student', 'current_streak', 'longest_streak', 'last_activity_date', 'updated_at')
    list_filter = ('current_streak', 'longest_streak', 'last_activity_date')
    search_fields = ('student__email', 'student__full_name')
    ordering = ('-current_streak',)


@admin.register(TeachingStreak)
class TeachingStreakAdmin(admin.ModelAdmin):
    list_display = ('student', 'current_streak', 'longest_streak', 'last_activity_date', 'updated_at')
    list_filter = ('current_streak', 'longest_streak', 'last_activity_date')
    search_fields = ('student__email', 'student__full_name')
    ordering = ('-current_streak',)


@admin.register(ContributionLevel)
class ContributionLevelAdmin(admin.ModelAdmin):
    list_display = ('student', 'total_points', 'level', 'level_name', 'updated_at')
    list_filter = ('level', 'updated_at')
    search_fields = ('student__email', 'student__full_name', 'level_name')
    ordering = ('-total_points',)


@admin.register(MonthlyLeaderboard)
class MonthlyLeaderboardAdmin(admin.ModelAdmin):
    list_display = ('student', 'month', 'year', 'points', 'rank', 'sessions_taught', 'sessions_learned')
    list_filter = ('month', 'year', 'rank')
    search_fields = ('student__email', 'student__full_name')
    ordering = ('-year', '-month', 'rank')


@admin.register(ChallengeParticipation)
class ChallengeParticipationAdmin(admin.ModelAdmin):
    list_display = ('student', 'challenge', 'submitted', 'accepted', 'points_earned', 'participated_at')
    list_filter = ('submitted', 'accepted', 'participated_at')
    search_fields = ('student__email', 'student__full_name', 'challenge__title')
    ordering = ('-participated_at',)


@admin.register(VerifiedSkillAchievement)
class VerifiedSkillAchievementAdmin(admin.ModelAdmin):
    list_display = ('student', 'skill_name', 'verified_at')
    list_filter = ('verified_at',)
    search_fields = ('student__email', 'student__full_name', 'skill_name')
    ordering = ('-verified_at',)