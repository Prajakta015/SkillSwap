from django import forms
from .models import ExchangeRequest, Session, Review


class ExchangeRequestForm(forms.ModelForm):
    """Form to create an exchange request."""

    class Meta:
        model = ExchangeRequest
        fields = ('message',)
        widgets = {
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Write a short message to the teacher (optional)...'}),
        }

    def __init__(self, *args, **kwargs):
        self.listing = kwargs.pop('listing', None)
        self.learner = kwargs.pop('learner', None)
        super().__init__(*args, **kwargs)

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.listing:
            instance.listing = self.listing
        if self.learner:
            instance.learner = self.learner
            instance.teacher = self.listing.student
            instance.credits = self.listing.credits_per_hour
        if commit:
            instance.save()
        return instance


class SessionForm(forms.ModelForm):
    """Form to schedule a session."""

    class Meta:
        model = Session
        fields = ('scheduled_at', 'duration_minutes', 'google_meet_link')
        widgets = {
            'scheduled_at': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'duration_minutes': forms.NumberInput(attrs={'class': 'form-control', 'min': '15', 'max': '480'}),
            'google_meet_link': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://meet.google.com/...'}),
        }


class ReviewForm(forms.ModelForm):
    """Form to leave a rating and review after a completed session."""

    class Meta:
        model = Review
        fields = ('rating', 'comment')
        widgets = {
            'rating': forms.Select(attrs={'class': 'form-select'}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Share your experience about this session...'}),
        }