# Pharmacy Management System — Django App

A complete Django pharmacy management system. Manage medicine
categories, medicines, suppliers, customers and sales — with a
dashboard showing total medicines, low-stock and expiring-soon
warnings, today's sales and total revenue. Full Django admin
support included.

## Features

- **Medicine Categories:** name and description; a category with
  medicines cannot be deleted
- **Suppliers:** name, contact person, phone, email and address;
  detail page lists the medicines they supply; a supplier with
  medicines cannot be deleted
- **Medicines:** name, generic name, category, supplier,
  manufacturer, price, stock quantity, low-stock threshold and
  expiry date; detail page shows stock value, total sold and
  recent sales; a medicine that appears on sales cannot be deleted
- **Customers:** name, phone, email and address; detail page shows
  purchase history and total spent
- **Sales:** customer (or walk-in), date, payment method
  (Cash / bKash / Card / Bank Transfer) and status
  (Completed / Cancelled); each sale holds one or more medicines
  with quantity and the unit price at the time of sale
- **Business rules (enforced in code and covered by tests):**
  expired medicines can never be sold; selling more than the
  available stock is blocked, so stock can never go below zero;
  every sale reduces stock, and cancelling a sale or removing an
  item from it returns the units to stock; the unit price is
  snapshotted at sale time, so later price changes do not rewrite
  old sales
- **Dashboard:** total medicines, low-stock count, out-of-stock
  count, medicines expiring within 30 days, expired medicines,
  sales today, revenue today, revenue this month and total revenue,
  plus low-stock and expiring-soon warning tables and recent sales
- **Search & filters:** medicines by name, generic name or
  manufacturer and by category or stock status (in stock, low
  stock, out of stock, expiring soon, expired); customers by name,
  email or phone; suppliers by name, contact or phone; sales by
  customer, status or payment method
- **CRUD:** full add, edit, view and delete for categories,
  suppliers, medicines, customers and sales, plus adding and
  removing medicines on a sale and cancelling a sale
- Django admin with search, filters, date hierarchy, and sale
  item inlines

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
pharmacy-management-system/
├── pharmacy_management_project/   # Django project settings and URLs
├── pharmacy/                      # App: models, views, forms, admin, tests
│   ├── templates/pharmacy/        # Dashboard, medicine, category,
│   │                              # supplier, customer and sale pages
│   └── migrations/
├── manage.py
├── requirements.txt
└── README.md
```

## Running the tests

```bash
python manage.py test
```
