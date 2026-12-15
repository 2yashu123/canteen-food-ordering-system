# 12. Test Plan & Test Report

## 12.1 Test Strategy
Automated unit and integration tests are written using `pytest` with an isolated in-memory SQLite database (`TestingConfig`). Every test runs against fresh seeded fixtures.

## 12.2 Test Case Table
| Test ID | Description | Input / Action | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|
| **TC-01** | Student registration & login | Register `new@test.edu`, then POST `/auth/login` | Account created, redirected, welcome flash shown | Redirected, welcome message shown | **PASS** |
| **TC-02** | Login lockout after 5 failures | 5 wrong passwords on `student@test.edu` | Account locked; 6th valid login blocked | Lockout message displayed | **PASS** |
| **TC-03** | Role-based access control | Student accesses `/admin/`, `/staff/dashboard`, `/reports/` | HTTP 403 Forbidden | HTTP 403 returned | **PASS** |
| **TC-04** | Password reset flow | POST `/auth/forgot-password`, use generated token | Password updated; login works with new password | Login succeeded with new password | **PASS** |
| **TC-05** | Menu search & filter | GET `/menu?q=Samosa` | Only Samosa shown, Masala Dosa excluded | Filtered correctly | **PASS** |
| **TC-06** | Favourites toggle | POST `/menu/favourite/1` twice | Added then removed from `/menu/favourites` | Toggled as expected | **PASS** |
| **TC-07** | Cart add, update, remove | Add 2, update to 3, remove item 1 | Subtotal updates (`50.00 -> 75.00 -> empty`) | Exact totals rendered | **PASS** |
| **TC-08** | Slot capacity enforcement | Place 2 orders on Slot 1 (`max_capacity=1`) | 1st succeeds, 2nd rejected (`is full`) | 2nd order blocked | **PASS** |
| **TC-09** | Cancel only when `Placed` | Cancel `Placed` order; try cancelling `Preparing` order | `Placed` cancels & refunds; `Preparing` blocked | Behaved as expected | **PASS** |
| **TC-10** | Staff status flow & feedback | `Placed -> Preparing -> Ready -> Collected` + 5-star rating | Status updates + feedback saved | Feedback saved | **PASS** |
| **TC-11** | Strategy pattern tax & coupons | `Percentage(10)`, `Flat(20)`, `StudentSpecial(10)` on Rs.100 | Discounts `10.0`, `20.0`, `15.0` + 5% tax | Exact amounts computed | **PASS** |
| **TC-12** | Checkout coupon, invoice & QR | Checkout with `SAVE10`, GET invoice & QR PNG | Total `47.25`, invoice 200, QR `image/png` | All assertions passed | **PASS** |
| **TC-13** | Wallet top-up | POST `/billing/wallet` with `150` | Balance increases from `500.00` to `650.00` | `Rs. 650.00` displayed | **PASS** |
| **TC-14** | Admin CRUD, reports & audit | View low stock, add item, export CSV, check AuditLog | CSV downloaded, `CREATE_MENU_ITEM` logged | All checks passed | **PASS** |
| **TC-15** | Friendly 404 page | GET `/nonexistent-page-xyz` | HTTP 404 with custom error template | HTTP 404 rendered | **PASS** |

## 12.3 Execution & Coverage Summary
- **Command:** `pytest --cov=blueprints --cov=models --cov=patterns --cov=utils --cov-report=term-missing`
- **Result:** **15 passed, 0 failed**
- **Overall Coverage:** **74%** (1200 statements, 309 missed)
  - `models/`: 88% – 100%
  - `patterns/`: 88% – 93%
  - `utils/decorators.py`: 100%, `utils/security.py`: 87%
  - `blueprints/reports.py`: 97%, `blueprints/menu.py`: 86%, `blueprints/auth.py`: 81%
