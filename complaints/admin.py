from django.contrib import admin
from .models import Complaint, ComplaintEvidence


class ComplaintEvidenceInline(admin.TabularInline):
    model = ComplaintEvidence
    extra = 0
    readonly_fields = ('uploaded_at',)


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('title', 'reporter', 'reported_user', 'category', 'status', 'created_at', 'resolved_at')
    list_filter = ('status', 'category', 'created_at')
    search_fields = ('title', 'description', 'reporter__email', 'reporter__full_name', 'reported_user__email', 'reported_user__full_name')
    ordering = ('-created_at',)
    list_editable = ('status',)
    readonly_fields = ('created_at', 'updated_at', 'resolved_at')
    inlines = [ComplaintEvidenceInline]
    fieldsets = (
        (None, {'fields': ('title', 'reporter', 'reported_user', 'category', 'status')}),
        ('Details', {'fields': ('description', 'admin_response', 'resolved_by', 'resolved_at')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(ComplaintEvidence)
class ComplaintEvidenceAdmin(admin.ModelAdmin):
    list_display = ('complaint', 'file', 'uploaded_at')
    list_filter = ('uploaded_at',)
    search_fields = ('complaint__title', 'complaint__reporter__email')
    ordering = ('-uploaded_at',)