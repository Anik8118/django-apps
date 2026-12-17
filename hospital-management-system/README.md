# Hospital Management System — Django App

A complete Django hospital management system. Manage departments,
doctors and patients, and book appointments with double-booking
protection — with the dashboard showing today's appointments, total
patients and doctors, and per-department counts. Full Django admin
support included.

## Features

- **Departments:** name and description; a department cannot be
  deleted while it still has doctors (protected delete)
- **Doctors:** name, department, specialization, phone, email and an
  available flag; unavailable doctors cannot take new appointments
- **Patients:** name, date of birth (with age calculated), gender,
  phone, email, address and blood group; date of birth cannot be in
  the future
- **Appointments:** patient, doctor, date, time, status (scheduled /
  completed / cancelled / no show), reason and notes; the date
  cannot be in the past, and the same doctor cannot be double-booked
  at the same date and time — a cancelled appointment frees its slot
  again
- **Dashboard:** today's appointments, total patients, total doctors,
  total departments, available doctors, and per-department doctor
  and appointment counts, plus upcoming appointments
- **Search & filters:** doctors by name or specialization, filter by
  department or availability; patients by name or phone;
  appointments by status, doctor or date
- **CRUD:** full add, edit, view and delete for departments, doctors,
  patients and appointments; doctor and patient detail pages list
  their appointments
- Django admin with search, filters, date hierarchy and inlines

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
hospital-management-system/
├── manage.py
├── requirements.txt
├── hospital_management_project/  # project settings and URLs
│   ├── settings.py
│   └── urls.py
└── hospital/                     # the hospital app
    ├── models.py                 # Department, Doctor, Patient, Appointment
    ├── views.py                  # dashboard / department / doctor / patient / appointment views
    ├── forms.py                  # ModelForms for all four models
    ├── urls.py
    ├── admin.py
    └── templates/hospital/       # dashboard, list, detail and form pages
```

## Tests / checks

```bash
python manage.py check
python -m py_compile manage.py hospital_management_project/*.py hospital/*.py
python manage.py test
```
