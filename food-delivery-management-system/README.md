# Food Delivery Management System — Django App

A complete Django food delivery management system. Register
restaurants with menus, take orders from customers, assign
delivery partners and track every order from Placed to
Delivered — with a dashboard showing total restaurants,
menu items, customers and partners, today's orders and
revenue, and orders by status. Full Django admin support
included.

## Features

- **Restaurants:** name, cuisine (Bangladeshi / Chinese /
  Indian / Fast Food / Italian / Thai / Other), address,
  phone, email, rating (0–5), open/closed status, opening
  and closing times, delivery fee and minimum order amount
  in BDT; one-click open/close toggle
- **Categories:** menu categories inside a restaurant
  (e.g. Starters, Main Course, Desserts); a category name
  is unique per restaurant
- **Menu items:** name, restaurant, category, price in BDT,
  description, availability, vegetarian flag and
  preparation time in minutes; price must be greater than 0
- **Customers:** name, phone, email (unique — duplicates
  are blocked), address and area
- **Delivery partners:** name, phone, vehicle type (Bike /
  Cycle / Car), vehicle number, availability, active status
  and a running total of completed deliveries
- **Orders:** customer, restaurant, delivery partner
  (optional), status flow Placed → Confirmed → Preparing →
  Out for Delivery → Delivered (or Cancelled), delivery
  address, notes and delivery fee copied from the
  restaurant; order items with quantity and unit price
  (copied from the menu item); items total and total amount
  (items + delivery fee) shown on every order
- **Business rules (enforced in code and covered by tests):**
  menu item price must be greater than 0; a category name
  cannot repeat inside the same restaurant; a customer
  email cannot repeat; an order item must belong to the
  same restaurant as the order and must be available; an
  order needs at least one item; delivery fee cannot be
  negative; a Delivered or Cancelled order cannot be
  cancelled or advanced; only a cancelled order can be
  deleted; completing a delivery increments the partner's
  total deliveries
- **Dashboard:** total restaurants, open restaurants, total
  and available menu items, total customers, total and
  available delivery partners, total orders, orders today,
  today's revenue, orders by status, open restaurants and
  recent orders
- **Search & filters:** restaurants by keyword and cuisine;
  menu items by keyword, restaurant and availability;
  customers by keyword; partners by keyword and vehicle
  type; orders by keyword and status
- **CRUD:** full add, edit, view and delete for
  restaurants, categories, menu items, customers, delivery
  partners and orders, plus placing an order with an
  inline item formset, advancing an order's status,
  assigning a delivery partner and cancelling an order
- Django admin with search, filters, date hierarchy, and
  category, menu item and order item inlines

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
food-delivery-management-system/
├── food_delivery_project/     # Django project settings and URLs
├── delivery/                  # App: models, views, forms, admin, tests
│   ├── templates/delivery/    # Dashboard, restaurant, category,
│   │                          # menu item, customer, partner and
│   │                          # order pages
│   └── migrations/
├── manage.py
├── requirements.txt
└── README.md
```

## Running the tests

```bash
python manage.py test
```
