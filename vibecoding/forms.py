from django import forms
from django.core.exceptions import ValidationError
from .models import VibeProject, VibeProjectCategory, VibeTeamMember, VibeResource, VibeProgressUpdate, VibeReport


class VibeProjectForm(forms.ModelForm):
    """Form to create or edit a Vibe Coding project."""

    class Meta:
        model = VibeProject
        fields = (
            'title', 'slug', 'description', 'category', 'required_skills',
            'status', 'github_link', 'demo_link', 'screenshot', 'is_active',
        )
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'slug': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'required_skills': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Python, React, Figma'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'github_link': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://github.com/...'}),
            'demo_link': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://...'}),
            'screenshot': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = VibeProjectCategory.objects.filter(is_active=True)
        self.fields['category'].empty_label = 'Select a category (optional)'
        # Make slug optional - auto-generated from title in clean_slug()
        self.fields['slug'].required = False
        # Make status optional - model has default
        self.fields['status'].required = False

    def clean_slug(self):
        slug = self.cleaned_data.get('slug')
        if not slug:
            title = self.cleaned_data.get('title', '')
            slug = title.lower().replace(' ', '-')
        qs = VibeProject.objects.filter(creator=self.user, slug=slug)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError('A project with this slug already exists.')
        return slug


class VibeResourceForm(forms.ModelForm):
    """Form to add a resource to a project."""

    class Meta:
        model = VibeResource
        fields = ('title', 'description', 'url', 'resource_type')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://...'}),
            'resource_type': forms.Select(attrs={'class': 'form-select'}),
        }


class VibeProgressUpdateForm(forms.ModelForm):
    """Form to add a progress update."""

    class Meta:
        model = VibeProgressUpdate
        fields = ('title', 'content')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }


class VibeReportForm(forms.ModelForm):
    """Form to report a project."""

    class Meta:
        model = VibeReport
        fields = ('title', 'description')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }