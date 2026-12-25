"""URL configuration for the jobs app."""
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
    # Companies
    path('companies/', views.company_list, name='company_list'),
    path('companies/add/', views.company_create,
         name='company_create'),
    path('companies/<int:pk>/', views.company_detail,
         name='company_detail'),
    path('companies/<int:pk>/edit/', views.company_update,
         name='company_update'),
    path('companies/<int:pk>/delete/', views.company_delete,
         name='company_delete'),
    # Jobs
    path('jobs/', views.job_list, name='job_list'),
    path('jobs/add/', views.job_create, name='job_create'),
    path('jobs/<int:pk>/', views.job_detail, name='job_detail'),
    path('jobs/<int:pk>/edit/', views.job_update,
         name='job_update'),
    path('jobs/<int:pk>/delete/', views.job_delete,
         name='job_delete'),
    # Applications
    path('applications/', views.application_list,
         name='application_list'),
    path('applications/add/', views.application_create,
         name='application_create'),
    path('applications/<int:pk>/', views.application_detail,
         name='application_detail'),
    path('applications/<int:pk>/edit/', views.application_update,
         name='application_update'),
    path('applications/<int:pk>/delete/', views.application_delete,
         name='application_delete'),
]
