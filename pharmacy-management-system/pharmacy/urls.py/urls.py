"""URL configuration for the pharmacy app."""
from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    # Medicine categories
    path('categories/', views.category_list, name='category_list'),
    path('categories/add/', views.category_create,
         name='category_create'),
    path('categories/<int:pk>/edit/', views.category_update,
         name='category_update'),
    path('categories/<int:pk>/delete/', views.category_delete,
         name='category_delete'),
    # Suppliers
    path('suppliers/', views.supplier_list, name='supplier_list'),
    path('suppliers/add/', views.supplier_create,
         name='supplier_create'),
    path('suppliers/<int:pk>/', views.supplier_detail,
         name='supplier_detail'),
    path('suppliers/<int:pk>/edit/', views.supplier_update,
         name='supplier_update'),
    path('suppliers/<int:pk>/delete/', views.supplier_delete,
         name='supplier_delete'),
    # Medicines
    path('medicines/', views.medicine_list, name='medicine_list'),
    path('medicines/add/', views.medicine_create,
         name='medicine_create'),
    path('medicines/<int:pk>/', views.medicine_detail,
         name='medicine_detail'),
    path('medicines/<int:pk>/edit/', views.medicine_update,
         name='medicine_update'),
    path('medicines/<int:pk>/delete/', views.medicine_delete,
         name='medicine_delete'),
    # Customers
    path('customers/', views.customer_list, name='customer_list'),
    path('customers/add/', views.customer_create,
         name='customer_create'),
    path('customers/<int:pk>/', views.customer_detail,
         name='customer_detail'),
    path('customers/<int:pk>/edit/', views.customer_update,
         name='customer_update'),
    path('customers/<int:pk>/delete/', views.customer_delete,
         name='customer_delete'),
    # Sales
    path('sales/', views.sale_list, name='sale_list'),
    path('sales/add/', views.sale_create, name='sale_create'),
    path('sales/<int:pk>/', views.sale_detail, name='sale_detail'),
    path('sales/<int:pk>/edit/', views.sale_update,
         name='sale_update'),
    path('sales/<int:pk>/delete/', views.sale_delete,
         name='sale_delete'),
    path('sales/<int:pk>/cancel/', views.sale_cancel,
         name='sale_cancel'),
    path('sales/<int:pk>/add-item/', views.sale_item_create,
         name='sale_item_create'),
    path('sales/<int:sale_pk>/items/<int:pk>/delete/',
         views.sale_item_delete, name='sale_item_delete'),
]
