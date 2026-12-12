"""Reusable validators for file uploads and other security checks."""

import os

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator


def validate_file_size(value, max_size_mb=5):
    """Validate that an uploaded file does not exceed max_size_mb."""
    max_size = max_size_mb * 1024 * 1024
    if value.size > max_size:
        raise ValidationError(
            f'File size must not exceed {max_size_mb} MB. Your file is {value.size / (1024 * 1024):.1f} MB.'
        )


def validate_image_file(value):
    """Validate that an uploaded file is a safe image type."""
    allowed_extensions = ['jpg', 'jpeg', 'png', 'webp']
    ext = os.path.splitext(value.name)[1].lower().lstrip('.')
    if ext not in allowed_extensions:
        raise ValidationError(
            f'Unsupported file type: .{ext}. Allowed types: {", ".join(allowed_extensions)}.'
        )
    validate_file_size(value, max_size_mb=5)


def validate_document_file(value):
    """Validate that an uploaded file is a safe document type."""
    allowed_extensions = ['pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png', 'webp', 'txt']
    ext = os.path.splitext(value.name)[1].lower().lstrip('.')
    if ext not in allowed_extensions:
        raise ValidationError(
            f'Unsupported file type: .{ext}. Allowed types: {", ".join(allowed_extensions)}.'
        )
    validate_file_size(value, max_size_mb=10)


def validate_code_file(value):
    """Validate that an uploaded file is a safe code/archive type."""
    allowed_extensions = ['pdf', 'zip', 'rar', '7z', 'tar', 'gz', 'py', 'js', 'ts', 'java', 'cpp', 'c', 'html', 'css', 'txt', 'json', 'md']
    ext = os.path.splitext(value.name)[1].lower().lstrip('.')
    if ext not in allowed_extensions:
        raise ValidationError(
            f'Unsupported file type: .{ext}. Allowed types: {", ".join(allowed_extensions)}.'
        )
    validate_file_size(value, max_size_mb=25)