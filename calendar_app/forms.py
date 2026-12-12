from django import forms
from django.core.exceptions import ValidationError
from .models import WeeklyAvailability, BlockedDate, CalendarEvent


class WeeklyAvailabilityForm(forms.ModelForm):
    """Form to create or edit weekly availability."""

    class Meta:
        model = WeeklyAvailability
        fields = ('day_of_week', 'start_time', 'end_time', 'timezone', 'is_active')
        widgets = {
            'day_of_week': forms.Select(attrs={'class': 'form-select'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'timezone': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        self.student = kwargs.pop('student', None)
        super().__init__(*args, **kwargs)
        # Common timezone choices
        self.fields['timezone'].choices = [
            ('UTC', 'UTC'),
            ('America/New_York', 'Eastern Time (US)'),
            ('America/Chicago', 'Central Time (US)'),
            ('America/Denver', 'Mountain Time (US)'),
            ('America/Los_Angeles', 'Pacific Time (US)'),
            ('Europe/London', 'London'),
            ('Europe/Paris', 'Paris'),
            ('Europe/Berlin', 'Berlin'),
            ('Asia/Kolkata', 'India (IST)'),
            ('Asia/Tokyo', 'Tokyo (JST)'),
            ('Asia/Shanghai', 'Shanghai (CST)'),
            ('Australia/Sydney', 'Sydney (AEST)'),
        ]

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')

        if start_time and end_time and start_time >= end_time:
            raise ValidationError('End time must be after start time.')

        return cleaned_data


class BlockedDateForm(forms.ModelForm):
    """Form to create or edit a blocked date."""

    class Meta:
        model = BlockedDate
        fields = ('date', 'start_time', 'end_time', 'reason', 'notes', 'is_all_day')
        widgets = {
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'reason': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_all_day': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        self.student = kwargs.pop('student', None)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        is_all_day = cleaned_data.get('is_all_day')

        if not is_all_day and start_time and end_time and start_time >= end_time:
            raise ValidationError('End time must be after start time.')

        return cleaned_data


class CalendarEventForm(forms.ModelForm):
    """Form to create or edit a calendar event."""

    class Meta:
        model = CalendarEvent
        fields = ('title', 'description', 'event_type', 'start_datetime', 'end_datetime', 'is_all_day', 'location')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'event_type': forms.Select(attrs={'class': 'form-select'}),
            'start_datetime': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'end_datetime': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'is_all_day': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Meeting location or Google Meet link'}),
        }

    def __init__(self, *args, **kwargs):
        self.student = kwargs.pop('student', None)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        start_dt = cleaned_data.get('start_datetime')
        end_dt = cleaned_data.get('end_datetime')

        if start_dt and end_dt and start_dt >= end_dt:
            raise ValidationError('End time must be after start time.')

        return cleaned_data