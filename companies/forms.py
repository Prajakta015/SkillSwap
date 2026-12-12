from django import forms
from .models import Company, Shortlist


class CompanyProfileForm(forms.ModelForm):
    """Form to create or edit a company profile."""

    class Meta:
        model = Company
        fields = ('company_name', 'description', 'website', 'industry', 'location')
        widgets = {
            'company_name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'website': forms.URLInput(attrs={'class': 'form-control'}),
            'industry': forms.TextInput(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
        }


class ShortlistForm(forms.ModelForm):
    """Form to shortlist a student."""

    class Meta:
        model = Shortlist
        fields = ('student', 'notes')
        widgets = {
            'student': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        self.company = kwargs.pop('company', None)
        super().__init__(*args, **kwargs)
        from django.contrib.auth import get_user_model
        User = get_user_model()
        # Only show verified students
        self.fields['student'].queryset = User.objects.filter(
            role='student',
            is_email_verified=True,
        ).exclude(
            id__in=Shortlist.objects.filter(company=self.company).values_list('student_id', flat=True)
        )

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.company:
            instance.company = self.company
        if commit:
            instance.save()
        return instance