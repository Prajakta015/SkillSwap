def unread_notifications(request):
    """Add unread notification count to all template contexts."""
    if request.user.is_authenticated:
        return {
            'unread_notification_count': request.user.notifications.filter(is_read=False).count(),
        }
    return {'unread_notification_count': 0}