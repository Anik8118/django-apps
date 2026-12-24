"""URL configuration for the bus app."""
from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    # Routes
    path('routes/', views.route_list, name='route_list'),
    path('routes/add/', views.route_create, name='route_create'),
    path('routes/<int:pk>/', views.route_detail,
         name='route_detail'),
    path('routes/<int:pk>/edit/', views.route_update,
         name='route_update'),
    path('routes/<int:pk>/delete/', views.route_delete,
         name='route_delete'),
    # Buses
    path('buses/', views.bus_list, name='bus_list'),
    path('buses/add/', views.bus_create, name='bus_create'),
    path('buses/<int:pk>/', views.bus_detail, name='bus_detail'),
    path('buses/<int:pk>/edit/', views.bus_update,
         name='bus_update'),
    path('buses/<int:pk>/delete/', views.bus_delete,
         name='bus_delete'),
    # Trips
    path('trips/', views.trip_list, name='trip_list'),
    path('trips/add/', views.trip_create, name='trip_create'),
    path('trips/<int:pk>/', views.trip_detail, name='trip_detail'),
    path('trips/<int:pk>/edit/', views.trip_update,
         name='trip_update'),
    path('trips/<int:pk>/delete/', views.trip_delete,
         name='trip_delete'),
    # Bookings
    path('bookings/', views.booking_list, name='booking_list'),
    path('bookings/add/', views.booking_create,
         name='booking_create'),
    path('bookings/<int:pk>/', views.booking_detail,
         name='booking_detail'),
    path('bookings/<int:pk>/edit/', views.booking_update,
         name='booking_update'),
    path('bookings/<int:pk>/delete/', views.booking_delete,
         name='booking_delete'),
]
