# Online Course Management System — Django App

A complete Django online course management system. Manage course
categories, courses, students, enrollments and lessons — with a
dashboard showing total courses, students and enrollments, plus total
revenue from active enrollments. Full Django admin support included.

## Features

- **Categories:** name and description; a category with courses
  cannot be deleted
- **Courses:** title, category, instructor name, price, duration and
  status (Published / Draft); a negative price is rejected, and a
  price of ৳0.00 means a free course
- **Students:** name, phone, email and address; detail page shows
  their enrollments and total spent on active enrollments
- **Enrollments:** student, course, enrolled date, status (Active /
  Completed / Dropped) and progress (0–100%); a student cannot
  enroll in the same course twice; an active enrollment can be
  marked completed (progress becomes 100%) or dropped
- **Lessons:** each course has ordered lessons with a duration in
  minutes; deleting a course deletes its lessons too
- **Dashboard:** total courses, published and draft courses, total
  students, total enrollments, active enrollments, total lessons,
  total revenue from active enrollments, courses by category, recent
  enrollments and recent courses
- **Search & filters:** courses by title, instructor, category or
  status; students by name, email or phone; enrollments by status,
  student or course; categories by name
- **CRUD:** full add, edit, view and delete for categories, courses,
  students, enrollments and lessons; course and student detail pages
  list their enrollments, and the course page lists its lessons
- Django admin with search, filters, date hierarchy, and lesson and
  enrollment inlines on the course page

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
online-course-management-system/
├── course_management_project/   # Django project settings and URLs
├── courses/                     # App: models, views, forms, admin, tests
│   ├── templates/courses/       # Dashboard, course, student,
│   │                            # enrollment, category and lesson pages
│   └── migrations/
├── manage.py
├── requirements.txt
└── README.md
```

## Running the tests

```bash
python manage.py test
```
