from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from skills.models import Skill, SkillListing, SkillVerification
from skills.forms import SkillVerificationForm
from skillswap.file_validators import (
    validate_file_extension,
    validate_file_size,
    validate_file_magic,
    validate_extension_matches_content,
    validate_skill_evidence_file,
)

User = get_user_model()


class FileValidationTests(TestCase):
    """Test file validation functions for skill verification evidence."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            full_name='Test User',
            college='Test College',
            course='Computer Science',
            is_email_verified=True,
        )

    def test_valid_image_file(self):
        """Test that valid image files pass validation."""
        for ext, content_type, header in [
            ('jpg', 'image/jpeg', b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01'),
            ('jpeg', 'image/jpeg', b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01'),
            ('png', 'image/png', b'\x89PNG\r\n\x1a\n'),
            ('webp', 'image/webp', b'RIFF\x00\x00\x00\x00WEBPVP8 '),
        ]:
            with self.subTest(ext=ext):
                file = SimpleUploadedFile(
                    f'test.{ext}',
                    header,
                    content_type=content_type
                )
                try:
                    validate_skill_evidence_file(file)
                except ValidationError:
                    self.fail(f'Valid {ext} file was rejected.')

    def test_valid_pdf_file(self):
        """Test that valid PDF files pass validation."""
        file = SimpleUploadedFile(
            'test.pdf',
            b'%PDF-1.4\n%\xe2\xf3\xc4\xd6',
            content_type='application/pdf'
        )
        try:
            validate_skill_evidence_file(file)
        except ValidationError:
            self.fail('Valid PDF file was rejected.')

    def test_invalid_extension(self):
        """Test that invalid file extensions are rejected."""
        for ext in ['exe', 'php', 'html', 'js', 'sh', 'py']:
            with self.subTest(ext=ext):
                file = SimpleUploadedFile(
                    f'test.{ext}',
                    b'some content',
                    content_type='application/octet-stream'
                )
                with self.assertRaises(ValidationError):
                    validate_skill_evidence_file(file)

    def test_oversized_file(self):
        """Test that files exceeding 10 MB are rejected."""
        # Create a file slightly larger than 10 MB
        large_content = b'x' * (10 * 1024 * 1024 + 1)
        file = SimpleUploadedFile(
            'large.jpg',
            large_content,
            content_type='image/jpeg'
        )
        with self.assertRaises(ValidationError):
            validate_skill_evidence_file(file)

    def test_empty_file(self):
        """Test that empty files are rejected."""
        file = SimpleUploadedFile(
            'empty.jpg',
            b'',
            content_type='image/jpeg'
        )
        with self.assertRaises(ValidationError):
            validate_skill_evidence_file(file)

    def test_mime_type_mismatch(self):
        """Test that files with mismatched extensions are rejected."""
        # PDF content with .jpg extension
        file = SimpleUploadedFile(
            'fake.jpg',
            b'%PDF-1.4\n%\xe2\xf3\xc4\xd6',
            content_type='image/jpeg'
        )
        with self.assertRaises(ValidationError):
            validate_skill_evidence_file(file)

        # JPEG content with .pdf extension
        file = SimpleUploadedFile(
            'fake.pdf',
            b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01',
            content_type='application/pdf'
        )
        with self.assertRaises(ValidationError):
            validate_skill_evidence_file(file)

    def test_form_validation(self):
        """Test that the form validation works correctly."""
        # Valid file
        file = SimpleUploadedFile(
            'test.jpg',
            b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01',
            content_type='image/jpeg'
        )
        form = SkillVerificationForm(
            data={'skill': 1, 'description': 'Test verification'},
            files={'evidence_file': file}
        )
        # skill field will fail validation because skill ID 1 doesn't exist,
        # but evidence_file should pass
        self.assertFalse(form.is_valid())
        self.assertNotIn('evidence_file', form.errors)

        # Invalid file
        file = SimpleUploadedFile(
            'malware.exe',
            b'MZ\x90\x00',  # PE executable header
            content_type='application/octet-stream'
        )
        form = SkillVerificationForm(
            data={'skill': 1, 'description': 'Test verification'},
            files={'evidence_file': file}
        )
        self.assertFalse(form.is_valid())
        self.assertIn('evidence_file', form.errors)


class SkillVerificationModelTests(TestCase):
    """Test SkillVerification model with file validation."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            full_name='Test User',
            college='Test College',
            course='Computer Science',
            is_email_verified=True,
        )
        self.skill = Skill.objects.create(
            name='Python Programming',
            category='Technology',
            description='Python programming skill',
            is_verified=False,
        )

    def test_create_verification_with_valid_file(self):
        """Test creating a skill verification with a valid file."""
        file = SimpleUploadedFile(
            'cert.pdf',
            b'%PDF-1.4\n%\xe2\xf3\xc4\xd6',
            content_type='application/pdf'
        )
        verification = SkillVerification.objects.create(
            student=self.user,
            skill=self.skill,
            evidence_file=file,
            description='My Python certification',
            status='pending',
        )
        self.assertIsNotNone(verification.pk)
        self.assertEqual(verification.status, 'pending')

    def test_create_verification_with_invalid_file(self):
        """Test that creating a verification with an invalid file raises validation error."""
        file = SimpleUploadedFile(
            'malware.exe',
            b'MZ\x90\x00',  # PE executable header
            content_type='application/octet-stream'
        )
        verification = SkillVerification(
            student=self.user,
            skill=self.skill,
            evidence_file=file,
            description='My skill verification',
            status='pending',
        )
        with self.assertRaises(ValidationError):
            verification.full_clean()