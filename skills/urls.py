from django.urls import path
from . import views

app_name = 'skills'

urlpatterns = [
    path('', views.marketplace, name='marketplace'),
    path('listing/<int:pk>/', views.listing_detail, name='listing_detail'),
    path('my-listings/', views.my_listings, name='my_listings'),
    path('my-listings/create/', views.create_listing, name='create_listing'),
    path('my-listings/<int:pk>/edit/', views.edit_listing, name='edit_listing'),
    path('my-listings/<int:pk>/delete/', views.delete_listing, name='delete_listing'),
    path('verify/', views.verify_skill, name='verify_skill'),
    path('my-verifications/', views.my_verifications, name='my_verifications'),
    path('evidence/<int:verification_id>/', views.serve_skill_evidence, name='serve_skill_evidence'),
]