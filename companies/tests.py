from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from companies.models import Company, Shortlist
from companies.forms import CompanyProfileForm, ShortlistForm

User = get_user_model()


class CompanyModelTests(TestCase):
    """Test Company model functionality."""

    def setUp(self):
        self.company_user = User.objects.create_user(
            email='company@example.com',
            password='testpass123',
            full_name='Company User',
            role='company',
            is_email_verified=True,
        )
        self.student_user = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            full_name='Student User',
            role='student',
            is_email_verified=True,
        )

    def test_create_company(self):
        """Test creating a company profile."""
        company = Company.objects.create(
            user=self.company_user,
            company_name='Test Corp',
            description='A test company',
            website='https://testcorp.com',
            industry='Technology',
            location='San Francisco',
        )
        self.assertEqual(company.company_name, 'Test Corp')
        self.assertEqual(company.user, self.company_user)
        self.assertFalse(company.is_verified)
        self.assertEqual(str(company), 'Test Corp')

    def test_company_ordering(self):
        """Test companies ordered by company_name."""
        Company.objects.create(user=self.company_user, company_name='Zebra Corp')
        user2 = User.objects.create_user(
            email='company2@example.com', password='testpass123', role='company'
        )
        Company.objects.create(user=user2, company_name='Alpha Corp')

        companies = list(Company.objects.all())
        self.assertEqual(companies[0].company_name, 'Alpha Corp')
        self.assertEqual(companies[1].company_name, 'Zebra Corp')

    def test_company_unique_per_user(self):
        """Test one company per user."""
        Company.objects.create(user=self.company_user, company_name='First Corp')
        with self.assertRaises(Exception):
            Company.objects.create(user=self.company_user, company_name='Second Corp')


class ShortlistModelTests(TestCase):
    """Test Shortlist model functionality."""

    def setUp(self):
        self.company_user = User.objects.create_user(
            email='company@example.com',
            password='testpass123',
            full_name='Company User',
            role='company',
            is_email_verified=True,
        )
        self.student_user = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            full_name='Student User',
            role='student',
            is_email_verified=True,
        )
        self.student_user2 = User.objects.create_user(
            email='student2@example.com',
            password='testpass123',
            full_name='Student Two',
            role='student',
            is_email_verified=True,
        )
        self.company = Company.objects.create(
            user=self.company_user,
            company_name='Test Corp',
        )

    def test_create_shortlist(self):
        """Test creating a shortlist."""
        shortlist = Shortlist.objects.create(
            company=self.company,
            student=self.student_user,
            notes='Great candidate!',
        )
        self.assertEqual(shortlist.company, self.company)
        self.assertEqual(shortlist.student, self.student_user)
        self.assertEqual(shortlist.notes, 'Great candidate!')

    def test_shortlist_str(self):
        """Test string representation."""
        shortlist = Shortlist.objects.create(
            company=self.company,
            student=self.student_user,
        )
        expected = f'{self.company.company_name} → {self.student_user.full_name or self.student_user.email}'
        self.assertEqual(str(shortlist), expected)

    def test_unique_together_company_student(self):
        """Test company can only shortlist a student once."""
        Shortlist.objects.create(company=self.company, student=self.student_user)
        with self.assertRaises(Exception):
            Shortlist.objects.create(company=self.company, student=self.student_user)

    def test_multiple_students_shortlisted(self):
        """Test company can shortlist multiple students."""
        Shortlist.objects.create(company=self.company, student=self.student_user)
        Shortlist.objects.create(company=self.company, student=self.student_user2)
        self.assertEqual(self.company.shortlists.count(), 2)

    def test_shortlist_ordering(self):
        """Test shortlists ordered by created_at descending."""
        s1 = Shortlist.objects.create(company=self.company, student=self.student_user)
        import time
        time.sleep(0.01)
        s2 = Shortlist.objects.create(company=self.company, student=self.student_user2)
        shortlists = list(self.company.shortlists.all())
        self.assertEqual(shortlists[0], s2)
        self.assertEqual(shortlists[1], s1)


class CompanyProfileFormTests(TestCase):
    """Test CompanyProfileForm validation."""

    def test_valid_form(self):
        """Test form with valid data."""
        form = CompanyProfileForm(data={
            'company_name': 'Test Company',
            'description': 'A great company',
            'website': 'https://test.com',
            'industry': 'Technology',
            'location': 'New York',
        })
        self.assertTrue(form.is_valid())

    def test_invalid_website(self):
        """Test invalid website URL."""
        form = CompanyProfileForm(data={
            'company_name': 'Test',
            'website': 'not-a-url',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('website', form.errors)

    def test_valid_website(self):
        """Test valid website URLs."""
        for url in ['https://example.com', 'http://example.com', 'https://sub.example.com/path']:
            form = CompanyProfileForm(data={'company_name': 'Test', 'website': url})
            self.assertTrue(form.is_valid(), f'URL {url} should be valid')

    def test_optional_fields(self):
        """Test optional fields can be empty."""
        form = CompanyProfileForm(data={
            'company_name': 'Minimal Company',
        })
        self.assertTrue(form.is_valid())


class ShortlistFormTests(TestCase):
    """Test ShortlistForm validation."""

    def setUp(self):
        self.company_user = User.objects.create_user(
            email='company@example.com',
            password='testpass123',
            role='company',
            is_email_verified=True,
        )
        self.student_user = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        self.company = Company.objects.create(
            user=self.company_user,
            company_name='Test Corp',
        )

    def test_valid_form(self):
        """Test form with valid data."""
        form = ShortlistForm(data={
            'student': self.student_user.id,
            'notes': 'Great skills',
        }, company=self.company)
        self.assertTrue(form.is_valid())

    def test_save_assigns_company(self):
        """Test save assigns company."""
        form = ShortlistForm(data={
            'student': self.student_user.id,
            'notes': 'Notes',
        }, company=self.company)
        self.assertTrue(form.is_valid())
        shortlist = form.save()
        self.assertEqual(shortlist.company, self.company)
        self.assertEqual(shortlist.student, self.student_user)

    def test_queryset_excludes_shortlisted(self):
        """Test queryset excludes already shortlisted students."""
        Shortlist.objects.create(company=self.company, student=self.student_user)
        form = ShortlistForm(company=self.company)
        self.assertNotIn(self.student_user, form.fields['student'].queryset)

    def test_queryset_only_verified_students(self):
        """Test queryset only includes verified students."""
        unverified = User.objects.create_user(
            email='unverified@example.com',
            password='testpass123',
            role='student',
            is_email_verified=False,
        )
        form = ShortlistForm(company=self.company)
        self.assertIn(self.student_user, form.fields['student'].queryset)
        self.assertNotIn(unverified, form.fields['student'].queryset)


class CompanyViewTests(TestCase):
    """Test Company views."""

    def setUp(self):
        self.company_user = User.objects.create_user(
            email='company@example.com',
            password='testpass123',
            full_name='Company User',
            role='company',
            is_email_verified=True,
        )
        self.company_user2 = User.objects.create_user(
            email='company2@example.com',
            password='testpass123',
            full_name='Company Two',
            role='company',
            is_email_verified=True,
        )
        self.student_user = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            full_name='Student User',
            role='student',
            is_email_verified=True,
        )
        self.student_user2 = User.objects.create_user(
            email='student2@example.com',
            password='testpass123',
            full_name='Student Two',
            role='student',
            is_email_verified=True,
        )
        self.admin_user = User.objects.create_user(
            email='admin@example.com',
            password='testpass123',
            role='admin',
            is_staff=True,
            is_email_verified=True,
        )
        self.company = Company.objects.create(
            user=self.company_user,
            company_name='Test Corp',
        )

    def test_company_profile_requires_company_role(self):
        """Test only company role can access profile."""
        # Student cannot access
        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/companies/profile/')
        self.assertEqual(response.status_code, 302)

        # Company can access
        self.client.login(email='company@example.com', password='testpass123')
        response = self.client.get('/companies/profile/')
        self.assertEqual(response.status_code, 200)

    def test_company_profile_create_and_update(self):
        """Test creating and updating company profile."""
        # Delete existing company to test creation
        self.company.delete()

        self.client.login(email='company@example.com', password='testpass123')
        # GET - create form
        response = self.client.get('/companies/profile/')
        self.assertEqual(response.status_code, 200)

        # POST - create
        response = self.client.post('/companies/profile/', {
            'company_name': 'New Corp',
            'description': 'New company',
            'website': 'https://newcorp.com',
            'industry': 'Tech',
            'location': 'NYC',
        })
        self.assertEqual(response.status_code, 302)

        company = Company.objects.get(user=self.company_user)
        self.assertEqual(company.company_name, 'New Corp')
        self.assertEqual(company.website, 'https://newcorp.com')

        # POST - update
        response = self.client.post('/companies/profile/', {
            'company_name': 'Updated Corp',
            'description': 'Updated',
        })
        self.assertEqual(response.status_code, 302)

        company.refresh_from_db()
        self.assertEqual(company.company_name, 'Updated Corp')

    def test_company_dashboard(self):
        """Test company dashboard view."""
        Shortlist.objects.create(company=self.company, student=self.student_user)
        Shortlist.objects.create(company=self.company, student=self.student_user2)

        self.client.login(email='company@example.com', password='testpass123')
        response = self.client.get('/companies/dashboard/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Student User')
        self.assertContains(response, 'Student Two')

    def test_company_students_browse(self):
        """Test browsing students for shortlisting."""
        # Shortlist one student
        Shortlist.objects.create(company=self.company, student=self.student_user)

        self.client.login(email='company@example.com', password='testpass123')
        response = self.client.get('/companies/students/')
        self.assertEqual(response.status_code, 200)
        # Should not see already shortlisted student
        self.assertNotContains(response, 'Student User')
        # Should see other students
        self.assertContains(response, 'Student Two')

    def test_company_students_search(self):
        """Test searching students."""
        self.client.login(email='company@example.com', password='testpass123')
        response = self.client.get('/companies/students/?q=Student')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Student User')
        self.assertContains(response, 'Student Two')

    def test_shortlist_student(self):
        """Test shortlisting a student."""
        self.client.login(email='company@example.com', password='testpass123')
        response = self.client.get(f'/companies/students/{self.student_user.id}/shortlist/')
        self.assertEqual(response.status_code, 200)

        response = self.client.post(f'/companies/students/{self.student_user.id}/shortlist/', {
            'student': self.student_user.id,
            'notes': 'Great candidate',
        })
        self.assertEqual(response.status_code, 302)

        self.assertTrue(Shortlist.objects.filter(
            company=self.company, student=self.student_user
        ).exists())

    def test_shortlist_student_already_shortlisted(self):
        """Test shortlisting already shortlisted student."""
        Shortlist.objects.create(company=self.company, student=self.student_user)

        self.client.login(email='company@example.com', password='testpass123')
        response = self.client.get(f'/companies/students/{self.student_user.id}/shortlist/')
        self.assertEqual(response.status_code, 302)  # Redirect with info message

    def test_unshortlist_student(self):
        """Test removing student from shortlist."""
        Shortlist.objects.create(company=self.company, student=self.student_user)

        self.client.login(email='company@example.com', password='testpass123')
        response = self.client.get(f'/companies/students/{self.student_user.id}/unshortlist/')
        self.assertEqual(response.status_code, 200)

        response = self.client.post(f'/companies/students/{self.student_user.id}/unshortlist/')
        self.assertEqual(response.status_code, 302)

        self.assertFalse(Shortlist.objects.filter(
            company=self.company, student=self.student_user
        ).exists())

    def test_admin_companies_view(self):
        """Test admin companies view."""
        Company.objects.create(
            user=self.company_user2,
            company_name='Another Corp',
        )

        self.client.login(email='admin@example.com', password='testpass123')
        response = self.client.get('/companies/admin/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Corp')
        self.assertContains(response, 'Another Corp')

    def test_non_admin_cannot_access_admin(self):
        """Test non-admin cannot access admin view."""
        self.client.login(email='company@example.com', password='testpass123')
        response = self.client.get('/companies/admin/')
        self.assertEqual(response.status_code, 302)  # Redirect (staff_member_required)

    def test_company_website_validation_in_view(self):
        """Test website validation through view."""
        self.client.login(email='company@example.com', password='testpass123')
        response = self.client.post('/companies/profile/', {
            'company_name': 'Test',
            'website': 'not-a-url',
        })
        self.assertEqual(response.status_code, 200)  # Form error, re-render
        self.assertContains(response, 'Enter a valid URL')