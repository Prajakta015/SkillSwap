from django.urls import path
from . import views

app_name = 'gamification'

urlpatterns = [
    path('', views.gamification_dashboard, name='gamification_dashboard'),
    path('badges/', views.badge_list, name='badge_list'),
    path('badges/<slug:slug>/', views.badge_detail, name='badge_detail'),
    path('my-badges/', views.my_badges, name='my_badges'),
    path('streaks/', views.streak_details, name='streak_details'),
    path('leaderboard/', views.leaderboard, name='leaderboard'),
    path('contribution/', views.contribution_details, name='contribution_details'),
    path('check-badges/', views.check_new_badges, name='check_new_badges'),
    path('admin/badges/', views.admin_badges, name='admin_badges'),
    path('admin/leaderboard/', views.admin_leaderboard, name='admin_leaderboard'),
]