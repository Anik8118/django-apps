"""URL configuration for the school app."""
from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    # Classes
    path('classes/', views.class_list, name='class_list'),
    path('classes/add/', views.class_create, name='class_create'),
    path('classes/<int:pk>/', views.class_detail, name='class_detail'),
    path('classes/<int:pk>/edit/', views.class_update,
         name='class_update'),
    path('classes/<int:pk>/delete/', views.class_delete,
         name='class_delete'),
    # Subjects
    path('subjects/', views.subject_list, name='subject_list'),
    path('subjects/add/', views.subject_create,
         name='subject_create'),
    path('subjects/<int:pk>/edit/', views.subject_update,
         name='subject_update'),
    path('subjects/<int:pk>/delete/', views.subject_delete,
         name='subject_delete'),
    # Teachers
    path('teachers/', views.teacher_list, name='teacher_list'),
    path('teachers/add/', views.teacher_create,
         name='teacher_create'),
    path('teachers/<int:pk>/', views.teacher_detail,
         name='teacher_detail'),
    path('teachers/<int:pk>/edit/', views.teacher_update,
         name='teacher_update'),
    path('teachers/<int:pk>/delete/', views.teacher_delete,
         name='teacher_delete'),
    # Students
    path('students/', views.student_list, name='student_list'),
    path('students/add/', views.student_create,
         name='student_create'),
    path('students/<int:pk>/', views.student_detail,
         name='student_detail'),
    path('students/<int:pk>/edit/', views.student_update,
         name='student_update'),
    path('students/<int:pk>/delete/', views.student_delete,
         name='student_delete'),
    # Attendance
    path('attendance/', views.attendance_list,
         name='attendance_list'),
    path('attendance/add/', views.attendance_create,
         name='attendance_create'),
    path('attendance/<int:pk>/edit/', views.attendance_update,
         name='attendance_update'),
    path('attendance/<int:pk>/delete/', views.attendance_delete,
         name='attendance_delete'),
    # Exams & results
    path('exams/', views.exam_list, name='exam_list'),
    path('exams/add/', views.exam_create, name='exam_create'),
    path('exams/<int:pk>/', views.exam_detail, name='exam_detail'),
    path('exams/<int:pk>/edit/', views.exam_update,
         name='exam_update'),
    path('exams/<int:pk>/delete/', views.exam_delete,
         name='exam_delete'),
    path('exams/<int:pk>/add-result/', views.result_create,
         name='result_create'),
    path('exams/<int:exam_pk>/results/<int:pk>/delete/',
         views.result_delete, name='result_delete'),
    # Fees
    path('fees/', views.fee_list, name='fee_list'),
    path('fees/add/', views.fee_create, name='fee_create'),
    path('fees/<int:pk>/edit/', views.fee_update, name='fee_update'),
    path('fees/<int:pk>/delete/', views.fee_delete,
         name='fee_delete'),
]
