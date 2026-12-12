from django.db import models
from django.conf import settings
from django.utils import timezone
from django.urls import reverse
from django.core.exceptions import ValidationError
from datetime import date, time, datetime, timedelta

try:
    import pytz
except ImportError:
    pytz = None

try:
    from dateutil.rrule import rrulestr
except ImportError:
    rrulestr = None


class WeeklyAvailability(models.Model):
    """A student's recurring weekly availability for skill exchange sessions."""

    DAY_MONDAY = 0
    DAY_TUESDAY = 1
    DAY_WEDNESDAY = 2
    DAY_THURSDAY = 3
    DAY_FRIDAY = 4
    DAY_SATURDAY = 5
    DAY_SUNDAY = 6

    DAY_CHOICES = [
        (DAY_MONDAY, 'Monday'),
        (DAY_TUESDAY, 'Tuesday'),
        (DAY_WEDNESDAY, 'Wednesday'),
        (DAY_THURSDAY, 'Thursday'),
        (DAY_FRIDAY, 'Friday'),
        (DAY_SATURDAY, 'Saturday'),
        (DAY_SUNDAY, 'Sunday'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='weekly_availability',
        limit_choices_to={'role': 'student'},
    )
    day_of_week = models.PositiveSmallIntegerField(choices=DAY_CHOICES)
    start_time = models.TimeField(help_text='Start time in local time')
    end_time = models.TimeField(help_text='End time in local time')
    timezone = models.CharField(max_length=50, default='UTC', help_text='IANA timezone name')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['day_of_week', 'start_time']
        unique_together = ('student', 'day_of_week', 'start_time')
        verbose_name = 'Weekly Availability'
        verbose_name_plural = 'Weekly Availability'

    def __str__(self):
        return f'{self.student.email} — {self.get_day_of_week_display()} {self.start_time}-{self.end_time}'

    def clean(self):
        if self.start_time >= self.end_time:
            raise ValidationError('End time must be after start time.')

    def is_available_at(self, dt, user_timezone='UTC'):
        """Check if the student is available at the given datetime."""
        if not self.is_active:
            return False
        
        # Convert datetime to student's timezone
        import pytz
        try:
            tz = pytz.timezone(self.timezone)
            local_dt = dt.astimezone(tz)
        except Exception:
            local_dt = dt
        
        # Check day of week
        if local_dt.weekday() != self.day_of_week:
            return False
        
        # Check time range
        local_time = local_dt.time()
        return self.start_time <= local_time < self.end_time


class BlockedDate(models.Model):
    """A specific date when a student is unavailable for sessions."""

    REASON_PERSONAL = 'personal'
    REASON_VACATION = 'vacation'
    REASON_ILLNESS = 'illness'
    REASON_EXAM = 'exam'
    REASON_OTHER = 'other'

    REASON_CHOICES = [
        (REASON_PERSONAL, 'Personal'),
        (REASON_VACATION, 'Vacation'),
        (REASON_ILLNESS, 'Illness'),
        (REASON_EXAM, 'Exam'),
        (REASON_OTHER, 'Other'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='blocked_dates',
        limit_choices_to={'role': 'student'},
    )
    date = models.DateField(help_text='Date when student is unavailable')
    start_time = models.TimeField(null=True, blank=True, help_text='Optional: start time of unavailability')
    end_time = models.TimeField(null=True, blank=True, help_text='Optional: end time of unavailability')
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='blocked_dates',
        limit_choices_to={'role': 'student'},
    )
    date = models.DateField(help_text='Date when student is unavailable')
    start_time = models.TimeField(null=True, blank=True, help_text='Optional: start time of unavailability')
    end_time = models.TimeField(null=True, blank=True, help_text='Optional: end time of unavailability')
    reason = models.CharField(max_length=20, choices=REASON_CHOICES, default=REASON_OTHER)
    notes = models.TextField(blank=True, help_text='Optional notes about this blocked date')
    is_all_day = models.BooleanField(default=True, help_text='Whether the student is unavailable all day')
    
    # Recurrence fields for recurring blocked dates
    recurrence_rule = models.CharField(
        max_length=20,
        choices=[
            ('none', 'Does Not Repeat'),
            ('daily', 'Daily'),
            ('weekly', 'Weekly'),
            ('monthly', 'Monthly'),
            ('yearly', 'Yearly'),
            ('custom', 'Custom (RRULE)'),
        ],
        default='none',
    )
    rrule = models.TextField(blank=True, help_text='RFC 5545 RRULE string for custom recurrence')
    recurrence_end = models.DateField(null=True, blank=True, help_text='When recurrence ends (optional)')
    recurrence_count = models.PositiveIntegerField(null=True, blank=True, help_text='Number of occurrences (optional)')
    parent_blocked_date = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='recurring_instances',
        help_text='Parent blocked date if this is a recurring instance'
    )
    is_recurring_instance = models.BooleanField(default=False, help_text='Whether this is a recurring instance')

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'start_time']
        verbose_name = 'Blocked Date'
        verbose_name_plural = 'Blocked Dates'

    def __str__(self):
        return f'{self.student.email} — {self.date} ({self.get_reason_display()})'

    def clean(self):
        if self.start_time and self.end_time and self.start_time >= self.end_time:
            raise ValidationError('End time must be after start time.')

    def get_occurrences(self, start, end):
        """Get all occurrences of this blocked date within a date range."""
        if self.recurrence_rule == 'none' or not self.rrule:
            if self.date >= start and self.date <= end:
                return [self]
            return []

        # For recurring blocked dates, expand using rrule
        if rrulestr:
            try:
                rule = rrulestr(self.rrule, dtstart=datetime.combine(self.date, self.start_time or time(0, 0)))
                occurrences = rule.between(start, end, inc=True)
                return list(occurrences)
            except Exception:
                return []
        return []


class CalendarEvent(models.Model):
    """A calendar event - can be a session, blocked time, or reminder."""

    EVENT_SESSION = 'session'
    EVENT_BLOCKED = 'blocked'
    EVENT_REMINDER = 'reminder'

    EVENT_CHOICES = [
        (EVENT_SESSION, 'Session'),
        (EVENT_BLOCKED, 'Blocked Time'),
        (EVENT_REMINDER, 'Reminder'),
    ]

    # Recurrence types
    RECUR_NONE = 'none'
    RECUR_DAILY = 'daily'
    RECUR_WEEKLY = 'weekly'
    RECUR_MONTHLY = 'monthly'
    RECUR_YEARLY = 'yearly'
    RECUR_CUSTOM = 'custom'

    RECUR_CHOICES = [
        (RECUR_NONE, 'Does Not Repeat'),
        (RECUR_DAILY, 'Daily'),
        (RECUR_WEEKLY, 'Weekly'),
        (RECUR_MONTHLY, 'Monthly'),
        (RECUR_YEARLY, 'Yearly'),
        (RECUR_CUSTOM, 'Custom (RRULE)'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='calendar_events',
        limit_choices_to={'role': 'student'},
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    event_type = models.CharField(max_length=20, choices=EVENT_CHOICES, default=EVENT_SESSION)
    start_datetime = models.DateTimeField(help_text='Event start time in UTC')
    end_datetime = models.DateTimeField(help_text='Event end time in UTC')
    is_all_day = models.BooleanField(default=False)
    location = models.CharField(max_length=200, blank=True, help_text='Meeting location or Google Meet link')
    exchange = models.ForeignKey(
        'exchanges.ExchangeRequest',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='calendar_events',
    )
    session = models.ForeignKey(
        'exchanges.Session',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='calendar_events',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Recurrence fields
    recurrence_rule = models.CharField(
        max_length=20,
        choices=[
            ('none', 'Does Not Repeat'),
            ('daily', 'Daily'),
            ('weekly', 'Weekly'),
            ('monthly', 'Monthly'),
            ('yearly', 'Yearly'),
            ('custom', 'Custom (RRULE)'),
        ],
        default='none',
    )
    rrule = models.TextField(blank=True, help_text='RFC 5545 RRULE string for custom recurrence')
    recurrence_end = models.DateTimeField(null=True, blank=True, help_text='When recurrence ends (optional)')
    recurrence_count = models.PositiveIntegerField(null=True, blank=True, help_text='Number of occurrences (optional)')
    parent_event = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='recurring_instances',
        help_text='Parent event if this is a recurring instance'
    )
    is_recurring_instance = models.BooleanField(default=False, help_text='Whether this is a recurring instance')

    # Timezone support
    timezone = models.CharField(max_length=50, default='UTC', help_text='IANA timezone name')

    # Session type
    SESSION_TYPE_VIDEO = 'video'
    SESSION_TYPE_IN_PERSON = 'in_person'
    SESSION_TYPE_HYBRID = 'hybrid'

    SESSION_TYPE_CHOICES = [
        (SESSION_TYPE_VIDEO, 'Video Call'),
        (SESSION_TYPE_IN_PERSON, 'In Person'),
        (SESSION_TYPE_HYBRID, 'Hybrid'),
    ]
    session_type = models.CharField(max_length=20, choices=SESSION_TYPE_CHOICES, default=SESSION_TYPE_VIDEO)

    # Buffer time
    buffer_before = models.PositiveIntegerField(default=0, help_text='Buffer time before event in minutes')
    buffer_after = models.PositiveIntegerField(default=0, help_text='Buffer time after event in minutes')

    # Waiting list
    max_attendees = models.PositiveIntegerField(default=1, help_text='Maximum attendees (1 for 1-on-1)')
    current_attendees = models.PositiveIntegerField(default=1)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['start_datetime']
        verbose_name = 'Calendar Event'
        verbose_name_plural = 'Calendar Events'

    def __str__(self):
        return f'{self.title} — {self.start_datetime.strftime("%b %d, %Y %H:%M")}'

    def clean(self):
        if self.start_datetime >= self.end_datetime:
            raise ValidationError('End time must be after start time.')

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('calendar_app:event_detail', kwargs={'pk': self.pk})

    def get_occurrences(self, start, end):
        """Get all occurrences of this event within a date range."""
        if self.recurrence_rule == 'none' or not self.rrule:
            if self.start_datetime < end and self.start_datetime >= start:
                return [self]
            return []

        # For recurring events, we'd need to expand the RRULE
        # This is a simplified implementation - in production, use rrule library
        from dateutil.rrule import rrulestr
        try:
            rule = rrulestr(self.rrule, dtstart=self.start_datetime)
            occurrences = rule.between(start, end, inc=True)
            return list(occurrences)
        except Exception:
            return []


class SessionReminder(models.Model):
    """A reminder for an upcoming session."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='session_reminders',
        limit_choices_to={'role': 'student'},
    )
    session = models.ForeignKey(
        'exchanges.Session',
        on_delete=models.CASCADE,
        related_name='reminders',
    )
    reminder_type = models.CharField(
        max_length=20,
        choices=[
            ('24h', '24 Hours Before'),
            ('12h', '12 Hours Before'),
            ('1h', '1 Hour Before'),
            ('30m', '30 Minutes Before'),
        ],
        default='1h',
    )
    sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('student', 'session', 'reminder_type')
        verbose_name = 'Session Reminder'
        verbose_name_plural = 'Session Reminders'

    def __str__(self):
        return f'Reminder for {self.student.email} — {self.session.id} ({self.get_reminder_type_display()})'


class SessionConflict(models.Model):
    """Tracks potential scheduling conflicts for a student."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='session_conflicts',
        limit_choices_to={'role': 'student'},
    )
    session = models.ForeignKey(
        'exchanges.Session',
        on_delete=models.CASCADE,
        related_name='conflicts',
    )
    conflicting_event = models.CharField(max_length=200, help_text='Description of conflicting event')
    conflict_type = models.CharField(
        max_length=20,
        choices=[
            ('overlap', 'Time Overlap'),
            ('blocked_date', 'Blocked Date'),
            ('outside_availability', 'Outside Availability'),
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Session Conflict'
        verbose_name_plural = 'Session Conflicts'

    def __str__(self):
        return f'{self.student.email} — {self.conflict_type} for session {self.session.id}'