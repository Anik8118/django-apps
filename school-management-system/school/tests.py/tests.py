"""Tests for the School Management System."""
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (Attendance, Exam, Fee, Result, SchoolClass,
                     Student, Subject, Teacher, grade_for_percentage)


def make_class(name='Class 6', section='A'):
    school_class, _ = SchoolClass.objects.get_or_create(
        name=name, section=section)
    return school_class


def make_subject(name='Mathematics', code='MAT-101'):
    subject, _ = Subject.objects.get_or_create(
        name=name, defaults={'code': code})
    return subject


def make_teacher(subject=None):
    return Teacher.objects.create(
        first_name='Rahim', last_name='Uddin',
        subject=subject or make_subject(),
        qualification='B.Sc. in Mathematics',
        phone='01711111111', email='rahim@example.com')


def make_student(school_class=None, admission_number='ADM-2026-001'):
    return Student.objects.create(
        first_name='Karim', last_name='Hasan',
        admission_number=admission_number,
        school_class=school_class or make_class(),
        admission_date=date(2026, 1, 10),
        guardian_name='Abdul Hasan', guardian_phone='01722222222')


def make_exam(school_class=None, subject=None, total_marks=100):
    return Exam.objects.create(
        name='Mid-Term Exam 2026',
        subject=subject or make_subject(),
        school_class=school_class or make_class(),
        exam_date=date(2026, 12, 20), total_marks=total_marks)


class GradeHelperTests(TestCase):
    def test_grade_boundaries(self):
        self.assertEqual(grade_for_percentage(100), 'A+')
        self.assertEqual(grade_for_percentage(80), 'A+')
        self.assertEqual(grade_for_percentage(79.9), 'A')
        self.assertEqual(grade_for_percentage(70), 'A')
        self.assertEqual(grade_for_percentage(60), 'B')
        self.assertEqual(grade_for_percentage(50), 'C')
        self.assertEqual(grade_for_percentage(40), 'D')
        self.assertEqual(grade_for_percentage(39.9), 'F')
        self.assertEqual(grade_for_percentage(0), 'F')


class ClassAndSubjectTests(TestCase):
    def test_class_str(self):
        self.assertEqual(str(make_class()), 'Class 6 — Section A')

    def test_duplicate_class_section_blocked(self):
        make_class()
        with self.assertRaises(ValidationError):
            SchoolClass.objects.create(name='Class 6', section='A')

    def test_same_name_different_section_allowed(self):
        make_class()
        other = SchoolClass.objects.create(
            name='Class 6', section='B')
        self.assertEqual(other.section, 'B')

    def test_subject_code_unique(self):
        make_subject()
        with self.assertRaises(ValidationError):
            Subject.objects.create(name='Physics', code='MAT-101')

    def test_class_with_students_cannot_be_deleted(self):
        school_class = make_class()
        make_student(school_class=school_class)
        with self.assertRaises(Exception):
            school_class.delete()


class TeacherTests(TestCase):
    def test_teacher_str(self):
        self.assertEqual(str(make_teacher()), 'Rahim Uddin')

    def test_teacher_classes_assignment(self):
        teacher = make_teacher()
        school_class = make_class()
        teacher.classes.add(school_class)
        self.assertIn(school_class, teacher.classes.all())
        self.assertEqual(school_class.teacher_count, 1)


class StudentTests(TestCase):
    def test_student_str(self):
        self.assertEqual(str(make_student()), 'Karim Hasan')

    def test_admission_number_unique(self):
        make_student()
        with self.assertRaises(ValidationError):
            make_student(admission_number='ADM-2026-001')

    def test_attendance_percentage_none_when_unmarked(self):
        self.assertIsNone(make_student().attendance_percentage)

    def test_attendance_percentage_counts_late_as_present(self):
        student = make_student()
        today = timezone.localdate()
        Attendance.objects.create(
            student=student, date=today, status='present')
        Attendance.objects.create(
            student=student, date=today - timedelta(days=1),
            status='late')
        Attendance.objects.create(
            student=student, date=today - timedelta(days=2),
            status='absent')
        self.assertEqual(student.attendance_percentage, 66.7)


class AttendanceTests(TestCase):
    def test_duplicate_attendance_same_day_blocked(self):
        student = make_student()
        today = timezone.localdate()
        Attendance.objects.create(
            student=student, date=today, status='present')
        with self.assertRaises(ValidationError):
            Attendance.objects.create(
                student=student, date=today, status='absent')

    def test_same_student_different_day_allowed(self):
        student = make_student()
        today = timezone.localdate()
        Attendance.objects.create(
            student=student, date=today, status='present')
        record = Attendance.objects.create(
            student=student, date=today - timedelta(days=1),
            status='absent')
        self.assertEqual(record.status, 'absent')

    def test_different_students_same_day_allowed(self):
        school_class = make_class()
        first = make_student(school_class=school_class)
        second = make_student(
            school_class=school_class,
            admission_number='ADM-2026-002')
        today = timezone.localdate()
        Attendance.objects.create(
            student=first, date=today, status='present')
        record = Attendance.objects.create(
            student=second, date=today, status='late')
        self.assertEqual(record.status, 'late')


class ResultTests(TestCase):
    def test_grade_auto_calculated(self):
        exam = make_exam()
        student = make_student()
        result = Result.objects.create(
            exam=exam, student=student,
            marks_obtained=Decimal('85'))
        self.assertEqual(result.grade, 'A+')
        self.assertEqual(result.percentage, 85.0)
        self.assertTrue(result.passed)

    def test_failing_grade(self):
        exam = make_exam()
        student = make_student()
        result = Result.objects.create(
            exam=exam, student=student,
            marks_obtained=Decimal('30'))
        self.assertEqual(result.grade, 'F')
        self.assertFalse(result.passed)

    def test_marks_above_100_blocked(self):
        exam = make_exam()
        student = make_student()
        with self.assertRaises(ValidationError):
            Result.objects.create(
                exam=exam, student=student,
                marks_obtained=Decimal('101'))

    def test_marks_below_zero_blocked(self):
        exam = make_exam()
        student = make_student()
        with self.assertRaises(ValidationError):
            Result.objects.create(
                exam=exam, student=student,
                marks_obtained=Decimal('-5'))

    def test_marks_above_exam_total_blocked(self):
        exam = make_exam(total_marks=50)
        student = make_student()
        with self.assertRaises(ValidationError):
            Result.objects.create(
                exam=exam, student=student,
                marks_obtained=Decimal('60'))

    def test_duplicate_result_same_exam_blocked(self):
        exam = make_exam()
        student = make_student()
        Result.objects.create(
            exam=exam, student=student,
            marks_obtained=Decimal('70'))
        with self.assertRaises(ValidationError):
            Result.objects.create(
                exam=exam, student=student,
                marks_obtained=Decimal('80'))

    def test_result_for_student_of_other_class_blocked(self):
        exam = make_exam()
        other_class = make_class(name='Class 7', section='A')
        outsider = make_student(
            school_class=other_class,
            admission_number='ADM-2026-009')
        with self.assertRaises(ValidationError):
            Result.objects.create(
                exam=exam, student=outsider,
                marks_obtained=Decimal('70'))

    def test_exam_average_marks(self):
        exam = make_exam()
        first = make_student()
        second = make_student(
            admission_number='ADM-2026-002')
        Result.objects.create(
            exam=exam, student=first,
            marks_obtained=Decimal('80'))
        Result.objects.create(
            exam=exam, student=second,
            marks_obtained=Decimal('60'))
        self.assertEqual(exam.average_marks, 70.0)


class FeeTests(TestCase):
    def test_overpayment_blocked(self):
        student = make_student()
        with self.assertRaises(ValidationError):
            Fee.objects.create(
                student=student, fee_type='tuition',
                amount=Decimal('1000.00'),
                amount_paid=Decimal('1000.01'))

    def test_fee_status_due_partial_paid(self):
        student = make_student()
        due = Fee.objects.create(
            student=student, fee_type='tuition',
            amount=Decimal('1000.00'),
            amount_paid=Decimal('0.00'))
        self.assertEqual(due.status, 'due')
        self.assertEqual(due.balance_due, Decimal('1000.00'))
        due.amount_paid = Decimal('400.00')
        due.save()
        self.assertEqual(due.status, 'partial')
        self.assertEqual(due.balance_due, Decimal('600.00'))
        due.amount_paid = Decimal('1000.00')
        due.save()
        self.assertEqual(due.status, 'paid')
        self.assertEqual(due.balance_due, Decimal('0.00'))

    def test_overdue_fee(self):
        student = make_student()
        fee = Fee.objects.create(
            student=student, fee_type='exam',
            amount=Decimal('500.00'),
            amount_paid=Decimal('0.00'),
            due_date=timezone.localdate() - timedelta(days=1))
        self.assertTrue(fee.is_overdue)
        fee.amount_paid = Decimal('500.00')
        fee.save()
        self.assertFalse(fee.is_overdue)


class ViewTests(TestCase):
    def setUp(self):
        self.school_class = make_class()
        self.subject = make_subject()
        self.teacher = make_teacher(subject=self.subject)
        self.student = make_student(school_class=self.school_class)
        self.exam = make_exam(
            school_class=self.school_class, subject=self.subject)
        self.today = timezone.localdate()

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Students')

    def test_list_pages_return_200(self):
        for name in ('class_list', 'subject_list', 'teacher_list',
                     'student_list', 'attendance_list', 'exam_list',
                     'fee_list'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)

    def test_detail_pages_return_200(self):
        for name, pk in (('class_detail', self.school_class.pk),
                         ('teacher_detail', self.teacher.pk),
                         ('student_detail', self.student.pk),
                         ('exam_detail', self.exam.pk)):
            with self.subTest(page=name):
                response = self.client.get(reverse(name, args=[pk]))
                self.assertEqual(response.status_code, 200)

    def test_dashboard_shows_counts_and_fees(self):
        Fee.objects.create(
            student=self.student, fee_type='tuition',
            amount=Decimal('2000.00'),
            amount_paid=Decimal('1500.00'))
        Attendance.objects.create(
            student=self.student, date=self.today,
            status='present')
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, '1')
        self.assertContains(response, '৳2000')
        self.assertContains(response, '৳1500')
        self.assertContains(response, '৳500')

    def test_create_student_via_post(self):
        response = self.client.post(reverse('student_create'), {
            'first_name': 'Salma', 'last_name': 'Begum',
            'admission_number': 'ADM-2026-050',
            'school_class': self.school_class.pk,
            'admission_date': '2026-01-15',
            'guardian_name': 'Hossain Ali',
            'guardian_phone': '01733333333',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Student.objects.filter(
            admission_number='ADM-2026-050').exists())

    def test_create_attendance_via_post(self):
        response = self.client.post(reverse('attendance_create'), {
            'student': self.student.pk,
            'date': self.today.isoformat(),
            'status': 'late',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Attendance.objects.filter(
            student=self.student, date=self.today).exists())

    def test_duplicate_attendance_via_post_is_rejected(self):
        Attendance.objects.create(
            student=self.student, date=self.today,
            status='present')
        response = self.client.post(reverse('attendance_create'), {
            'student': self.student.pk,
            'date': self.today.isoformat(),
            'status': 'absent',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Attendance.objects.filter(
            student=self.student, date=self.today).count(), 1)

    def test_create_result_via_post_shows_grade(self):
        response = self.client.post(
            reverse('result_create', args=[self.exam.pk]), {
                'student': self.student.pk,
                'marks_obtained': '88',
            })
        self.assertEqual(response.status_code, 302)
        result = Result.objects.get(
            exam=self.exam, student=self.student)
        self.assertEqual(result.grade, 'A+')

    def test_create_fee_overpayment_via_post_is_rejected(self):
        response = self.client.post(reverse('fee_create'), {
            'student': self.student.pk,
            'fee_type': 'tuition',
            'amount': '1000.00',
            'amount_paid': '1500.00',
            'due_date': self.today.isoformat(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Fee.objects.count(), 0)

    def test_search_students(self):
        response = self.client.get(
            reverse('student_list'), {'q': 'Karim'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Karim Hasan')
        response = self.client.get(
            reverse('student_list'), {'q': 'Nobody'})
        self.assertNotContains(response, 'Karim Hasan')

    def test_admin_login_page_returns_200(self):
        User.objects.create_superuser(
            'admin', 'admin@example.com', 'password123')
        self.client.login(username='admin', password='password123')
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 200)
        response = self.client.get('/admin/school/student/')
        self.assertEqual(response.status_code, 200)
