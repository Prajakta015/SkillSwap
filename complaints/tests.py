from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from complaints.models import Complaint, ComplaintEvidence
from skillswap.file_validators import validate_complaint_evidence_file

User = get_user_model()


class ComplaintEvidenceValidationTests(TestCase):
    """Test complaint evidence file validation."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            full_name='Test User',
            college='Test College',
            course='Computer Science',
            is_email_verified=True,
        )
        self.complaint = Complaint.objects.create(
            reporter=self.user,
            reported_user=User.objects.create_user(
                email='other@example.com',
                password='testpass123',
                full_name='Other User',
                college='Test College',
                course='Computer Science',
                is_email_verified=True,
            ),
            title='Test Complaint',
            description='Test complaint description',
            category='harassment',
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
                    validate_complaint_evidence_file(file)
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
            validate_complaint_evidence_file(file)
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
                    validate_complaint_evidence_file(file)

    def test_oversized_file(self):
        """Test that files exceeding 10 MB are rejected."""
        large_content = b'x' * (10 * 1024 * 1024 + 1)
        file = SimpleUploadedFile(
            'large.jpg',
            large_content,
            content_type='image/jpeg'
        )
        with self.assertRaises(ValidationError):
            validate_complaint_evidence_file(file)

    def test_empty_file(self):
        """Test that empty files are rejected."""
        file = SimpleUploadedFile(
            'empty.jpg',
            b'',
            content_type='image/jpeg'
        )
        with self.assertRaises(ValidationError):
            validate_complaint_evidence_file(file)

    def test_mime_type_mismatch(self):
        """Test that files with mismatched extensions are rejected."""
        # PDF content with .jpg extension
        file = SimpleUploadedFile(
            'fake.jpg',
            b'%PDF-1.4\n%\xe2\xf3\xc4\xd6',
            content_type='image/jpeg'
        )
        with self.assertRaises(ValidationError):
            validate_complaint_evidence_file(file)

        # JPEG content with .pdf extension
        file = SimpleUploadedFile(
            'fake.pdf',
            b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01',
            content_type='application/pdf'
        )
        with self.assertRaises(ValidationError):
            validate_complaint_evidence_file(file)

    def test_create_complaint_evidence_with_valid_file(self):
        """Test creating a complaint evidence with a valid file."""
        file = SimpleUploadedFile(
            'evidence.pdf',
            b'%PDF-1.4\n%\xe2\xf3\xc4\xd6',
            content_type='application/pdf'
        )
        evidence = ComplaintEvidence.objects.create(
            complaint=self.complaint,
            file=file,
        )
        self.assertIsNotNone(evidence.pk)
        self.assertEqual(evidence.complaint, self.complaint)

    def test_create_complaint_evidence_with_invalid_file(self):
        """Test that creating complaint evidence with an invalid file raises validation error."""
        file = SimpleUploadedFile(
            'malware.exe',
            b'MZ\x90\x00',  # PE executable header
            content_type='application/octet-stream'
        )
        evidence = ComplaintEvidence(
            complaint=self.complaint,
            file=file,
        )
        with self.assertRaises(ValidationError):
            evidence.full_clean()