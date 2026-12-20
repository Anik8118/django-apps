"""Admin for the Online Course Management System."""
from django.contrib import admin

from .models import Category, Course, Enrollment, Lesson, Student


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 0
    fields = ('order', 'title', 'duration_minutes')


class EnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 0
    fields = ('student', 'course', 'status', 'progress', 'enrolled_date')
    readonly_fields = ('enrolled_date',)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'course_count')
    search_fields = ('name', 'description')
    ordering = ('name',)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'instructor', 'price',
                    'duration', 'status', 'enrollment_count')
    list_filter = ('category', 'status')
    search_fields = ('title', 'instructor', 'description')
    ordering = ('title',)
    inlines = [LessonInline, EnrollmentInline]


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'phone', 'email',
                    'enrollment_count', 'total_spent')
    search_fields = ('first_name', 'last_name', 'email', 'phone')
    ordering = ('last_name', 'first_name')
    inlines = [EnrollmentInline]


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'course', 'enrolled_date',
                    'status', 'progress')
    list_filter = ('status', 'course__category', 'enrolled_date')
    search_fields = ('student__first_name', 'student__last_name',
                     'course__title')
    date_hierarchy = 'enrolled_date'
    ordering = ('-enrolled_date',)


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ('order', 'title', 'course', 'duration_minutes')
    list_filter = ('course',)
    search_fields = ('title', 'course__title')
    ordering = ('course', 'order')
