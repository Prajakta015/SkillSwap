from django.contrib import admin
from .models import Connection, Message


@admin.register(Connection)
class ConnectionAdmin(admin.ModelAdmin):
    list_display = ('from_student', 'to_student', 'status', 'created_at', 'updated_at')
    list_filter = ('status', 'created_at')
    search_fields = ('from_student__email', 'from_student__full_name', 'to_student__email', 'to_student__full_name')
    ordering = ('-created_at',)
    list_editable = ('status',)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'connection', 'created_at', 'is_read')
    list_filter = ('is_read', 'created_at')
    search_fields = ('sender__email', 'sender__full_name', 'content')
    ordering = ('-created_at',)