# Clinic Management System — Django App

A complete Django clinic management system. Register
doctors and patients, book appointments, write
prescriptions and keep track of every visit — with a
dashboard showing total doctors, patients, today's and
upcoming appointments, and appointments by status. Full
Django admin support included.

## Features

- **Doctors:** name, specialization (General Physician /
  Cardiology / Pediatrics / Dermatology / Orthopedics /
  Dentistry / Ophthalmology / Gynecology / Neurology /
  Other), email, phone, consultation fee in BDT and
  active status; one doctor per email address —
  duplicates are blocked
- **Patients:** name, age (0–120), gender, phone, email,
  blood group and address
- **Appointments:** doctor, patient, date and time,
  status (Scheduled / Completed / Cancelled / No Show),
  reason and notes; one-click "Mark Completed" /
  "Cancel" / "No Show" from the appointment page, and a
  dedicated page listing all of today's appointments
- **Prescriptions:** linked to one appointment and one
  patient, with diagnosis, medication, dosage, treatment
  / advice and prescribed date
- **Business rules (enforced in code and covered by tests):**
  no duplicate doctor email; consultation fee cannot be
  negative; patient age must be 0–120; an appointment
  cannot be booked in the past; the same doctor cannot
  be double-booked at the same time (cancelling frees
  the slot); only an active doctor can take new
  appointments; a completed appointment cannot be edited
  or deleted; a prescription's patient must be the
  appointment's patient; no prescription for a cancelled
  appointment; a prescribed date cannot be in the future;
  a doctor with appointments cannot be deleted
- **Dashboard:** total doctors, active doctors, total
  patients, total / scheduled / completed / cancelled /
  no-show appointments, total prescriptions, appointments
  today, upcoming appointments, appointments by status,
  doctors by specialization, today's appointments,
  upcoming appointments, recently registered patients
  and recent prescriptions
- **Search & filters:** doctors by keyword and
  specialization; patients by keyword, gender and blood
  group; appointments by keyword, status, doctor and
  patient; prescriptions by keyword and patient
- **CRUD:** full add, edit, view and delete for doctors,
  patients, appointments and prescriptions, plus booking
  an appointment straight from a doctor's or a patient's
  page and writing a prescription straight from an
  appointment's or a patient's page
- Django admin with search, filters, date hierarchy, and
  appointment inlines on doctors and patients plus
  prescription inlines on patients and appointments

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
clinic-management-system/
├── clinic_project/            # Django project settings and URLs
├── clinic/                    # App: models, views, forms, admin, tests
│   ├── templates/clinic/      # Dashboard, doctor, patient, appointment
│   │                          # and prescription pages
│   └── migrations/
├── manage.py
├── requirements.txt
└── README.md
```

## Running the tests

```bash
python manage.py test
```
