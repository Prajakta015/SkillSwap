from django.contrib import admin
from .models import Skill, SkillListing, SkillVerification


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'is_verified', 'created_at')
    list_filter = ('is_verified', 'category', 'created_at')
    search_fields = ('name', 'category')
    ordering = ('name',)


@admin.register(SkillListing)
class SkillListingAdmin(admin.ModelAdmin):
    list_display = ('title', 'student', 'skill', 'type', 'experience_level', 'credits_per_hour', 'is_active', 'created_at')
    list_filter = ('type', 'experience_level', 'is_active', 'created_at', 'skill')
    search_fields = ('title', 'student__email', 'student__full_name', 'skill__name')
    ordering = ('-created_at',)
    list_editable = ('is_active',)


@admin.register(SkillVerification)
class SkillVerificationAdmin(admin.ModelAdmin):
    list_display = ('student', 'skill', 'status', 'submitted_at', 'reviewed_at')
    list_filter = ('status', 'submitted_at', 'skill')
    search_fields = ('student__email', 'student__full_name', 'skill__name')
    ordering = ('-submitted_at',)
    list_editable = ('status',)
    readonly_fields = ('submitted_at',)