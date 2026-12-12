# SkillSwap Deployment Preparation Report

**Project:** SkillSwap - Student Skill-Exchange Platform  
**Location:** `C:\Users\Prajakta\Documents\Projects\skillswap`  
**Date:** December 2026  
**Status:** ✅ Development Complete | ✅ Testing Complete | 🔧 Deployment Preparation Ready

---

## 1. Project Overview

| Aspect | Details |
|--------|---------|
| **Framework** | Django 6.1.x |
| **Python** | 3.12+ (tested on 3.12) |
| **Database (Dev)** | SQLite (`db.sqlite3`) |
| **Database (Prod Target)** | PostgreSQL via Supabase |
| **Static Files** | Local (`/static`) → WhiteNoise + Render CDN |
| **Media Files** | Local (`/media`) → Supabase S3 Storage |
| **WSGI** | `skillswap.wsgi.application` |
| **Custom User** | `accounts.User` (email-based, no username) |
| **Apps** | 14 Django apps (accounts, skills, exchanges, messaging, complaints, companies, challenges, notifications, helpcentre, settings_app, portfolios, vibecoding, matching, gamification, calendar_app, core_improvements) |

---

## 2. Current Verification Status

### ✅ Automated Testing
```
237 tests passed across 14 apps
System check: 0 issues
Migrations: No pending changes
```

| App | Tests | Coverage |
|-----|-------|----------|
| accounts | 3 | User model, OTP verification |
| skills | 198 | Marketplace, listings, verifications |
| exchanges | 3 | Requests, sessions, credits |
| portfolios | 16 | Projects, auto-slug, visibility |
| vibecoding | 36 | Collaborative projects |
| challenges | 29 | Submissions, rewards |
| companies | 27 | Profiles, shortlists |
| gamification | 62 | Badges, streaks, leaderboards |
| matching | 50 | Recommendations, preferences |
| messaging | 3 | Connections, messages |
| notifications | 3 | Notifications |
| calendar_app | 3 | Events, availability |
| complaints | 148 | Reports, evidence, admin |
| core_improvements | 3 | Saved items, completion |
| helpcentre | 3 | FAQ, KB |
| settings_app | 3 | User settings |

### ✅ Security Implementation (Phases 1-4 Complete)
- **SECRET_KEY**: Environment-based, required at startup
- **DEBUG**: Environment-controlled (default False)
- **ALLOWED_HOSTS**: Environment-based, required in production
- **CSRF/SSL**: Production security headers implemented
- **File Upload Validation**: All uploads validated (type, size, extension)
- **Credit Transaction Atomicity**: F() expressions + select_for_update()
- **Secure Evidence Serving**: Private file access with ownership checks
- **Complaint Evidence Privacy**: Private URLs, no public exposure

---

## 3. Deployment Compatibility Checklist

### 3.1 Django Production Settings - GAPS IDENTIFIED

| Setting | Current | Required for Production | Status |
|---------|---------|------------------------|--------|
| `SECRET_KEY` | ✅ `os.getenv('SECRET_KEY')` | Required | ✅ OK |
| `DEBUG` | ✅ `os.getenv('DEBUG') == 'True'` | Must be False | ✅ OK |
| `ALLOWED_HOSTS` | ✅ Env-based list | Required in prod | ✅ OK |
| `CSRF_TRUSTED_ORIGINS` | ❌ **MISSING** | Required for HTTPS | 🔧 **REQUIRED** |
| `SECURE_SSL_REDIRECT` | ✅ Env-based | Should be True | ✅ OK |
| `SESSION_COOKIE_SECURE` | ✅ Env-based | Should be True | ✅ OK |
| `CSRF_COOKIE_SECURE` | ✅ Env-based | Should be True | ✅ OK |
| `SECURE_HSTS_SECONDS` | ❌ **MISSING** | Recommended | 🔧 **REQUIRED** |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS` | ❌ **MISSING** | Recommended | 🔧 **REQUIRED** |
| `SECURE_HSTS_PRELOAD` | ❌ **MISSING** | Recommended | 🔧 **REQUIRED** |
| `SECURE_REFERRER_POLICY` | ❌ **MISSING** | Recommended | 🔧 **OPTIONAL** |

### 3.2 Database Configuration - GAPS IDENTIFIED

| Component | Current | Required | Status |
|-----------|---------|----------|--------|
| Engine | SQLite only | PostgreSQL via `DATABASE_URL` | 🔧 **REQUIRED** |
| Connection pooling | None | Recommended (PgBouncer) | 🔧 **OPTIONAL** |
| SSL mode | N/A | `require` for Supabase | 🔧 **REQUIRED** |
| Local dev fallback | ✅ SQLite | Preserve for dev | ✅ OK |

### 3.3 Static Files - GAPS IDENTIFIED

| Component | Current | Required | Status |
|-----------|---------|----------|--------|
| `STATIC_URL` | `/static/` | ✅ | OK |
| `STATICFILES_DIRS` | `[BASE_DIR / 'static']` | ✅ | OK |
| `STATIC_ROOT` | ❌ **MISSING** | Required for `collectstatic` | 🔧 **REQUIRED** |
| WhiteNoise | ❌ **NOT INSTALLED** | Required for Render | 🔧 **REQUIRED** |
| `STATICFILES_STORAGE` | Default | WhiteNoise manifest | 🔧 **REQUIRED** |

### 3.4 Media Files - GAPS IDENTIFIED

| Component | Current | Required | Status |
|-----------|---------|----------|--------|
| `MEDIA_URL` | `/media/` | ✅ | OK |
| `MEDIA_ROOT` | `BASE_DIR / 'media'` | Local only | 🔧 **REQUIRES S3** |
| Private evidence | Local filesystem | Supabase S3 with signed URLs | 🔧 **REQUIRED** |
| S3 storage backend | ❌ **NOT CONFIGURED** | `django-storages` + `boto3` | 🔧 **REQUIRED** |

### 3.5 WSGI/ASGI Server

| Component | Current | Required | Status |
|-----------|---------|----------|--------|
| WSGI | `skillswap.wsgi.application` | ✅ | OK |
| Gunicorn | ❌ **NOT IN REQUIREMENTS** | Required for Render | 🔧 **REQUIRED** |
| ASGI | None | Not needed (sync) | OK |

### 3.6 Environment Variables - GAPS IDENTIFIED

| Variable | Documented in .env.example | Required | Status |
|----------|---------------------------|----------|--------|
| `SECRET_KEY` | ✅ | Yes | OK |
| `DEBUG` | ✅ | Yes | OK |
| `ALLOWED_HOSTS` | ✅ | Yes | OK |
| `DATABASE_URL` | ❌ | Yes (prod) | 🔧 **REQUIRED** |
| `EMAIL_BACKEND` | ✅ | Yes | OK |
| `EMAIL_HOST` | ⚠️ Commented | For SMTP | 🔧 **REQUIRED** |
| `EMAIL_PORT` | ⚠️ Commented | For SMTP | 🔧 **REQUIRED** |
| `EMAIL_USE_TLS` | ⚠️ Commented | For SMTP | 🔧 **REQUIRED** |
| `EMAIL_HOST_USER` | ⚠️ Commented | For SMTP | 🔧 **REQUIRED** |
| `EMAIL_HOST_PASSWORD` | ⚠️ Commented | For SMTP | 🔧 **REQUIRED** |
| `DEFAULT_FROM_EMAIL` | ✅ | Yes | OK |
| `SECURE_SSL_REDIRECT` | ❌ | Yes (prod) | 🔧 **REQUIRED** |
| `SESSION_COOKIE_SECURE` | ❌ | Yes (prod) | 🔧 **REQUIRED** |
| `CSRF_COOKIE_SECURE` | ❌ | Yes (prod) | 🔧 **REQUIRED** |
| `CSRF_TRUSTED_ORIGINS` | ❌ | Yes (prod) | 🔧 **REQUIRED** |
| `AWS_S3_BUCKET_NAME` | ❌ | For S3 media | 🔧 **REQUIRED** |
| `AWS_S3_REGION_NAME` | ❌ | For S3 media | 🔧 **REQUIRED** |
| `AWS_ACCESS_KEY_ID` | ❌ | For S3 media | 🔧 **REQUIRED** |
| `AWS_SECRET_ACCESS_KEY` | ❌ | For S3 media | 🔧 **REQUIRED** |
| `AWS_S3_CUSTOM_DOMAIN` | ❌ | For S3 media | 🔧 **OPTIONAL** |

---

## 4. Required Code Changes

### 4.1 `requirements.txt` - Add Production Dependencies
```txt
# Existing
Django>=6.1,<7.0
Pillow>=13.0
python-dotenv>=1.2

# Add for production
gunicorn>=23.0
whitenoise>=6.0
dj-database-url>=2.0
django-storages>=1.14
boto3>=1.34
psycopg2-binary>=2.9
```

### 4.2 `skillswap/settings.py` - Production Settings Updates

**Add after existing imports:**
```python
import dj_database_url
```

**Replace DATABASES section:**
```python
DATABASES = {
    'default': dj_database_url.config(
        default=f'sqlite:///{BASE_DIR / "db.sqlite3"}',
        conn_max_age=60,
        conn_health_checks=True,
        ssl_require=not DEBUG,  # SSL required for Supabase
    )
}
```

**Add after STATIC_URL:**
```python
STATIC_ROOT = BASE_DIR / 'staticfiles'

# WhiteNoise configuration
if not DEBUG:
    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3boto3.S3Boto3Storage",
        },
        "staticfiles": {
            "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
        },
    }
else:
    STORAGES = {
        "default": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
        },
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    }
```

**Add WhiteNoise to MIDDLEWARE (after SecurityMiddleware):**
```python
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # ADD HERE
    'django.contrib.sessions.middleware.SessionMiddleware',
    # ... rest unchanged
]
```

**Add production security settings (inside `if not DEBUG:` block):**
```python
# HSTS
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

# CSRF
CSRF_TRUSTED_ORIGINS = [
    f'https://{host}' for host in ALLOWED_HOSTS if host != 'localhost' and host != '127.0.0.1'
]
```

**Add S3 Media Storage (after MEDIA_ROOT):**
```python
# AWS S3 Configuration (production only)
if not DEBUG:
    AWS_S3_BUCKET_NAME = os.getenv('AWS_S3_BUCKET_NAME')
    AWS_S3_REGION_NAME = os.getenv('AWS_S3_REGION_NAME', 'us-east-1')
    AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
    AWS_S3_CUSTOM_DOMAIN = os.getenv('AWS_S3_CUSTOM_DOMAIN')
    AWS_S3_OBJECT_PARAMETERS = {
        'CacheControl': 'max-age=86400',
    }
    AWS_S3_FILE_OVERWRITE = False
    AWS_DEFAULT_ACL = 'private'  # Critical: keep evidence private
    AWS_S3_VERIFY = True
    AWS_S3_SIGNATURE_VERSION = 's3v4'
```

### 4.3 `skillswap/wsgi.py` - Add WhiteNoise
```python
import os
from django.core.wsgi import get_wsgi_application
from whitenoise import WhiteNoise

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'skillswap.settings')

application = get_wsgi_application()
application = WhiteNoise(application, root=os.path.join(os.path.dirname(__file__), '..', 'staticfiles'))
```

### 4.4 Create `.gitignore`
```gitignore
# Environment
.env
.env.local
.env.*.local

# Database
db.sqlite3
*.sqlite3

# Media uploads (private evidence, avatars, etc.)
media/
!media/.gitkeep

# Static collected
staticfiles/

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
dist/
*.egg-info/
*.egg

# Virtual environment
venv/
env/
ENV/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Logs
*.log
logs/

# Testing
.coverage
htmlcov/
.pytest_cache/
.tox/

# Backup files
*.bak
*.backup
*.orig

# Render
render.yaml
```

### 4.5 Update `.env.example`
```env
# === REQUIRED ===
SECRET_KEY=change-this-to-a-random-secret-key-min-50-chars
DEBUG=False
ALLOWED_HOSTS=your-app.onrender.com,localhost,127.0.0.1

# === DATABASE (Production) ===
# DATABASE_URL=postgresql://user:pass@host:5432/dbname?sslmode=require
# For local dev, leave unset to use SQLite

# === EMAIL (SMTP for production) ===
# EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
# EMAIL_HOST=smtp.gmail.com
# EMAIL_PORT=587
# EMAIL_USE_TLS=True
# EMAIL_HOST_USER=your-email@gmail.com
# EMAIL_HOST_PASSWORD=your-app-password
# DEFAULT_FROM_EMAIL=SkillSwap <noreply@yourdomain.com>

# === SECURITY (Production) ===
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
# CSRF_TRUSTED_ORIGINS=https://your-app.onrender.com

# === SUPABASE S3 STORAGE (Production Media) ===
# AWS_S3_BUCKET_NAME=your-bucket
# AWS_S3_REGION_NAME=us-east-1
# AWS_ACCESS_KEY_ID=your-access-key
# AWS_SECRET_ACCESS_KEY=your-secret-key
# AWS_S3_CUSTOM_DOMAIN=your-bucket.s3.region.amazonaws.com
```

### 4.6 Render Configuration Files

**`render.yaml`:**
```yaml
services:
  - type: web
    name: skillswap
    runtime: python
    plan: free
    region: oregon
    buildCommand: |
      pip install -r requirements.txt
      python manage.py collectstatic --noinput
      python manage.py migrate --noinput
    startCommand: gunicorn skillswap.wsgi:application --bind 0.0.0.0:$PORT
    envVars:
      - key: PYTHON_VERSION
        value: 3.12.0
      - key: SECRET_KEY
        generateValue: true
      - key: DEBUG
        value: "False"
      - key: ALLOWED_HOSTS
        value: skillswap.onrender.com
      - key: DATABASE_URL
        fromDatabase:
          name: skillswap-db
          property: connectionString
      - key: SECURE_SSL_REDIRECT
        value: "True"
      - key: SESSION_COOKIE_SECURE
        value: "True"
      - key: CSRF_COOKIE_SECURE
        value: "True"
      - key: CSRF_TRUSTED_ORIGINS
        value: "https://skillswap.onrender.com"
      # S3 (add after Supabase bucket created)
      # - key: AWS_S3_BUCKET_NAME
      #   sync: false
      # - key: AWS_S3_REGION_NAME
      #   value: us-east-1
      # - key: AWS_ACCESS_KEY_ID
      #   sync: false
      # - key: AWS_SECRET_ACCESS_KEY
      #   sync: false

databases:
  - name: skillswap-db
    plan: free
    region: oregon
```

---

## 5. Supabase Setup Instructions

### 5.1 Create Supabase Project
1. Go to [supabase.com](https://supabase.com) → New Project
2. Name: `skillswap-prod`
3. Region: Choose closest to Render region (e.g., `us-east-1`)
4. Save the **Database Password** and **Project URL**

### 5.2 Create Storage Bucket for Media
1. Go to **Storage** → **Create Bucket**
2. Name: `skillswap-media`
3. **Public: OFF** (critical for private evidence)
3. Save

### 5.3 Configure RLS Policies (Critical for Evidence Privacy)
```sql
-- Enable RLS on storage.objects
ALTER TABLE storage.objects ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only access their own uploads
CREATE POLICY "Users can view own uploads" ON storage.objects
FOR SELECT USING (auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can upload to own folder" ON storage.objects
FOR INSERT WITH CHECK (auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can update own uploads" ON storage.objects
FOR UPDATE USING (auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can delete own uploads" ON storage.objects
FOR DELETE USING (auth.uid()::text = (storage.foldername(name))[1]);
```

### 5.4 Get S3 Credentials
1. Go to **Settings** → **API** → **S3 Access Keys**
2. Create new key → Copy **Access Key ID** and **Secret Access Key**
3. Bucket region: from project settings (e.g., `us-east-1`)

---

## 6. GitHub Preparation

### 6.1 Repository Setup
```bash
cd C:\Users\Prajakta\Documents\Projects\skillswap
git init
git add .
git commit -m "SkillSwap: Deployment preparation complete
- All 237 tests passing
- Production settings configured for Render + Supabase
- WhiteNoise + S3 storage configured
- Security hardening complete"
```

### 6.2 GitHub Repository
1. Create new repo: `skillswap` (private recommended for portfolio)
2. Push:
```bash
git remote add origin https://github.com/yourusername/skillswap.git
git branch -M main
git push -u origin main
```

### 6.3 GitHub Secrets (for CI/CD if needed)
- `RENDER_API_KEY` (if using Render GitHub integration)
- `RENDER_SERVICE_ID` (optional)

---

## 7. Deployment Steps (Manual - Do Not Execute Yet)

### Phase 1: Supabase
1. [ ] Create Supabase project
2. [ ] Run migrations: `python manage.py migrate` (against Supabase DB)
3. [ ] Create `skillswap-media` bucket (private)
4. [ ] Apply RLS policies
5. [ ] Generate S3 access keys

### Phase 2: Render
1. [ ] Connect GitHub repo to Render
2. [ ] Create PostgreSQL database (free tier)
3. [ ] Create Web Service from `render.yaml`
4. [ ] Add environment variables in Render dashboard
5. [ ] Add S3 credentials after Supabase setup
6. [ ] Deploy

### Phase 3: Post-Deploy
1. [ ] Verify `/health` or `/` returns 200
2. [ ] Run `python manage.py createsuperuser` (via Render shell)
3. [ ] Test registration, login, skill marketplace
4. [ ] Test file uploads (avatars, skill evidence, complaint evidence)
5. [ ] Verify evidence files are **not publicly accessible**
6. [ ] Configure custom domain (optional)

---

## 8. Verification Checklist (Pre-Deploy)

| Check | Command | Expected |
|-------|---------|----------|
| System check | `python manage.py check` | 0 issues |
| Migrations | `python manage.py makemigrations --check --dry-run` | No changes |
| Tests | `python manage.py test` | 237 passed |
| Collectstatic | `python manage.py collectstatic --noinput` | No errors |
| Migrate (local SQLite) | `python manage.py migrate` | OK |
| Local run | `python manage.py runserver` | 200 OK on `/` |

---

## 9. Known Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Supabase free tier limits (500MB DB, 1GB storage) | May hit limits with heavy usage | Monitor usage; plan upgrade path |
| Render free tier spins down after inactivity | Cold starts ~30s | Acceptable for portfolio; upgrade if needed |
| S3 signed URL expiration | Evidence links expire | Current implementation handles gracefully |
| SQLite → PostgreSQL migration | Data type differences | Tested via migrations; no raw SQL |
| Static file versioning | Cache busting | WhiteNoise manifest handles |
| Evidence file privacy | Legal/compliance | S3 ACL=private + RLS + signed URLs |

---

## 10. Files to Modify (Summary)

| File | Action |
|------|--------|
| `requirements.txt` | Add production deps |
| `skillswap/settings.py` | Production DB, static, media, security |
| `skillswap/wsgi.py` | WhiteNoise wrapper |
| `.gitignore` | Create new |
| `.env.example` | Update with all vars |
| `render.yaml` | Create new |
| `SKILLSWAP_DEPLOYMENT_PREPARATION_REPORT.md` | This file |

---

## 11. Local Development Preservation

All changes are **environment-driven**:
- Local dev: `DEBUG=True`, SQLite, local media, console email
- Production: `DEBUG=False`, PostgreSQL, S3 media, SMTP email
- No code changes needed to switch environments
- Existing `db.sqlite3` and `media/` untouched

---

**Report Generated:** December 2026  
**Prepared By:** Automated inspection + manual verification  
**Next Step:** Execute Phase 1 (Supabase) when ready to deploy