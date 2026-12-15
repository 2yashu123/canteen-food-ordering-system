# 13. CampusBite — College Canteen Food Ordering System

A complete, modular Flask + SQLite web application built for a 4-student Software Engineering & Project Management (SEPM) course project.

## Features
- **Tier 1 (Core):** Role-based auth (Student/Staff/Admin), searchable menu, cart, capacity-limited pickup slots, order lifecycle (`Placed -> Preparing -> Ready -> Collected`), staff queue, admin CRUD, printable itemised bill with tax, Pay-at-Counter.
- **Tier 2 (Enhancements):** Pickup QR token, cancel while `Placed`, ratings/feedback, reorder & favourites, sold-out toggle & low-stock alerts, coupons (Strategy pattern), simulated wallet, in-app notifications (Observer pattern), simulated password reset, Chart.js reports + CSV export, AuditLog.
- **Tier 3 (Polish & Security):** Dark mode toggle, responsive Bootstrap 5 UI, 403/404/500 pages, password hashing, CSRF protection, input sanitisation, login lockout, session timeout, logging, GitHub Actions CI.

## Quick Start
```bash
pip install -r requirements.txt
python seed.py
python app.py
```
Open `http://127.0.0.1:5000` in your browser.

### Demo Accounts (from `seed.py`)
| Role | Email | Password |
|---|---|---|
| Admin | `admin@college.edu` | `Admin@123` |
| Staff | `staff@college.edu` | `Staff@123` |
| Student | `aarav@college.edu` | `Student@123` |
| Student | `sneha@college.edu` | `Student@123` |

## Running Tests & Linter
```bash
pytest --cov=blueprints --cov=models --cov=patterns --cov=utils --cov-report=term-missing
flake8 app.py config.py extensions.py seed.py models patterns blueprints utils tests --max-line-length=120
```

## Screenshot Placeholders
- `[Screenshot 1: Student Menu & Dark Mode]`
- `[Screenshot 2: Checkout with Pickup Slots & Coupons]`
- `[Screenshot 3: Printable Invoice with QR Code]`
- `[Screenshot 4: Staff Kitchen Queue]`
- `[Screenshot 5: Admin Analytics Dashboard (Chart.js)]`

## Team Roles (4 Students)
- **Member 1:** Auth, Security & Database Models (`models/`, `blueprints/auth.py`, `utils/security.py`)
- **Member 2:** Menu, Cart & Order Tracking (`blueprints/menu.py`, `blueprints/cart_orders.py`)
- **Member 3:** Billing, Wallet & Design Patterns (`blueprints/billing.py`, `patterns/`)
- **Member 4:** Admin, Reports, Tests & CI/CD (`blueprints/admin.py`, `blueprints/reports.py`, `tests/`, `.github/`)
