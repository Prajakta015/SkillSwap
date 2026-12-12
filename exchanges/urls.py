from django.urls import path
from . import views

app_name = 'exchanges'

urlpatterns = [
    path('request/<int:listing_id>/', views.request_exchange, name='request_exchange'),
    path('my-requests/', views.my_requests, name='my_requests'),
    path('respond/<int:pk>/<str:action>/', views.respond_to_request, name='respond_to_request'),
    path('schedule/<int:exchange_id>/', views.schedule_session, name='schedule_session'),
    path('my-sessions/', views.my_sessions, name='my_sessions'),
    path('credits/', views.credit_history, name='credit_history'),
    path('sessions/<int:session_id>/review/', views.leave_review, name='leave_review'),
    path('reviews/given/', views.my_reviews_given, name='my_reviews_given'),
    path('reviews/received/', views.my_reviews_received, name='my_reviews_received'),
    path('students/<int:student_id>/', views.student_profile, name='student_profile'),
]