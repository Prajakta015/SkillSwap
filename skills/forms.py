from django import forms
from django.core.exceptions import ValidationError
from skillswap.file_validators import validate_skill_evidence_file
from .models import Skill, SkillListing, SkillVerification


class SkillListingForm(forms.ModelForm):
    """Form to create or edit a skill listing (teach or learn)."""

    class Meta:
        model = SkillListing
        fields = ('skill', 'type', 'title', 'description', 'experience_level', 'credits_per_hour', 'is_active')
        widgets = {
            'skill': forms.Select(attrs={'class': 'form-select'}),
            'type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'experience_level': forms.Select(attrs={'class': 'form-select'}),
            'credits_per_hour': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['skill'].queryset = Skill.objects.all().order_by('name')
        self.fields['credits_per_hour'].help_text = 'Credits charged per hour (only applies when teaching)'


class SkillVerificationForm(forms.ModelForm):
    """Form to submit skill verification evidence."""

    class Meta:
        model = SkillVerification
        fields = ('skill', 'description', 'evidence_file')
        widgets = {
            'skill': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'evidence_file': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['skill'].queryset = Skill.objects.all().order_by('name')

    def clean_evidence_file(self):
        evidence_file = self.cleaned_data.get('evidence_file')
        if evidence_file:
            return validate_skill_evidence_file(evidence_file)
        return evidence_file