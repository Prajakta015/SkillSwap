from django.contrib import admin
from .models import UserSettings, DeletedAccount, DataExportRequest, ConnectedAccount


@admin.register(UserSettings)
class UserSettingsAdmin(admin.ModelAdmin):
    list_display = ('user', 'email_notifications', 'marketing_emails', 'profile_visible_to', 'allow_search', 'updated_at')
    list_filter = ('email_notifications', 'marketing_emails', 'profile_visible_to', 'allow_search', 'allow_messages')
    search_fields = ('user__email', 'user__full_name')
    ordering = ('-updated_at',)


@admin.register(DeletedAccount)
class DeletedAccountAdmin(admin.ModelAdmin):
    list_display = ('user_email', 'user_role', 'is_permanently_deleted', 'scheduled_deletion_date', 'days_remaining', 'created_at')
    list_filter = ('is_permanently_deleted', 'user_role', 'created_at')
    search_fields = ('user_email', 'user_full_name')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'permanently_deleted_at')


@admin.register(DataExportRequest)
class DataExportRequestAdmin(admin.ModelAdmin):
    list_display = ('user', 'status', 'created_at', 'completed_at', 'expires_at')
    list_filter = ('status', 'created_at')
    search_fields = ('user__email', 'user__full_name')
    ordering = ('-created_at',)


@admin.register(ConnectedAccount)
class ConnectedAccountAdmin(admin.ModelAdmin):
    list_display = ('user', 'provider', 'provider_email', 'connected_at')
    list_filter = ('provider', 'connected_at')
    search_fields = ('user__email', 'provider_user_id', 'provider_email')
    ordering = ('-connected_at',)