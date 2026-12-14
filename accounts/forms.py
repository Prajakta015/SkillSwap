from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
import os

from .models import User, OTPVerification


class RegistrationForm(UserCreationForm):
    """Student registration form."""

    email = forms.EmailField(required=True)
    full_name = forms.CharField(max_length=100, required=True)
    college = forms.CharField(max_length=200, required=True)
    course = forms.CharField(max_length=100, required=True)
    year = forms.CharField(max_length=20, required=True)

    class Meta:
        model = User
        fields = ('email', 'full_name', 'college', 'course', 'year', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            # Normalize to lowercase for consistent storage and case-insensitive check
            email = email.lower().strip()
            if User.objects.filter(email__iexact=email).exists():
                raise forms.ValidationError('A user with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        # Email is already normalized to lowercase in clean_email
        user.email = self.cleaned_data['email']
        user.full_name = self.cleaned_data['full_name']
        user.college = self.cleaned_data['college']
        user.course = self.cleaned_data['course']
        user.year = self.cleaned_data['year']
        user.role = User.ROLE_STUDENT
        user.is_email_verified = False
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    """Email-based login form."""

    username = forms.EmailField(label='Email', widget=forms.EmailInput(attrs={'autofocus': True}))

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username:
            return username.lower().strip()
        return username


class OTPVerifyForm(forms.Form):
    """Form to verify an OTP code."""

    code = forms.CharField(max_length=6, min_length=6, label='OTP Code')


class ProfileForm(forms.ModelForm):
    """Student profile edit form."""

    class Meta:
        model = User
        fields = ('full_name', 'college', 'course', 'year', 'phone', 'bio', 'avatar')
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'college': forms.TextInput(attrs={'class': 'form-control'}),
            'course': forms.TextInput(attrs={'class': 'form-control'}),
            'year': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'avatar': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if avatar:
            allowed_extensions = ['jpg', 'jpeg', 'png', 'webp']
            ext = os.path.splitext(avatar.name)[1].lower().lstrip('.')
            if ext not in allowed_extensions:
                raise ValidationError(
                    f'Unsupported file type: .{ext}. Allowed types: {", ".join(allowed_extensions)}.'
                )
            max_size = 5 * 1024 * 1024  # 5 MB
            if avatar.size > max_size:
                raise ValidationError(
                    f'File size must not exceed 5 MB. Your file is {avatar.size / (1024 * 1024):.1f} MB.'
                )
        return avatar