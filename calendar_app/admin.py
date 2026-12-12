from django.contrib import admin
from .models import (
    WeeklyAvailability, BlockedDate, CalendarEvent,
    SessionReminder, SessionConflict,
)


@admin.register(WeeklyAvailability)
class WeeklyAvailabilityAdmin(admin.ModelAdmin):
    list_display = ('student', 'day_of_week', 'start_time', 'end_time', 'timezone', 'is_active', 'created_at')
    list_filter = ('day_of_week', 'is_active', 'timezone', 'created_at')
    search_fields = ('student__email', 'student__full_name')
    ordering = ('student', 'day_of_week', 'start_time')
    list_editable = ('is_active',)


@admin.register(BlockedDate)
class BlockedDateAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'start_time', 'end_time', 'reason', 'is_all_day', 'created_at')
    list_filter = ('date', 'reason', 'is_all_day', 'created_at')
    search_fields = ('student__email', 'student__full_name', 'notes')
    ordering = ('-date', 'start_time')


@admin.register(CalendarEvent)
class CalendarEventAdmin(admin.ModelAdmin):
    list_display = ('title', 'student', 'event_type', 'start_datetime', 'end_datetime', 'is_all_day', 'created_at')
    list_filter = ('event_type', 'is_all_day', 'start_datetime', 'created_at')
    search_fields = ('student__email', 'student__full_name', 'title', 'description')
    ordering = ('-start_datetime',)


@admin.register(SessionReminder)
class SessionReminderAdmin(admin.ModelAdmin):
    list_display = ('student', 'session', 'reminder_type', 'sent', 'sent_at', 'created_at')
    list_filter = ('reminder_type', 'sent', 'created_at')
    search_fields = ('student__email', 'student__full_name', 'session__exchange__listing__title')
    ordering = ('-created_at',)


@admin.register(SessionConflict)
class SessionConflictAdmin(admin.ModelAdmin):
    list_display = ('student', 'session', 'conflict_type', 'created_at', 'resolved')
    list_filter = ('conflict_type', 'resolved', 'created_at')
    search_fields = ('student__email', 'student__full_name', 'conflicting_event')
    ordering = ('-created_at',)
    list_editable = ('resolved',)