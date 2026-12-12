from django.urls import path
from . import views

app_name = 'calendar_app'

urlpatterns = [
    # Availability
    path('availability/', views.availability_settings, name='availability_settings'),
    path('availability/<int:slot_id>/delete/', views.delete_availability, name='delete_availability'),

    # Blocked Dates
    path('blocked-dates/', views.blocked_dates, name='blocked_dates'),
    path('blocked-dates/<int:date_id>/delete/', views.delete_blocked_date, name='delete_blocked_date'),

    # Calendar View
    path('', views.calendar_view, name='calendar_view'),
    path('api/events/', views.calendar_events_api, name='calendar_events_api'),

    # Create Calendar Event
    path('event/create/', views.create_calendar_event, name='create_calendar_event'),

    # Check Conflicts
    path('api/check-conflicts/', views.check_conflicts, name='check_conflicts'),

    # Create Session from Availability
    path('session/create/', views.create_session_from_availability, name='create_session_from_availability'),

    # Session Reminders
    path('reminders/', views.session_reminders, name='session_reminders'),
    path('reminders/<int:reminder_id>/sent/', views.mark_reminder_sent, name='mark_reminder_sent'),

    # Admin
    path('admin/calendar/', views.admin_calendar, name='admin_calendar'),
    path('admin/conflicts/', views.admin_conflicts, name='admin_conflicts'),
]