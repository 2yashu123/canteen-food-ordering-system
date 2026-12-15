# 6. Risk Register

| Risk ID | Risk Description | Probability (1-5) | Impact (1-5) | Exposure (P x I) | Mitigation Strategy | Owner |
|---|---|---|---|---|---|---|
| **R-01** | Pickup slot overbooking under concurrent checkouts | 3 | 4 | 12 | Re-check `slot.is_full` inside checkout transaction before commit | Member 2 |
| **R-02** | Unauthorized access to Staff/Admin routes | 2 | 5 | 10 | Enforce `@role_required(...)` on every privileged route + pytest checks | Member 1 |
| **R-03** | Scope creep delaying Tier 1 core delivery | 4 | 4 | 16 | Build and test strictly in Priority Tiers (1 -> 2 -> 3) | Member 4 |
| **R-04** | Git merge conflicts across 4 team members | 4 | 3 | 12 | One Flask blueprint per member + feature branches + PR reviews | Member 4 |
| **R-05** | Brute-force login or CSRF attacks | 2 | 4 | 8 | `Flask-WTF` CSRFProtect + 5-attempt lockout in `utils/security.py` | Member 1 |
| **R-06** | Item sold out while sitting in student's cart | 3 | 3 | 9 | Re-validate `stock_qty` and `is_orderable` at `/checkout` POST | Member 3 |
