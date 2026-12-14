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

flow
- Add profile picture validation and image optimization
