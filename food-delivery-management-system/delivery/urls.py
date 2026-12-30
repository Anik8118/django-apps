"""URL configuration for the delivery app."""
from django.urls import path

from . import views

app_name = 'delivery'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    # Restaurants
    path('restaurants/', views.restaurant_list,
         name='restaurant_list'),
    path('restaurants/create/', views.restaurant_create,
         name='restaurant_create'),
    path('restaurants/<int:pk>/', views.restaurant_detail,
         name='restaurant_detail'),
    path('restaurants/<int:pk>/edit/', views.restaurant_update,
         name='restaurant_update'),
    path('restaurants/<int:pk>/delete/', views.restaurant_delete,
         name='restaurant_delete'),
    path('restaurants/<int:pk>/toggle-open/',
         views.restaurant_toggle_open,
         name='restaurant_toggle_open'),
    # Categories (under a restaurant)
    path('restaurants/<int:restaurant_pk>/categories/create/',
         views.category_create, name='category_create'),
    path('categories/<int:pk>/edit/', views.category_update,
         name='category_update'),
    path('categories/<int:pk>/delete/', views.category_delete,
         name='category_delete'),
    # Menu items
    path('menu-items/', views.menuitem_list,
         name='menuitem_list'),
    path('menu-items/create/', views.menuitem_create,
         name='menuitem_create'),
    path('menu-items/<int:pk>/edit/', views.menuitem_update,
         name='menuitem_update'),
    path('menu-items/<int:pk>/delete/', views.menuitem_delete,
         name='menuitem_delete'),
    path('menu-items/<int:pk>/toggle/', views.menuitem_toggle,
         name='menuitem_toggle'),
    # Customers
    path('customers/', views.customer_list,
         name='customer_list'),
    path('customers/create/', views.customer_create,
         name='customer_create'),
    path('customers/<int:pk>/', views.customer_detail,
         name='customer_detail'),
    path('customers/<int:pk>/edit/', views.customer_update,
         name='customer_update'),
    path('customers/<int:pk>/delete/', views.customer_delete,
         name='customer_delete'),
    # Delivery partners
    path('partners/', views.partner_list, name='partner_list'),
    path('partners/create/', views.partner_create,
         name='partner_create'),
    path('partners/<int:pk>/edit/', views.partner_update,
         name='partner_update'),
    path('partners/<int:pk>/delete/', views.partner_delete,
         name='partner_delete'),
    path('partners/<int:pk>/toggle/', views.partner_toggle,
         name='partner_toggle'),
    # Orders
    path('orders/', views.order_list, name='order_list'),
    path('orders/create/', views.order_create,
         name='order_create'),
    path('orders/<int:pk>/', views.order_detail,
         name='order_detail'),
    path('orders/<int:pk>/status/', views.order_update_status,
         name='order_update_status'),
    path('orders/<int:pk>/assign/', views.order_assign_partner,
         name='order_assign_partner'),
    path('orders/<int:pk>/cancel/', views.order_cancel,
         name='order_cancel'),
    path('orders/<int:pk>/delete/', views.order_delete,
         name='order_delete'),
]
