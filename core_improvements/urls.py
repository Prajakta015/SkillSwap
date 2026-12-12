from django.urls import path
from . import views

app_name = 'core_improvements'

urlpatterns = [
    # Saved Profiles
    path('saved-profiles/', views.saved_profiles, name='saved_profiles'),
    path('save-profile/<int:student_id>/', views.save_profile, name='save_profile'),
    path('unsave-profile/<int:student_id>/', views.unsave_profile, name='unsave_profile'),

    # Saved Skills
    path('saved-skills/', views.saved_skills, name='saved_skills'),
    path('save-skill/<int:listing_id>/', views.save_skill, name='save_skill'),
    path('unsave-skill/<int:listing_id>/', views.unsave_skill, name='unsave_skill'),

    # Recently Viewed
    path('recently-viewed/', views.recently_viewed, name='recently_viewed'),
    path('record-view/<int:student_id>/', views.record_profile_view, name='record_profile_view'),

    # Announcements
    path('announcements/', views.platform_announcements, name='platform_announcements'),
    path('admin/announcements/', views.admin_announcements, name='admin_announcements'),
    path('admin/announcements/create/', views.create_announcement, name='create_announcement'),

    # Profile Completion
    path('profile-completion/', views.profile_completion, name='profile_completion'),

    # Onboarding
    path('onboarding/', views.onboarding_state, name='onboarding_state'),
    path('onboarding/step/<int:step>/', views.update_onboarding_step, name='update_onboarding_step'),

    # Company Invitations
    path('invitations/', views.company_invitations, name='company_invitations'),
    path('invitations/<int:invitation_id>/<str:response>/', views.respond_to_invitation, name='respond_to_invitation'),
    path('admin/invitations/', views.company_invitations_admin, name='admin_invitations'),

    # Blocked Users
    path('blocked-users/', views.blocked_users, name='blocked_users'),
    path('block-user/<int:student_id>/', views.block_user, name='block_user'),
    path('unblock-user/<int:student_id>/', views.unblock_user, name='unblock_user'),
]