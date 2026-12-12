from django import forms
from django.core.exceptions import ValidationError
import os

from .models import SupportTicket, SupportTicketReply


class SupportTicketForm(forms.ModelForm):
    """Form to submit a support ticket."""

    class Meta:
        model = SupportTicket
        fields = ('subject', 'category', 'description')
        widgets = {
            'subject': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
        }

    def clean_subject(self):
        subject = self.cleaned_data.get('subject')
        if not subject or len(subject.strip()) < 5:
            raise ValidationError('Subject must be at least 5 characters long.')
        return subject.strip()

    def clean_description(self):
        description = self.cleaned_data.get('description')
        if not description or len(description.strip()) < 10:
            raise ValidationError('Please provide more details (at least 10 characters).')
        return description.strip()


class SupportTicketReplyForm(forms.ModelForm):
    """Form to reply to a support ticket."""

    class Meta:
        model = SupportTicketReply
        fields = ('message',)
        widgets = {
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Type your reply...'}),
        }

    def clean_message(self):
        message = self.cleaned_data.get('message')
        if not message or len(message.strip()) < 2:
            raise ValidationError('Reply cannot be empty.')
        return message.strip()


class AdminTicketResponseForm(forms.ModelForm):
    """Form for admin to respond to and resolve tickets."""

    class Meta:
        model = SupportTicket
        fields = ('status', 'admin_response')
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'admin_response': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }