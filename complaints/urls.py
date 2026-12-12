from django.urls import path
from . import views

app_name = 'complaints'

urlpatterns = [
    path('submit/', views.submit_complaint, name='submit_complaint'),
    path('my-complaints/', views.my_complaints, name='my_complaints'),
    path('against-me/', views.complaints_against_me, name='complaints_against_me'),
    path('admin/', views.admin_complaints, name='admin_complaints'),
    path('admin/<int:pk>/', views.admin_complaint_detail, name='admin_complaint_detail'),
    path('evidence/<int:evidence_id>/', views.serve_complaint_evidence, name='serve_complaint_evidence'),
]