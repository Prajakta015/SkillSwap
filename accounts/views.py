from django.shortcuts import render, redirect
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.urls import reverse
from django.db.models import Q, Sum
from skillswap.ratelimit import is_rate_limited, reset_rate_limit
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

            # Create and send OTP
            otp = OTPVerification.create_for_user(user, purpose=OTPVerification.PURPOSE_REGISTRATION)
            send_mail(
                subject='Verify your SkillSwap account',
                message=f'Your verification code is: {otp.code}\nIt expires in 10 minutes.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

            request.session['pending_user_id'] = user.id
            messages.success(
                request,
                'Account created successfully. Please check your email (console) for the OTP code to verify your account.'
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

    if request.method == 'POST':
        form = OTPVerifyForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']
            try:
                otp = OTPVerification.objects.filter(
                    user=user,
                    code=code,
                    purpose=OTPVerification.PURPOSE_REGISTRATION,
                    is_used=False,
                ).latest('created_at')
            except OTPVerification.DoesNotExist:
                messages.error(request, 'Invalid or expired OTP code.')
                return render(request, 'accounts/verify_otp.html', {'form': form})

            if not otp.is_valid():
                messages.error(request, 'OTP code has expired. Please request a new one.')
                return render(request, 'accounts/verify_otp.html', {'form': form})

            # Mark OTP used and activate user
            otp.is_used = True
            otp.save()
            user.is_email_verified = True
            user.is_active = True
            user.save()

            # Log the user in
            auth_login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            messages.success(request, 'Email verified successfully! Welcome to SkillSwap.')
            del request.session['pending_user_id']
            reset_rate_limit(f'otp:{ip}')
            return redirect('accounts:dashboard')
    else:
        form = OTPVerifyForm()

    return render(request, 'accounts/verify_otp.html', {'form': form})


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
    send_mail(
        subject='Your SkillSwap verification code',
        message=f'Your new verification code is: {otp.code}\nIt expires in 10 minutes.',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )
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
                send_mail(
                    subject='Your SkillSwap login code',
                    message=f'Your login code is: {otp.code}\nIt expires in 10 minutes.',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=False,
                )
                request.session['pending_user_id'] = user.id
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
            user = User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            # Don't reveal whether the email exists
            messages.info(
                request,
                'If an account with this email exists, a password reset code has been sent.'
            )
            return redirect('accounts:password_reset_confirm')

        # Create OTP for password reset
        otp = OTPVerification.create_for_user(user, purpose=OTPVerification.PURPOSE_PASSWORD_RESET)
        send_mail(
            subject='Your SkillSwap password reset code',
            message=f'Your password reset code is: {otp.code}\nIt expires in 10 minutes.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        request.session['reset_user_id'] = user.id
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
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)

    return render(request, 'accounts/profile.html', {'form': form})