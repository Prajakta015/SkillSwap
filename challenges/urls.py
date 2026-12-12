from django.urls import path
from . import views

app_name = 'challenges'

urlpatterns = [
    path('', views.challenge_list, name='challenge_list'),
    path('<int:pk>/', views.challenge_detail, name='challenge_detail'),
    path('create/', views.create_challenge, name='create_challenge'),
    path('<int:pk>/edit/', views.edit_challenge, name='edit_challenge'),
    path('<int:pk>/submit/', views.submit_challenge, name='submit_challenge'),
    path('my-submissions/', views.my_submissions, name='my_submissions'),
    path('admin/', views.admin_challenges, name='admin_challenges'),
    path('admin/submission/<int:submission_id>/<str:action>/', views.review_submission, name='review_submission'),
]