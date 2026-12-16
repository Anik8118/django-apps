# Restaurant Management System — Django App

A complete Django restaurant management system. Manage menu
categories and dishes, tables and their status, and orders from
opening to payment — with the bill total calculated automatically,
unavailable dishes blocked from new orders, and the dashboard
showing today's orders, revenue, table status and the most popular
dishes. Full Django admin support included.

## Features

- **Menu categories:** name and description; a category cannot be
  deleted while it still has menu items (protected delete)
- **Menu items:** name, category, price, description and an
  available flag; prices cannot be negative, and unavailable dishes
  never appear in the add-item form for an order
- **Tables:** number, seats and status (free / occupied /
  reserved); a table with an active order cannot be deleted, and
  its status updates automatically — a new order occupies a free
  table, and paying or cancelling the last active order frees it
  again
- **Orders:** table, status (pending / preparing / served / paid /
  cancelled) and notes; the total is auto-calculated from the order
  items, and each item's price is snapshotted at order time so later
  menu price changes never rewrite an old bill
- **Order items:** add dishes with a quantity to an open order;
  unavailable dishes are rejected, and closed (paid / cancelled)
  orders accept no more changes
- **Dashboard:** orders today, today's revenue from paid orders,
  active orders, free / occupied / reserved table counts, the most
  popular dishes and recent orders
- **Search & filters:** menu items by name or description, filter
  by category or availability; orders by status or table; tables by
  status
- **CRUD:** full add, edit, view and delete for menu items,
  categories, tables and orders
- Django admin with search, filters, inlines and per-model counts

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
restaurant-management-system/
├── manage.py
├── requirements.txt
├── restaurant_management_project/  # project settings and URLs
│   ├── settings.py
│   └── urls.py
└── restaurant/                     # the restaurant app
    ├── models.py                   # MenuCategory, MenuItem, Table, Order, OrderItem
    ├── views.py                    # dashboard / menu / category / table / order views
    ├── forms.py                    # ModelForms for all five models
    ├── urls.py
    ├── admin.py
    └── templates/restaurant/       # dashboard, list, detail and form pages
```

## Tests / checks

```bash
python manage.py check
python -m py_compile manage.py restaurant_management_project/*.py restaurant/*.py
python manage.py test
```
