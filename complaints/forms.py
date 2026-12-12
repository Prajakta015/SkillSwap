from django import forms
from .models import Complaint, ComplaintEvidence


class ComplaintForm(forms.ModelForm):
    """Form to submit a complaint."""

    class Meta:
        model = Complaint
        fields = ('reported_user', 'title', 'description', 'category')
        widgets = {
            'reported_user': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'category': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        self.reporter = kwargs.pop('reporter', None)
        super().__init__(*args, **kwargs)
        from django.contrib.auth import get_user_model
        User = get_user_model()
        # Exclude self from reported user choices
        self.fields['reported_user'].queryset = User.objects.filter(
            role='student'
        ).exclude(id=self.reporter.id)


class ComplaintEvidenceFormSet(forms.BaseInlineFormSet):
    pass


class AdminComplaintResponseForm(forms.ModelForm):
    """Form for admin to respond to and resolve/reject a complaint."""

    class Meta:
        model = Complaint
        fields = ('status', 'admin_response')
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'admin_response': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }