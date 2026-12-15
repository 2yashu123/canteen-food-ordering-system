# 4. Work Breakdown Structure (WBS)

```mermaid
flowchart TD
  Root["CampusBite SEPM Project"]
  Root --> P1["1.0 Project Management & Docs"]
  Root --> P2["2.0 Database & Auth (Member 1)"]
  Root --> P3["3.0 Menu & Ordering (Member 2)"]
  Root --> P4["4.0 Billing, Wallet & Patterns (Member 3)"]
  Root --> P5["5.0 Admin, Reports & QA (Member 4)"]

  P1 --> P11["1.1 SRS & Diagrams"]
  P1 --> P12["1.2 COCOMO, WBS & Schedule"]
  P1 --> P13["1.3 SQA, Risk & EVA"]

  P2 --> P21["2.1 3NF SQLAlchemy Models"]
  P2 --> P22["2.2 Auth Blueprint & Lockout"]
  P2 --> P23["2.3 Password Reset & Roles"]

  P3 --> P31["3.1 Menu Search & Favourites"]
  P3 --> P32["3.2 Cart & Slot Capacity"]
  P3 --> P33["3.3 Staff Queue & Cancel"]

  P4 --> P41["4.1 Strategy (Tax & Coupons)"]
  P4 --> P42["4.2 Factory & Observer"]
  P4 --> P43["4.3 Invoice, QR & Wallet"]

  P5 --> P51["5.1 Admin CRUD & Low-Stock"]
  P5 --> P52["5.2 Chart.js Reports & CSV"]
  P5 --> P53["5.3 Pytest Suite & CI"]
```

## Team Role Assignment (4 Students)
| Member | Primary Blueprints / Modules | SEPM Docs Ownership |
|---|---|---|
| **Member 1** | `models/`, `blueprints/auth.py`, `utils/security.py` | SRS, ER/Class Diagrams, Security |
| **Member 2** | `blueprints/menu.py`, `blueprints/cart_orders.py` | Use Cases, Sequence/DFD, User Manuals |
| **Member 3** | `blueprints/billing.py`, `patterns/` (`factory`, `strategy`, `observer`) | Effort Estimation, WBS, Schedule |
| **Member 4** | `blueprints/admin.py`, `blueprints/reports.py`, `tests/`, `.github/workflows/` | SQA Plan, Risk Register, RTM, Test Report |
