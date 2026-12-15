# 11. Git Workflow & Collaboration Guide

## 11.1 Branching Strategy
- `main`: Always deployable, green CI required.
- `develop`: Integration branch for completed sprint features.
- `feature/<blueprint>-<short-desc>`: Individual work branches (e.g., `feature/auth-reset-password`, `feature/billing-qr`).

## 11.2 Commit Message Conventions (Conventional Commits)
- `feat: add coupon strategy pattern`
- `fix: enforce slot capacity check on checkout`
- `docs: add ER and sequence diagrams`
- `test: add pytest cases for login lockout`
- `refactor: extract BillingCalculator strategy`

## 11.3 Pull Request (PR) Checklist
- [ ] Branch rebased/merged with latest `develop`
- [ ] `flake8` passes with 0 errors
- [ ] `pytest` passes with 0 failures
- [ ] No secrets or `.db` / `.env` files committed
- [ ] Reviewed by at least 1 teammate
