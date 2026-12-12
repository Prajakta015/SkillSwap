# SkillSwap

A student skill-exchange platform where students teach skills to one another without spending money. Students earn platform credits by teaching and use those credits to learn from others.

## Tech Stack

- **Backend:** Python + Django 6.1
- **Frontend:** HTML, CSS, JavaScript + Bootstrap 5
- **Database:** SQLite (development), migratable to PostgreSQL
- **Styling:** Bootstrap 5, Font Awesome

## Project Structure

```
skillswap/
├── manage.py
├── requirements.txt
├── .env.example
├── skillswap/          # Django project config
├── accounts/           # Custom User, OTP verification, profiles, auth
├── templates/          # Shared HTML templates
├── static/             # CSS, JS
├── media/              # User uploads (avatars, etc.)
└── db.sqlite3
```

## Phase 1 — Complete ✅

- Custom email-based `User` model (no username)
- Student registration with email OTP verification
- Login with OTP verification for unverified users
- Student profile (college, course, year, phone, bio, avatar)
- Credits balance tracking
- Admin dashboard for user management
- Responsive Bootstrap UI (blue-grey & white palette)

## Getting Started

### 1. Create and activate a virtual environment

```bash
python -m venv venv
.\venv\Scripts\activate        # Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up environment variables

```bash
copy .env.example .env   # Windows
# then edit .env as needed
```

### 4. Run migrations

```bash
python manage.py migrate
```

### 5. Create a superuser (optional)

```bash
python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
User.objects.create_superuser(email='admin@skillswap.local', password='admin123')
"
```

Or use the created superuser: `admin@skillswap.local` / `admin123`

### 6. Run the development server

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/` in your browser.

### OTP Emails in Development

The console email backend is configured by default, so OTP codes are printed to the terminal running the server instead of being sent by email. Check your server console for the 6-digit verification code.

## Phase 2 — Complete ✅

- `Skill` model (name, category, description, verified flag)
- `SkillListing` model — teach or learn a skill, with title, description, experience level, credits/hour, active flag
- `SkillVerification` model — evidence-based skill verification (pending/verified/rejected)
- Skill marketplace with search, skill/type/level filters, and pagination
- Create, edit, delete your own skill listings
- Submit skill verification with evidence file upload
- View your own verifications and their status
- Admin management for skills, listings, and verifications

## Phase 3 — Complete ✅

- `ExchangeRequest` model — learner → teacher exchange requests (pending/accepted/rejected/completed/cancelled)
- `Session` model — scheduled sessions with Google Meet link integration
- `CreditTransaction` model — credit earned/spent history
- Send exchange requests (credits reserved on request)
- Accept/reject received requests (credits refunded on rejection)
- Schedule sessions for accepted exchanges
- View your sessions and credit history
- Admin management for exchanges, sessions, and credit transactions

## Phase 4 — Complete ✅

- `Review` model — 1-5 star rating + comment after a completed session, linked to a Session
- `Connection` model — student-to-student connection requests (pending/accepted/blocked)
- `Message` model — direct messages within an accepted connection
- Leave a review for a completed session (1-5 stars + comment)
- View reviews given and received, with average rating
- View public student profiles with ratings and active listings
- Send connection requests to other students
- Accept/reject connection requests
- View and manage all your connections
- Conversation list with unread counts
- Real-time-feeling messaging within a connection
- Browse all students to connect with
- Admin management for reviews, connections, and messages

## Phase 5 — Complete ✅

- `Complaint` model — report another student (harassment, scam, inappropriate content, fake profile, payment issue, other)
- `ComplaintEvidence` model — screenshot/document file uploads attached to complaints
- Submit complaints with optional multiple evidence files
- View your own reported complaints (status tracking)
- View complaints filed against you
- Admin complaint moderation dashboard — list all complaints with status/category filtering
- Admin complaint detail — respond, mark as reviewed/resolved/rejected, view evidence files
- Admin inline management of complaint evidence files
- Full Django admin for complaints and evidence

## Phase 6 — Complete ✅

- `Company` model — company accounts (name, description, website, industry, location, verified flag)
- `Shortlist` model — companies shortlist verified students with notes
- Company profile creation/management
- Company dashboard showing shortlisted students
- Browse verified students with search
- Shortlist/unshortlist students
- Admin company management
- `Challenge` model — challenges/bug bounties with credit rewards, start/end dates, status
- `ChallengeSubmission` model — student submissions with file uploads, review status, reward awarded
- Public challenge list (active only for non-staff)
- Challenge detail with submission form
- Create/edit challenges (admin/company only)
- Submit to challenges (students only)
- Review submissions — accept (award credits) or reject (admin only)
- My submissions page for students
- Full Django admin for companies, shortlists, challenges, submissions

## Phase 7 — Complete ✅

- `Notification` model — notifications with type (info/success/warning/error), link, read status
- Notification list page with pagination and unread count
- Mark individual notifications as read
- Mark all notifications as read
- Unread notification count API (AJAX)
- Notification bell in navbar with unread badge
- Context processor injects unread count into all templates
- Student dashboard — credits, listings, pending requests, completed sessions, recent notifications, recent credit activity, quick actions
- Admin dashboard — platform stats (students, companies, listings, exchanges, sessions, complaints, connections, messages, challenges, credits earned), recent complaints, recent registrations, quick actions
- Admin access restricted to admin/superuser roles

## Next Steps (Recommended)

- Write automated tests (Django TestCase) for each app
- Add email SMTP configuration for production OTP delivery
- Add Google Meet API integration for real meeting links (currently manual link entry)
- Deploy to production with PostgreSQL, WhiteNoise for static files, and a WSGI server (Gunicorn)
- Add password reset flow
- Add profile picture validation and image optimization