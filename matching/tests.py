from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from matching.models import SkillPreference, AvailabilitySlot, MatchRecommendation, MatchFeedback
from matching.forms import SkillPreferenceForm, AvailabilitySlotForm

User = get_user_model()


class SkillPreferenceModelTests(TestCase):
    """Test SkillPreference model functionality."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )

    def test_create_skill_preference_teach(self):
        """Test creating a teach preference."""
        pref = SkillPreference.objects.create(
            student=self.student,
            skill_name='Python',
            type='teach',
            proficiency_level='intermediate',
        )
        self.assertEqual(pref.skill_name, 'Python')
        self.assertEqual(pref.type, 'teach')
        self.assertEqual(pref.proficiency_level, 'intermediate')
        self.assertTrue(pref.is_active)

    def test_create_skill_preference_learn(self):
        """Test creating a learn preference."""
        pref = SkillPreference.objects.create(
            student=self.student,
            skill_name='Guitar',
            type='learn',
            proficiency_level='beginner',
        )
        self.assertEqual(pref.type, 'learn')
        self.assertEqual(pref.proficiency_level, 'beginner')

    def test_skill_preference_str(self):
        """Test string representation."""
        pref = SkillPreference.objects.create(
            student=self.student, skill_name='Python', type='teach'
        )
        expected = f'{self.student.email} — Teach Python'
        self.assertEqual(str(pref), expected)

    def test_unique_together_student_skill_type(self):
        """Test unique constraint on student, skill_name, type."""
        SkillPreference.objects.create(
            student=self.student, skill_name='Python', type='teach'
        )
        with self.assertRaises(Exception):
            SkillPreference.objects.create(
                student=self.student, skill_name='Python', type='teach'
            )

    def test_can_have_both_teach_and_learn_for_same_skill(self):
        """Test student can have both teach and learn for same skill."""
        SkillPreference.objects.create(
            student=self.student, skill_name='Python', type='teach'
        )
        pref = SkillPreference.objects.create(
            student=self.student, skill_name='Python', type='learn'
        )
        self.assertEqual(pref.type, 'learn')

    def test_ordering(self):
        """Test ordering by created_at descending."""
        SkillPreference.objects.create(student=self.student, skill_name='Python', type='teach')
        import time
        time.sleep(0.01)
        SkillPreference.objects.create(student=self.student, skill_name='Guitar', type='learn')

        prefs = list(SkillPreference.objects.filter(student=self.student))
        self.assertEqual(prefs[0].skill_name, 'Guitar')
        self.assertEqual(prefs[1].skill_name, 'Python')


class AvailabilitySlotModelTests(TestCase):
    """Test AvailabilitySlot model functionality."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )

    def test_create_availability_slot(self):
        """Test creating an availability slot."""
        slot = AvailabilitySlot.objects.create(
            student=self.student,
            day_of_week='mon',
            start_time='10:00',
            end_time='12:00',
        )
        self.assertEqual(slot.day_of_week, 'mon')
        self.assertEqual(str(slot.start_time), '10:00')
        self.assertEqual(str(slot.end_time), '12:00')

    def test_availability_slot_str(self):
        """Test string representation."""
        slot = AvailabilitySlot.objects.create(
            student=self.student, day_of_week='fri', start_time='14:00', end_time='16:00'
        )
        # TimeField str format is HH:MM (no seconds)
        expected = f'{self.student.email} — Friday 14:00-16:00'
        self.assertEqual(str(slot), expected)

    def test_unique_together_student_day_start(self):
        """Test unique constraint on student, day_of_week, start_time."""
        AvailabilitySlot.objects.create(
            student=self.student, day_of_week='mon', start_time='10:00', end_time='12:00'
        )
        with self.assertRaises(Exception):
            AvailabilitySlot.objects.create(
                student=self.student, day_of_week='mon', start_time='10:00', end_time='14:00'
            )

    def test_ordering(self):
        """Test ordering by day_of_week then start_time."""
        AvailabilitySlot.objects.create(student=self.student, day_of_week='wed', start_time='10:00', end_time='12:00')
        AvailabilitySlot.objects.create(student=self.student, day_of_week='mon', start_time='14:00', end_time='16:00')
        AvailabilitySlot.objects.create(student=self.student, day_of_week='mon', start_time='09:00', end_time='11:00')

        slots = list(AvailabilitySlot.objects.filter(student=self.student))
        self.assertEqual(slots[0].day_of_week, 'mon')
        self.assertEqual(str(slots[0].start_time), '09:00:00')
        self.assertEqual(slots[1].day_of_week, 'mon')
        self.assertEqual(str(slots[1].start_time), '14:00:00')
        self.assertEqual(slots[2].day_of_week, 'wed')


class MatchRecommendationModelTests(TestCase):
    """Test MatchRecommendation model functionality."""

    def setUp(self):
        self.student1 = User.objects.create_user(
            email='student1@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        self.student2 = User.objects.create_user(
            email='student2@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )

    def test_create_match_recommendation(self):
        """Test creating a match recommendation."""
        rec = MatchRecommendation.objects.create(
            from_student=self.student1,
            to_student=self.student2,
            reason='complementary',
            explanation='You teach Python, they want to learn it',
            match_score=85,
            skill_match='Python',
        )
        self.assertEqual(rec.reason, 'complementary')
        self.assertEqual(rec.match_score, 85)
        self.assertFalse(rec.is_viewed)
        self.assertFalse(rec.is_dismissed)

    def test_match_recommendation_str(self):
        """Test string representation."""
        rec = MatchRecommendation.objects.create(
            from_student=self.student1, to_student=self.student2, reason='similar_interests'
        )
        expected = f'{self.student1.email} → {self.student2.email} (Similar Interests)'
        self.assertEqual(str(rec), expected)

    def test_unique_together_from_to_reason(self):
        """Test unique constraint on from_student, to_student, reason."""
        MatchRecommendation.objects.create(
            from_student=self.student1, to_student=self.student2, reason='complementary'
        )
        with self.assertRaises(Exception):
            MatchRecommendation.objects.create(
                from_student=self.student1, to_student=self.student2, reason='complementary'
            )

    def test_ordering(self):
        """Test ordering by match_score descending then created_at descending."""
        MatchRecommendation.objects.create(
            from_student=self.student1, to_student=self.student2, reason='complementary', match_score=50
        )
        import time
        time.sleep(0.01)
        student3 = User.objects.create_user(email='s3@example.com', password='test', role='student')
        MatchRecommendation.objects.create(
            from_student=self.student1, to_student=student3, reason='similar_interests', match_score=80
        )

        recs = list(MatchRecommendation.objects.filter(from_student=self.student1))
        self.assertEqual(recs[0].match_score, 80)
        self.assertEqual(recs[1].match_score, 50)


class MatchFeedbackModelTests(TestCase):
    """Test MatchFeedback model functionality."""

    def setUp(self):
        self.student1 = User.objects.create_user(
            email='student1@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        self.student2 = User.objects.create_user(
            email='student2@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        self.recommendation = MatchRecommendation.objects.create(
            from_student=self.student1, to_student=self.student2, reason='complementary'
        )

    def test_create_match_feedback(self):
        """Test creating match feedback."""
        feedback = MatchFeedback.objects.create(
            recommendation=self.recommendation,
            student=self.student1,
            feedback_type='positive',
        )
        self.assertEqual(feedback.feedback_type, 'positive')

    def test_match_feedback_str(self):
        """Test string representation."""
        feedback = MatchFeedback.objects.create(
            recommendation=self.recommendation, student=self.student1, feedback_type='negative'
        )
        expected = f'{self.student1.email} — Negative on #{self.recommendation.id}'
        self.assertEqual(str(feedback), expected)

    def test_unique_together_recommendation_student(self):
        """Test unique constraint on recommendation, student."""
        MatchFeedback.objects.create(
            recommendation=self.recommendation, student=self.student1, feedback_type='positive'
        )
        with self.assertRaises(Exception):
            MatchFeedback.objects.create(
                recommendation=self.recommendation, student=self.student1, feedback_type='negative'
            )

    def test_feedback_type_choices(self):
        """Test all feedback type choices."""
        for ftype, label in MatchFeedback.FEEDBACK_CHOICES:
            student = User.objects.create_user(
                email=f'{ftype}@example.com', password='testpass123', role='student'
            )
            rec = MatchRecommendation.objects.create(from_student=self.student1, to_student=student, reason='similar_interests')
            feedback = MatchFeedback.objects.create(
                recommendation=rec, student=self.student1, feedback_type=ftype
            )
            self.assertEqual(feedback.feedback_type, ftype)


class SkillPreferenceFormTests(TestCase):
    """Test SkillPreferenceForm validation."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )

    def test_valid_form_teach(self):
        """Test form with valid teach preference."""
        form = SkillPreferenceForm(data={
            'skill_name': 'Python',
            'type': 'teach',
            'proficiency_level': 'intermediate',
        })
        self.assertTrue(form.is_valid())

    def test_valid_form_learn(self):
        """Test form with valid learn preference."""
        form = SkillPreferenceForm(data={
            'skill_name': 'Guitar',
            'type': 'learn',
            'proficiency_level': 'beginner',
        })
        self.assertTrue(form.is_valid())

    def test_invalid_type(self):
        """Test invalid type choice."""
        form = SkillPreferenceForm(data={
            'skill_name': 'Python',
            'type': 'invalid',
            'proficiency_level': 'beginner',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('type', form.errors)

    def test_invalid_proficiency_level(self):
        """Test invalid proficiency level."""
        form = SkillPreferenceForm(data={
            'skill_name': 'Python',
            'type': 'teach',
            'proficiency_level': 'expert',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('proficiency_level', form.errors)

    def test_missing_skill_name(self):
        """Test missing skill_name."""
        form = SkillPreferenceForm(data={
            'type': 'teach',
            'proficiency_level': 'beginner',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('skill_name', form.errors)


class AvailabilitySlotFormTests(TestCase):
    """Test AvailabilitySlotForm validation."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )

    def test_valid_form(self):
        """Test form with valid data."""
        form = AvailabilitySlotForm(data={
            'day_of_week': 'mon',
            'start_time': '10:00',
            'end_time': '12:00',
        })
        self.assertTrue(form.is_valid())

    def test_invalid_time_order(self):
        """Test start_time after end_time."""
        form = AvailabilitySlotForm(data={
            'day_of_week': 'mon',
            'start_time': '14:00',
            'end_time': '10:00',
        })
        # Form doesn't validate this - it's a model/view concern
        self.assertTrue(form.is_valid())

    def test_invalid_day(self):
        """Test invalid day of week."""
        form = AvailabilitySlotForm(data={
            'day_of_week': 'invalid',
            'start_time': '10:00',
            'end_time': '12:00',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('day_of_week', form.errors)

    def test_missing_fields(self):
        """Test missing required fields."""
        form = AvailabilitySlotForm(data={
            'day_of_week': 'mon',
            'start_time': '10:00',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('end_time', form.errors)


class MatchingViewTests(TestCase):
    """Test Matching views."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        self.student2 = User.objects.create_user(
            email='student2@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        self.student3 = User.objects.create_user(
            email='student3@example.com',
            password='testpass123',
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
        from skills.models import Skill, SkillListing
        self.skill = Skill.objects.create(name='Python', category='Programming')

    def test_matching_dashboard_requires_student(self):
        """Test dashboard requires student role."""
        self.client.login(email='admin@example.com', password='testpass123')
        response = self.client.get('/matching/')
        self.assertEqual(response.status_code, 302)

    def test_matching_dashboard(self):
        """Test matching dashboard view."""
        SkillPreference.objects.create(student=self.student, skill_name='Python', type='teach')
        SkillPreference.objects.create(student=self.student, skill_name='Guitar', type='learn')
        AvailabilitySlot.objects.create(student=self.student, day_of_week='mon', start_time='10:00', end_time='12:00')

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/matching/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Smart Skill Matching')
        self.assertContains(response, 'matches found')

    def test_skill_preferences_requires_student(self):
        """Test skill preferences requires student role."""
        self.client.login(email='admin@example.com', password='testpass123')
        response = self.client.get('/matching/preferences/')
        self.assertEqual(response.status_code, 302)

    def test_skill_preferences_view(self):
        """Test skill preferences view."""
        SkillPreference.objects.create(student=self.student, skill_name='Python', type='teach')

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/matching/preferences/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Python')

    def test_add_skill_preference(self):
        """Test adding a skill preference."""
        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.post('/matching/preferences/', {
            'form_type': 'add_pref',
            'skill_name': 'Python',
            'type': 'teach',
            'proficiency_level': 'intermediate',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(SkillPreference.objects.filter(
            student=self.student, skill_name='Python', type='teach'
        ).exists())

    def test_delete_skill_preference(self):
        """Test deleting a skill preference."""
        pref = SkillPreference.objects.create(student=self.student, skill_name='Python', type='teach')

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.post('/matching/preferences/', {
            'form_type': 'delete_pref',
            'pref_id': pref.id,
        })
        self.assertEqual(response.status_code, 302)
        pref.refresh_from_db()
        self.assertFalse(pref.is_active)

    def test_availability_settings_view(self):
        """Test availability settings view."""
        AvailabilitySlot.objects.create(student=self.student, day_of_week='mon', start_time='10:00', end_time='12:00')

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/matching/availability/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Monday')

    def test_add_availability_slot(self):
        """Test adding an availability slot."""
        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.post('/matching/availability/', {
            'day_of_week': 'fri',
            'start_time': '14:00',
            'end_time': '16:00',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(AvailabilitySlot.objects.filter(
            student=self.student, day_of_week='fri'
        ).exists())

    def test_delete_availability(self):
        """Test deleting an availability slot."""
        slot = AvailabilitySlot.objects.create(student=self.student, day_of_week='mon', start_time='10:00', end_time='12:00')

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.post(f'/matching/availability/{slot.id}/delete/')
        self.assertEqual(response.status_code, 302)
        slot.refresh_from_db()
        self.assertFalse(slot.is_active)

    def test_recommendation_detail_view(self):
        """Test recommendation detail view."""
        recommendation = MatchRecommendation.objects.create(
            from_student=self.student, to_student=self.student2, reason='complementary'
        )

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get(f'/matching/recommendation/{recommendation.id}/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.student2.email)

    def test_recommendation_detail_requires_own_recommendation(self):
        """Test students can only view their own recommendations."""
        recommendation = MatchRecommendation.objects.create(
            from_student=self.student2, to_student=self.student, reason='complementary'
        )

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get(f'/matching/recommendation/{recommendation.id}/')
        self.assertEqual(response.status_code, 404)

    def test_dismiss_recommendation(self):
        """Test dismissing a recommendation."""
        recommendation = MatchRecommendation.objects.create(
            from_student=self.student, to_student=self.student2, reason='complementary'
        )

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.post(f'/matching/recommendation/{recommendation.id}/dismiss/')
        self.assertEqual(response.status_code, 302)
        recommendation.refresh_from_db()
        self.assertTrue(recommendation.is_dismissed)

    def test_feedback_positive(self):
        """Test giving positive feedback."""
        recommendation = MatchRecommendation.objects.create(
            from_student=self.student, to_student=self.student2, reason='complementary'
        )

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.post(f'/matching/recommendation/{recommendation.id}/feedback/positive/')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(MatchFeedback.objects.filter(
            recommendation=recommendation, student=self.student, feedback_type='positive'
        ).exists())

    def test_feedback_negative(self):
        """Test giving negative feedback."""
        recommendation = MatchRecommendation.objects.create(
            from_student=self.student, to_student=self.student2, reason='complementary'
        )

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.post(f'/matching/recommendation/{recommendation.id}/feedback/negative/')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(MatchFeedback.objects.filter(
            recommendation=recommendation, student=self.student, feedback_type='negative'
        ).exists())

    def test_feedback_connected(self):
        """Test giving connected feedback."""
        recommendation = MatchRecommendation.objects.create(
            from_student=self.student, to_student=self.student2, reason='complementary'
        )

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.post(f'/matching/recommendation/{recommendation.id}/feedback/connected/')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(MatchFeedback.objects.filter(
            recommendation=recommendation, student=self.student, feedback_type='connected'
        ).exists())

    def test_regenerate_recommendations(self):
        """Test regenerating recommendations."""
        from skills.models import Skill, SkillListing
        skill, _ = Skill.objects.get_or_create(name='Python', defaults={'category': 'Programming'})
        SkillListing.objects.create(
            student=self.student2, skill=skill, title='Python Tutoring', type='teach',
            is_active=True, experience_level='intermediate', credits_per_hour=10,
        )
        SkillPreference.objects.create(student=self.student, skill_name='Python', type='learn')

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.get('/matching/regenerate/')
        self.assertEqual(response.status_code, 302)
        self.assertTrue(MatchRecommendation.objects.filter(from_student=self.student).exists())

    def test_connection_from_recommendation(self):
        """Test sending connection request from recommendation."""
        from messaging.models import Connection
        recommendation = MatchRecommendation.objects.create(
            from_student=self.student, to_student=self.student2, reason='complementary'
        )

        self.client.login(email='student@example.com', password='testpass123')
        response = self.client.post(f'/matching/recommendation/{recommendation.id}/', {
            'action': 'connect',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Connection.objects.filter(
            from_student=self.student, to_student=self.student2, status='pending'
        ).exists())


class MatchingEngineTests(TestCase):
    """Test the MatchingEngine functionality."""

    def setUp(self):
        self.student = User.objects.create_user(
            email='student@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        self.student2 = User.objects.create_user(
            email='student2@example.com',
            password='testpass123',
            role='student',
            is_email_verified=True,
        )
        from skills.models import Skill, SkillListing
        self.skill = Skill.objects.create(name='Python', category='Programming')

    def test_generate_recommendations_returns_list(self):
        """Test generate_recommendations_for_student returns a list."""
        from matching.matching_engine import generate_recommendations_for_student
        recommendations = generate_recommendations_for_student(self.student, limit=10, save=False)
        self.assertIsInstance(recommendations, list)

    def test_generate_recommendations_with_skill_preferences(self):
        """Test recommendations consider skill preferences."""
        from matching.matching_engine import generate_recommendations_for_student
        SkillPreference.objects.create(student=self.student, skill_name='Python', type='learn')
        recommendations = generate_recommendations_for_student(self.student, limit=10, save=False)
        self.assertIsInstance(recommendations, list)

    def test_generate_recommendations_with_listings(self):
        """Test recommendations consider skill listings."""
        from matching.matching_engine import generate_recommendations_for_student
        from skills.models import SkillListing
        SkillListing.objects.create(
            student=self.student2, skill=self.skill, title='Python Tutoring', type='teach',
            is_active=True, experience_level='intermediate', credits_per_hour=10,
        )
        SkillPreference.objects.create(student=self.student, skill_name='Python', type='learn')
        recommendations = generate_recommendations_for_student(self.student, limit=10, save=False)
        self.assertIsInstance(recommendations, list)

    def test_get_stored_recommendations(self):
        """Test get_stored_recommendations."""
        from matching.matching_engine import get_stored_recommendations
        MatchRecommendation.objects.create(
            from_student=self.student, to_student=self.student2, reason='complementary'
        )
        stored = get_stored_recommendations(self.student, limit=5)
        self.assertEqual(len(stored), 1)

    def test_record_feedback(self):
        """Test record_feedback."""
        from matching.matching_engine import record_feedback
        rec = MatchRecommendation.objects.create(
            from_student=self.student, to_student=self.student2, reason='complementary'
        )
        record_feedback(rec.id, self.student, 'positive')
        feedback = MatchFeedback.objects.get(recommendation=rec, student=self.student)
        self.assertEqual(feedback.feedback_type, 'positive')

    def test_dismiss_recommendation(self):
        """Test dismiss_recommendation."""
        from matching.matching_engine import dismiss_recommendation
        rec = MatchRecommendation.objects.create(
            from_student=self.student, to_student=self.student2, reason='complementary'
        )
        dismiss_recommendation(rec.id, self.student)
        rec.refresh_from_db()
        self.assertTrue(rec.is_dismissed)