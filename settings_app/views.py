from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import logout as auth_logout, update_session_auth_hash
from django.contrib.admin.views.decorators import staff_member_required
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.http import HttpResponse, JsonResponse
from django.db.models import Q
from datetime import timedelta
import json
import csv
import io

from django.contrib.auth import get_user_model
User = get_user_model()

from accounts.models import OTPVerification
from .models import UserSettings, DeletedAccount, DataExportRequest, ConnectedAccount
from .forms import (
    ProfileSettingsForm,
    UserSettingsForm,
    EmailChangeForm,
    PasswordChangeForm,
    AccountDeletionForm,
    DataExportForm,
)


def _ensure_user_settings(user):
    """Ensure the user has a settings object."""
    settings_obj, created = UserSettings.objects.get_or_create(user=user)
    return settings_obj


@login_required
def settings_index(request):
    """Main settings page."""
    user_settings = _ensure_user_settings(request.user)
    connected_accounts = request.user.connected_accounts.all()
    return render(request, 'settings_app/settings_index.html', {
        'user_settings': user_settings,
        'connected_accounts': connected_accounts,
    })


@login_required
def profile_settings(request):
    """Edit personal profile information."""
    if request.method == 'POST':
        form = ProfileSettingsForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('settings_app:settings_index')
    else:
        form = ProfileSettingsForm(instance=request.user)

    return render(request, 'settings_app/profile_settings.html', {'form': form})


@login_required
def notification_settings(request):
    """Edit notification preferences."""
    user_settings = _ensure_user_settings(request.user)
    if request.method == 'POST':
        form = UserSettingsForm(request.POST, instance=user_settings)
        if form.is_valid():
            form.save()
            messages.success(request, 'Notification preferences updated.')
            return redirect('settings_app:settings_index')
    else:
        form = UserSettingsForm(instance=user_settings)

    return render(request, 'settings_app/notification_settings.html', {'form': form})


@login_required
def privacy_settings(request):
    """Edit privacy and visibility settings."""
    user_settings = _ensure_user_settings(request.user)
    if request.method == 'POST':
        form = UserSettingsForm(request.POST, instance=user_settings)
        if form.is_valid():
            form.save()
            messages.success(request, 'Privacy settings updated.')
            return redirect('settings_app:settings_index')
    else:
        form = UserSettingsForm(instance=user_settings)

    return render(request, 'settings_app/privacy_settings.html', {'form': form})


@login_required
def email_change(request):
    """Change email with verification."""
    if request.method == 'POST':
        form = EmailChangeForm(request.user, request.POST)
        if form.is_valid():
            new_email = form.cleaned_data['new_email']
            # Store the new email in session for verification
            request.session['pending_email_change'] = new_email
            request.session['pending_email_change_password'] = form.cleaned_data['current_password']

            # Send OTP to new email
            from skillswap.ratelimit import is_rate_limited
            ip = request.META.get('REMOTE_ADDR', '')
            if is_rate_limited(f'email_change:{ip}', max_attempts=5, window_seconds=300):
                messages.error(request, 'Too many email change requests. Please try again later.')
                return render(request, 'settings_app/email_change.html', {'form': form})

            try:
                otp = OTPVerification.create_for_user(
                    request.user,
                    purpose='email_change',
                    ttl_minutes=10,
                )

                send_mail(
                    subject='Confirm your new SkillSwap email',
                    message=f'Your email change confirmation code is: {otp.code}\nIt expires in 10 minutes.',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[new_email],
                    fail_silently=False,
                )
                messages.info(request, f'A confirmation code has been sent to {new_email}.')
                return redirect('settings_app:email_change_confirm')
            except Exception as e:
                messages.error(request, 'Failed to send confirmation email. Please try again.')
    else:
        form = EmailChangeForm(request.user)

    return render(request, 'settings_app/email_change.html', {'form': form})


@login_required
def email_change_confirm(request):
    """Confirm email change with OTP."""
    new_email = request.session.get('pending_email_change')
    if not new_email:
        messages.error(request, 'No email change request found.')
        return redirect('settings_app:settings_index')

    if request.method == 'POST':
        code = request.POST.get('code', '').strip()
        try:
            otp = OTPVerification.objects.filter(
                user=request.user,
                code=code,
                purpose='email_change',
                is_used=False,
            ).latest('created_at')
        except OTPVerification.DoesNotExist:
            messages.error(request, 'Invalid or expired confirmation code.')
            return render(request, 'settings_app/email_change_confirm.html')

        if not otp.is_valid():
            messages.error(request, 'Confirmation code has expired.')
            return redirect('settings_app:email_change')

        # Apply the email change
        otp.is_used = True
        otp.save()
        request.user.email = new_email
        request.user.is_email_verified = False  # Require re-verification
        request.user.save()

        # Send verification to new email
        verification_otp = OTPVerification.create_for_user(request.user, purpose='registration', ttl_minutes=10)
        send_mail(
            subject='Verify your new SkillSwap email',
            message=f'Please verify your new email. Your code is: {verification_otp.code}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[new_email],
            fail_silently=False,
        )

        del request.session['pending_email_change']
        del request.session['pending_email_change_password']
        messages.success(request, f'Email changed to {new_email}. Please check your inbox to verify.')
        return redirect('settings_app:settings_index')

    return render(request, 'settings_app/email_change_confirm.html', {'new_email': new_email})


@login_required
def password_change(request):
    """Change password."""
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # Keep user logged in
            messages.success(request, 'Password changed successfully.')
            return redirect('settings_app:settings_index')
    else:
        form = PasswordChangeForm(request.user)

    return render(request, 'settings_app/password_change.html', {'form': form})


@login_required
def connected_accounts(request):
    """View connected third-party accounts."""
    accounts = request.user.connected_accounts.all()
    return render(request, 'settings_app/connected_accounts.html', {'accounts': accounts})


@login_required
def data_export(request):
    """Request or download personal data export."""
    if request.method == 'POST':
        form = DataExportForm(request.POST)
        if form.is_valid():
            # Create export request
            export = DataExportRequest.objects.create(
                user=request.user,
                status=DataExportRequest.STATUS_PENDING,
            )
            # Mark as completed immediately for MVP (in production, this would be async)
            export.status = DataExportRequest.STATUS_COMPLETED
            export.completed_at = timezone.now()
            export.expires_at = timezone.now() + timedelta(days=7)
            export.save()

            # Generate CSV data
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="skillswap_data_{request.user.email}.csv"'

            writer = csv.writer(response)
            writer.writerow(['Data Type', 'Field', 'Value'])

            # User profile data
            writer.writerow(['Profile', 'Email', request.user.email])
            writer.writerow(['Profile', 'Full Name', request.user.full_name or ''])
            writer.writerow(['Profile', 'College', request.user.college or ''])
            writer.writerow(['Profile', 'Course', request.user.course or ''])
            writer.writerow(['Profile', 'Year', request.user.year or ''])
            writer.writerow(['Profile', 'Phone', request.user.phone or ''])
            writer.writerow(['Profile', 'Bio', request.user.bio or ''])
            writer.writerow(['Profile', 'Role', request.user.get_role_display()])
            writer.writerow(['Profile', 'Credits Balance', request.user.credits_balance])
            writer.writerow(['Profile', 'Email Verified', request.user.is_email_verified])
            writer.writerow(['Profile', 'Date Joined', request.user.date_joined.isoformat()])

            # Settings
            us = _ensure_user_settings(request.user)
            writer.writerow(['Settings', 'Email Notifications', us.email_notifications])
            writer.writerow(['Settings', 'Marketing Emails', us.marketing_emails])
            writer.writerow(['Settings', 'Profile Visible To', us.profile_visible_to])
            writer.writerow(['Settings', 'Show Email', us.show_email])
            writer.writerow(['Settings', 'Allow Search', us.allow_search])
            writer.writerow(['Settings', 'Allow Messages', us.allow_messages])

            messages.success(request, 'Your data has been exported and downloaded.')
            return response
    else:
        form = DataExportForm()

    recent_exports = request.user.data_exports.all()[:5]
    return render(request, 'settings_app/data_export.html', {
        'form': form,
        'recent_exports': recent_exports,
    })


@login_required
def account_deletion(request):
    """Request account deletion with grace period."""
    if request.method == 'POST':
        form = AccountDeletionForm(request.user, request.POST)
        if form.is_valid():
            # Create deletion record with grace period
            grace_days = 7
            scheduled = timezone.now() + timedelta(days=grace_days)

            DeletedAccount.objects.create(
                user_email=request.user.email,
                user_full_name=request.user.full_name or '',
                user_college=request.user.college or '',
                user_role=request.user.role,
                deletion_reason=form.cleaned_data.get('deletion_reason', ''),
                scheduled_deletion_date=scheduled,
                grace_period_days=grace_days,
            )

            # Mark user as inactive immediately (cannot log in)
            request.user.is_active = False
            request.user.save()

            # Log the user out
            auth_logout(request)

            messages.success(
                request,
                f'Your account has been deactivated. It will be permanently deleted in {grace_days} days. '
                f'You can contact support to cancel the deletion during this period.'
            )
            return redirect('accounts:home')
    else:
        form = AccountDeletionForm(request.user)

    return render(request, 'settings_app/account_deletion.html', {'form': form})


@login_required
def cancel_deletion(request):
    """Cancel account deletion during grace period."""
    deletion = DeletedAccount.objects.filter(
        user_email=request.user.email,
        is_permanently_deleted=False,
    ).first()

    if not deletion:
        messages.error(request, 'No active deletion request found.')
        return redirect('settings_app:settings_index')

    if deletion.is_in_grace_period:
        # Reactivate user
        try:
            user = User.objects.get(email=request.user.email)
            user.is_active = True
            user.save()
            deletion.is_permanently_deleted = True
            deletion.permanently_deleted_at = timezone.now()
            deletion.save()
            messages.success(request, 'Account deletion cancelled. Your account is active again.')
        except User.DoesNotExist:
            messages.error(request, 'User account not found.')
    else:
        messages.error(request, 'The grace period has expired. The account has been permanently deleted.')

    return redirect('accounts:home')


@staff_member_required
def admin_permanent_deletion(request):
    """Admin view to permanently delete accounts past grace period."""
    if request.method == 'POST':
        deletion_id = request.POST.get('deletion_id')
        deletion = get_object_or_404(DeletedAccount, pk=deletion_id, is_permanently_deleted=False)

        if not deletion.is_in_grace_period:
            # Anonymize related data instead of hard delete to preserve records
            try:
                user = User.objects.get(email=deletion.user_email)
                # Anonymize personal data
                user.email = f'deleted_{user.id}@deleted.skillswap.local'
                user.full_name = 'Deleted User'
                user.college = ''
                user.course = ''
                user.phone = ''
                user.bio = ''
                user.avatar = None
                user.is_active = False
                user.is_email_verified = False
                user.save()

                deletion.is_permanently_deleted = True
                deletion.permanently_deleted_at = timezone.now()
                deletion.save()

                messages.success(request, f'Account {deletion.user_email} permanently deleted and anonymized.')
            except User.DoesNotExist:
                deletion.is_permanently_deleted = True
                deletion.permanently_deleted_at = timezone.now()
                deletion.save()
                messages.success(request, 'Deletion record marked as complete.')
        else:
            messages.error(request, 'Account is still in grace period.')

    deletions = DeletedAccount.objects.filter(is_permanently_deleted=False).order_by('scheduled_deletion_date')
    return render(request, 'settings_app/admin_permanent_deletion.html', {'deletions': deletions})