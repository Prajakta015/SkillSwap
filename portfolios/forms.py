from django import forms
from django.core.exceptions import ValidationError
from .models import Project, ProjectCategory


class ProjectForm(forms.ModelForm):
    """Form to create or edit a project."""

    class Meta:
        model = Project
        fields = (
            'title', 'slug', 'description', 'thumbnail',
            'github_link', 'live_demo_link', 'technologies_used',
            'category', 'completion_date', 'personal_contribution',
            'is_featured', 'visibility',
        )
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'slug': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'thumbnail': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'github_link': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://github.com/...'}),
            'live_demo_link': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://...'}),
            'technologies_used': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Python, React, Django'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'completion_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'personal_contribution': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'visibility': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = ProjectCategory.objects.filter(is_active=True)
        self.fields['category'].empty_label = 'Select a category (optional)'

    def clean_slug(self):
        slug = self.cleaned_data.get('slug')
        if not slug:
            # Auto-generate from title
            title = self.cleaned_data.get('title', '')
            slug = title.lower().replace(' ', '-')
        qs = Project.objects.filter(student=self.user, slug=slug)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError('A project with this slug already exists.')
        return slug

    def clean_github_link(self):
        url = self.cleaned_data.get('github_link')
        if url and not url.startswith(('http://', 'https://')):
            raise ValidationError('Please enter a valid URL starting with http:// or https://')
        return url

    def clean_live_demo_link(self):
        url = self.cleaned_data.get('live_demo_link')
        if url and not url.startswith(('http://', 'https://')):
            raise ValidationError('Please enter a valid URL starting with http:// or https://')
        return url