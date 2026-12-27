"""URL configuration for the crm app."""
from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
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
    # Contacts
    path('contacts/', views.contact_list, name='contact_list'),
    path('contacts/add/', views.contact_create,
         name='contact_create'),
    path('customers/<int:customer_pk>/contacts/add/',
         views.contact_create, name='customer_contact_create'),
    path('contacts/<int:pk>/', views.contact_detail,
         name='contact_detail'),
    path('contacts/<int:pk>/edit/', views.contact_update,
         name='contact_update'),
    path('contacts/<int:pk>/delete/', views.contact_delete,
         name='contact_delete'),
    # Deals
    path('deals/', views.deal_list, name='deal_list'),
    path('deals/add/', views.deal_create, name='deal_create'),
    path('customers/<int:customer_pk>/deals/add/',
         views.deal_create, name='customer_deal_create'),
    path('deals/<int:pk>/', views.deal_detail, name='deal_detail'),
    path('deals/<int:pk>/edit/', views.deal_update,
         name='deal_update'),
    path('deals/<int:pk>/delete/', views.deal_delete,
         name='deal_delete'),
    path('deals/<int:pk>/close/<str:result>/',
         views.deal_close, name='deal_close'),
    # Interactions
    path('interactions/', views.interaction_list,
         name='interaction_list'),
    path('interactions/add/', views.interaction_create,
         name='interaction_create'),
    path('customers/<int:customer_pk>/interactions/add/',
         views.interaction_create,
         name='customer_interaction_create'),
    path('interactions/<int:pk>/', views.interaction_detail,
         name='interaction_detail'),
    path('interactions/<int:pk>/edit/', views.interaction_update,
         name='interaction_update'),
    path('interactions/<int:pk>/delete/', views.interaction_delete,
         name='interaction_delete'),
    path('interactions/follow-ups/', views.follow_up_list,
         name='follow_up_list'),
]
