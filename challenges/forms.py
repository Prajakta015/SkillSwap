from django import forms
from django.core.exceptions import ValidationError
import os

from .models import Challenge, ChallengeSubmission


class ChallengeForm(forms.ModelForm):
    """Form to create or edit a challenge."""

    class Meta:
        model = Challenge
        fields = ('title', 'description', 'reward_credits', 'start_date', 'end_date', 'status')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'reward_credits': forms.NumberInput(attrs={'class': 'form-control'}),
            'start_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'end_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }


class ChallengeSubmissionForm(forms.ModelForm):
    """Form to submit to a challenge."""

    class Meta:
        model = ChallengeSubmission
        fields = ('description', 'submission_file')
        widgets = {
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'submission_file': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def clean_submission_file(self):
        submission_file = self.cleaned_data.get('submission_file')
        if submission_file:
            allowed_extensions = [
                'pdf', 'zip', 'rar', '7z', 'tar', 'gz', 'py', 'js', 'ts',
                'java', 'cpp', 'c', 'html', 'css', 'txt', 'json', 'md',
            ]
            ext = os.path.splitext(submission_file.name)[1].lower().lstrip('.')
            if ext not in allowed_extensions:
                raise ValidationError(
                    f'Unsupported file type: .{ext}. Allowed types: {", ".join(allowed_extensions)}.'
                )
            max_size = 25 * 1024 * 1024  # 25 MB
            if submission_file.size > max_size:
                raise ValidationError(
                    f'File size must not exceed 25 MB. Your file is {submission_file.size / (1024 * 1024):.1f} MB.'
                )
        return submission_file