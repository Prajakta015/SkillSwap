# SkillSwap Deployment Guide

This guide covers deploying SkillSwap to production using **Render** (web service) and **Supabase** (PostgreSQL database + S3-compatible storage).

---

## Prerequisites

- GitHub account with the SkillSwap repository
- Render account (free tier available)
- Supabase account (free tier available)
- Domain name (optional, but recommended for production)

---

## Phase 1: Supabase Setup (PostgreSQL Database + S3 Storage)

### 1. Create Supabase Project
1. Go to [supabase.com](https://supabase.com) and create a new project
2. Choose a region close to your users (e.g., `us-east-1` for US East)
3. Save the **Database Password** - you'll need it for `DATABASE_URL`
4. Note the **Project URL** and **API Keys** (Settings → API)
5. **Enable PostgreSQL** - Supabase provides a managed PostgreSQL database automatically

### 2. Get PostgreSQL Connection String
1. Go to **Settings → Database** in Supabase dashboard
2. Copy the **Connection String** (URI format) - this will be your `DATABASE_URL`
3. Format: `postgresql://postgres:[password]@db.[project-ref].supabase.co:5432/postgres?sslmode=require`

### 3. Create Storage Bucket for Media Files
1. Go to **Storage** in Supabase dashboard
2. Create a new bucket named `skillswap-media`
3. **Set bucket to Private** (critical for evidence files)
4. **Configure RLS Policies** (Storage → Policies):
   ```sql
   -- Allow users to upload to their own folder
   CREATE POLICY "Users can upload own files" ON storage.objects
   FOR INSERT WITH CHECK (auth.uid()::text = (storage.foldername(name))[1]);

   -- Allow users to view their own files
   CREATE POLICY "Users can view own files" ON storage.objects
   FOR SELECT USING (auth.uid()::text = (storage.foldername(name))[1]);

   -- Allow users to delete their own files
   CREATE POLICY "Users can delete own files" ON storage.objects
   FOR DELETE USING (auth.uid()::text = (storage.foldername(name))[1]);
   ```

### 4. Get S3 Credentials
1. Go to **Settings → API** in Supabase
2. Scroll to **S3 Access Keys**
3. Generate new access key
4. Save: **Access Key ID**, **Secret Access Key**, **Region** (e.g., `us-east-1`)

---

## Phase 2: Render Setup

### 1. Connect Repository
1. Go to [dashboard.render.com](https://dashboard.render.com)
2. Click **New +** → **Web Service**
3. Connect your GitHub repository
4. Configure:
   - **Name**: `skillswap`
   - **Runtime**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate --noinput`
   - **Start Command**: `gunicorn skillswap.wsgi:application --bind 0.0.0.0:$PORT --workers 3 --timeout 120`
   - **Plan**: Free (or Starter for production)

### 2. Configure Environment Variables
In the Web Service settings, add these environment variables:

| Key | Value | Notes |
|-----|-------|-------|
| `SECRET_KEY` | (auto-generated) | Click "Generate" in Render |
| `DEBUG` | `False` | |
| `ALLOWED_HOSTS` | `your-app.onrender.com,yourdomain.com` | Your Render URL + custom domain |
| `DATABASE_URL` | (from Supabase) | PostgreSQL connection string from Supabase |
| `SECURE_SSL_REDIRECT` | `True` | |
| `SESSION_COOKIE_SECURE` | `True` | |
| `CSRF_COOKIE_SECURE` | `True` | |
| `CSRF_TRUSTED_ORIGINS` | `https://your-app.onrender.com,https://yourdomain.com` | |
| `AWS_S3_BUCKET_NAME` | `skillswap-media` | From Supabase |
| `AWS_S3_REGION_NAME` | `us-east-1` | Or your Supabase region |
| `AWS_ACCESS_KEY_ID` | (from Supabase) | S3 Access Key ID |
| `AWS_SECRET_ACCESS_KEY` | (from Supabase) | S3 Secret Access Key |
| `AWS_S3_CUSTOM_DOMAIN` | `your-bucket.s3.region.amazonaws.com` | Optional |

### 3. Deploy
1. Render will auto-detect the `render.yaml` and deploy
2. Watch build logs for:
   - `pip install -r requirements.txt` ✓
   - `python manage.py collectstatic --noinput` ✓
   - `python manage.py migrate --noinput` ✓
   - `gunicorn skillswap.wsgi:application` ✓

---

## Phase 3: Deploy

### 1. Push to GitHub
```bash
git init
git add .
git commit -m "Production ready: security, static files, S3 storage, PostgreSQL config"
git branch -M main
git remote add origin https://github.com/yourusername/skillswap.git
git push -u origin main
```

### 2. Deploy on Render
1. Render will auto-detect the `render.yaml` and deploy
2. Watch build logs for:
   - `pip install -r requirements.txt` ✓
   - `python manage.py collectstatic --noinput` ✓
   - `python manage.py migrate --noinput` ✓
   - `gunicorn skillswap.wsgi:application` ✓

### 3. Post-Deploy Verification
1. Visit `https://your-app.onrender.com` - should load homepage
2. Test registration → check email console for OTP
3. Test login, skill listing, exchange request
4. Test file upload (skill evidence, complaint evidence)
5. Verify files are uploaded to Supabase Storage (private)
6. Test secure file serving (evidence URLs should be signed, short-lived)

---

## Local Development vs Production

| Setting | Local (SQLite) | Production (Render + Supabase) |
|---------|---------------|---------------------|
| `DEBUG` | `True` | `False` |
| `DATABASE_URL` | `sqlite:///db.sqlite3` | `postgresql://...` (Supabase) |
| `DEBUG` | `True` | `False` |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | `your-app.onrender.com,yourdomain.com` |
| `CSRF_TRUSTED_ORIGINS` | Not needed | `https://your-app.onrender.com` |
| `SECURE_SSL_REDIRECT` | `False` | `True` |
| `SESSION_COOKIE_SECURE` | `False` | `True` |
| `CSRF_COOKIE_SECURE` | `False` | `True` |
| `SECURE_SSL_REDIRECT` | `False` | `True` |
| `STATIC_ROOT` | Not used | `staticfiles/` (WhiteNoise) |
| `DEFAULT_FILE_STORAGE` | Local filesystem | `storages.backends.s3boto3.S3Boto3Storage` |
| `MEDIA_ROOT` | `BASE_DIR/media` | Not used (S3) |

---

## Post-Deployment Checklist

- [ ] Homepage loads at `https://your-app.onrender.com`
- [ ] User registration works (OTP email sent to console/email)
- [ ] Login/logout works
- [ ] Skill marketplace loads with listings
- [ ] Create skill listing (teach/learn)
- [ ] Submit skill verification with file upload
- [ ] Create exchange request
- [ ] Schedule session
- [ ] Submit complaint with evidence
- [ ] Verify evidence files are **private** in Supabase Storage
- [ ] Test secure evidence serving (signed URLs, access control)
- [ ] Test challenge creation and submission
- [ ] Test portfolio project creation
- [ ] Test gamification (badges, streaks, leaderboard)
- [ ] Test matching recommendations

---

## Troubleshooting

### Build Fails: `collectstatic` fails
- Ensure `whitenoise` is in `requirements.txt`
- Check `STATIC_ROOT = BASE_DIR / 'staticfiles'` in settings
- Run locally: `python manage.py collectstatic --noinput`

### Database Connection Fails
- Verify `DATABASE_URL` is set in Render
- Check Supabase/Render PostgreSQL allows connections from Render IPs
- Ensure `sslmode=require` in DATABASE_URL

### S3 Upload Fails
- Verify AWS credentials in Render env vars
- Check Supabase bucket is private with correct RLS policies
- Ensure `AWS_S3_REGION_NAME` matches Supabase region

### Static Files Not Loading
- Run `python manage.py collectstatic --noinput`
- Check WhiteNoise middleware is after `SecurityMiddleware`
- Verify `STATIC_ROOT = BASE_DIR / 'staticfiles'`

---

## Useful Commands

```bash
# Local development
python manage.py runserver

# Run tests
python manage.py test

# Check for issues
python manage.py check
python manage.py makemigrations --check --dry-run

# Collect static files
python manage.py collectstatic --noinput

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Django shell
python manage.py shell

# Check deployment config
python manage.py check --deploy
```

---

## Support

- Render Docs: https://render.com/docs
- Supabase Docs: https://supabase.com/docs
- Django Deployment: https://docs.djangoproject.com/en/6.1/howto/deployment/
- WhiteNoise: http://whitenoise.evans.io/en/stable/
- django-storages: https://django-storages.readthedocs.io/