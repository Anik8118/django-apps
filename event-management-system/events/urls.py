"""URL configuration for the events app."""
from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    # Categories
    path('categories/', views.category_list, name='category_list'),
    path('categories/add/', views.category_create,
         name='category_create'),
    path('categories/<int:pk>/', views.category_detail,
         name='category_detail'),
    path('categories/<int:pk>/edit/', views.category_update,
         name='category_update'),
    path('categories/<int:pk>/delete/', views.category_delete,
         name='category_delete'),
    # Organizers
    path('organizers/', views.organizer_list, name='organizer_list'),
    path('organizers/add/', views.organizer_create,
         name='organizer_create'),
    path('organizers/<int:pk>/', views.organizer_detail,
         name='organizer_detail'),
    path('organizers/<int:pk>/edit/', views.organizer_update,
         name='organizer_update'),
    path('organizers/<int:pk>/delete/', views.organizer_delete,
         name='organizer_delete'),
    # Events
    path('events/', views.event_list, name='event_list'),
    path('events/add/', views.event_create, name='event_create'),
    path('events/<int:pk>/', views.event_detail,
         name='event_detail'),
    path('events/<int:pk>/edit/', views.event_update,
         name='event_update'),
    path('events/<int:pk>/delete/', views.event_delete,
         name='event_delete'),
    # Registrations
    path('registrations/', views.registration_list,
         name='registration_list'),
    path('registrations/add/', views.registration_create,
         name='registration_create'),
    path('events/<int:event_pk>/register/',
         views.registration_create, name='event_register'),
    path('registrations/<int:pk>/', views.registration_detail,
         name='registration_detail'),
    path('registrations/<int:pk>/edit/', views.registration_update,
         name='registration_update'),
    path('registrations/<int:pk>/cancel/',
         views.registration_cancel, name='registration_cancel'),
    path('registrations/<int:pk>/delete/',
         views.registration_delete, name='registration_delete'),
]
