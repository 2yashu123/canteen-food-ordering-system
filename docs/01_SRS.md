# 1. Software Requirements Specification (SRS)
**Project:** CampusBite — College Canteen Food Ordering System

## 1.1 Introduction
CampusBite is a web-based food ordering and kitchen queue management system built for a college canteen. It eliminates long counter queues by letting students pre-order meals into capacity-controlled pickup time slots, pay via campus wallet or at the counter, and receive live in-app status updates.

## 1.2 Scope
- **Students:** Browse/search menu, manage cart, apply coupons, choose pickup slots, pay (counter/wallet), track orders with QR tokens, cancel while `Placed`, reorder, favourite items, and submit feedback.
- **Canteen Staff:** View active kitchen queue, advance order statuses (`Placed -> Preparing -> Ready -> Collected`), mark items sold out, and confirm counter payments.
- **Admin:** Manage users/staff, categories, menu items, pickup slots, coupons, view low-stock alerts, inspect audit logs, and export sales reports.

## 1.3 Functional Requirements
| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Role-based registration, login, logout, and password reset | Tier 1 |
| FR-02 | Menu browsing with category filter, keyword search, and stock visibility | Tier 1 |
| FR-03 | Session cart (add, update quantity, remove) with stock validation | Tier 1 |
| FR-04 | Pre-order pickup time slots with enforced maximum capacity | Tier 1 |
| FR-05 | Order lifecycle (`Placed -> Preparing -> Ready -> Collected`) | Tier 1 |
| FR-06 | Itemised printable bill with 5% tax and QR pickup token | Tier 1/2 |
| FR-07 | Order cancellation allowed only while status is `Placed` | Tier 2 |
| FR-08 | Discount coupons evaluated via Strategy pattern | Tier 2 |
| FR-09 | Simulated student wallet with top-up and automatic refund on cancel | Tier 2 |
| FR-10 | In-app notifications on order status changes (Observer pattern) | Tier 2 |
| FR-11 | Admin analytics dashboard (Chart.js), CSV export, and AuditLog | Tier 2 |

## 1.4 Non-Functional Requirements
- **Security:** PBKDF2/scrypt password hashing, CSRF protection (`Flask-WTF`), parameterised SQLAlchemy ORM queries, input sanitisation, 30-minute session timeout, 5-attempt login lockout, and `@role_required` on all privileged routes.
- **Usability & Accessibility:** Bootstrap 5 responsive UI, dark mode toggle, labelled form controls, friendly 403/404/500 pages.
- **Maintainability:** Modular Flask Blueprints (one per feature), 3NF SQLite schema, flake8 linting, and pytest suite.

## 1.5 User Stories & Acceptance Criteria
1. **US-01 (Student Pre-Order):** *As a student, I want to select a pickup time slot and place an order so I don't miss my next lecture.*
   - **Acceptance Criteria:** Cannot place order if slot is full; receives unique `CAN-...` token and QR code; order starts in `Placed` status.
2. **US-02 (Order Cancellation):** *As a student, I want to cancel my order if it hasn't started cooking yet.*
   - **Acceptance Criteria:** Cancel button works only when status is `Placed`; stock is restored; wallet payments are refunded automatically.
3. **US-03 (Staff Queue):** *As canteen staff, I want to update order statuses step-by-step so students know when to pick up.*
   - **Acceptance Criteria:** Only valid transitions (`Placed -> Preparing -> Ready -> Collected`) are permitted; each update notifies the student and records an `AuditLog`.
4. **US-04 (Admin Reporting):** *As an admin, I want to view daily sales and peak hours and export CSVs.*
   - **Acceptance Criteria:** Non-cancelled orders aggregate into Chart.js charts; CSV download includes all order totals.

## 1.6 Use Cases
- **UC-01 Place Order:** Actor: Student. Precondition: Logged in, non-empty cart. Main flow: Select slot -> apply optional coupon -> choose payment -> confirm -> Order + Payment + Notification created.
- **UC-02 Process Order:** Actor: Staff. Precondition: Order in `Placed`/`Preparing`/`Ready`. Main flow: Click next status -> validate transition -> notify student -> log audit entry.
