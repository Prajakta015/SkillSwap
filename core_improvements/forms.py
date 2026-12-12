from django import forms
from .models import PlatformAnnouncement, CompanyOpportunityInvitation, BlockedUser


class PlatformAnnouncementForm(forms.ModelForm):
    """Form for admins to create platform announcements."""

    class Meta:
        model = PlatformAnnouncement
        fields = ('title', 'content', 'announcement_type', 'target_roles', 'is_active', 'starts_at', 'expires_at')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'announcement_type': forms.Select(attrs={'class': 'form-select'}),
            'target_roles': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'all, student, company, admin'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'starts_at': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'expires_at': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
        }


class CompanyOpportunityInvitationForm(forms.ModelForm):
    """Form for companies to invite students to opportunities."""

    class Meta:
        model = CompanyOpportunityInvitation
        fields = ('student', 'title', 'description')
        widgets = {
            'student': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }


class BlockedUserForm(forms.ModelForm):
    """Form for students to block other users."""

    class Meta:
        model = BlockedUser
        fields = ('blocked_user', 'reason')
        widgets = {
            'blocked_user': forms.Select(attrs={'class': 'form-select'}),
            'reason': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Reason for blocking (optional)'}),
        }