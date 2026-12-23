"""Admin for the School Management System."""
from django.contrib import admin

from .models import (Attendance, Exam, Fee, Result, SchoolClass,
                     Student, Subject, Teacher)


class ResultInline(admin.TabularInline):
    model = Result
    extra = 0
    fields = ('student', 'marks_obtained', 'grade', 'passed')
    readonly_fields = ('grade', 'passed')


@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin):
    list_display = ('name', 'section', 'room_number',
                    'student_count', 'teacher_count')
    search_fields = ('name', 'section', 'room_number')
    ordering = ('name', 'section')


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'teacher_count')
    search_fields = ('name', 'code')
    ordering = ('name',)


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'subject',
                    'qualification', 'phone', 'email',
                    'joining_date')
    list_filter = ('subject', 'joining_date')
    search_fields = ('first_name', 'last_name', 'qualification',
                     'phone', 'email')
    filter_horizontal = ('classes',)
    ordering = ('last_name', 'first_name')


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'admission_number',
                    'school_class', 'admission_date', 'guardian_name',
                    'guardian_phone', 'attendance_percentage',
                    'total_fees_due')
    list_filter = ('school_class', 'admission_date')
    search_fields = ('first_name', 'last_name', 'admission_number',
                     'guardian_name', 'guardian_phone')
    date_hierarchy = 'admission_date'
    ordering = ('school_class', 'last_name', 'first_name')


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'status', 'remarks')
    list_filter = ('status', 'date')
    search_fields = ('student__first_name', 'student__last_name',
                     'student__admission_number')
    date_hierarchy = 'date'
    ordering = ('-date',)


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'school_class', 'exam_date',
                    'total_marks', 'result_count', 'average_marks')
    list_filter = ('subject', 'school_class', 'exam_date')
    search_fields = ('name', 'subject__name')
    date_hierarchy = 'exam_date'
    ordering = ('-exam_date',)
    inlines = [ResultInline]


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ('student', 'exam', 'marks_obtained',
                    'percentage', 'grade', 'passed')
    list_filter = ('exam', 'exam__subject')
    search_fields = ('student__first_name', 'student__last_name',
                     'exam__name')
    ordering = ('-exam__exam_date',)


@admin.register(Fee)
class FeeAdmin(admin.ModelAdmin):
    list_display = ('student', 'fee_type', 'amount', 'amount_paid',
                    'balance_due', 'status_display', 'due_date',
                    'is_overdue')
    list_filter = ('fee_type', 'due_date')
    search_fields = ('student__first_name', 'student__last_name',
                     'student__admission_number')
    date_hierarchy = 'due_date'
    ordering = ('-due_date',)
