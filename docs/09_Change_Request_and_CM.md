# 9. Change Request Log & Configuration Management Plan

## 9.1 Configuration Management (CM) Plan
- **Version Control:** Git hosted on GitHub with `main` (protected) and `develop` branches.
- **Configuration Items (CIs):** Source code (`blueprints/`, `models/`, `patterns/`, `templates/`), `requirements.txt`, `seed.py`, `.github/workflows/ci.yml`, and `docs/*.md`.
- **Environment Config:** Secrets and database URLs are externalized via `.env` (never committed; `.env.example` serves as template).

## 9.2 Change Request (CR) Log Template
| CR ID | Date | Requested By | Description | Impact (Scope / Schedule) | Status | Approved By |
|---|---|---|---|---|---|---|
| **CR-001** | `YYYY-MM-DD` | Canteen Staff | Add "Sold Out" quick toggle on Staff Queue | Low (+2 hrs, `cart_orders.py`) | Approved | Mentor |
| **CR-002** | `YYYY-MM-DD` | `...` | `...` | `...` | `Pending/Approved/Rejected` | `...` |
