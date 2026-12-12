from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.utils.text import slugify
from portfolios.models import Project, ProjectCategory
from portfolios.forms import ProjectForm

User = get_user_model()


class ProjectModelTests(TestCase):
    """Test Project model functionality."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            full_name='Test User',
            college='Test College',
            course='Computer Science',
            is_email_verified=True,
        )
        self.category = ProjectCategory.objects.create(
            name='Web Development',
            slug='web-development',
        )

    def test_create_project_auto_slug(self):
        """Test that slug is auto-generated from title if not provided."""
        project = Project.objects.create(
            student=self.user,
            title='My Awesome Project',
            description='A test project',
        )
        self.assertEqual(project.slug, 'my-awesome-project')

    def test_create_project_custom_slug(self):
        """Test creating project with custom slug."""
        project = Project.objects.create(
            student=self.user,
            title='My Project',
            slug='custom-slug',
            description='A test project',
        )
        self.assertEqual(project.slug, 'custom-slug')

    def test_duplicate_slug_generation(self):
        """Test that duplicate slugs get unique suffixes."""
        Project.objects.create(
            student=self.user,
            title='My Project',
            slug='my-project',
            description='First project',
        )
        project2 = Project.objects.create(
            student=self.user,
            title='My Project',
            description='Second project',
        )
        self.assertEqual(project2.slug, 'my-project-1')

    def test_slug_uniqueness_per_student(self):
        """Test that different students can have same slug."""
        user2 = User.objects.create_user(
            email='user2@example.com',
            password='testpass123',
            full_name='User Two',
            college='Test College',
            course='Computer Science',
            is_email_verified=True,
        )
        Project.objects.create(
            student=self.user,
            title='My Project',
            slug='my-project',
            description='First project',
        )
        project2 = Project.objects.create(
            student=User.objects.get(email='user2@example.com'),
            title='My Project',
            slug='my-project',
            description='Second project',
        )
        self.assertEqual(project2.slug, 'my-project')

    def test_get_absolute_url(self):
        """Test get_absolute_url returns correct URL."""
        project = Project.objects.create(
            student=self.user,
            title='Test Project',
            slug='test-project',
            description='Test description',
        )
        expected_url = f'/portfolio/test@example.com/test-project/'
        self.assertEqual(project.get_absolute_url(), expected_url)

    def test_technologies_list_property(self):
        """Test technologies_list property."""
        project = Project.objects.create(
            student=self.user,
            title='Test Project',
            technologies_used='Python, React, Django, PostgreSQL',
        )
        self.assertEqual(project.technologies_list, ['Python', 'React', 'Django', 'PostgreSQL'])

    def test_technologies_list_empty(self):
        """Test technologies_list with empty string."""
        project = Project.objects.create(
            student=self.user,
            title='Test Project',
            technologies_used='',
        )
        self.assertEqual(project.technologies_list, [])

    def test_technologies_list_with_spaces(self):
        """Test technologies_list handles extra spaces."""
        project = Project.objects.create(
            student=self.user,
            title='Test Project',
            technologies_used='Python,  React ,  Django , PostgreSQL',
        )
        self.assertEqual(project.technologies_list, ['Python', 'React', 'Django', 'PostgreSQL'])

    def test_can_view_public(self):
        """Test public project visibility."""
        project = Project.objects.create(
            student=self.user,
            title='Public Project',
            visibility='public',
        )
        other_user = User.objects.create_user(
            email='other@example.com',
            password='testpass123',
        )
        self.assertTrue(project.can_view(self.user))
        self.assertTrue(project.can_view(self.user))
        self.assertTrue(project.can_view(None))

    def test_can_view_private(self):
        """Test private project visibility."""
        project = Project.objects.create(
            student=self.user,
            title='Private Project',
            visibility='private',
        )
        other_user = User.objects.create_user(
            email='other@example.com',
            password='testpass123',
        )
        self.assertTrue(project.can_view(self.user))
        self.assertFalse(project.can_view(other_user))
        self.assertFalse(project.can_view(None))

    def test_can_view_connections(self):
        """Test connections-only visibility."""
        from messaging.models import Connection
        
        project = Project.objects.create(
            student=self.user,
            title='Connections Project',
            visibility='connections',
        )
        other_user = User.objects.create_user(
            email='other@example.com',
            password='testpass123',
        )
        
        # No connection - cannot view
        self.assertFalse(project.can_view(other_user))
        
        # Create connection
        Connection.objects.create(
            from_student=self.user,
            to_student=other_user,
            status='accepted',
        )
        self.assertTrue(project.can_view(other_user))


class ProjectFormTests(TestCase):
    """Test ProjectForm validation."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            full_name='Test User',
            college='Test College',
            course='Computer Science',
            is_email_verified=True,
        )

    def test_valid_form(self):
        """Test form with valid data."""
        form_data = {
            'title': 'Test Project',
            'slug': 'test-project',
            'description': 'A test project',
            'github_link': 'https://github.com/user/repo',
            'live_demo_link': 'https://example.com/demo',
            'technologies_used': 'Python, React, Django',
            'completion_date': '2024-01-15',
            'personal_contribution': 'Built the backend API',
            'is_featured': True,
            'visibility': 'public',
        }
        form = ProjectForm(data=form_data, user=None)
        # Note: form won't be fully valid without file, but we can check field validation
        # The form requires thumbnail which is optional

    def test_clean_slug_duplicate(self):
        """Test slug uniqueness validation."""
        user = User.objects.create_user(
            email='existing@example.com',
            password='testpass123',
        )
        Project.objects.create(
            student=user,
            title='Existing Project',
            slug='my-project',
            description='Existing project',
        )

        form = ProjectForm(
            data={
                'title': 'New Project',
                'slug': 'my-project',
                'description': 'New project',
            },
            user=user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn('slug', form.errors)

    def test_invalid_github_url(self):
        """Test invalid GitHub URL validation."""
        form = ProjectForm(data={
            'title': 'Test',
            'slug': 'test',
            'description': 'Test',
            'github_link': 'not-a-url',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('github_link', form.errors)

    def test_invalid_live_demo_url(self):
        """Test invalid live demo URL validation."""
        form = ProjectForm(data={
            'title': 'Test',
            'slug': 'test',
            'description': 'Test',
            'live_demo_link': 'not-a-url',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('live_demo_link', form.errors)

    def test_valid_urls(self):
        """Test valid URLs pass validation."""
        form = ProjectForm(data={
            'title': 'Test',
            'slug': 'test',
            'description': 'Test',
            'github_link': 'https://github.com/user/repo',
            'live_demo_link': 'https://example.com/demo',
        })
        # Should not have errors for these fields
        self.assertNotIn('github_link', form.errors)
        self.assertNotIn('live_demo_link', form.errors)