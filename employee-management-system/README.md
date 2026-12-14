# Employee Management System — Django App

A complete Django employee management system. Manage departments and
employees, see the dashboard for headcount, per-department counts and
recent joiners, search employees by name, employee ID or email, and
filter by department or employment status. Full Django admin support
included.

## Features

- **Departments:** name, description, location; a department cannot be
  deleted while it still has employees (protected delete)
- **Employees:** unique employee ID, name, email, phone, department,
  designation/position, joining date, salary, employment status
  (active / on leave / resigned), and address; salary must be positive
  and the joining date cannot be in the future
- **Dashboard:** total, active, on-leave and resigned headcount,
  employees per department, and the most recent joiners
- **Search & filters:** employees by name, employee ID or email;
  filter by department or status
- **CRUD:** full add, edit, view and delete for both employees and
  departments
- Django admin with search, filters and per-model counts

## How to run

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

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
employee-management-system/
├── manage.py
├── requirements.txt
├── employee_management_project/  # project settings and URLs
│   ├── settings.py
│   └── urls.py
└── employees/                    # the employees app
    ├── models.py                 # Department, Employee
    ├── views.py                  # dashboard / employee / department views
    ├── forms.py                  # ModelForms for employees, departments
    ├── urls.py
    ├── admin.py
    └── templates/employees/      # dashboard, list, detail and form pages
```

## Tests / checks

```bash
python manage.py check
python -m py_compile manage.py employee_management_project/*.py employees/*.py
python manage.py test
```
