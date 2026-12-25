"""Tests for the Job Portal."""
from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Application, Category, Company, Job


def make_category(name='Software Development'):
    category, _ = Category.objects.get_or_create(
        name=name, defaults={'description': 'Software jobs'})
    return category


def make_company(name='Tech Solutions Ltd.',
                 location='Dhaka'):
    company, _ = Company.objects.get_or_create(
        name=name, defaults={
            'website': 'https://example.com',
            'location': location,
            'description': 'A software company'})
    return company


def make_job(title='Junior Software Engineer',
             category=None, company=None, days_to_deadline=30,
             job_type='full_time', is_active=True,
             salary_min=Decimal('40000.00'),
             salary_max=Decimal('60000.00')):
    return Job.objects.create(
        title=title, description='Build and maintain web apps',
        company=company or make_company(),
        category=category or make_category(),
        location='Dhaka',
        salary_min=salary_min, salary_max=salary_max,
        job_type=job_type,
        application_deadline=date.today()
        + timedelta(days=days_to_deadline),
        is_active=is_active)


def make_application(job=None, name='Karim Hasan',
                     email='karim@example.com',
                     phone='01711111111'):
    return Application.objects.create(
        job=job or make_job(), applicant_name=name,
        applicant_email=email, applicant_phone=phone,
        resume_link='https://example.com/cv.pdf',
        cover_letter='I would love to join your team.')


class CategoryTests(TestCase):
    def test_category_str(self):
        self.assertEqual(str(make_category()),
                         'Software Development')

    def test_category_name_unique(self):
        make_category()
        with self.assertRaises(ValidationError):
            Category.objects.create(name='Software Development')

    def test_category_job_count(self):
        category = make_category()
        self.assertEqual(category.job_count, 0)
        make_job(category=category)
        self.assertEqual(category.job_count, 1)


class CompanyTests(TestCase):
    def test_company_str(self):
        self.assertEqual(str(make_company()),
                         'Tech Solutions Ltd.')

    def test_company_name_unique(self):
        make_company()
        with self.assertRaises(ValidationError):
            Company.objects.create(
                name='Tech Solutions Ltd.', location='Dhaka')

    def test_company_active_job_count(self):
        company = make_company()
        make_job(company=company)
        make_job(company=company, title='Marketing Executive',
                 is_active=False)
        self.assertEqual(company.job_count, 2)
        self.assertEqual(company.active_job_count, 1)


class JobTests(TestCase):
    def test_job_str(self):
        self.assertEqual(
            str(make_job()),
            'Junior Software Engineer — Tech Solutions Ltd.')

    def test_salary_max_below_min_blocked(self):
        with self.assertRaises(ValidationError):
            Job.objects.create(
                title='Tester', description='Test software',
                company=make_company(), category=make_category(),
                location='Dhaka',
                salary_min=Decimal('50000.00'),
                salary_max=Decimal('30000.00'),
                job_type='full_time',
                application_deadline=date.today()
                + timedelta(days=10))

    def test_negative_salary_blocked(self):
        with self.assertRaises(ValidationError):
            Job.objects.create(
                title='Tester', description='Test software',
                company=make_company(), category=make_category(),
                location='Dhaka',
                salary_min=Decimal('-1000.00'),
                job_type='full_time',
                application_deadline=date.today()
                + timedelta(days=10))

    def test_is_open_for_active_future_deadline(self):
        job = make_job()
        self.assertTrue(job.is_open)
        self.assertFalse(job.is_deadline_passed)
        self.assertEqual(job.days_left, 30)

    def test_is_not_open_after_deadline(self):
        job = make_job(days_to_deadline=-1)
        self.assertTrue(job.is_deadline_passed)
        self.assertFalse(job.is_open)

    def test_is_not_open_when_inactive(self):
        job = make_job(is_active=False)
        self.assertFalse(job.is_open)

    def test_salary_display_both_values(self):
        job = make_job()
        self.assertEqual(job.salary_display,
                         '৳40,000 – ৳60,000')

    def test_salary_display_no_values(self):
        job = make_job(salary_min=None, salary_max=None)
        self.assertEqual(job.salary_display, 'Negotiable')

    def test_salary_display_min_only(self):
        job = make_job(salary_min=Decimal('50000.00'),
                       salary_max=None)
        self.assertEqual(job.salary_display, '৳50,000+')

    def test_job_application_count(self):
        job = make_job()
        self.assertEqual(job.application_count, 0)
        make_application(job=job)
        self.assertEqual(job.application_count, 1)


class ApplicationTests(TestCase):
    def test_application_str(self):
        application = make_application()
        self.assertIn('Karim Hasan', str(application))
        self.assertIn('Junior Software Engineer',
                      str(application))

    def test_duplicate_email_for_same_job_blocked(self):
        job = make_job()
        make_application(job=job)
        with self.assertRaises(ValidationError):
            Application.objects.create(
                job=job, applicant_name='Rahim Uddin',
                applicant_email='karim@example.com',
                applicant_phone='01722222222',
                resume_text='My CV text')

    def test_same_email_for_different_job_allowed(self):
        job1 = make_job()
        job2 = make_job(title='Marketing Executive',
                        category=make_category('Marketing'))
        make_application(job=job1)
        application = make_application(
            job=job2, email='karim@example.com')
        self.assertEqual(application.applicant_email,
                         'karim@example.com')

    def test_application_after_deadline_blocked(self):
        job = make_job(days_to_deadline=-1)
        with self.assertRaises(ValidationError):
            Application.objects.create(
                job=job, applicant_name='Rahim Uddin',
                applicant_email='rahim@example.com',
                applicant_phone='01722222222',
                resume_link='https://example.com/cv.pdf')

    def test_application_to_inactive_job_blocked(self):
        job = make_job(is_active=False)
        with self.assertRaises(ValidationError):
            Application.objects.create(
                job=job, applicant_name='Rahim Uddin',
                applicant_email='rahim@example.com',
                applicant_phone='01722222222',
                resume_link='https://example.com/cv.pdf')

    def test_application_without_resume_blocked(self):
        with self.assertRaises(ValidationError):
            Application.objects.create(
                job=make_job(), applicant_name='Rahim Uddin',
                applicant_email='rahim@example.com',
                applicant_phone='01722222222')

    def test_application_with_resume_text_only_allowed(self):
        application = Application.objects.create(
            job=make_job(), applicant_name='Rahim Uddin',
            applicant_email='rahim@example.com',
            applicant_phone='01722222222',
            resume_text='B.Sc. in CSE, 2 years of experience')
        self.assertEqual(application.resume_text,
                         'B.Sc. in CSE, 2 years of experience')

    def test_editing_existing_application_after_deadline_allowed(self):
        # An application submitted in time can still have its
        # status updated after the deadline.
        job = make_job(days_to_deadline=5)
        application = make_application(job=job)
        Job.objects.filter(pk=job.pk).update(
            application_deadline=date.today()
            - timedelta(days=1))
        application.status = 'shortlisted'
        application.save()
        application.refresh_from_db()
        self.assertEqual(application.status, 'shortlisted')


class ViewTests(TestCase):
    def setUp(self):
        self.job = make_job()
        self.application = make_application(job=self.job)

    def test_dashboard_returns_200(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_jobs'], 1)
        self.assertEqual(response.context['active_jobs'], 1)
        self.assertEqual(response.context['open_jobs'], 1)
        self.assertEqual(response.context['total_applications'], 1)
        self.assertEqual(response.context['applications_today'], 1)

    def test_all_list_pages_return_200(self):
        for name in ('category_list', 'company_list', 'job_list',
                     'application_list'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)

    def test_all_detail_pages_return_200(self):
        for name, pk in (
                ('category_detail', self.job.category.pk),
                ('company_detail', self.job.company.pk),
                ('job_detail', self.job.pk),
                ('application_detail', self.application.pk)):
            response = self.client.get(reverse(name, args=[pk]))
            self.assertEqual(response.status_code, 200, name)

    def test_all_form_pages_return_200(self):
        for name in ('category_create', 'company_create',
                     'job_create', 'application_create'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)
        for name, pk in (
                ('category_update', self.job.category.pk),
                ('company_update', self.job.company.pk),
                ('job_update', self.job.pk),
                ('application_update', self.application.pk)):
            response = self.client.get(reverse(name, args=[pk]))
            self.assertEqual(response.status_code, 200, name)

    def test_application_create_page_with_job_preselected(self):
        response = self.client.get(
            reverse('application_create'), {'job': self.job.pk})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Junior Software Engineer')

    def test_job_search_filters_by_keyword(self):
        response = self.client.get(
            reverse('job_list'), {'q': 'Junior'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Junior Software Engineer')
        response = self.client.get(
            reverse('job_list'), {'q': 'Nobody'})
        self.assertNotContains(response,
                               'Junior Software Engineer')

    def test_job_filter_by_category(self):
        make_job(title='Marketing Executive',
                 category=make_category('Marketing'))
        response = self.client.get(
            reverse('job_list'),
            {'category': self.job.category.pk})
        self.assertContains(response, 'Junior Software Engineer')
        self.assertNotContains(response, 'Marketing Executive')

    def test_job_filter_by_type_and_location(self):
        make_job(title='Remote Designer', job_type='remote',
                 category=make_category('Design'))
        response = self.client.get(
            reverse('job_list'), {'type': 'remote'})
        self.assertContains(response, 'Remote Designer')
        self.assertNotContains(response,
                               'Junior Software Engineer')
        response = self.client.get(
            reverse('job_list'), {'location': 'Chittagong'})
        self.assertNotContains(response,
                               'Junior Software Engineer')

    def test_application_create_post_applies(self):
        job = make_job(title='Marketing Executive',
                       category=make_category('Marketing'))
        response = self.client.post(
            reverse('application_create'), {
                'job': job.pk,
                'applicant_name': 'Rahim Uddin',
                'applicant_email': 'rahim@example.com',
                'applicant_phone': '01733333333',
                'resume_link': 'https://example.com/cv.pdf',
                'resume_text': '',
                'cover_letter': 'I am interested.',
                'status': 'pending',
            })
        self.assertEqual(response.status_code, 302)
        application = Application.objects.get(
            applicant_email='rahim@example.com')
        self.assertEqual(application.job, job)

    def test_application_create_duplicate_email_fails(self):
        response = self.client.post(
            reverse('application_create'), {
                'job': self.job.pk,
                'applicant_name': 'Karim Hasan',
                'applicant_email': 'karim@example.com',
                'applicant_phone': '01744444444',
                'resume_link': 'https://example.com/cv2.pdf',
                'resume_text': '',
                'cover_letter': '',
                'status': 'pending',
            })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Application.objects.filter(
                applicant_email='karim@example.com').count(), 1)

    def test_application_create_after_deadline_fails(self):
        job = make_job(title='Closed Role', days_to_deadline=-1)
        response = self.client.post(
            reverse('application_create'), {
                'job': job.pk,
                'applicant_name': 'Rahim Uddin',
                'applicant_email': 'rahim@example.com',
                'applicant_phone': '01733333333',
                'resume_link': 'https://example.com/cv.pdf',
                'resume_text': '',
                'cover_letter': '',
                'status': 'pending',
            })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Application.objects.filter(
            applicant_email='rahim@example.com').exists())

    def test_job_create_post(self):
        response = self.client.post(reverse('job_create'), {
            'title': 'Data Analyst',
            'description': 'Analyse business data',
            'company': self.job.company.pk,
            'category': self.job.category.pk,
            'location': 'Dhaka',
            'salary_min': '35000.00',
            'salary_max': '50000.00',
            'job_type': 'full_time',
            'application_deadline': (
                date.today() + timedelta(days=20)).isoformat(),
            'is_active': 'on',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Job.objects.filter(
            title='Data Analyst').exists())

    def test_category_with_jobs_cannot_be_deleted(self):
        response = self.client.post(reverse(
            'category_delete', args=[self.job.category.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Category.objects.filter(
            pk=self.job.category.pk).exists())

    def test_company_with_jobs_cannot_be_deleted(self):
        response = self.client.post(reverse(
            'company_delete', args=[self.job.company.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Company.objects.filter(
            pk=self.job.company.pk).exists())

    def test_application_delete_post(self):
        response = self.client.post(reverse(
            'application_delete', args=[self.application.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Application.objects.filter(
            pk=self.application.pk).exists())

    def test_job_delete_post(self):
        response = self.client.post(reverse(
            'job_delete', args=[self.job.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Job.objects.filter(
            pk=self.job.pk).exists())
