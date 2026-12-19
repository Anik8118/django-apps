# Hotel Booking Management System — Django App

A complete Django hotel booking management system. Manage rooms,
guests and bookings with overlap protection — with the dashboard
showing total and available rooms, today's check-ins and check-outs,
total revenue and recent bookings. Full Django admin support included.

## Features

- **Rooms:** number, type (Single / Double / Deluxe / Suite / Family),
  price per night, capacity and status (Available / Occupied /
  Maintenance); rooms under maintenance cannot be booked
- **Guests:** name, phone, email and address; detail page shows their
  bookings and total spent
- **Bookings:** guest, room, check-in and check-out dates, status
  (Confirmed / Checked In / Completed / Cancelled) and notes;
  check-in cannot be in the past, check-out must be after check-in,
  and the same room cannot be double-booked on overlapping dates —
  a cancelled booking frees its dates again; back-to-back bookings
  (check-out day = next check-in day) are allowed; the total bill is
  nights × price per night
- **Stay flow:** check in a confirmed booking (room becomes Occupied),
  complete a checked-in stay (room becomes Available again), or
  cancel a confirmed/checked-in booking (room freed, dates released)
- **Dashboard:** total rooms, available / occupied / maintenance
  rooms, today's check-ins and check-outs, total revenue from
  confirmed and completed bookings, and recent bookings
- **Search & filters:** rooms by number, type or status; guests by
  name, email or phone; bookings by status, guest, room or date
- **CRUD:** full add, edit, view and delete for rooms, guests and
  bookings; room and guest detail pages list their bookings
- Django admin with search, filters, date hierarchy and a booking
  inline on the guest page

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
hotel-booking-management-system/
├── hotel_booking_project/   # Django project settings and URLs
├── hotel/                   # App: models, views, forms, admin, tests
│   ├── templates/hotel/     # Dashboard, room, guest and booking pages
│   └── migrations/
├── manage.py
├── requirements.txt
└── README.md
```

## Running the tests

```bash
python manage.py test
```
