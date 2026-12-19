"""URL configuration for the hotel app."""
from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('rooms/', views.room_list, name='room_list'),
    path('rooms/add/', views.room_create, name='room_create'),
    path('rooms/<int:pk>/', views.room_detail, name='room_detail'),
    path('rooms/<int:pk>/edit/', views.room_update, name='room_update'),
    path('rooms/<int:pk>/delete/', views.room_delete,
         name='room_delete'),
    path('guests/', views.guest_list, name='guest_list'),
    path('guests/add/', views.guest_create, name='guest_create'),
    path('guests/<int:pk>/', views.guest_detail, name='guest_detail'),
    path('guests/<int:pk>/edit/', views.guest_update,
         name='guest_update'),
    path('guests/<int:pk>/delete/', views.guest_delete,
         name='guest_delete'),
    path('bookings/', views.booking_list, name='booking_list'),
    path('bookings/add/', views.booking_create, name='booking_create'),
    path('bookings/<int:pk>/', views.booking_detail,
         name='booking_detail'),
    path('bookings/<int:pk>/edit/', views.booking_update,
         name='booking_update'),
    path('bookings/<int:pk>/delete/', views.booking_delete,
         name='booking_delete'),
    path('bookings/<int:pk>/check-in/', views.booking_check_in,
         name='booking_check_in'),
    path('bookings/<int:pk>/complete/', views.booking_complete,
         name='booking_complete'),
    path('bookings/<int:pk>/cancel/', views.booking_cancel,
         name='booking_cancel'),
]
