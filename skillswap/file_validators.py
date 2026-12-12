"""
File validation utilities for secure file uploads.

Provides validation for file uploads including:
- File extension validation
- File size limits
- MIME type validation via magic byte inspection (no external dependencies)
- MIME type vs extension mismatch detection
"""

import os

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


# Magic byte signatures for common file types
# Each entry: (magic_bytes, offset, expected_extension, description)
_FILE_SIGNATURES = [
    (b'\xff\xd8\xff', 0, 'jpg', 'JPEG image'),
    (b'\x89PNG\r\n\x1a\n', 0, 'png', 'PNG image'),
    (b'GIF87a', 0, 'gif', 'GIF image'),
    (b'GIF89a', 0, 'gif', 'GIF image'),
    (b'RIFF', 0, 'webp', 'WebP image'),
    (b'%PDF', 0, 'pdf', 'PDF document'),
    (b'\x25\x50\x44\x46', 0, 'pdf', 'PDF document'),
]

# Mapping of file extensions to their expected magic byte prefixes
_EXTENSION_MAGIC_MAP = {
    'jpg': [b'\xff\xd8\xff'],
    'jpeg': [b'\xff\xd8\xff'],
    'png': [b'\x89PNG\r\n\x1a\n'],
    'webp': [b'RIFF'],  # WEBP files start with RIFF, with 'WEBP' at offset 8
    'pdf': [b'%PDF', b'\x25\x50\x44\x46'],
    'doc': [b'\xd0\xcf\x11\xe0'],  # Old Office document
    'docx': [b'\x50\x4b\x03\x04'],  # ZIP-based (docx is a zip file)
}

# Maximum file size in bytes (10 MB)
MAX_FILE_SIZE = 10 * 1024 * 1024


def _read_file_header(file_obj, num_bytes=32):
    """Read the first num_bytes from a file object without consuming it."""
    file_obj.seek(0)
    header = file_obj.read(num_bytes)
    file_obj.seek(0)
    return header


def _get_file_magic(file_obj):
    """Read magic bytes from a file object."""
    return _read_file_header(file_obj, 32)


def _check_webp_magic(header):
    """Check if header matches WebP format (RIFF + WEBP at offset 8)."""
    if len(header) < 12:
        return False
    return header[:4] == b'RIFF' and header[8:12] == b'WEBP'


def detect_file_type(file_obj):
    """
    Detect file type from magic bytes.

    Returns (detected_extension, description) or (None, None) if unknown.
    """
    header = _get_file_magic(file_obj)

    for magic_bytes, offset, ext, description in _FILE_SIGNATURES:
        if header.startswith(magic_bytes):
            # Special case for WEBP: needs additional check
            if ext == 'webp':
                if _check_webp_magic(header):
                    return ext, 'WebP image'
                continue
            return ext, description

    return None, None


def validate_file_extension(file_obj):
    """Validate that the file extension is allowed."""
    allowed_extensions = ['jpg', 'jpeg', 'png', 'webp', 'pdf']
    filename = file_obj.name
    ext = os.path.splitext(filename)[1].lower().lstrip('.')

    if not ext:
        raise ValidationError(
            'No file extension provided. Please upload a file with a valid extension.'
        )

    if ext not in allowed_extensions:
        raise ValidationError(
            f'Unsupported file type: .{ext}. '
            f'Allowed types: {", ".join(sorted(allowed_extensions))}.'
        )

    return ext


def validate_file_size(file_obj):
    """Validate that the file size does not exceed the maximum."""
    max_size = MAX_FILE_SIZE
    file_obj.seek(0, 2)  # Seek to end
    file_size = file_obj.tell()
    file_obj.seek(0)  # Reset to beginning

    if file_size == 0:
        raise ValidationError(
            'The uploaded file is empty. Please upload a file with content.'
        )

    if file_size > max_size:
        max_size_mb = max_size / (1024 * 1024)
        file_size_mb = file_size / (1024 * 1024)
        raise ValidationError(
            f'File size must not exceed {max_size_mb:.0f} MB. '
            f'Your file is {file_size_mb:.1f} MB.'
        )


def validate_file_magic(file_obj):
    """Validate file content type using magic byte inspection."""
    header = _get_file_magic(file_obj)

    if len(header) == 0:
        raise ValidationError(
            'The uploaded file is empty or could not be read.'
        )

    detected_ext, description = detect_file_type(file_obj)

    if detected_ext is None:
        raise ValidationError(
            'Unable to determine file type. The file may be corrupted '
            'or of an unsupported type.'
        )

    return detected_ext, description


def validate_extension_matches_content(file_obj):
    """
    Validate that the file extension matches the actual file content.

    This prevents attacks where a file with a misleading extension
    (e.g., 'malware.php.jpg') is uploaded.
    """
    detected_ext, description = validate_file_magic(file_obj)

    # Get the actual file extension from the filename
    filename = file_obj.name
    file_ext = os.path.splitext(filename)[1].lower().lstrip('.')

    if not file_ext:
        raise ValidationError(
            'The uploaded file has no extension. Please upload a file with '
            'a valid extension.'
        )

    # Map detected extension to acceptable file extensions
    # (e.g., 'jpeg' should match 'jpg')
    extension_aliases = {
        'jpg': ['jpg', 'jpeg'],
        'jpeg': ['jpg', 'jpeg'],
    }

    allowed_extensions_for_type = extension_aliases.get(
        detected_ext, [detected_ext]
    )

    if file_ext not in allowed_extensions_for_type:
        raise ValidationError(
            f'File extension .{file_ext} does not match the file content '
            f'({description}). Please upload a file with the correct extension.'
        )


def validate_skill_evidence_file(file_obj):
    """
    Validate a skill verification evidence file.

    Validates:
    - File extension is allowed
    - File size is within limits
    - File content matches the extension (magic byte check)
    - File is not empty or corrupted
    """
    validate_file_extension(file_obj)
    validate_file_size(file_obj)
    validate_extension_matches_content(file_obj)
    return file_obj


def validate_complaint_evidence_file(file_obj):
    """
    Validate a complaint evidence file.

    Validates:
    - File extension is allowed
    - File size is within limits
    - File content matches the extension (magic byte check)
    - File is not empty or corrupted
    """
    validate_file_extension(file_obj)
    validate_file_size(file_obj)
    validate_extension_matches_content(file_obj)
    return file_obj