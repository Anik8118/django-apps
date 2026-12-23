# School Management System — Django App

A complete Django school management system. Manage classes,
subjects, teachers, students, attendance, exams with results, and
fees — with a dashboard showing total students, teachers and
classes, today's attendance and a fee collection summary. Full
Django admin support included.

## Features

- **Classes:** name and section (e.g. Class 6 — Section A) with a
  room number; a class with students or exams cannot be deleted
- **Subjects:** name and unique code (e.g. MAT-101); a subject
  used by teachers or exams cannot be deleted
- **Teachers:** name, main subject, qualification, phone, email,
  joining date and the classes they teach; detail page lists
  their classes
- **Students:** name, unique admission number, class, admission
  date, date of birth, guardian name, phone and email; detail
  page shows attendance percentage, exam results and fee totals
- **Attendance:** present / absent / late per student per day,
  filterable by date, class and status; one record per student
  per day — duplicates are blocked
- **Exams & Results:** exam name, subject, class, date and total
  marks; results hold marks from 0 to 100 and the grade is
  calculated automatically (A+ 80+, A 70+, B 60+, C 50+, D 40+,
  F below 40); a student can have only one result per exam, and
  only students of the exam's class can get a result
- **Fees:** fee type (Tuition / Admission / Exam / Transport /
  Library / Other), amount, amount paid and due date; status is
  worked out automatically — Paid, Partially Paid or Due — and
  overpayment is blocked, so the paid amount can never be more
  than the fee amount
- **Business rules (enforced in code and covered by tests):**
  no duplicate attendance for the same student on the same day;
  marks are capped at 0–100 and cannot exceed the exam total;
  grades are auto-calculated from the percentage; a fee can
  never be overpaid; a class with students or exams and a
  subject used by teachers or exams cannot be deleted
- **Dashboard:** total students, teachers, classes and subjects,
  present / late / absent today, attendance marked today, total
  fees charged, total collected, still due, collected this
  month, overdue fees, plus upcoming exams, recently added
  students and recent results
- **Search & filters:** students by name, admission number or
  guardian and by class; teachers by name, qualification or
  phone and by subject; attendance by date, class or status;
  exams by name or subject and by class; fees by student, fee
  type or payment status
- **CRUD:** full add, edit, view and delete for classes,
  subjects, teachers, students, attendance, exams and fees,
  plus adding and removing results on an exam
- Django admin with search, filters, date hierarchy, and result
  inlines on exams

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
school-management-system/
├── school_management_project/   # Django project settings and URLs
├── school/                      # App: models, views, forms, admin, tests
│   ├── templates/school/        # Dashboard, class, subject, teacher,
│   │                            # student, attendance, exam, result
│   │                            # and fee pages
│   └── migrations/
├── manage.py
├── requirements.txt
└── README.md
```

## Running the tests

```bash
python manage.py test
```
