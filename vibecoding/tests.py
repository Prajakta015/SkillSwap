from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.utils.text import slugify
from vibecoding.models import (
    VibeProject, VibeProjectCategory, VibeTeamMember,
    VibeResource, VibeProgressUpdate, VibeReport
)
from vibecoding.forms import VibeProjectForm, VibeResourceForm, VibeProgressUpdateForm, VibeReportForm

User = get_user_model()


class VibeProjectModelTests(TestCase):
    """Test VibeProject model functionality."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            full_name='Test User',
            college='Test College',
            course='Computer Science',
            is_email_verified=True,
        )
        self.category = VibeProjectCategory.objects.create(
            name='Web Development',
            slug='web-development',
        )

    def test_create_project_auto_slug(self):
        """Test that slug is auto-generated from title if not provided."""
        project = VibeProject.objects.create(
            creator=self.user,
            title='My Awesome Project',
            description='A test project',
        )
        self.assertEqual(project.slug, 'my-awesome-project')

    def test_create_project_custom_slug(self):
        """Test creating project with custom slug."""
        project = VibeProject.objects.create(
            creator=self.user,
            title='My Project',
            slug='custom-slug',
            description='A test project',
        )
        self.assertEqual(project.slug, 'custom-slug')

    def test_duplicate_slug_generation(self):
        """Test that duplicate slugs get unique suffixes."""
        VibeProject.objects.create(
            creator=self.user,
            title='My Project',
            slug='my-project',
            description='First project',
        )
        project2 = VibeProject.objects.create(
            creator=self.user,
            title='My Project',
            description='Second project',
        )
        self.assertEqual(project2.slug, 'my-project-1')

    def test_slug_uniqueness_per_creator(self):
        """Test that different creators can have same slug."""
        user2 = User.objects.create_user(
            email='user2@example.com',
            password='testpass123',
            full_name='User Two',
            college='Test College',
            course='Computer Science',
            is_email_verified=True,
        )
        VibeProject.objects.create(
            creator=self.user,
            title='My Project',
            slug='my-project',
            description='First project',
        )
        project2 = VibeProject.objects.create(
            creator=user2,
            title='My Project',
            slug='my-project',
            description='Second project',
        )
        self.assertEqual(project2.slug, 'my-project')

    def test_get_absolute_url(self):
        """Test get_absolute_url returns correct URL."""
        project = VibeProject.objects.create(
            creator=self.user,
            title='Test Project',
            slug='test-project',
            description='Test description',
        )
        # URL is mounted at /vibe/ in main urls.py
        expected_url = '/vibe/test-project/'
        self.assertEqual(project.get_absolute_url(), expected_url)

    def test_skills_list_property(self):
        """Test skills_list property."""
        project = VibeProject.objects.create(
            creator=self.user,
            title='Test Project',
            required_skills='Python, React, Django, PostgreSQL',
        )
        self.assertEqual(project.skills_list, ['Python', 'React', 'Django', 'PostgreSQL'])

    def test_skills_list_empty(self):
        """Test skills_list with empty string."""
        project = VibeProject.objects.create(
            creator=self.user,
            title='Test Project',
            required_skills='',
        )
        self.assertEqual(project.skills_list, [])

    def test_skills_list_with_spaces(self):
        """Test skills_list handles extra spaces."""
        project = VibeProject.objects.create(
            creator=self.user,
            title='Test Project',
            required_skills='Python,  React ,  Django , PostgreSQL',
        )
        self.assertEqual(project.skills_list, ['Python', 'React', 'Django', 'PostgreSQL'])

    def test_member_count_property(self):
        """Test member_count property."""
        project = VibeProject.objects.create(
            creator=self.user,
            title='Test Project',
        )
        self.assertEqual(project.member_count, 0)

        user2 = User.objects.create_user(
            email='user2@example.com',
            password='testpass123',
        )
        VibeTeamMember.objects.create(project=project, user=user2, role='member')
        self.assertEqual(project.member_count, 1)

        # Inactive member should not count
        user3 = User.objects.create_user(
            email='user3@example.com',
            password='testpass123',
        )
        VibeTeamMember.objects.create(project=project, user=user3, role='member', is_active=False)
        self.assertEqual(project.member_count, 1)


class VibeProjectCategoryTests(TestCase):
    """Test VibeProjectCategory model."""

    def test_create_category(self):
        """Test creating a category."""
        category = VibeProjectCategory.objects.create(
            name='AI/ML',
            slug='ai-ml',
            description='AI and Machine Learning projects',
        )
        self.assertEqual(str(category), 'AI/ML')

    def test_category_ordering(self):
        """Test categories are ordered by name."""
        VibeProjectCategory.objects.create(name='Zebra', slug='zebra')
        VibeProjectCategory.objects.create(name='Alpha', slug='alpha')
        VibeProjectCategory.objects.create(name='Beta', slug='beta')

        categories = list(VibeProjectCategory.objects.all())
        self.assertEqual([c.name for c in categories], ['Alpha', 'Beta', 'Zebra'])


class VibeTeamMemberTests(TestCase):
    """Test VibeTeamMember model."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
        )
        self.user2 = User.objects.create_user(
            email='user2@example.com',
            password='testpass123',
        )
        self.project = VibeProject.objects.create(
            creator=self.user,
            title='Test Project',
            slug='test-project',
        )

    def test_create_member(self):
        """Test creating a team member."""
        member = VibeTeamMember.objects.create(
            project=self.project,
            user=self.user2,
            role='member',
        )
        self.assertEqual(member.role, 'member')
        self.assertTrue(member.is_active)

    def test_unique_together_project_user(self):
        """Test that a user can only be a member once per project."""
        VibeTeamMember.objects.create(
            project=self.project,
            user=self.user2,
            role='member',
        )
        with self.assertRaises(Exception):
            VibeTeamMember.objects.create(
                project=self.project,
                user=self.user2,
                role='lead',
            )

    def test_str_representation(self):
        """Test string representation."""
        member = VibeTeamMember.objects.create(
            project=self.project,
            user=self.user2,
            role='member',
        )
        expected = f'{self.user2.email} — {self.project.title}'
        self.assertEqual(str(member), expected)


class VibeResourceTests(TestCase):
    """Test VibeResource model."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
        )
        self.user2 = User.objects.create_user(
            email='user2@example.com',
            password='testpass123',
        )
        self.project = VibeProject.objects.create(
            creator=self.user,
            title='Test Project',
            slug='test-project',
        )

    def test_create_resource(self):
        """Test creating a resource."""
        resource = VibeResource.objects.create(
            project=self.project,
            title='React Tutorial',
            description='Learn React',
            url='https://reactjs.org/tutorial',
            resource_type='tutorial',
            created_by=self.user2,
        )
        self.assertEqual(resource.resource_type, 'tutorial')
        self.assertEqual(str(resource), 'React Tutorial')

    def test_resource_types(self):
        """Test all resource types."""
        for rtype, label in VibeResource.RESOURCE_TYPE_CHOICES:
            resource = VibeResource.objects.create(
                project=self.project,
                title=f'Test {label}',
                url='https://example.com',
                resource_type=rtype,
                created_by=self.user,
            )
            self.assertEqual(resource.resource_type, rtype)


class VibeProgressUpdateTests(TestCase):
    """Test VibeProgressUpdate model."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
        )
        self.user2 = User.objects.create_user(
            email='user2@example.com',
            password='testpass123',
        )
        self.project = VibeProject.objects.create(
            creator=self.user,
            title='Test Project',
            slug='test-project',
        )

    def test_create_progress_update(self):
        """Test creating a progress update."""
        update = VibeProgressUpdate.objects.create(
            project=self.project,
            title='Week 1 Progress',
            content='Set up the project and created basic components.',
            created_by=self.user2,
        )
        self.assertEqual(update.title, 'Week 1 Progress')
        self.assertEqual(str(update), 'Week 1 Progress')

    def test_ordering(self):
        """Test progress updates are ordered by created_at descending."""
        import time
        VibeProgressUpdate.objects.create(
            project=self.project,
            title='Update 1',
            content='First',
            created_by=self.user,
        )
        time.sleep(0.01)  # Ensure different timestamps
        update2 = VibeProgressUpdate.objects.create(
            project=self.project,
            title='Update 2',
            content='Second',
            created_by=self.user,
        )
        updates = list(VibeProgressUpdate.objects.filter(project=self.project))
        self.assertEqual(updates[0], update2)


class VibeReportTests(TestCase):
    """Test VibeReport model."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
        )
        self.user2 = User.objects.create_user(
            email='user2@example.com',
            password='testpass123',
        )
        self.project = VibeProject.objects.create(
            creator=self.user,
            title='Test Project',
            slug='test-project',
        )

    def test_create_report(self):
        """Test creating a report."""
        report = VibeReport.objects.create(
            project=self.project,
            reporter=self.user2,
            title='Inappropriate Content',
            description='This project contains inappropriate content.',
        )
        self.assertEqual(report.status, 'open')
        self.assertEqual(str(report), 'Report: Inappropriate Content')

    def test_report_status_choices(self):
        """Test report status choices."""
        for status, label in VibeReport.STATUS_CHOICES:
            report = VibeReport.objects.create(
                project=self.project,
                reporter=self.user2,
                title=f'Report {label}',
                description='Test',
                status=status,
            )
            self.assertEqual(report.status, status)


class VibeProjectFormTests(TestCase):
    """Test VibeProjectForm validation."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
        )
        self.category = VibeProjectCategory.objects.create(
            name='Web Development',
            slug='web-development',
        )

    def test_valid_form(self):
        """Test form with valid data."""
        form = VibeProjectForm(data={
            'title': 'Test Project',
            'slug': 'test-project',
            'description': 'A test project',
            'category': self.category.id,
            'required_skills': 'Python, React',
            'status': 'idea',
            'github_link': 'https://github.com/user/repo',
            'demo_link': 'https://example.com/demo',
        }, user=self.user)
        self.assertTrue(form.is_valid())

    def test_auto_slug_generation_in_form(self):
        """Test slug is auto-generated from title in form."""
        form = VibeProjectForm(data={
            'title': 'Auto Slug Project',
            'description': 'A test project',
        }, user=self.user)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['slug'], 'auto-slug-project')

    def test_clean_slug_duplicate(self):
        """Test slug uniqueness validation in form."""
        VibeProject.objects.create(
            creator=self.user,
            title='Existing Project',
            slug='my-project',
            description='Existing project',
        )

        form = VibeProjectForm(data={
            'title': 'New Project',
            'slug': 'my-project',
            'description': 'New project',
        }, user=self.user)
        self.assertFalse(form.is_valid())
        self.assertIn('slug', form.errors)

    def test_invalid_github_url(self):
        """Test invalid GitHub URL validation."""
        form = VibeProjectForm(data={
            'title': 'Test',
            'slug': 'test',
            'description': 'Test',
            'github_link': 'not-a-url',
        }, user=self.user)
        self.assertFalse(form.is_valid())
        self.assertIn('github_link', form.errors)

    def test_invalid_demo_url(self):
        """Test invalid demo URL validation."""
        form = VibeProjectForm(data={
            'title': 'Test',
            'slug': 'test',
            'description': 'Test',
            'demo_link': 'not-a-url',
        }, user=self.user)
        self.assertFalse(form.is_valid())
        self.assertIn('demo_link', form.errors)

    def test_valid_urls(self):
        """Test valid URLs pass validation."""
        form = VibeProjectForm(data={
            'title': 'Test',
            'slug': 'test',
            'description': 'Test',
            'github_link': 'https://github.com/user/repo',
            'demo_link': 'https://example.com/demo',
        }, user=self.user)
        self.assertNotIn('github_link', form.errors)
        self.assertNotIn('demo_link', form.errors)

    def test_form_excludes_non_student_categories(self):
        """Test form only shows active categories."""
        VibeProjectCategory.objects.create(name='Inactive', slug='inactive', is_active=False)
        form = VibeProjectForm(user=self.user)
        categories = list(form.fields['category'].queryset)
        self.assertEqual(len(categories), 1)
        self.assertEqual(categories[0].name, 'Web Development')


class VibeResourceFormTests(TestCase):
    """Test VibeResourceForm validation."""

    def test_valid_form(self):
        """Test form with valid data."""
        form = VibeResourceForm(data={
            'title': 'React Tutorial',
            'description': 'Learn React',
            'url': 'https://reactjs.org/tutorial',
            'resource_type': 'tutorial',
        })
        self.assertTrue(form.is_valid())

    def test_invalid_url(self):
        """Test invalid URL validation."""
        form = VibeResourceForm(data={
            'title': 'Test',
            'url': 'not-a-url',
            'resource_type': 'tutorial',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('url', form.errors)


class VibeProgressUpdateFormTests(TestCase):
    """Test VibeProgressUpdateForm validation."""

    def test_valid_form(self):
        """Test form with valid data."""
        form = VibeProgressUpdateForm(data={
            'title': 'Week 1 Progress',
            'content': 'Completed basic setup.',
        })
        self.assertTrue(form.is_valid())


class VibeReportFormTests(TestCase):
    """Test VibeReportForm validation."""

    def test_valid_form(self):
        """Test form with valid data."""
        form = VibeReportForm(data={
            'title': 'Inappropriate Content',
            'description': 'This project violates guidelines.',
        })
        self.assertTrue(form.is_valid())


class VibeProjectValidatorsTests(TestCase):
    """Test custom validators."""

    def test_validate_image_file_valid(self):
        """Test valid image file passes validation."""
        from vibecoding.models import validate_image_file
        from django.core.files.uploadedfile import SimpleUploadedFile

        # Create a small valid PNG (1x1 pixel)
        png_content = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x01\x01\x00\x05\x00\x1a\x0c\x0b\x8d\x00\x00\x00\x00IEND\xaeB`\x82'
        file = SimpleUploadedFile('test.png', png_content, content_type='image/png')
        try:
            validate_image_file(file)
        except ValidationError:
            self.fail('Valid PNG should pass validation')

    def test_validate_image_file_invalid_extension(self):
        """Test invalid file extension fails validation."""
        from vibecoding.models import validate_image_file
        from django.core.files.uploadedfile import SimpleUploadedFile

        file = SimpleUploadedFile('test.txt', b'content', content_type='text/plain')
        with self.assertRaises(ValidationError) as cm:
            validate_image_file(file)
        self.assertIn('Unsupported file type', str(cm.exception))

    def test_validate_image_file_too_large(self):
        """Test file too large fails validation."""
        from vibecoding.models import validate_image_file
        from django.core.files.uploadedfile import SimpleUploadedFile

        # Create a 6MB file
        large_content = b'x' * (6 * 1024 * 1024)
        file = SimpleUploadedFile('test.png', large_content, content_type='image/png')
        with self.assertRaises(ValidationError) as cm:
            validate_image_file(file)
        self.assertIn('File size must not exceed 5 MB', str(cm.exception))

    def test_validate_url_valid(self):
        """Test valid URLs pass validation."""
        from vibecoding.models import validate_url
        validate_url('https://example.com')
        validate_url('http://example.com')

    def test_validate_url_invalid(self):
        """Test invalid URLs fail validation."""
        from vibecoding.models import validate_url
        from django.core.exceptions import ValidationError

        with self.assertRaises(ValidationError):
            validate_url('not-a-url')
        with self.assertRaises(ValidationError):
            validate_url('ftp://example.com')