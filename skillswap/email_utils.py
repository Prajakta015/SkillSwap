"""
Email utility functions for SkillSwap.
Handles sending templated emails with both HTML and plain text versions.
"""
import logging
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings

logger = logging.getLogger(__name__)


def send_templated_email(
    subject: str,
    template_name: str,
    context: dict,
    recipient_list: list,
    from_email: str = None,
    fail_silently: bool = False,
) -> bool:
    """
    Send an email using both HTML and plain text templates.

    Args:
        subject: Email subject line
        template_name: Base template name (without extension), e.g., 'welcome'
        context: Dictionary of template context variables
        recipient_list: List of recipient email addresses
        from_email: Sender email (defaults to DEFAULT_FROM_EMAIL)
        fail_silently: If True, suppress exceptions

    Returns:
        True if email was sent successfully, False otherwise
    """
    if from_email is None:
        from_email = settings.DEFAULT_FROM_EMAIL

    # Render HTML and plain text versions
    try:
        html_content = render_to_string(f'emails/{template_name}.html', context)
        text_content = render_to_string(f'emails/txt/{template_name}.txt', context)
    except Exception as e:
        logger.error(f"Failed to render email templates for {template_name}: {e}")
        if not fail_silently:
            raise
        return False

    # Create and send email
    try:
        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=from_email,
            to=recipient_list,
        )
        email.attach_alternative(html_content, "text/html")
        email.send(fail_silently=fail_silently)
        logger.info(f"Email sent successfully: {subject} to {recipient_list}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email '{subject}' to {recipient_list}: {e}")
        if not fail_silently:
            raise
        return False


def send_registration_email(user, otp, verify_url):
    """Send welcome/registration verification email."""
    context = {
        'user': user,
        'otp': otp,
        'verify_url': verify_url,
    }
    return send_templated_email(
        subject='Verify your SkillSwap account',
        template_name='welcome',
        context=context,
        recipient_list=[user.email],
    )


def send_otp_email(user, otp, purpose, action_url):
    """Send OTP email for registration, login, or password reset."""
    context = {
        'user': user,
        'otp': otp,
        'purpose': purpose,
        'action_url': action_url,
    }
    subject_map = {
        'registration': 'Verify your SkillSwap account',
        'login': 'Your SkillSwap login code',
        'password_reset': 'Your SkillSwap password reset code',
    }
    return send_templated_email(
        subject=subject_map.get(purpose, 'Your SkillSwap verification code'),
        template_name='otp',
        context=context,
        recipient_list=[user.email],
    )


def send_password_reset_email(user, otp, reset_url):
    """Send password reset email."""
    context = {
        'user': user,
        'otp': otp,
        'reset_url': reset_url,
    }
    return send_templated_email(
        subject='Your SkillSwap password reset code',
        template_name='password_reset',
        context=context,
        recipient_list=[user.email],
    )


def send_exchange_request_email(teacher, learner, listing, request_obj, request_url, dashboard_url):
    """Send exchange request notification to teacher."""
    context = {
        'teacher': teacher,
        'learner': learner,
        'listing': listing,
        'request': request_obj,
        'request_url': request_url,
        'dashboard_url': dashboard_url,
    }
    return send_templated_email(
        subject=f'New exchange request: {listing.title}',
        template_name='exchange_request',
        context=context,
        recipient_list=[teacher.email],
    )


def send_session_update_email(user, subject, message, session=None, action_url=None, action_text=None, dashboard_url=None):
    """Send session update/reminder email."""
    context = {
        'user': user,
        'subject': subject,
        'message': message,
        'session': session,
        'action_url': action_url,
        'action_text': action_text,
        'dashboard_url': dashboard_url,
    }
    return send_templated_email(
        subject=subject,
        template_name='session_update',
        context=context,
        recipient_list=[user.email],
    )


def send_session_scheduled_email(session):
    """Send session scheduled confirmation to both participants."""
    exchange = session.exchange
    learner = exchange.learner
    teacher = exchange.teacher

    # Email to learner
    learner_context = {
        'user': learner,
        'subject': f'Session Scheduled: {session.exchange.listing.title}',
        'message': f'Your session with {teacher.full_name} has been scheduled.',
        'session': session,
        'action_url': None,  # Could add dashboard URL
        'action_text': 'View Session',
        'dashboard_url': None,
    }
    send_templated_email(
        subject=learner_context['subject'],
        template_name='session_update',
        context=learner_context,
        recipient_list=[learner.email],
        fail_silently=True,
    )

    # Email to teacher
    teacher_context = {
        'user': teacher,
        'subject': f'Session Scheduled: {session.exchange.listing.title}',
        'message': f'Your session with {learner.full_name} has been scheduled.',
        'session': session,
        'action_url': None,
        'action_text': 'View Session',
        'dashboard_url': None,
    }
    send_templated_email(
        subject=teacher_context['subject'],
        template_name='session_update',
        context=teacher_context,
        recipient_list=[teacher.email],
        fail_silently=True,
    )


def send_session_reminder_email(session, hours_before=24):
    """Send session reminder email to both participants."""
    exchange = session.exchange
    learner = exchange.learner
    teacher = exchange.teacher

    subject = f'Reminder: Session in {hours_before} hours - {session.exchange.listing.title}'

    for user, other_user in [(learner, teacher), (teacher, learner)]:
        context = {
            'user': user,
            'subject': subject,
            'message': f'Your session with {other_user.full_name} starts in {hours_before} hours.',
            'session': session,
            'action_url': None,
            'action_text': 'View Session',
            'dashboard_url': None,
        }
        send_templated_email(
            subject=subject,
            template_name='session_update',
            context=context,
            recipient_list=[user.email],
            fail_silently=True,
        )


def send_session_cancelled_email(session, cancelled_by):
    """Send session cancellation email to the other participant."""
    exchange = session.exchange
    other_user = exchange.learner if cancelled_by == exchange.teacher else exchange.teacher

    context = {
        'user': other_user,
        'subject': f'Session Cancelled: {session.exchange.listing.title}',
        'message': f'{cancelled_by.full_name} has cancelled your scheduled session.',
        'session': session,
        'action_url': None,
        'action_text': 'View Sessions',
        'dashboard_url': None,
    }
    send_templated_email(
        subject=context['subject'],
        template_name='session_update',
        context=context,
        recipient_list=[other_user.email],
        fail_silently=True,
    )