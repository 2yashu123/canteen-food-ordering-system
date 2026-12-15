# 7. Requirements Traceability Matrix (RTM)

| Req ID | Requirement Summary | Design / Pattern | Code Location | Test Case(s) |
|---|---|---|---|---|
| **FR-01** | Register, login, lockout, password reset | `User` model, `auth_bp` | `blueprints/auth.py`, `utils/security.py` | `test_register_and_login_student`, `test_login_lockout_after_max_attempts`, `test_forgot_and_reset_password` |
| **FR-02** | Role-based access control | `@role_required` decorator | `utils/decorators.py` | `test_role_access_control` |
| **FR-03** | Menu search, filter & favourites | `Category`, `MenuItem`, `Favourite` | `blueprints/menu.py` | `test_menu_search_and_filter`, `test_toggle_favourite` |
| **FR-04** | Cart & slot capacity checkout | Session cart, `TimeSlot` | `blueprints/cart_orders.py` | `test_cart_add_update_remove`, `test_order_placement_and_slot_capacity` |
| **FR-05** | Order status lifecycle & feedback | State machine (`STATUS_TRANSITIONS`) | `models/order.py`, `blueprints/cart_orders.py` | `test_staff_status_flow_and_feedback` |
| **FR-06** | Cancel only when `Placed` | `Order.can_cancel` | `blueprints/cart_orders.py` | `test_order_cancellation_only_when_placed` |
| **FR-07** | Coupons & Tax calculation | Strategy Pattern (`BillingCalculator`) | `patterns/strategy.py` | `test_strategy_pattern_discount_and_tax`, `test_checkout_with_coupon_and_invoice_qr` |
| **FR-08** | Printable bill, QR & Wallet | `billing_bp`, `qrcode`, `Wallet` | `blueprints/billing.py` | `test_checkout_with_coupon_and_invoice_qr`, `test_wallet_topup` |
| **FR-09** | Admin CRUD, Factory, Reports, Audit | `MenuItemFactory`, `AuditLog` | `blueprints/admin.py`, `blueprints/reports.py` | `test_admin_dashboard_and_crud` |
| **NFR-01** | Friendly 404/403 error pages | Flask `@app.errorhandler` | `app.py`, `templates/errors/` | `test_404_page`, `test_role_access_control` |
