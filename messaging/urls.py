from django.urls import path
from . import views

app_name = 'messaging'

urlpatterns = [
    path('connections/', views.my_connections, name='my_connections'),
    path('connections/send/', views.send_connection_request, name='send_connection_request'),
    path('connections/send/<int:student_id>/', views.send_connection_request, name='send_connection_request_to'),
    path('connections/<int:pk>/<str:action>/', views.respond_to_connection, name='respond_to_connection'),
    path('conversations/', views.conversation_list, name='conversation_list'),
    path('conversations/<int:connection_id>/', views.conversation_detail, name='conversation_detail'),
    path('students/', views.all_students, name='all_students'),
]