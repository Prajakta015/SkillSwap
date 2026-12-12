from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import SetPasswordForm
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta

from .models import UserSettings, DeletedAccount, DataExportRequest

User = get_user_model()


class ProfileSettingsForm(forms.ModelForm):
    """Form to edit personal profile information."""

    class Meta:
        model = User
        fields = ('full_name', 'college', 'course', 'year', 'phone', 'bio')
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'college': forms.TextInput(attrs={'class': 'form-control'}),
            'course': forms.TextInput(attrs={'class': 'form-control'}),
            'year': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }


class UserSettingsForm(forms.ModelForm):
    """Form to edit notification and privacy settings."""

    class Meta:
        model = UserSettings
        fields = (
            'email_notifications', 'push_notifications', 'marketing_emails',
            'session_reminders', 'review_requests', 'connection_requests', 'complaint_updates',
            'profile_visible_to', 'show_email', 'show_college', 'show_course', 'show_year',
            'show_credits', 'allow_search', 'allow_messages', 'allow_connection_requests',
        )
        widgets = {
            'profile_visible_to': forms.Select(attrs={'class': 'form-select'}),
        }


class EmailChangeForm(forms.Form):
    """Form to request email change with verification."""

    new_email = forms.EmailField(label='New Email Address')
    current_password = forms.CharField(label='Current Password', widget=forms.PasswordInput(attrs={'class': 'form-control'}))

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields['new_email'].widget.attrs.update({'class': 'form-control'})
        self.fields['current_password'].widget.attrs.update({'class': 'form-control'})

    def clean_new_email(self):
        email = self.cleaned_data.get('new_email')
        if email == self.user.email:
            raise ValidationError('This is already your email address.')
        if User.objects.filter(email=email).exists():
            raise ValidationError('A user with this email already exists.')
        return email

    def clean_current_password(self):
        password = self.cleaned_data.get('current_password')
        if not self.user.check_password(password):
            raise ValidationError('Current password is incorrect.')
        return password


class PasswordChangeForm(SetPasswordForm):
    """Form to change password with current password verification."""

    current_password = forms.CharField(label='Current Password', widget=forms.PasswordInput(attrs={'class': 'form-control'}))

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(user, *args, **kwargs)
        self.fields['current_password'].widget.attrs.update({'class': 'form-control'})
        self.fields['new_password1'].widget.attrs.update({'class': 'form-control'})
        self.fields['new_password2'].widget.attrs.update({'class': 'form-control'})

    def clean_current_password(self):
        password = self.cleaned_data.get('current_password')
        if not self.user.check_password(password):
            raise ValidationError('Current password is incorrect.')
        return password


class AccountDeletionForm(forms.Form):
    """Form to request account deletion with confirmation."""

    confirm_password = forms.CharField(label='Confirm Password', widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    confirm_delete = forms.BooleanField(
        label='I understand that my account will be permanently deleted after the grace period',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=True,
    )
    deletion_reason = forms.CharField(
        label='Reason for deletion (optional)',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Why are you leaving SkillSwap?'}),
        required=False,
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields['confirm_password'].widget.attrs.update({'class': 'form-control'})

    def clean_confirm_password(self):
        password = self.cleaned_data.get('confirm_password')
        if not self.user.check_password(password):
            raise ValidationError('Password is incorrect.')
        return password


class DataExportForm(forms.Form):
    """Form to request a data export."""

    confirm = forms.BooleanField(
        label='I want to download a copy of my personal data',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=True,
    )