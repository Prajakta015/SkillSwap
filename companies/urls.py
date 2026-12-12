from django.urls import path
from . import views

app_name = 'companies'

urlpatterns = [
    path('profile/', views.company_profile, name='company_profile'),
    path('dashboard/', views.company_dashboard, name='company_dashboard'),
    path('students/', views.company_students, name='company_students'),
    path('students/<int:student_id>/shortlist/', views.shortlist_student, name='shortlist_student'),
    path('students/<int:student_id>/unshortlist/', views.unshortlist_student, name='unshortlist_student'),
    path('admin/', views.admin_companies, name='admin_companies'),
]