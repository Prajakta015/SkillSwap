from django.urls import path
from . import views

app_name = 'settings_app'

urlpatterns = [
    path('', views.settings_index, name='settings_index'),
    path('profile/', views.profile_settings, name='profile_settings'),
    path('notifications/', views.notification_settings, name='notification_settings'),
    path('privacy/', views.privacy_settings, name='privacy_settings'),
    path('email-change/', views.email_change, name='email_change'),
    path('email-change/confirm/', views.email_change_confirm, name='email_change_confirm'),
    path('password-change/', views.password_change, name='password_change'),
    path('connected-accounts/', views.connected_accounts, name='connected_accounts'),
    path('data-export/', views.data_export, name='data_export'),
    path('delete-account/', views.account_deletion, name='account_deletion'),
    path('cancel-deletion/', views.cancel_deletion, name='cancel_deletion'),
    path('admin/permanent-deletion/', views.admin_permanent_deletion, name='admin_permanent_deletion'),
]