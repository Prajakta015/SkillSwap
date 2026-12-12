from django import forms
from .models import SkillPreference, AvailabilitySlot


class SkillPreferenceForm(forms.ModelForm):
    """Form to add or edit a skill preference."""

    class Meta:
        model = SkillPreference
        fields = ('skill_name', 'type', 'proficiency_level')
        widgets = {
            'skill_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Python, Guitar'}),
            'type': forms.Select(attrs={'class': 'form-select'}),
            'proficiency_level': forms.Select(attrs={'class': 'form-select'}),
        }


class AvailabilitySlotForm(forms.ModelForm):
    """Form to add or edit an availability slot."""

    class Meta:
        model = AvailabilitySlot
        fields = ('day_of_week', 'start_time', 'end_time')
        widgets = {
            'day_of_week': forms.Select(attrs={'class': 'form-select'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
        }