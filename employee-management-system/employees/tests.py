"""Tests for the Employee Management System."""
from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Department, Employee


def make_employee(department, **kwargs):
    defaults = {
        'employee_id': 'EMP-001',
        'name': 'Rahim Uddin',
        'email': 'rahim@example.com',
        'phone': '01700000001',
        'designation': 'Software Engineer',
        'joining_date': date(2024, 1, 15),
        'salary': Decimal('60000'),
        'status': 'active',
        'address': 'Dhaka, Bangladesh',
    }
    defaults.update(kwargs)
    return Employee.objects.create(department=department, **defaults)


class EmployeeModelTests(TestCase):
    def setUp(self):
        self.eng = Department.objects.create(
            name='Engineering', description='Builds the product',
            location='Dhaka')
        self.hr = Department.objects.create(name='HR', location='Dhaka')
        self.rahim = make_employee(self.eng)
        self.karim = make_employee(
            self.eng, employee_id='EMP-002', name='Karim Ahmed',
            email='karim@example.com', designation='QA Engineer',
            joining_date=date(2025, 6, 1), salary=Decimal('45000'),
            status='on_leave')
        self.sumi = make_employee(
            self.hr, employee_id='EMP-003', name='Sumi Akter',
            email='sumi@example.com', designation='HR Executive',
            joining_date=date(2026, 11, 20), salary=Decimal('40000'),
            status='resigned')

    def test_department_str_and_counts(self):
        self.assertEqual(str(self.eng), 'Engineering')
        self.assertEqual(self.eng.employee_count, 2)
        self.assertEqual(self.eng.active_employee_count, 1)
        self.assertEqual(self.hr.employee_count, 1)

    def test_employee_str(self):
        self.assertEqual(
            str(self.rahim),
            'Rahim Uddin (EMP-001) — Software Engineer')

    def test_negative_salary_rejected(self):
        emp = Employee(
            employee_id='EMP-099', name='Bad Salary',
            email='bad@example.com', department=self.eng,
            designation='Tester', joining_date=date(2026, 1, 1),
            salary=Decimal('-100'), status='active')
        with self.assertRaises(ValidationError):
            emp.full_clean()

    def test_future_joining_date_rejected(self):
        emp = Employee(
            employee_id='EMP-099', name='Future Joiner',
            email='future@example.com', department=self.eng,
            designation='Tester',
            joining_date=timezone.localdate() + timedelta(days=1),
            salary=Decimal('30000'), status='active')
        with self.assertRaises(ValidationError):
            emp.full_clean()

    def test_duplicate_employee_id_rejected(self):
        emp = Employee(
            employee_id='EMP-001', name='Copy',
            email='copy@example.com', department=self.hr,
            designation='Tester', joining_date=date(2026, 1, 1),
            salary=Decimal('30000'), status='active')
        with self.assertRaises(ValidationError):
            emp.full_clean()

    def test_department_delete_is_protected(self):
        from django.db.models.deletion import ProtectedError
        with self.assertRaises(ProtectedError):
            self.eng.delete()


class EmployeeViewTests(TestCase):
    def setUp(self):
        self.eng = Department.objects.create(name='Engineering')
        self.hr = Department.objects.create(name='HR')
        self.rahim = make_employee(self.eng)
        self.karim = make_employee(
            self.eng, employee_id='EMP-002', name='Karim Ahmed',
            email='karim@example.com', designation='QA Engineer',
            joining_date=date(2025, 6, 1), salary=Decimal('45000'),
            status='on_leave')
        self.sumi = make_employee(
            self.hr, employee_id='EMP-003', name='Sumi Akter',
            email='sumi@example.com', designation='HR Executive',
            joining_date=date(2026, 11, 20), salary=Decimal('40000'),
            status='resigned')

    def test_dashboard_counts_and_recent_joiners(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_employees'], 3)
        self.assertEqual(response.context['active_employees'], 1)
        self.assertEqual(response.context['on_leave_employees'], 1)
        self.assertEqual(response.context['resigned_employees'], 1)
        counts = {d.name: d.dept_employee_count
                  for d in response.context['department_counts']}
        self.assertEqual(counts, {'Engineering': 2, 'HR': 1})
        # Most recent joiner first.
        self.assertEqual(response.context['recent_joiners'][0].name,
                         'Sumi Akter')

    def test_employee_list_search_by_name_and_id(self):
        response = self.client.get(reverse('employee_list'), {'q': 'Karim'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['employees']), 1)
        response = self.client.get(reverse('employee_list'),
                                   {'q': 'EMP-003'})
        self.assertEqual(len(response.context['employees']), 1)
        self.assertEqual(response.context['employees'][0].name, 'Sumi Akter')

    def test_employee_list_filter_by_department_and_status(self):
        response = self.client.get(
            reverse('employee_list'), {'department': self.eng.pk})
        self.assertEqual(len(response.context['employees']), 2)
        response = self.client.get(reverse('employee_list'),
                                   {'status': 'active'})
        self.assertEqual(len(response.context['employees']), 1)
        response = self.client.get(
            reverse('employee_list'),
            {'department': self.hr.pk, 'status': 'resigned'})
        self.assertEqual(len(response.context['employees']), 1)

    def test_employee_detail_page(self):
        response = self.client.get(
            reverse('employee_detail', args=[self.rahim.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rahim Uddin')
        self.assertContains(response, 'EMP-001')

    def test_employee_crud(self):
        create = self.client.post(reverse('employee_create'), {
            'employee_id': 'EMP-004', 'name': 'Nusrat Jahan',
            'email': 'nusrat@example.com', 'phone': '01700000004',
            'department': self.eng.pk, 'designation': 'Designer',
            'joining_date': '2026-12-01', 'salary': '50000',
            'status': 'active', 'address': 'Chattogram'})
        self.assertEqual(create.status_code, 302)
        emp = Employee.objects.get(employee_id='EMP-004')
        update = self.client.post(
            reverse('employee_update', args=[emp.pk]), {
                'employee_id': 'EMP-004', 'name': 'Nusrat Jahan',
                'email': 'nusrat@example.com', 'phone': '01700000004',
                'department': self.eng.pk,
                'designation': 'Senior Designer',
                'joining_date': '2026-12-01', 'salary': '55000',
                'status': 'active', 'address': 'Chattogram'})
        self.assertEqual(update.status_code, 302)
        emp.refresh_from_db()
        self.assertEqual(emp.designation, 'Senior Designer')
        self.assertEqual(emp.salary, Decimal('55000'))
        delete = self.client.post(
            reverse('employee_delete', args=[emp.pk]))
        self.assertEqual(delete.status_code, 302)
        self.assertFalse(Employee.objects.filter(pk=emp.pk).exists())

    def test_department_crud_and_pages(self):
        create = self.client.post(reverse('department_create'), {
            'name': 'Sales', 'description': 'Sells the product',
            'location': 'Dhaka'})
        self.assertEqual(create.status_code, 302)
        dept = Department.objects.get(name='Sales')
        update = self.client.post(
            reverse('department_update', args=[dept.pk]), {
                'name': 'Sales', 'description': 'Sells the product',
                'location': 'Sylhet'})
        self.assertEqual(update.status_code, 302)
        dept.refresh_from_db()
        self.assertEqual(dept.location, 'Sylhet')
        delete = self.client.post(
            reverse('department_delete', args=[dept.pk]))
        self.assertEqual(delete.status_code, 302)
        self.assertFalse(Department.objects.filter(pk=dept.pk).exists())
        for name in ('employee_list', 'department_list'):
            self.assertEqual(
                self.client.get(reverse(name)).status_code, 200)

    def test_department_delete_blocked_when_it_has_employees(self):
        response = self.client.post(
            reverse('department_delete', args=[self.eng.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Department.objects.filter(pk=self.eng.pk).exists())
