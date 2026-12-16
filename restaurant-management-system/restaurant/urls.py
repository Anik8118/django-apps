"""URL configuration for the restaurant app."""
from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('menu/', views.menu_list, name='menu_list'),
    path('menu/add/', views.menu_item_create, name='menu_item_create'),
    path('menu/<int:pk>/edit/', views.menu_item_update,
         name='menu_item_update'),
    path('menu/<int:pk>/delete/', views.menu_item_delete,
         name='menu_item_delete'),
    path('categories/', views.category_list, name='category_list'),
    path('categories/add/', views.category_create,
         name='category_create'),
    path('categories/<int:pk>/edit/', views.category_update,
         name='category_update'),
    path('categories/<int:pk>/delete/', views.category_delete,
         name='category_delete'),
    path('tables/', views.table_list, name='table_list'),
    path('tables/add/', views.table_create, name='table_create'),
    path('tables/<int:pk>/edit/', views.table_update,
         name='table_update'),
    path('tables/<int:pk>/delete/', views.table_delete,
         name='table_delete'),
    path('orders/', views.order_list, name='order_list'),
    path('orders/add/', views.order_create, name='order_create'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
    path('orders/<int:pk>/edit/', views.order_update,
         name='order_update'),
    path('orders/<int:pk>/delete/', views.order_delete,
         name='order_delete'),
    path('order-items/<int:pk>/delete/', views.order_item_delete,
         name='order_item_delete'),
]
