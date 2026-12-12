from django.urls import path
from . import views

app_name = 'matching'

urlpatterns = [
    path('', views.matching_dashboard, name='matching_dashboard'),
    path('preferences/', views.skill_preferences, name='skill_preferences'),
    path('availability/', views.availability_settings, name='availability_settings'),
    path('availability/<int:slot_id>/delete/', views.delete_availability, name='delete_availability'),
    path('recommendation/<int:rec_id>/', views.recommendation_detail, name='recommendation_detail'),
    path('recommendation/<int:rec_id>/feedback/<str:feedback_type>/', views.recommendation_feedback, name='recommendation_feedback'),
    path('recommendation/<int:rec_id>/dismiss/', views.dismiss_recommendation_view, name='dismiss_recommendation'),
    path('regenerate/', views.regenerate_recommendations, name='regenerate_recommendations'),
]