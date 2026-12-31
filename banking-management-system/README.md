# Banking Management System — Django App

A complete Django banking management system. Register branches,
customers and accounts, take deposits, withdrawals and transfers
between accounts, manage loans, and see totals and today's
transactions on the dashboard — with all money in BDT (৳).
Full Django admin support included.

## Features

- **Branches:** name, unique branch code, address, phone,
  manager and active/inactive status; a branch with accounts
  cannot be deleted
- **Customers:** name, phone, email, address, unique NID and
  date of birth, with account count and total balance across
  all their accounts
- **Accounts:** Savings / Current / Fixed Deposit, with a
  unique 10-digit account number generated automatically when
  the account is opened, branch, customer, balance in BDT and
  active/inactive status
- **Transactions:** Deposit, Withdrawal, Transfer In and
  Transfer Out, each recording the amount and the balance
  right after the transaction; a transfer creates a matching
  pair of records on the two accounts
- **Loans:** Personal / Home / Business / Education /
  Agriculture, amount, annual interest rate, duration in
  months, status flow Pending → Approved → Active → Closed
  (plus Rejected), with simple-interest total payable and
  monthly EMI calculated automatically
- **Business rules (enforced in code and covered by tests):**
  a transaction amount must be greater than zero; a
  withdrawal or a transfer cannot be larger than the
  available balance — no overdraft is allowed; a transfer's
  source and destination accounts must be different; every
  account number is unique; a loan amount must be positive
  and its interest rate cannot be negative; transactions can
  only happen on an active account; a loan's disbursement
  account must belong to the same customer
- **Dashboard:** total branches, customers, accounts, active
  accounts, total deposits (sum of all balances), total /
  today's transactions, deposits and withdrawals today,
  total / active loans and active loan amount, accounts by
  type, transactions by type, loans by type, recent
  transactions, recently opened accounts and recent loans
- **Search & filters:** branches by keyword; customers by
  keyword; accounts by keyword, type and branch; transactions
  by keyword and type; loans by keyword, type and status
- **CRUD:** full add, edit, view and delete for branches,
  customers, accounts and loans, plus deposit, withdraw and
  transfer forms and one-click loan status moves — including
  opening an account straight from a customer or branch page,
  and applying for a loan straight from a customer page
- Django admin with search, filters, date hierarchy, and
  inlines (accounts on branches, accounts and loans on
  customers, transactions and loans on accounts)

## How to run

```bash
# 1. Create and activate a virtual environment (Windows)
python -m venv .venv
.venv\Scripts\activate

# 2. Install Django
pip install -r requirements.txt

# 3. Apply migrations
python manage.py migrate

# 4. (Optional) Create an admin user
python manage.py createsuperuser

# 5. Start the development server
python manage.py runserver
```

Then open http://127.0.0.1:8000/ in your browser.
The Django admin is at http://127.0.0.1:8000/admin/.

## Tests

```bash
python manage.py test
```
