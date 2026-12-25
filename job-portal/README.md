# Job Portal — Django App

A complete Django job portal. Manage job categories,
companies/employers and job postings, and take applications
from job seekers — with a dashboard showing total jobs,
active jobs, total applications and recent postings. Full
Django admin support included.

## Features

- **Categories:** job categories such as Software
  Development or Marketing; a category with jobs cannot be
  deleted
- **Companies:** employer name, website, location and
  description; a company with jobs cannot be deleted
- **Jobs:** title, description, company, category, location,
  salary range in BDT, job type (Full-time / Part-time /
  Remote / Contract), application deadline, posted date and
  active/inactive; maximum salary cannot be less than
  minimum salary
- **Applications:** applicant name, email, phone, CV/resume
  link or pasted resume text, cover letter and status
  (Pending / Reviewed / Shortlisted / Rejected)
- **Business rules (enforced in code and covered by tests):**
  one email address cannot apply twice to the same job;
  applications cannot be submitted after the deadline or to
  a closed (inactive) posting; an application must include
  either a resume link or pasted resume text; a submitted
  application can still have its status updated after the
  deadline
- **Dashboard:** total jobs, active jobs, open jobs,
  categories, companies, total applications, applications
  today, pending and shortlisted applications, jobs closing
  in the next 7 days, recent job postings and recent
  applications
- **Search & filters:** jobs by keyword (title, description
  or company), category, location and job type; applications
  by applicant name, email or phone, and by job or status;
  categories and companies by name or location
- **CRUD:** full add, edit, view and delete for categories,
  companies, jobs and applications, plus applying straight
  from a job's detail page
- Django admin with search, filters, date hierarchy, and job
  inlines on categories and companies plus application
  inlines on jobs

## How to run

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows PowerShell

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply migrations
python manage.py migrate

# 4. (Optional) Create an admin user
python manage.py createsuperuser

# 5. Start the development server
python manage.py runserver
```

Then open http://127.0.0.1:8000/ for the dashboard and
http://127.0.0.1:8000/admin/ for the Django admin.

## Project structure

```
job-portal/
├── job_portal_project/  # Django project settings and URLs
├── jobs/                # App: models, views, forms, admin, tests
│   ├── templates/jobs/  # Dashboard, category, company, job
│   │                    # and application pages
│   └── migrations/
├── manage.py
├── requirements.txt
└── README.md
```

## Running the tests

```bash
python manage.py test
```
