# Bus Ticket Booking System — Django App

A complete Django bus ticket booking system. Manage routes,
buses, scheduled trips and seat bookings — with a dashboard
showing total trips, today's bookings and revenue. Full Django
admin support included.

## Features

- **Routes:** origin and destination, distance, typical journey
  time and fare per seat in BDT; the same place cannot be both
  origin and destination, and a route cannot be repeated
- **Buses:** operator (e.g. Green Line), coach type (AC /
  Non-AC / Sleeper / Luxury), unique registration number and
  total seats; a bus with trips cannot be deleted
- **Trips:** a bus running a route on a date and time, with
  departure and arrival times and a status (Scheduled /
  Completed / Cancelled); arrival must be after departure, and
  a route or bus with trips cannot be deleted
- **Bookings:** passenger name and phone, seat number, booking
  status (Confirmed / Cancelled) and payment status (Unpaid /
  Paid / Refunded); the fare is always taken from the trip's
  route, never typed in by hand
- **Business rules (enforced in code and covered by tests):**
  a seat already booked on the same trip cannot be booked
  again; a seat number must exist on the bus (1 to total
  seats); a fully booked trip takes no more bookings; a trip
  that has already departed cannot be booked; a confirmed
  booking cannot be marked refunded — cancel it first; a
  cancelled booking frees its seat, so the seat can be
  rebooked
- **Dashboard:** total routes, buses, trips and bookings,
  bookings today (confirmed / cancelled), unpaid bookings,
  total revenue from paid bookings, revenue today, upcoming
  trips with seats left, and recent bookings
- **Search & filters:** routes by origin or destination; buses
  by operator or registration number and by coach type; trips
  by route or operator and by status; bookings by passenger
  name or phone, and by trip, booking status or payment status
- **CRUD:** full add, edit, view and delete for routes, buses,
  trips and bookings, plus booking straight from a trip's
  detail page
- Django admin with search, filters, date hierarchy, and
  booking inlines on trips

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
bus-ticket-booking-system/
├── bus_ticket_booking_project/  # Django project settings and URLs
├── bus/                         # App: models, views, forms, admin, tests
│   ├── templates/bus/           # Dashboard, route, bus, trip
│   │                            # and booking pages
│   └── migrations/
├── manage.py
├── requirements.txt
└── README.md
```

## Running the tests

```bash
python manage.py test
```
