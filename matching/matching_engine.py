"""
Smart Skill Matching Engine

Generates rule-based match recommendations between students based on:
- Complementary skills (A wants to learn what B can teach)
- Similar interests (both want to learn the same skill)
- Recently active students
- Profile completeness

All logic is transparent and explainable - no black-box AI.
"""

from django.db.models import Q
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import timedelta

from skills.models import SkillListing
from messaging.models import Connection
from .models import SkillPreference, MatchRecommendation, MatchFeedback

User = get_user_model()


class MatchingEngine:
    """Rule-based skill matching engine."""

    def __init__(self, student):
        self.student = student
        self.recommendations = []

    def generate_recommendations(self, limit=20):
        """Generate match recommendations for the given student."""
        self.recommendations = []

        # Get existing connections to avoid recommending already-connected students
        connected_ids = self._get_connected_student_ids()

        # Get student's skill preferences and listings
        teach_listings = SkillListing.objects.filter(
            student=self.student, type='teach', is_active=True
        ).select_related('skill')
        learn_listings = SkillListing.objects.filter(
            student=self.student, type='learn', is_active=True
        ).select_related('skill')

        # Get skill preferences
        teach_prefs = SkillPreference.objects.filter(
            student=self.student, type='teach', is_active=True
        )
        learn_prefs = SkillPreference.objects.filter(
            student=self.student, type='learn', is_active=True
        )

        # Collect skill names
        teach_skills = set()
        for listing in teach_listings:
            teach_skills.add(listing.skill.name.lower())
        for pref in teach_prefs:
            teach_skills.add(pref.skill_name.lower())

        learn_skills = set()
        for listing in learn_listings:
            learn_skills.add(listing.skill.name.lower())
        for pref in learn_prefs:
            learn_skills.add(pref.skill_name.lower())

        # Get all other students
        other_students = User.objects.filter(
            role='student', is_email_verified=True, is_active=True
        ).exclude(id=self.student.id).exclude(id__in=connected_ids)

        for other in other_students:
            score = 0
            reasons = []

            # Get other student's skills
            other_teach_listings = SkillListing.objects.filter(
                student=other, type='teach', is_active=True
            ).select_related('skill')
            other_learn_listings = SkillListing.objects.filter(
                student=other, type='learn', is_active=True
            ).select_related('skill')

            other_teach_prefs = SkillPreference.objects.filter(
                student=other, type='teach', is_active=True
            )
            other_learn_prefs = SkillPreference.objects.filter(
                student=other, type='learn', is_active=True
            )

            other_teach_skills = set()
            for listing in other_teach_listings:
                other_teach_skills.add(listing.skill.name.lower())
            for pref in other_teach_prefs:
                other_teach_skills.add(pref.skill_name.lower())

            other_learn_skills = set()
            for listing in other_learn_listings:
                other_learn_skills.add(listing.skill.name.lower())
            for pref in other_learn_prefs:
                other_learn_skills.add(pref.skill_name.lower())

            # 1. Can teach you: other teaches something you want to learn
            can_teach_you = learn_skills & other_teach_skills
            if can_teach_you:
                skill = sorted(can_teach_you)[0]
                score += 30 * len(can_teach_you)
                reasons.append({
                    'reason': 'can_teach_you',
                    'skill': skill,
                    'explanation': f'{other.full_name or other.email} can teach you {skill}',
                })

            # 2. Can learn from you: other wants to learn something you can teach
            can_learn_from_you = teach_skills & other_learn_skills
            if can_learn_from_you:
                skill = sorted(can_learn_from_you)[0]
                score += 25 * len(can_learn_from_you)
                reasons.append({
                    'reason': 'can_learn_from_you',
                    'skill': skill,
                    'explanation': f'{other.full_name or other.email} wants to learn {skill} from you',
                })

            # 3. Complementary skills: both teach and learn different but complementary skills
            # e.g., A teaches Python, B teaches Guitar; A wants Guitar, B wants Python
            complementary = (
                (teach_skills & other_learn_skills) and (learn_skills & other_teach_skills)
            )
            if complementary:
                score += 40
                reasons.append({
                    'reason': 'complementary',
                    'skill': sorted(teach_skills & other_learn_skills)[0] if teach_skills & other_learn_skills else '',
                    'explanation': f'You and {other.full_name or other.email} have complementary skills to exchange',
                })

            # 4. Similar interests: both want to learn the same skill
            similar_interests = learn_skills & other_learn_skills
            if similar_interests:
                skill = sorted(similar_interests)[0]
                score += 20
                reasons.append({
                    'reason': 'similar_interests',
                    'skill': skill,
                    'explanation': f'You and {other.full_name or other.email} both want to learn {skill}',
                })

            # 5. Recently active (logged in within last 7 days)
            if other.last_login and (timezone.now() - other.last_login) <= timedelta(days=7):
                score += 10
                reasons.append({
                    'reason': 'recently_active',
                    'skill': '',
                    'explanation': f'{other.full_name or other.email} was recently active',
                })

            # Profile completeness bonus
            if other.full_name and other.college and other.course and other.bio and other.avatar:
                score += 5

            if score > 0:
                # Pick the primary reason (highest scored)
                primary_reason = max(reasons, key=lambda r: 30 if r['reason'] == 'complementary' else 25 if r['reason'] == 'can_teach_you' else 20 if r['reason'] == 'can_learn_from_you' else 15 if r['reason'] == 'similar_interests' else 10)

                self.recommendations.append({
                    'to_student': other,
                    'score': min(score, 100),
                    'reason': primary_reason['reason'],
                    'skill_match': primary_reason['skill'],
                    'explanation': primary_reason['explanation'],
                    'all_reasons': reasons,
                })

        # Sort by score descending
        self.recommendations.sort(key=lambda x: x['score'], reverse=True)

        return self.recommendations[:limit]

    def save_recommendations(self, recommendations=None):
        """Save recommendations to the database."""
        if recommendations is None:
            recommendations = self.recommendations

        # Clear existing non-dismissed recommendations for this student
        MatchRecommendation.objects.filter(
            from_student=self.student, is_dismissed=False
        ).delete()

        for rec in recommendations:
            MatchRecommendation.objects.create(
                from_student=self.student,
                to_student=rec['to_student'],
                reason=rec['reason'],
                explanation=rec['explanation'],
                match_score=rec['score'],
                skill_match=rec['skill_match'],
            )

        return len(recommendations)

    def _get_connected_student_ids(self):
        """Get IDs of students already connected to self.student."""
        connections = Connection.objects.filter(
            Q(from_student=self.student) | Q(to_student=self.student),
            status='accepted',
        )
        ids = set()
        for conn in connections:
            if conn.from_student.id == self.student.id:
                ids.add(conn.to_student.id)
            else:
                ids.add(conn.from_student.id)
        return ids


def generate_recommendations_for_student(student, limit=20, save=True):
    """Convenience function to generate and optionally save recommendations."""
    engine = MatchingEngine(student)
    recommendations = engine.generate_recommendations(limit=limit)
    if save:
        engine.save_recommendations(recommendations)
    return recommendations


def get_stored_recommendations(student, limit=20):
    """Get stored recommendations for a student."""
    return MatchRecommendation.objects.filter(
        from_student=student, is_dismissed=False
    ).select_related('to_student').order_by('-match_score', '-created_at')[:limit]


def record_feedback(recommendation_id, student, feedback_type):
    """Record user feedback on a recommendation."""
    recommendation = get_object_or_404(MatchRecommendation, id=recommendation_id, from_student=student)
    feedback, created = MatchFeedback.objects.update_or_create(
        recommendation=recommendation,
        student=student,
        defaults={'feedback_type': feedback_type},
    )
    return feedback


def dismiss_recommendation(recommendation_id, student):
    """Dismiss a recommendation."""
    recommendation = get_object_or_404(MatchRecommendation, id=recommendation_id, from_student=student)
    recommendation.is_dismissed = True
    recommendation.save()
    return recommendation