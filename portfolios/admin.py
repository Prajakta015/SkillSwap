from django.contrib import admin
from .models import Project, ProjectCategory


@admin.register(ProjectCategory)
class ProjectCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'description')
    ordering = ('name',)
    list_editable = ('is_active',)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'student', 'category', 'is_featured', 'visibility', 'created_at')
    list_filter = ('is_featured', 'visibility', 'category', 'created_at')
    search_fields = ('title', 'description', 'student__email', 'student__full_name', 'technologies_used')
    ordering = ('-created_at',)
    list_editable = ('is_featured', 'visibility')
    readonly_fields = ('created_at', 'updated_at')