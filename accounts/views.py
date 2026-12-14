from django.shortcuts import render, redirect
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.urls import reverse
from django.db.models import Q, Sum
from skillswap.ratelimit import is_rate_limited, reset_rate_limit
from skillswap.email_utils import (
    send_registration_email,
    send_otp_email,
    send_password_reset_email,
)
from .models import User, OTPVerification
from .forms import RegistrationForm, LoginForm, OTPVerifyForm, ProfileForm


def get_client_ip(request):
    """Extract the client IP address from the request."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR', '')
    return ip


def home(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    return render(request, 'accounts/home.html')


def register(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    ip = get_client_ip(request)
    if is_rate_limited(f'register:{ip}', max_attempts=5, window_seconds=300):
        messages.error(
            request,
            'Too many registration attempts. Please try again later.'
        )
        return render(request, 'accounts/register.html', {'form': RegistrationForm()})

    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False  # inactive until email verified
            user.save()

            # Create and send OTP using template
            otp = OTPVerification.create_for_user(user, purpose=OTPVerification.PURPOSE_REGISTRATION)
            verify_url = request.build_absolute_uri(reverse('accounts:verify_otp'))
            send_registration_email(user, otp, verify_url)

            request.session['pending_user_id'] = user.id
            messages.success(
                request,
                'Account created successfully. Please check your email for the OTP code to verify your account.'
            )
            return redirect('accounts:verify_otp')
    else:
        form = RegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def verify_otp(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    pending_user_id = request.session.get('pending_user_id')
    if not pending_user_id:
        messages.error(request, 'No pending verification found. Please register first.')
        return redirect('accounts:register')

    ip = get_client_ip(request)
    if is_rate_limited(f'otp:{ip}', max_attempts=10, window_seconds=300):
        messages.error(
            request,
            'Too many verification attempts. Please try again later.'
        )
        return render(request, 'accounts/verify_otp.html', {'form': OTPVerifyForm()})

    try:
        user = User.objects.get(id=pending_user_id)
    except User.DoesNotExist:
        messages.error(request, 'Invalid verification session.')
        return redirect('accounts:register')

    # Determine purpose from session or default to registration
    otp_purpose = request.session.get('otp_purpose', OTPVerification.PURPOSE_REGISTRATION)

    if request.method == 'POST':
        form = OTPVerifyForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']
            try:
                otp = OTPVerification.objects.filter(
                    user=user,
                    code=code,
                    purpose=otp_purpose,
                    is_used=False,
                ).latest('created_at')
            except OTPVerification.DoesNotExist:
                messages.error(request, 'Invalid or expired OTP code.')
                return render(request, 'accounts/verify_otp.html', {'form': form})

            if not otp.is_valid():
                messages.error(request, 'OTP code has expired. Please request a new one.')
                return render(request, 'accounts/verify_otp.html', {'form': form})

            # Mark OTP used
            otp.is_used = True
            otp.save()

            if otp_purpose == OTPVerification.PURPOSE_REGISTRATION:
                # Activate user
                user.is_email_verified = True
                user.is_active = True
                user.save()

                # Log the user in
                auth_login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                messages.success(request, 'Email verified successfully! Welcome to SkillSwap.')
                del request.session['pending_user_id']
                reset_rate_limit(f'otp:{ip}')
                return redirect('accounts:dashboard')

            elif otp_purpose == OTPVerification.PURPOSE_LOGIN:
                # Log the user in
                auth_login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                messages.success(request, f'Welcome back, {user.full_name or user.email}!')
                del request.session['pending_user_id']
                reset_rate_limit(f'otp:{ip}')
                next_url = request.GET.get('next', 'accounts:dashboard')
                return redirect(next_url)

            elif otp_purpose == OTPVerification.PURPOSE_PASSWORD_RESET:
                # Redirect to password reset confirmation
                request.session['reset_user_id'] = user.id
                request.session['otp_purpose'] = OTPVerification.PURPOSE_PASSWORD_RESET
                messages.success(request, 'Code verified. Please enter your new password.')
                return redirect('accounts:password_reset_confirm')

    else:
        form = OTPVerifyForm()

    # Add purpose to context for template
    purpose_labels = {
        OTPVerification.PURPOSE_REGISTRATION: 'registration',
        OTPVerification.PURPOSE_LOGIN: 'login',
        OTPVerification.PURPOSE_PASSWORD_RESET: 'password reset',
    }
    context = {'form': form, 'purpose': purpose_labels.get(otp_purpose, 'verification')}
    return render(request, 'accounts/verify_otp.html', context)


def resend_otp(request):
    pending_user_id = request.session.get('pending_user_id')
    if not pending_user_id:
        messages.error(request, 'No pending verification found.')
        return redirect('accounts:register')

    ip = get_client_ip(request)
    if is_rate_limited(f'resend_otp:{ip}', max_attempts=5, window_seconds=300):
        messages.error(
            request,
            'Too many resend attempts. Please try again later.'
        )
        return redirect('accounts:verify_otp')

    try:
        user = User.objects.get(id=pending_user_id)
    except User.DoesNotExist:
        return redirect('accounts:register')

    otp = OTPVerification.create_for_user(user, purpose=OTPVerification.PURPOSE_REGISTRATION)
    verify_url = request.build_absolute_uri(reverse('accounts:verify_otp'))
    send_otp_email(user, otp, 'registration', verify_url)
    messages.success(request, 'A new OTP has been sent to your email.')
    return redirect('accounts:verify_otp')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    ip = get_client_ip(request)
    if is_rate_limited(f'login:{ip}', max_attempts=10, window_seconds=300):
        messages.error(
            request,
            'Too many login attempts. Please try again later.'
        )
        return render(request, 'accounts/login.html', {'form': LoginForm()})

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            reset_rate_limit(f'login:{ip}')
            if not user.is_email_verified:
                # Send OTP for login verification
                otp = OTPVerification.create_for_user(user, purpose=OTPVerification.PURPOSE_LOGIN)
                verify_url = request.build_absolute_uri(reverse('accounts:verify_otp'))
                send_otp_email(user, otp, 'login', verify_url)
                request.session['pending_user_id'] = user.id
                request.session['otp_purpose'] = OTPVerification.PURPOSE_LOGIN
                messages.info(request, 'Please verify your identity with the OTP sent to your email.')
                return redirect('accounts:verify_otp')
            auth_login(request, user)
            messages.success(request, f'Welcome back, {user.full_name or user.email}!')
            next_url = request.GET.get('next', 'accounts:dashboard')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid email or password.')
    else:
        form = LoginForm()

    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    auth_logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('accounts:home')


@login_required
def dashboard(request):
    """Student dashboard with stats, notifications, and recent activity."""
    from exchanges.models import ExchangeRequest, Session, CreditTransaction
    from skills.models import SkillListing
    from notifications.models import Notification

    context = {'user': request.user}

    if request.user.role == 'student':
        context['credits_balance'] = request.user.credits_balance
        context['listings_count'] = request.user.skill_listings.filter(is_active=True).count()
        context['pending_requests'] = request.user.exchange_requests_sent.filter(status='pending').count()
        context['received_requests'] = request.user.exchange_requests_received.filter(status='pending').count()
        context['completed_sessions'] = Session.objects.filter(
            Q(exchange__learner=request.user) | Q(exchange__teacher=request.user),
            status='completed',
        ).count()
        context['recent_notifications'] = request.user.notifications.filter(is_read=False)[:5]
        context['recent_transactions'] = request.user.credit_transactions.all()[:5]
        
        # Profile completion data for progress steps
        profile = request.user
        steps = [
            {'label': 'Profile', 'completed': bool(profile.full_name and profile.college and profile.course and profile.bio and profile.avatar), 'url': '/accounts/profile/'},
            {'label': 'Skills', 'completed': profile.skill_listings.filter(is_active=True).exists(), 'url': '/skills/create/'},
            {'label': 'Verification', 'completed': profile.skill_verifications.filter(status='verified').exists(), 'url': '/skills/verify/'},
            {'label': 'Connect', 'completed': profile.connections_sent.filter(status='accepted').exists() or profile.connections_received.filter(status='accepted').exists(), 'url': '/messaging/connections/'},
        ]
        completed_steps = sum(1 for s in steps if s['completed'])
        context['profile_steps'] = steps
        context['profile_completion_step'] = completed_steps + 1 if completed_steps < 4 else 4
        context['profile_completion_percent'] = int((completed_steps / 4) * 100)
        
        # Credits earned this month
        from django.utils import timezone
        from datetime import timedelta
        from django.db.models import Sum
        month_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        credits_earned = CreditTransaction.objects.filter(
            student=request.user,
            type='earned',
            created_at__gte=month_start
        ).aggregate(total=Sum('amount'))['total'] or 0
        context['credits_earned_this_month'] = credits_earned

    return render(request, 'accounts/dashboard.html', context)


@login_required
def admin_dashboard(request):
    """Admin dashboard with platform overview stats."""
    if request.user.role != 'admin' and not request.user.is_superuser:
        messages.error(request, 'Admin access only.')
        return redirect('accounts:dashboard')

    from skills.models import Skill, SkillListing
    from exchanges.models import ExchangeRequest, Session, CreditTransaction, Review
    from complaints.models import Complaint
    from messaging.models import Connection, Message
    from companies.models import Company
    from challenges.models import Challenge

    context = {
        'total_students': User.objects.filter(role='student').count(),
        'total_companies': Company.objects.count(),
        'total_admins': User.objects.filter(role='admin').count(),
        'total_listings': SkillListing.objects.filter(is_active=True).count(),
        'total_skills': Skill.objects.count(),
        'total_exchanges': ExchangeRequest.objects.count(),
        'pending_exchanges': ExchangeRequest.objects.filter(status='pending').count(),
        'total_sessions': Session.objects.count(),
        'completed_sessions': Session.objects.filter(status='completed').count(),
        'total_credits': CreditTransaction.objects.filter(type='earned').aggregate(total=Sum('amount'))['total'] or 0,
        'total_complaints': Complaint.objects.count(),
        'pending_complaints': Complaint.objects.filter(status='pending').count(),
        'total_connections': Connection.objects.filter(status='accepted').count(),
        'total_messages': Message.objects.count(),
        'total_challenges': Challenge.objects.count(),
        'recent_users': User.objects.order_by('-date_joined')[:5],
        'recent_complaints': Complaint.objects.order_by('-created_at')[:5],
    }
    return render(request, 'accounts/admin_dashboard.html', context)


def password_reset_request(request):
    """Request a password reset OTP."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    ip = get_client_ip(request)
    if is_rate_limited(f'password_reset:{ip}', max_attempts=5, window_seconds=300):
        messages.error(
            request,
            'Too many password reset attempts. Please try again later.'
        )
        return render(request, 'accounts/password_reset_request.html')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        try:
            user = User.objects.get(email__iexact=email, is_active=True)
        except User.DoesNotExist:
            # Don't reveal whether the email exists
            messages.info(
                request,
                'If an account with this email exists, a password reset code has been sent.'
            )
            return redirect('accounts:password_reset_confirm')

        # Create OTP for password reset
        otp = OTPVerification.create_for_user(user, purpose=OTPVerification.PURPOSE_PASSWORD_RESET)
        reset_url = request.build_absolute_uri(reverse('accounts:password_reset_confirm'))
        send_password_reset_email(user, otp, reset_url)
        request.session['reset_user_id'] = user.id
        request.session['otp_purpose'] = OTPVerification.PURPOSE_PASSWORD_RESET
        messages.info(request, 'A password reset code has been sent to your email.')
        return redirect('accounts:password_reset_confirm')

    return render(request, 'accounts/password_reset_request.html')


def password_reset_confirm(request):
    """Confirm password reset with OTP and new password."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    reset_user_id = request.session.get('reset_user_id')
    if not reset_user_id:
        messages.error(request, 'No password reset session found. Please request a reset first.')
        return redirect('accounts:password_reset_request')

    ip = get_client_ip(request)
    if is_rate_limited(f'password_reset_confirm:{ip}', max_attempts=10, window_seconds=300):
        messages.error(
            request,
            'Too many verification attempts. Please try again later.'
        )
        return render(request, 'accounts/password_reset_confirm.html')

    try:
        user = User.objects.get(id=reset_user_id)
    except User.DoesNotExist:
        messages.error(request, 'Invalid reset session.')
        return redirect('accounts:password_reset_request')

    if request.method == 'POST':
        code = request.POST.get('code', '').strip()
        new_password1 = request.POST.get('new_password1', '').strip()
        new_password2 = request.POST.get('new_password2', '').strip()

        # Validate OTP
        try:
            otp = OTPVerification.objects.filter(
                user=user,
                code=code,
                purpose=OTPVerification.PURPOSE_PASSWORD_RESET,
                is_used=False,
            ).latest('created_at')
        except OTPVerification.DoesNotExist:
            messages.error(request, 'Invalid or expired reset code.')
            return render(request, 'accounts/password_reset_confirm.html')

        if not otp.is_valid():
            messages.error(request, 'Reset code has expired. Please request a new one.')
            return redirect('accounts:password_reset_request')

        # Validate passwords
        if not new_password1 or not new_password2:
            messages.error(request, 'Please enter and confirm your new password.')
            return render(request, 'accounts/password_reset_confirm.html')

        if new_password1 != new_password2:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'accounts/password_reset_confirm.html')

        if len(new_password1) < 8:
            messages.error(request, 'Password must be at least 8 characters long.')
            return render(request, 'accounts/password_reset_confirm.html')

        # Check for common passwords
        common_passwords = ['password', '12345678', 'qwertyui', 'abcdefgh', 'letmein']
        if new_password1.lower() in common_passwords:
            messages.error(request, 'This password is too common. Please choose a stronger password.')
            return render(request, 'accounts/password_reset_confirm.html')

        # Check if password contains user's email or name
        if user.email.split('@')[0].lower() in new_password1.lower():
            messages.error(request, 'Password cannot contain your email username.')
            return render(request, 'accounts/password_reset_confirm.html')

        # Apply the new password
        otp.is_used = True
        otp.save()
        user.set_password(new_password1)
        user.save()

        messages.success(request, 'Your password has been reset successfully. You can now log in.')
        del request.session['reset_user_id']
        return redirect('accounts:login')

    return render(request, 'accounts/password_reset_confirm.html')


@login_required
def profile(request):
    """Edit own profile."""
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)

    return render(request, 'accounts/profile.html', {'form': form, 'is_own_profile': True})


@login_required
def student_profile(request, student_id):
    """View another student's public profile."""
    from django.contrib.auth import get_user_model
    from skills.models import SkillListing
    from portfolios.models import Project
    from exchanges.models import Review
    from skills.models import SkillVerification
    from django.db.models import Avg
    
    User = get_user_model()
    profile_student = get_object_or_404(User, pk=student_id, role='student')
    
    # Get listings
    listings = profile_student.skill_listings.filter(is_active=True).select_related('skill')
    listings_count = listings.count()
    
    # Get reviews
    reviews = profile_student.reviews_received.all().select_related('reviewer', 'session').order_by('-created_at')
    reviews_count = reviews.count()
    
    # Get projects
    projects = profile_student.projects.all().select_related('category')
    projects_count = projects.count()
    
    # Filter projects visible to current user
    visible_projects = [p for p in projects if p.can_view(request.user)]
    
    # Get skill verifications
    verifications = profile_student.skill_verifications.filter(status='verified').select_related('skill')
    
    # Get average rating
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg']
    
    context = {
        'profile_student': profile_student,
        'is_own_profile': request.user == profile_student,
        'listings': listings,
        'listings_count': listings_count,
        'reviews': reviews,
        'reviews_count': reviews_count,
        'avg_rating': avg_rating,
        'projects': visible_projects,
        'projects_count': projects_count,
        'verifications': verifications,
    }
    
    return render(request, 'accounts/profile.html', context)