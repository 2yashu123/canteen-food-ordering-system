# 5. Project Schedule (Scrum Plan & Gantt Chart)

## 5.1 Product Backlog
| ID | Story / Task | Priority | Tier | Story Points |
|---|---|---|---|---|
| PB-01 | User registration, login, role access, session security | High | Tier 1 | 5 |
| PB-02 | Menu browsing, categories, search, availability | High | Tier 1 | 5 |
| PB-03 | Cart & checkout with capacity-limited pickup slots | High | Tier 1 | 8 |
| PB-04 | Staff dashboard & status flow (`Placed -> Collected`) | High | Tier 1 | 5 |
| PB-05 | Admin CRUD (users, categories, items, slots) & printable bill | High | Tier 1 | 8 |
| PB-06 | QR token, cancel (`Placed` only), reorder, favourites, feedback | Medium | Tier 2 | 8 |
| PB-07 | Coupons (Strategy), Wallet, Notifications (Observer), Reset PW | Medium | Tier 2 | 8 |
| PB-08 | Admin reports (Chart.js, CSV), low-stock alerts, AuditLog | Medium | Tier 2 | 5 |
| PB-09 | Dark mode, responsive UI, 404/500 pages, CI/CD, SEPM Docs | Low | Tier 3 | 5 |

## 5.2 Sprint Plan (4 Two-Week Sprints)
> **Note:** Fill in actual calendar dates, achieved velocity, and retrospective notes as your team progresses.

| Sprint | Dates (Fill-in) | Planned Goal | Planned Points | Actual Velocity (Fill-in) |
|---|---|---|---|---|
| **Sprint 1** | `YYYY-MM-DD to YYYY-MM-DD` | Setup, 3NF DB, Auth, Menu browsing (PB-01, PB-02) | 10 | `___` |
| **Sprint 2** | `YYYY-MM-DD to YYYY-MM-DD` | Cart, Slots, Staff Queue, Admin CRUD, Bill (PB-03..05) | 21 | `___` |
| **Sprint 3** | `YYYY-MM-DD to YYYY-MM-DD` | Tier 2 Patterns, QR, Wallet, Cancel, Reports (PB-06..08) | 21 | `___` |
| **Sprint 4** | `YYYY-MM-DD to YYYY-MM-DD` | Tier 3 Polish, Full Pytest Coverage, Docs & Viva (PB-09) | 5 | `___` |

## 5.3 Gantt Chart (Timeline Overview)
```mermaid
flowchart LR
  S1["Sprint 1 (W1-W2): Setup, DB, Auth, Menu"] --> S2["Sprint 2 (W3-W4): Cart, Slots, Staff, Admin"]
  S2 --> S3["Sprint 3 (W5-W6): Tier 2 Patterns, QR, Wallet, Reports"]
  S3 --> S4["Sprint 4 (W7-W8): Tier 3 Polish, Pytest, CI, Docs"]
```

## 5.4 Definition of Done (DoD)
A backlog item is **Done** only when:
1. Code is implemented in the assigned Flask blueprint with docstrings and comments.
2. All `flake8` lint checks pass with zero errors.
3. Unit/integration `pytest` cases are written and passing.
4. Role-based access control and CSRF tokens are verified on every route.
5. Pull request is reviewed and merged into `main`.

## 5.5 Sprint Retrospective & Meeting Minutes Template
- **Sprint Number:** `___` | **Date:** `YYYY-MM-DD`
- **Attendees:** `Member 1, Member 2, Member 3, Member 4`
- **What went well:**
  - `...`
- **What could be improved:**
  - `...`
- **Action items for next sprint:**
  - `...`
