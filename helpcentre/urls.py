from django.urls import path
from . import views

app_name = 'helpcentre'

urlpatterns = [
    # FAQ
    path('faq/', views.faq_list, name='faq_list'),
    path('faq/category/<slug:slug>/', views.faq_category, name='faq_category'),

    # Knowledge Base
    path('kb/', views.kb_list, name='kb_list'),
    path('kb/category/<slug:slug>/', views.kb_category, name='kb_category'),
    path('kb/article/<slug:slug>/', views.kb_article, name='kb_article'),

    # Support Tickets
    path('tickets/', views.ticket_list, name='ticket_list'),
    path('tickets/create/', views.ticket_create, name='ticket_create'),
    path('tickets/<int:pk>/', views.ticket_detail, name='ticket_detail'),

    # Admin Ticket Management
    path('admin/tickets/', views.admin_ticket_list, name='admin_ticket_list'),
    path('admin/tickets/<int:pk>/', views.admin_ticket_detail, name='admin_ticket_detail'),
    path('admin/tickets/<int:pk>/reply/', views.admin_ticket_reply, name='admin_ticket_reply'),
]