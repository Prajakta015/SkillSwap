from django.urls import path
from . import views

app_name = 'portfolios'

urlpatterns = [
    path('', views.project_list, name='project_list'),
    path('<str:username>/<slug:slug>/', views.project_detail, name='project_detail'),
    path('my-projects/', views.my_projects, name='my_projects'),
    path('create/', views.create_project, name='create_project'),
    path('<slug:slug>/edit/', views.edit_project, name='edit_project'),
    path('<slug:slug>/delete/', views.delete_project, name='delete_project'),
    path('admin/', views.admin_projects, name='admin_projects'),
    path('admin/<int:pk>/', views.admin_project_detail, name='admin_project_detail'),
]