from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import UserSettings


@receiver(post_save, sender=get_user_model())
def create_user_settings(sender, instance, created, **kwargs):
    """Auto-create UserSettings when a new user is created."""
    if created:
        UserSettings.objects.create(user=instance)


@receiver(post_save, sender=get_user_model())
def save_user_settings(sender, instance, **kwargs):
    """Save UserSettings when user is saved."""
    if hasattr(instance, 'settings'):
        instance.settings.save()