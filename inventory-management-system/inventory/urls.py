"""URL configuration for the inventory app."""
from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('products/', views.ProductListView.as_view(), name='product_list'),
    path('products/add/', views.ProductCreateView.as_view(),
         name='product_add'),
    path('products/<int:pk>/', views.ProductDetailView.as_view(),
         name='product_detail'),
    path('products/<int:pk>/edit/', views.ProductUpdateView.as_view(),
         name='product_edit'),
    path('products/<int:pk>/delete/', views.ProductDeleteView.as_view(),
         name='product_delete'),
    path('products/<int:pk>/stock/', views.stock_movement_create,
         name='product_stock'),
    path('categories/', views.CategoryListView.as_view(),
         name='category_list'),
    path('categories/add/', views.CategoryCreateView.as_view(),
         name='category_add'),
    path('categories/<int:pk>/edit/', views.CategoryUpdateView.as_view(),
         name='category_edit'),
    path('categories/<int:pk>/delete/', views.CategoryDeleteView.as_view(),
         name='category_delete'),
    path('suppliers/', views.SupplierListView.as_view(),
         name='supplier_list'),
    path('suppliers/add/', views.SupplierCreateView.as_view(),
         name='supplier_add'),
    path('suppliers/<int:pk>/edit/', views.SupplierUpdateView.as_view(),
         name='supplier_edit'),
    path('suppliers/<int:pk>/delete/', views.SupplierDeleteView.as_view(),
         name='supplier_delete'),
    path('movements/', views.StockMovementListView.as_view(),
         name='movement_list'),
    path('movements/add/', views.stock_movement_create,
         name='movement_add'),
]
