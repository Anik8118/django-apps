"""Tests for the Online Course Management System."""
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import reverse

from .models import Category, Course, Enrollment, Lesson, Student


class CategoryModelTests(TestCase):
    def test_category_str(self):
        category = Category.objects.create(name='Programming')
        self.assertEqual(str(category), 'Programming')

    def test_category_name_must_be_unique(self):
        Category.objects.create(name='Design')
        with self.assertRaises(ValidationError):
            Category.objects.create(name='Design')

    def test_category_course_count(self):
        category = Category.objects.create(name='Data Science')
        Course.objects.create(
            title='Python for Data', category=category,
            instructor='Tanvir Ahmed', price='3000.00',
            duration='8 weeks', status='published')
        self.assertEqual(category.course_count, 1)


class CourseModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Programming')

    def make_course(self, **kwargs):
        defaults = {
            'title': 'Django Basics', 'category': self.category,
            'instructor': 'Rahim Uddin', 'price': '2500.00',
            'duration': '6 weeks', 'status': 'published',
        }
        defaults.update(kwargs)
        return Course.objects.create(**defaults)

    def test_course_str(self):
        course = self.make_course()
        self.assertEqual(str(course), 'Django Basics')

    def test_course_is_draft_by_default(self):
        course = Course.objects.create(
            title='Draft Course', category=self.category,
            instructor='Karim Ali', price='1000.00', duration='4 weeks')
        self.assertEqual(course.status, 'draft')
        self.assertFalse(course.is_published)

    def test_negative_price_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_course(title='Bad Price', price='-100.00')

    def test_zero_price_allowed_for_free_course(self):
        course = self.make_course(title='Free Course', price='0.00')
        self.assertEqual(course.price, Decimal('0.00'))

    def test_lesson_count_and_total_minutes(self):
        course = self.make_course()
        Lesson.objects.create(course=course, title='Intro', order=1,
                              duration_minutes=30)
        Lesson.objects.create(course=course, title='Models', order=2,
                              duration_minutes=45)
        self.assertEqual(course.lesson_count, 2)
        self.assertEqual(course.total_lesson_minutes, 75)


class StudentModelTests(TestCase):
    def setUp(self):
        self.student = Student.objects.create(
            first_name='Ayesha', last_name='Khan',
            phone='01833333333', email='ayesha@example.com')

    def test_student_str(self):
        self.assertEqual(str(self.student), 'Ayesha Khan')

    def test_student_email_must_be_unique(self):
        with self.assertRaises(ValidationError):
            Student.objects.create(
                first_name='Nusrat', last_name='Jahan',
                phone='01555555555', email='ayesha@example.com')

    def test_student_starts_with_no_enrollments(self):
        self.assertEqual(self.student.enrollment_count, 0)
        self.assertEqual(self.student.total_spent, Decimal('0.00'))


class EnrollmentModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Programming')
        self.course = Course.objects.create(
            title='Django Basics', category=self.category,
            instructor='Rahim Uddin', price='2500.00',
            duration='6 weeks', status='published')
        self.other_course = Course.objects.create(
            title='React Basics', category=self.category,
            instructor='Karim Ali', price='2000.00',
            duration='5 weeks', status='published')
        self.student = Student.objects.create(
            first_name='Tanvir', last_name='Ahmed',
            phone='01944444444', email='tanvir@example.com')
        self.other_student = Student.objects.create(
            first_name='Sakib', last_name='Hossain',
            phone='01666666666', email='sakib@example.com')

    def make_enrollment(self, student=None, course=None, **kwargs):
        defaults = {'status': 'active', 'progress': 0}
        defaults.update(kwargs)
        return Enrollment.objects.create(
            student=student or self.student,
            course=course or self.course, **defaults)

    def test_enrollment_str(self):
        enrollment = self.make_enrollment()
        self.assertEqual(
            str(enrollment), 'Tanvir Ahmed enrolled in Django Basics')

    def test_enrollment_is_active_by_default(self):
        enrollment = self.make_enrollment()
        self.assertEqual(enrollment.status, 'active')
        self.assertTrue(enrollment.is_active)
        self.assertIsNotNone(enrollment.enrolled_date)

    def test_duplicate_enrollment_blocked(self):
        self.make_enrollment()
        with self.assertRaises(ValidationError):
            self.make_enrollment()

    def test_duplicate_enrollment_blocked_at_db_level(self):
        self.make_enrollment()
        with self.assertRaises((ValidationError, IntegrityError)):
            Enrollment.objects.create(
                student=self.student, course=self.course)

    def test_same_student_other_course_allowed(self):
        self.make_enrollment()
        second = self.make_enrollment(course=self.other_course)
        self.assertEqual(second.course, self.other_course)

    def test_same_course_other_student_allowed(self):
        self.make_enrollment()
        second = self.make_enrollment(student=self.other_student)
        self.assertEqual(second.student, self.other_student)

    def test_progress_over_100_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_enrollment(progress=101)

    def test_progress_below_0_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_enrollment(progress=-5)

    def test_progress_100_allowed(self):
        enrollment = self.make_enrollment(progress=100)
        self.assertEqual(enrollment.progress, 100)

    def test_progress_0_allowed(self):
        enrollment = self.make_enrollment(progress=0)
        self.assertEqual(enrollment.progress, 0)

    def test_editing_own_enrollment_does_not_clash_with_itself(self):
        enrollment = self.make_enrollment(progress=20)
        enrollment.progress = 50
        enrollment.save()  # Must not raise for its own record.
        self.assertEqual(enrollment.progress, 50)

    def test_complete_sets_progress_100(self):
        enrollment = self.make_enrollment(progress=80)
        enrollment.complete()
        self.assertEqual(enrollment.status, 'completed')
        self.assertEqual(enrollment.progress, 100)

    def test_complete_non_active_rejected(self):
        enrollment = self.make_enrollment()
        enrollment.drop()
        with self.assertRaises(ValidationError):
            enrollment.complete()

    def test_drop_active_enrollment(self):
        enrollment = self.make_enrollment()
        enrollment.drop()
        self.assertEqual(enrollment.status, 'dropped')

    def test_drop_completed_rejected(self):
        enrollment = self.make_enrollment()
        enrollment.complete()
        with self.assertRaises(ValidationError):
            enrollment.drop()

    def test_student_total_spent_sums_active_enrollments(self):
        self.make_enrollment()
        self.make_enrollment(course=self.other_course)
        self.student.refresh_from_db()
        self.assertEqual(self.student.total_spent, Decimal('4500.00'))

    def test_student_total_spent_excludes_dropped(self):
        first = self.make_enrollment()
        self.make_enrollment(course=self.other_course)
        first.drop()
        self.student.refresh_from_db()
        self.assertEqual(self.student.total_spent, Decimal('2000.00'))


class LessonModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Programming')
        self.course = Course.objects.create(
            title='Django Basics', category=self.category,
            instructor='Rahim Uddin', price='2500.00',
            duration='6 weeks', status='published')

    def test_lesson_str(self):
        lesson = Lesson.objects.create(
            course=self.course, title='Intro to Django', order=1,
            duration_minutes=30)
        self.assertEqual(
            str(lesson), 'Django Basics — Lesson 1: Intro to Django')

    def test_lessons_ordered_by_order(self):
        Lesson.objects.create(course=self.course, title='Second',
                              order=2, duration_minutes=20)
        Lesson.objects.create(course=self.course, title='First',
                              order=1, duration_minutes=10)
        titles = [lesson.title for lesson in self.course.lessons.all()]
        self.assertEqual(titles, ['First', 'Second'])

    def test_lesson_order_must_be_positive(self):
        with self.assertRaises(ValidationError):
            Lesson.objects.create(course=self.course, title='Bad',
                                  order=0, duration_minutes=10)

    def test_deleting_course_deletes_its_lessons(self):
        Lesson.objects.create(course=self.course, title='Intro',
                              order=1, duration_minutes=30)
        self.assertEqual(Lesson.objects.count(), 1)
        self.course.delete()
        self.assertEqual(Lesson.objects.count(), 0)


class CourseViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name='Programming')
        self.other_category = Category.objects.create(name='Design')
        self.course = Course.objects.create(
            title='Django Basics', category=self.category,
            instructor='Rahim Uddin', price='2500.00',
            duration='6 weeks', status='published')
        self.student = Student.objects.create(
            first_name='Tanvir', last_name='Ahmed',
            phone='01944444444', email='tanvir@example.com')

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Courses')

    def test_dashboard_stats(self):
        Enrollment.objects.create(
            student=self.student, course=self.course, progress=40)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['total_courses'], 1)
        self.assertEqual(response.context['published_courses'], 1)
        self.assertEqual(response.context['total_students'], 1)
        self.assertEqual(response.context['total_enrollments'], 1)
        self.assertEqual(response.context['active_enrollments'], 1)
        self.assertEqual(response.context['revenue'],
                         Decimal('2500.00'))

    def test_dashboard_revenue_counts_only_active_enrollments(self):
        active = Enrollment.objects.create(
            student=self.student, course=self.course)
        other_student = Student.objects.create(
            first_name='Sakib', last_name='Hossain',
            phone='01666666666', email='sakib@example.com')
        dropped = Enrollment.objects.create(
            student=other_student, course=self.course)
        dropped.drop()
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['revenue'],
                         Decimal('2500.00'))
        self.assertEqual(response.context['total_enrollments'], 2)

    def test_dashboard_revenue_excludes_completed(self):
        enrollment = Enrollment.objects.create(
            student=self.student, course=self.course)
        enrollment.complete()
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['revenue'], Decimal('0.00'))

    def test_dashboard_revenue_sums_multiple_active(self):
        other_course = Course.objects.create(
            title='React Basics', category=self.category,
            instructor='Karim Ali', price='2000.00',
            duration='5 weeks', status='published')
        Enrollment.objects.create(student=self.student,
                                  course=self.course)
        Enrollment.objects.create(student=self.student,
                                  course=other_course)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['revenue'],
                         Decimal('4500.00'))

    def test_course_pages_return_200(self):
        for url_name, kwargs in [
                ('course_list', {}),
                ('course_detail', {'pk': self.course.pk}),
                ('course_create', {}),
                ('course_update', {'pk': self.course.pk}),
                ('course_delete', {'pk': self.course.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_student_pages_return_200(self):
        for url_name, kwargs in [
                ('student_list', {}),
                ('student_detail', {'pk': self.student.pk}),
                ('student_create', {}),
                ('student_update', {'pk': self.student.pk}),
                ('student_delete', {'pk': self.student.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_enrollment_pages_return_200(self):
        enrollment = Enrollment.objects.create(
            student=self.student, course=self.course)
        for url_name, kwargs in [
                ('enrollment_list', {}),
                ('enrollment_detail', {'pk': enrollment.pk}),
                ('enrollment_create', {}),
                ('enrollment_update', {'pk': enrollment.pk}),
                ('enrollment_delete', {'pk': enrollment.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_category_and_lesson_pages_return_200(self):
        lesson = Lesson.objects.create(
            course=self.course, title='Intro', order=1,
            duration_minutes=30)
        for url_name, kwargs in [
                ('category_list', {}),
                ('category_create', {}),
                ('category_update', {'pk': self.category.pk}),
                ('category_delete', {'pk': self.category.pk}),
                ('lesson_create', {'course_pk': self.course.pk}),
                ('lesson_update', {'pk': lesson.pk}),
                ('lesson_delete', {'pk': lesson.pk})]:
            response = self.client.get(reverse(url_name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200, url_name)

    def test_create_course_via_form(self):
        response = self.client.post(reverse('course_create'), {
            'title': 'Python Basics', 'category': self.category.pk,
            'instructor': 'Nusrat Jahan', 'price': '1800.00',
            'duration': '4 weeks', 'status': 'published',
            'description': ''})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Course.objects.filter(title='Python Basics').exists())

    def test_negative_price_form_rejected(self):
        response = self.client.post(reverse('course_create'), {
            'title': 'Bad Course', 'category': self.category.pk,
            'instructor': 'Nusrat Jahan', 'price': '-500.00',
            'duration': '4 weeks', 'status': 'draft',
            'description': ''})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Course.objects.filter(title='Bad Course').exists())

    def test_create_student_via_form(self):
        response = self.client.post(reverse('student_create'), {
            'first_name': 'Nusrat', 'last_name': 'Jahan',
            'phone': '01555555555', 'email': 'nusrat@example.com',
            'address': ''})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Student.objects.filter(email='nusrat@example.com').exists())

    def test_create_enrollment_via_form(self):
        response = self.client.post(reverse('enrollment_create'), {
            'student': self.student.pk, 'course': self.course.pk,
            'status': 'active', 'progress': 10})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Enrollment.objects.count(), 1)

    def test_duplicate_enrollment_form_rejected(self):
        Enrollment.objects.create(
            student=self.student, course=self.course)
        response = self.client.post(reverse('enrollment_create'), {
            'student': self.student.pk, 'course': self.course.pk,
            'status': 'active', 'progress': 0})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Enrollment.objects.count(), 1)
        self.assertContains(response, 'already enrolled')

    def test_progress_over_100_form_rejected(self):
        response = self.client.post(reverse('enrollment_create'), {
            'student': self.student.pk, 'course': self.course.pk,
            'status': 'active', 'progress': 150})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_complete_action_sets_100_percent(self):
        enrollment = Enrollment.objects.create(
            student=self.student, course=self.course, progress=70)
        response = self.client.post(
            reverse('enrollment_complete', args=[enrollment.pk]))
        self.assertEqual(response.status_code, 302)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, 'completed')
        self.assertEqual(enrollment.progress, 100)

    def test_drop_action(self):
        enrollment = Enrollment.objects.create(
            student=self.student, course=self.course)
        response = self.client.post(
            reverse('enrollment_drop', args=[enrollment.pk]))
        self.assertEqual(response.status_code, 302)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, 'dropped')

    def test_course_list_search_and_filter(self):
        response = self.client.get(
            reverse('course_list'),
            {'q': 'Django', 'category': self.category.pk,
             'status': 'published'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Django Basics')
        response = self.client.get(
            reverse('course_list'), {'status': 'draft'})
        self.assertNotContains(response, 'Django Basics')

    def test_enrollment_list_status_filter(self):
        Enrollment.objects.create(
            student=self.student, course=self.course, status='active')
        response = self.client.get(
            reverse('enrollment_list'), {'status': 'dropped'})
        self.assertEqual(response.status_code, 200)
        # The active enrollment must not be in the filtered list
        # (the student name still appears in the filter dropdown).
        self.assertEqual(list(response.context['enrollments']), [])
        self.assertContains(response, 'No enrollments yet')

    def test_create_lesson_via_form(self):
        response = self.client.post(
            reverse('lesson_create', args=[self.course.pk]), {
                'course': self.course.pk, 'title': 'Getting Started',
                'order': 1, 'duration_minutes': 25})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Lesson.objects.filter(title='Getting Started').exists())


class AdminTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')
        self.client.force_login(self.admin)
        self.category = Category.objects.create(name='Programming')
        self.course = Course.objects.create(
            title='Django Basics', category=self.category,
            instructor='Rahim Uddin', price='2500.00',
            duration='6 weeks', status='published')
        self.student = Student.objects.create(
            first_name='Sakib', last_name='Hossain',
            phone='01666666666', email='sakib@example.com')
        self.enrollment = Enrollment.objects.create(
            student=self.student, course=self.course, progress=25)
        self.lesson = Lesson.objects.create(
            course=self.course, title='Intro', order=1,
            duration_minutes=30)

    def test_admin_index_returns_200(self):
        response = self.client.get(reverse('admin:index'))
        self.assertEqual(response.status_code, 200)

    def test_admin_course_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:courses_course_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Django Basics')

    def test_admin_student_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:courses_student_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sakib')

    def test_admin_enrollment_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:courses_enrollment_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sakib')

    def test_admin_category_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:courses_category_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Programming')

    def test_admin_lesson_changelist_returns_200(self):
        response = self.client.get(
            reverse('admin:courses_lesson_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Intro')
