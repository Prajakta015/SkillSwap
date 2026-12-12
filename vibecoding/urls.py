from django.urls import path
from . import views

app_name = 'vibecoding'

urlpatterns = [
    path('', views.project_list, name='project_list'),
    path('<slug:slug>/', views.project_detail, name='project_detail'),
    path('create/', views.create_project, name='create_project'),
    path('<slug:slug>/edit/', views.edit_project, name='edit_project'),
    path('<slug:slug>/delete/', views.delete_project, name='delete_project'),
    path('<slug:slug>/join/', views.join_project, name='join_project'),
    path('<slug:slug>/leave/', views.leave_project, name='leave_project'),
    path('my-projects/', views.my_projects, name='my_projects'),
    path('<slug:slug>/add-resource/', views.add_resource, name='add_resource'),
    path('<slug:slug>/add-progress/', views.add_progress_update, name='add_progress_update'),
    path('<slug:slug>/report/', views.report_project, name='report_project'),
    path('admin/', views.admin_projects, name='admin_projects'),
    path('admin/reports/', views.admin_reports, name='admin_reports'),
]