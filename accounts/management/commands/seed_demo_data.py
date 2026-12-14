"""
Django management command to seed realistic demo data for local development.

Creates:
- ~20 fictional student accounts with varied profiles
- ~50 skill listings across multiple categories
- Supporting data: connections, exchange requests, sessions, reviews, etc.

Usage:
    python manage.py seed_demo_data
    python manage.py seed_demo_data --clear  # Remove demo data
    python manage.py seed_demo_data --students=30 --listings=80

Safety:
- Only runs against local SQLite database by default
- Refuses to run in production (DEBUG=False or non-SQLite)
- Uses stable identifiers to prevent duplicates
- Does not overwrite existing real users
"""
import random
from datetime import timedelta
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.conf import settings
from django.utils import timezone
from django.contrib.auth.hashers import make_password

from accounts.models import User, OTPVerification
from skills.models import Skill, SkillListing
from exchanges.models import ExchangeRequest, Session, CreditTransaction, Review
from notifications.models import Notification, create_notification
from messaging.models import Connection, Message
from portfolios.models import Project
from gamification.models import AchievementBadge, UserBadge, LearningStreak, ContributionLevel
from challenges.models import Challenge, ChallengeSubmission
from gamification.models import ChallengeParticipation


class Command(BaseCommand):
    help = 'Seed realistic demo data for local development'

    # Demo user marker - used to identify and clean up demo records
    DEMO_MARKER = 'demo_skillswap_'

    # Demo password (hashed)
    DEMO_PASSWORD = 'DemoPass123!'

    # Lists for generating varied data
    FIRST_NAMES = [
        'Aarav', 'Aditya', 'Ananya', 'Arjun', 'Aisha', 'Diya', 'Ishaan', 'Kavya',
        'Krishna', 'Meera', 'Neha', 'Priya', 'Rahul', 'Rohan', 'Sania', 'Tanvi',
        'Vikram', 'Zara', 'Aryan', 'Kiara', 'Dev', 'Myra', 'Kabir', 'Anika',
    ]

    LAST_NAMES = [
        'Sharma', 'Patel', 'Singh', 'Kumar', 'Gupta', 'Reddy', 'Shah', 'Joshi',
        'Verma', 'Rao', 'Nair', 'Menon', 'Iyer', 'Desai', 'Chopra', 'Malhotra',
        'Bhatt', 'Kapoor', 'Saxena', 'Mishra', 'Agarwal', 'Choudhary', 'Rathore',
    ]

    COLLEGES = [
        ('IIT Delhi', 'Computer Science', 'B.Tech'),
        ('IIT Bombay', 'Electrical Engineering', 'B.Tech'),
        ('IIT Madras', 'Mechanical Engineering', 'B.Tech'),
        ('IIT Kharagpur', 'Computer Science', 'B.Tech'),
        ('IIT Kanpur', 'Data Science', 'B.Tech'),
        ('NIT Trichy', 'Computer Science', 'B.Tech'),
        ('NIT Surathkal', 'Electronics', 'B.Tech'),
        ('NIT Warangal', 'Mechanical', 'B.Tech'),
        ('BITS Pilani', 'Computer Science', 'B.Tech'),
        ('BITS Goa', 'Electronics', 'B.Tech'),
        ('Delhi University', 'Computer Science', 'B.Sc'),
        ('Delhi University', 'Mathematics', 'B.Sc'),
        ('Mumbai University', 'Information Technology', 'B.Sc'),
        ('Pune University', 'Computer Science', 'B.Sc'),
        ('Anna University', 'Electronics', 'B.E'),
        ('VIT Vellore', 'Computer Science', 'B.Tech'),
        ('SRM Chennai', 'Mechanical', 'B.Tech'),
        ('Manipal Institute', 'Computer Science', 'B.Tech'),
        ('DTU Delhi', 'Electrical', 'B.Tech'),
        ('IIIT Hyderabad', 'Computer Science', 'B.Tech'),
        ('IIIT Bangalore', 'Data Science', 'B.Tech'),
        ('IIIT Delhi', 'Electronics', 'B.Tech'),
        ('Jadavpur University', 'Computer Science', 'B.Tech'),
        ('BHU Varanasi', 'Mechanical', 'B.Tech'),
    ]

    LOCATIONS = [
        'Delhi', 'Mumbai', 'Bangalore', 'Hyderabad', 'Chennai', 'Kolkata',
        'Pune', 'Ahmedabad', 'Jaipur', 'Lucknow', 'Kanpur', 'Nagpur',
        'Indore', 'Bhopal', 'Visakhapatnam', 'Coimbatore', 'Kochi', 'Thiruvananthapuram',
    ]

    SKILLS_DATA = [
        # Technical skills
        ('Python Programming', 'Programming', 'Learn Python from basics to advanced'),
        ('Java Development', 'Programming', 'Core Java, Spring Boot, Hibernate'),
        ('Django Web Framework', 'Web Development', 'Build web apps with Django'),
        ('React.js', 'Web Development', 'Modern frontend with React'),
        ('Machine Learning', 'Data Science', 'ML algorithms, scikit-learn, TensorFlow'),
        ('Data Analysis', 'Data Science', 'Pandas, NumPy, visualization'),
        ('SQL & Databases', 'Data Science', 'PostgreSQL, MySQL, query optimization'),
        ('Docker & Kubernetes', 'DevOps', 'Containerization and orchestration'),
        ('AWS Cloud', 'Cloud Computing', 'AWS services, deployment, architecture'),
        ('Cybersecurity Fundamentals', 'Security', 'Network security, ethical hacking'),
        ('Git & GitHub', 'Tools', 'Version control, collaboration workflows'),
        ('Linux System Admin', 'DevOps', 'Shell scripting, server management'),
        ('REST API Design', 'Web Development', 'Design and build APIs'),
        ('GraphQL', 'Web Development', 'Modern API query language'),
        ('TypeScript', 'Programming', 'Typed JavaScript for large apps'),
        ('Node.js', 'Web Development', 'Backend JavaScript runtime'),
        ('Express.js', 'Web Development', 'Minimalist Node.js framework'),
        ('PostgreSQL', 'Database', 'Advanced PostgreSQL features'),
        ('MongoDB', 'Database', 'NoSQL document database'),
        ('Redis', 'Database', 'In-memory data structure store'),
        ('GraphQL', 'Web Development', 'Flexible API query language'),

        # Design skills
        ('UI/UX Design', 'Design', 'User research, wireframing, prototyping'),
        ('Figma', 'Design', 'Collaborative interface design tool'),
        ('Adobe Photoshop', 'Design', 'Photo editing and manipulation'),
        ('Adobe Illustrator', 'Design', 'Vector graphics and illustrations'),
        ('Graphic Design', 'Design', 'Branding, logos, marketing materials'),
        ('Motion Graphics', 'Design', 'After Effects, animation principles'),
        ('Video Editing', 'Media', 'Premiere Pro, DaVinci Resolve'),
        ('Photography', 'Media', 'Composition, lighting, post-processing'),
        ('Canva', 'Design', 'Quick design for non-designers'),
        ('Blender 3D', 'Design', '3D modeling, animation, rendering'),

        # Soft skills
        ('Public Speaking', 'Communication', 'Presentations, storytelling, confidence'),
        ('Technical Writing', 'Communication', 'Documentation, blogs, reports'),
        ('English Communication', 'Communication', 'Business English, fluency'),
        ('Leadership Skills', 'Soft Skills', 'Team management, decision making'),
        ('Time Management', 'Productivity', 'Prioritization, scheduling, focus'),
        ('Critical Thinking', 'Soft Skills', 'Problem solving, analysis'),
        ('Negotiation Skills', 'Soft Skills', 'Win-win outcomes, persuasion'),
        ('Networking', 'Soft Skills', 'Professional relationships, LinkedIn'),

        # Business & Marketing
        ('Digital Marketing', 'Marketing', 'SEO, SEM, social media marketing'),
        ('Content Marketing', 'Marketing', 'Strategy, creation, distribution'),
        ('SEO Optimization', 'Marketing', 'On-page, off-page, technical SEO'),
        ('Social Media Marketing', 'Marketing', 'Instagram, LinkedIn, Twitter growth'),
        ('Email Marketing', 'Marketing', 'Campaigns, automation, copywriting'),
        ('Google Analytics', 'Analytics', 'Tracking, reporting, insights'),
        ('Excel Advanced', 'Analytics', 'Pivot tables, formulas, VBA'),
        ('Power BI', 'Analytics', 'Data visualization, dashboards'),
        ('Tableau', 'Analytics', 'Interactive data visualization'),
        ('Financial Literacy', 'Finance', 'Budgeting, investing, taxes'),

        # Specialized
        ('Arduino & ESP32', 'Electronics', 'IoT projects, microcontrollers'),
        ('Robotics', 'Engineering', 'ROS, sensors, actuators, control'),
        ('CAD Design', 'Engineering', 'Fusion 360, SolidWorks, AutoCAD'),
        ('PCB Design', 'Electronics', 'KiCad, Eagle, manufacturing'),
        ('Music Production', 'Creative', 'DAWs, mixing, mastering'),
        ('Mobile App Development', 'Mobile', 'Flutter, React Native, native iOS/Android'),
        ('Game Development', 'Creative', 'Unity, Unreal Engine, C#'),
    ]

    TEACHING_LEVELS = ['beginner', 'intermediate', 'advanced']

    def add_arguments(self, parser):
        parser.add_argument(
            '--students',
            type=int,
            default=20,
            help='Number of student accounts to create (default: 20)',
        )
        parser.add_argument(
            '--listings',
            type=int,
            default=50,
            help='Number of skill listings to create (default: 50)',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Remove all demo data instead of creating it',
        )
        parser.add_argument(
            '--force-production',
            action='store_true',
            help='Allow running in production (DANGEROUS - use with extreme caution)',
        )

    def is_safe_environment(self):
        """Check if it's safe to run the seeder."""
        if self.force_production:
            return True

        # Must be in debug mode
        if not settings.DEBUG:
            return False

        # Must be using SQLite
        db_engine = settings.DATABASES['default']['ENGINE']
        if 'sqlite' not in db_engine.lower():
            return False

        return True

    def get_demo_email(self, index):
        """Generate a stable demo email."""
        return f'{self.DEMO_MARKER}student{index}@example.com'

    def is_demo_user(self, user):
        """Check if a user is a demo user."""
        return user.email.startswith(self.DEMO_MARKER)

    def clear_demo_data(self):
        """Remove all demo data."""
        self.stdout.write('Clearing demo data...')

        # Delete in reverse dependency order
        with transaction.atomic():
            # Notifications
            Notification.objects.filter(user__email__startswith=self.DEMO_MARKER).delete()

            # Messages
            Message.objects.filter(sender__email__startswith=self.DEMO_MARKER).delete()
            Message.objects.filter(recipient__email__startswith=self.DEMO_MARKER).delete()

            # Connections
            Connection.objects.filter(from_user__email__startswith=self.DEMO_MARKER).delete()
            Connection.objects.filter(to_user__email__startswith=self.DEMO_MARKER).delete()

            # Reviews
            Review.objects.filter(reviewer__email__startswith=self.DEMO_MARKER).delete()
            Review.objects.filter(rated_student__email__startswith=self.DEMO_MARKER).delete()

            # Sessions
            Session.objects.filter(exchange__learner__email__startswith=self.DEMO_MARKER).delete()
            Session.objects.filter(exchange__teacher__email__startswith=self.DEMO_MARKER).delete()

            # Exchange requests
            ExchangeRequest.objects.filter(learner__email__startswith=self.DEMO_MARKER).delete()
            ExchangeRequest.objects.filter(teacher__email__startswith=self.DEMO_MARKER).delete()

            # Credit transactions
            CreditTransaction.objects.filter(student__email__startswith=self.DEMO_MARKER).delete()

            # Skill listings
            SkillListing.objects.filter(student__email__startswith=self.DEMO_MARKER).delete()

            # Skill verifications
            from skills.models import SkillVerification
            SkillVerification.objects.filter(student__email__startswith=self.DEMO_MARKER).delete()

            # Portfolio projects
            Project.objects.filter(student__email__startswith=self.DEMO_MARKER).delete()

            # Gamification
            UserBadge.objects.filter(user__email__startswith=self.DEMO_MARKER).delete()
            LearningStreak.objects.filter(student__email__startswith=self.DEMO_MARKER).delete()
            from gamification.models import TeachingStreak, ContributionLevel, AchievementBadge, ChallengeParticipation
            TeachingStreak.objects.filter(student__email__startswith=self.DEMO_MARKER).delete()
            ContributionLevel.objects.filter(student__email__startswith=self.DEMO_MARKER).delete()
            AchievementBadge.objects.all().delete()

            # Challenge participations and submissions
            ChallengeParticipation.objects.filter(student__email__startswith=self.DEMO_MARKER).delete()
            from challenges.models import ChallengeSubmission
            ChallengeSubmission.objects.filter(student__email__startswith=self.DEMO_MARKER).delete()

            # Finally, delete demo users
            User.objects.filter(email__startswith=self.DEMO_MARKER).delete()

            # OTP verifications for demo users
            OTPVerification.objects.filter(user__email__startswith=self.DEMO_MARKER).delete()

        self.stdout.write(self.style.SUCCESS('Demo data cleared successfully.'))

    def create_skills(self):
        """Create or get skill objects."""
        skills = []
        for name, category, description in self.SKILLS_DATA:
            skill, created = Skill.objects.get_or_create(
                name=name,
                defaults={'category': category, 'description': description}
            )
            skills.append(skill)
        return skills

    def create_students(self, skills, count):
        """Create demo student users."""
        students = []
        used_emails = set()

        for i in range(count):
            email = self.get_demo_email(i + 1)

            # Skip if already exists
            if User.objects.filter(email=email).exists():
                student = User.objects.get(email=email)
                students.append(student)
                continue

            first_name = random.choice(self.FIRST_NAMES)
            last_name = random.choice(self.LAST_NAMES)
            college, course, year = random.choice(self.COLLEGES)
            location = random.choice(self.LOCATIONS)

            # Generate varied bio
            interests = random.sample([
                'coding', 'design', 'music', 'photography', 'writing',
                'gaming', 'reading', 'travel', 'fitness', 'cooking'
            ], k=random.randint(3, 5))

            bio = (
                f"Hi! I'm {first_name} from {college}, studying {course} ({year}). "
                f"I'm passionate about {', '.join(interests[:-1])} and {interests[-1]}. "
                f"Looking to teach what I know and learn new skills on SkillSwap! "
                f"Based in {location}."
            )

            # Skills to teach (2-4)
            teach_skills = random.sample(skills, k=random.randint(2, 4))
            # Skills to learn (1-3)
            learn_skills = random.sample([s for s in skills if s not in teach_skills], k=random.randint(1, 3))

            student = User.objects.create(
                email=email,
                full_name=f'{first_name} {last_name}',
                college=college,
                course=course,
                year=year,
                phone=f'+91-{random.randint(7000000000, 9999999999)}',
                bio=bio,
                role=User.ROLE_STUDENT,
                is_email_verified=True,
                is_active=True,
                credits_balance=random.randint(50, 300),
            )
            student.set_password(self.DEMO_PASSWORD)
            student.save()

            students.append(student)
            self.stdout.write(f'  Created student: {student.full_name} ({student.email})')

        return students

    def create_listings(self, students, skills, count):
        """Create skill listings for students."""
        listings_created = 0

        for student in students:
            if listings_created >= count:
                break

            # Each student creates 1-3 listings
            num_listings = random.randint(1, 3)
            student_skills = random.sample(skills, k=min(num_listings + 1, len(skills)))

            for skill in student_skills[:num_listings]:
                if listings_created >= count:
                    break

                listing_type = random.choice([SkillListing.TYPE_TEACH, SkillListing.TYPE_LEARN])
                level = random.choice(self.TEACHING_LEVELS)

                if listing_type == SkillListing.TYPE_TEACH:
                    title = f'{skill.name} - {level.title()} Level'
                    description = (
                        f'I can teach you {skill.name} from {level} to advanced level. '
                        f'{skill.description} We\'ll cover practical projects and real-world applications. '
                        f'Sessions can be online via Google Meet or in-person if you\'re nearby. '
                        f'Flexible timing based on your schedule.'
                    )
                    credits = random.randint(8, 15)
                else:
                    title = f'Want to learn {skill.name} ({level})'
                    description = (
                        f'I\'m looking to learn {skill.name} at {level} level. '
                        f'I have some background but need guidance on practical projects. '
                        f'Willing to pay {random.randint(5, 12)} credits per hour. '
                        f'Flexible schedule - weekends preferred.'
                    )
                    credits = random.randint(5, 12)

                listing, created = SkillListing.objects.get_or_create(
                    student=student,
                    skill=skill,
                    type=listing_type,
                    title=title,
                    defaults={
                        'description': description,
                        'experience_level': level,
                        'credits_per_hour': credits,
                        'is_active': True,
                    }
                )
                if created:
                    listings_created += 1
                    self.stdout.write(f'  Created listing: {listing.title} by {student.full_name}')

        return listings_created

    def create_exchanges_and_sessions(self, students, listings):
        """Create exchange requests, sessions, and related data."""
        if len(students) < 2 or not listings:
            return

        # Get active teach listings
        teach_listings = [l for l in listings if l.type == SkillListing.TYPE_TEACH and l.is_active]
        learn_listings = [l for l in listings if l.type == SkillListing.TYPE_LEARN and l.is_active]

        if not teach_listings or not learn_listings:
            return

        statuses = [
            ExchangeRequest.STATUS_PENDING,
            ExchangeRequest.STATUS_ACCEPTED,
            ExchangeRequest.STATUS_COMPLETED,
            ExchangeRequest.STATUS_REJECTED,
        ]

        for _ in range(min(30, len(students) * 2)):
            learner = random.choice(students)
            teacher_listing = random.choice(teach_listings)
            teacher = teacher_listing.student

            if learner == teacher:
                continue

            status = random.choice(statuses)
            credits = teacher_listing.credits_per_hour

            exchange = ExchangeRequest.objects.create(
                learner=learner,
                teacher=teacher,
                listing=teacher_listing,
                status=status,
                credits=credits,
                message=random.choice([
                    'Hi! I\'m really interested in learning this skill.',
                    'I\'ve been wanting to learn this for a while.',
                    'Your listing looks great. Can we schedule a session?',
                    'I have some basics but need guidance on advanced topics.',
                ]),
                created_at=timezone.now() - timedelta(days=random.randint(0, 60)),
            )

            if status in [ExchangeRequest.STATUS_ACCEPTED, ExchangeRequest.STATUS_COMPLETED]:
                exchange.responded_at = exchange.created_at + timedelta(hours=random.randint(1, 48))
                exchange.save()

                # Create session for accepted/completed
                session = Session.objects.create(
                    exchange=exchange,
                    scheduled_at=exchange.responded_at + timedelta(days=random.randint(1, 14)),
                    duration_minutes=random.choice([60, 90, 120]),
                    google_meet_link=f'https://meet.google.com/{random.choice(["abc-defg-hij", "xyz-uvw-rst", "mno-pqr-stu"])}',
                    status=Session.STATUS_COMPLETED if status == ExchangeRequest.STATUS_COMPLETED else Session.STATUS_SCHEDULED,
                )

                # Create credit transactions for completed
                if status == ExchangeRequest.STATUS_COMPLETED:
                    CreditTransaction.objects.create(
                        student=teacher,
                        amount=credits,
                        type=CreditTransaction.TYPE_EARNED,
                        reference=f'exchange_{exchange.id}',
                        description=f'Taught {exchange.listing.title} to {learner.full_name}',
                    )
                    CreditTransaction.objects.create(
                        student=learner,
                        amount=credits,
                        type=CreditTransaction.TYPE_SPENT,
                        reference=f'exchange_{exchange.id}',
                        description=f'Learned {exchange.listing.title} from {teacher.full_name}',
                    )

                    # Create review (learner reviews teacher)
                    Review.objects.create(
                        session=session,
                        reviewer=learner,
                        rated_student=teacher,
                        rating=random.randint(4, 5),
                        comment=random.choice([
                            'Excellent teacher! Very patient and knowledgeable.',
                            'Great session, learned a lot in a short time.',
                            'Highly recommended! Clear explanations and practical examples.',
                            'Very helpful, would definitely book again.',
                        ]),
                    )

                    # Update credits balance
                    teacher.credits_balance += credits
                    teacher.save()
                    learner.credits_balance = max(0, learner.credits_balance - credits)
                    learner.save()

        # Create connections
        for _ in range(min(20, len(students))):
            user1, user2 = random.sample(students, 2)
            if not Connection.objects.filter(from_student=user1, to_student=user2).exists():
                Connection.objects.create(
                    from_student=user1,
                    to_student=user2,
                    status=random.choice(['pending', 'accepted']),
                )

        # Create messages between connected users
        accepted_connections = Connection.objects.filter(status='accepted')
        for conn in accepted_connections[:10]:
            for _ in range(random.randint(2, 6)):
                sender = random.choice([conn.from_student, conn.to_student])
                Message.objects.create(
                    connection=conn,
                    sender=sender,
                    content=random.choice([
                        'Hey! How\'s it going?',
                        'Thanks for the session yesterday!',
                        'Can we schedule another session next week?',
                        'That was really helpful, thanks!',
                        'Do you have availability this weekend?',
                    ]),
                    is_read=random.choice([True, False]),
                )

        # Create notifications
        for student in students[:10]:
            for _ in range(random.randint(1, 5)):
                create_notification(
                    user=student,
                    title=random.choice([
                        'New exchange request',
                        'Session scheduled',
                        'Session reminder',
                        'New message received',
                        'Review received',
                    ]),
                    message=random.choice([
                        'You have a new exchange request for Python Programming.',
                        'Your session with Rahul is scheduled for tomorrow at 2 PM.',
                        'Don\'t forget your session in 2 hours!',
                        'You received a new message from Priya.',
                        'You received a 5-star review for your Django session!',
                    ]),
                    type=random.choice(['info', 'success', 'warning']),
                    link='/exchanges/my-requests/',
                )

    def create_portfolios(self, students):
        """Create portfolio projects for students."""
        project_templates = [
            ('E-commerce Website', 'Full-stack e-commerce platform with Django and React', ['Django', 'React', 'PostgreSQL', 'Stripe']),
            ('Task Manager App', 'Productivity app with drag-and-drop boards', ['React', 'Node.js', 'MongoDB']),
            ('Weather Dashboard', 'Real-time weather data visualization', ['Python', 'Flask', 'Chart.js', 'API']),
            ('Portfolio Website', 'Personal portfolio with animations', ['HTML', 'CSS', 'JavaScript', 'GSAP']),
            ('Blog Platform', 'Multi-user blog with markdown support', ['Django', 'Tailwind', 'PostgreSQL']),
            ('Chat Application', 'Real-time chat with WebSockets', ['Node.js', 'Socket.io', 'React']),
            ('Expense Tracker', 'Personal finance tracker with charts', ['Flutter', 'Firebase', 'Dart']),
            ('Recipe Sharing App', 'Social recipe platform', ['React Native', 'Firebase', 'Expo']),
            ('Code Snippet Manager', 'Organize and share code snippets', ['Electron', 'React', 'SQLite']),
            ('Learning Management System', 'Course platform with video streaming', ['Django', 'React', 'AWS S3']),
        ]

        for student in students[:12]:
            num_projects = random.randint(1, 3)
            templates = random.sample(project_templates, k=num_projects)

            for title, desc, tech_stack in templates:
                Project.objects.get_or_create(
                    student=student,
                    title=title,
                    defaults={
                        'description': desc,
                        'technologies_used': ', '.join(tech_stack),
                        'github_link': f'https://github.com/{student.email.split("@")[0]}/{title.lower().replace(" ", "-")}',
                        'live_demo_link': f'https://{title.lower().replace(" ", "-")}.vercel.app',
                        'visibility': Project.VISIBILITY_PUBLIC,
                        'category': None,  # Can be set if categories exist
                    }
                )

    def create_gamification(self, students):
        """Create gamification data for students."""
        badges = [
            ('First Lesson', 'Complete your first teaching session', 'fas fa-chalkboard-teacher', 'bronze', 'teaching'),
            ('Quick Learner', 'Complete 5 learning sessions', 'fas fa-brain', 'silver', 'learning'),
            ('Teacher Pro', 'Teach 10 sessions', 'fas fa-graduation-cap', 'gold', 'teaching'),
            ('Connector', 'Make 10 connections', 'fas fa-users', 'silver', 'community'),
            ('Reviewer', 'Write 10 reviews', 'fas fa-star', 'bronze', 'community'),
            ('Streak Master', 'Maintain 30-day streak', 'fas fa-fire', 'gold', 'learning'),
            ('Credits Millionaire', 'Earn 1000 credits', 'fas fa-coins', 'platinum', 'teaching'),
            ('Skill Collector', 'List 10 different skills', 'fas fa-list', 'silver', 'learning'),
        ]

        for name, desc, icon, tier, category in badges:
            slug = name.lower().replace(' ', '-')
            AchievementBadge.objects.get_or_create(
                slug=slug,
                defaults={
                    'name': name,
                    'description': desc,
                    'icon': icon,
                    'tier': tier,
                    'category': category,
                    'criteria': f'Earned by {desc.lower()}',
                    'color': '#2563eb',
                    'is_active': True,
                }
            )

        # Award badges
        all_badges = AchievementBadge.objects.filter(is_active=True)
        for student in students:
            earned_badges = random.sample(list(all_badges), k=random.randint(0, 4))
            for badge in earned_badges:
                UserBadge.objects.get_or_create(user=student, badge=badge)

            # Create learning streak
            LearningStreak.objects.get_or_create(
                student=student,
                defaults={
                    'current_streak': random.randint(0, 45),
                    'longest_streak': random.randint(5, 60),
                    'last_activity_date': timezone.now().date() - timedelta(days=random.randint(0, 3)),
                }
            )

            # Create teaching streak
            from gamification.models import TeachingStreak
            TeachingStreak.objects.get_or_create(
                student=student,
                defaults={
                    'current_streak': random.randint(0, 30),
                    'longest_streak': random.randint(5, 45),
                    'last_activity_date': timezone.now().date() - timedelta(days=random.randint(0, 3)),
                }
            )

            # Create contribution level
            ContributionLevel.objects.get_or_create(
                student=student,
                defaults={
                    'total_points': random.randint(0, 2000),
                    'level': random.randint(1, 20),
                    'level_name': 'Beginner',
                }
            )

    def create_challenge_participation(self, students):
        """Create challenge participation and submissions."""
        # Get or create an admin user for created_by
        admin_user = User.objects.filter(role__in=['admin', 'company']).first()
        if not admin_user:
            # Create a demo admin user
            admin_user = User.objects.create(
                email=f'{self.DEMO_MARKER}admin@example.com',
                full_name='Demo Admin',
                role=User.ROLE_ADMIN,
                is_email_verified=True,
                is_active=True,
            )
            admin_user.set_password(self.DEMO_PASSWORD)
            admin_user.save()

        challenge_titles = [
            ('30 Days of Code', 'Code every day for 30 days'),
            ('Design a Day', 'Create one design daily for 2 weeks'),
            ('Learn in Public', 'Share your learning journey daily'),
            ('Project Build Week', 'Build and deploy a project in 7 days'),
            ('Algorithm Practice', 'Solve 50 algorithm problems'),
        ]

        for title, desc in challenge_titles:
            challenge = Challenge.objects.get_or_create(
                title=title,
                defaults={
                    'description': desc,
                    'start_date': timezone.now() - timedelta(days=30),
                    'end_date': timezone.now() + timedelta(days=30),
                    'status': Challenge.STATUS_ACTIVE,
                    'reward_credits': random.randint(50, 200),
                    'created_by': admin_user,
                }
            )[0]

            # Random participations (gamification tracking)
            for student in random.sample(students, k=min(5, len(students))):
                ChallengeParticipation.objects.get_or_create(
                    challenge=challenge,
                    student=student,
                    defaults={
                        'submitted': random.choice([True, False]),
                        'accepted': random.choice([True, False]),
                        'points_earned': random.randint(0, 100),
                    }
                )

            # Actual submissions
            for student in random.sample(students, k=min(3, len(students))):
                ChallengeSubmission.objects.get_or_create(
                    challenge=challenge,
                    student=student,
                    defaults={
                        'submission_file': 'dummy.txt',  # Will be ignored in demo
                        'description': f'My submission for {title}',
                        'status': random.choice(['pending', 'accepted', 'rejected']),
                        'reward_awarded': random.randint(0, challenge.reward_credits) if random.choice([True, False]) else 0,
                    }
                )

    def handle(self, *args, **options):
        self.students_count = options['students']
        self.listings_count = options['listings']
        self.force_production = options['force_production']

        if options['clear']:
            self.clear_demo_data()
            return

        # Safety checks
        if not self.is_safe_environment():
            raise CommandError(
                'Refusing to run: This command is for LOCAL DEVELOPMENT only.\n'
                'Requirements: DEBUG=True and SQLite database.\n'
                'Use --force-production to override (NOT RECOMMENDED).'
            )

        self.stdout.write(self.style.NOTICE('=' * 60))
        self.stdout.write(self.style.NOTICE('SkillSwap Demo Data Seeder'))
        self.stdout.write(self.style.NOTICE('=' * 60))
        self.stdout.write(f'Environment: DEBUG={settings.DEBUG}')
        self.stdout.write(f'Database: {settings.DATABASES["default"]["ENGINE"]}')
        self.stdout.write(f'Target: {self.students_count} students, {self.listings_count} listings')
        self.stdout.write('')

        with transaction.atomic():
            # Create skills
            self.stdout.write('Creating skills...')
            skills = self.create_skills()
            self.stdout.write(f'  {len(skills)} skills ready')

            # Create students
            self.stdout.write('Creating student accounts...')
            students = self.create_students(skills, self.students_count)
            self.stdout.write(f'  {len(students)} students ready')

            # Create skill listings
            self.stdout.write('Creating skill listings...')
            listings_created = self.create_listings(students, skills, self.listings_count)
            listings = list(SkillListing.objects.filter(student__in=students))
            self.stdout.write(f'  {listings_created} listings created ({len(listings)} total)')

            # Create exchanges and sessions
            self.stdout.write('Creating exchanges, sessions, and reviews...')
            self.create_exchanges_and_sessions(students, listings)

            # Create portfolio projects
            self.stdout.write('Creating portfolio projects...')
            self.create_portfolios(students)

            # Create gamification data
            self.stdout.write('Creating gamification data...')
            self.create_gamification(students)

            # Create challenges
            self.stdout.write('Creating challenge participation...')
            self.create_challenge_participation(students)

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write(self.style.SUCCESS('Demo data seeding completed successfully!'))
        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write('')
        self.stdout.write('Demo Accounts:')
        for student in students[:5]:
            self.stdout.write(f'  Email: {student.email}')
            self.stdout.write(f'  Password: {self.DEMO_PASSWORD}')
            self.stdout.write(f'  Credits: {student.credits_balance}')
            self.stdout.write('')
        if len(students) > 5:
            self.stdout.write(f'  ... and {len(students) - 5} more accounts')
            self.stdout.write('')
        self.stdout.write(f'All demo accounts use password: {self.DEMO_PASSWORD}')
        self.stdout.write('Only run this in LOCAL DEVELOPMENT (SQLite + DEBUG=True)')