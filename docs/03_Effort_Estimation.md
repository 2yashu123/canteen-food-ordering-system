# 3. Effort Estimation (Function Points & Basic COCOMO)

## 3.1 Function Point (FP) Analysis

### Unadjusted Function Points (UFP)
We classify CampusBite's components by complexity (Low / Average / High):

| Component Type | Count | Weight (Avg) | Total | Examples |
|---|---|---|---|---|
| **External Inputs (EI)** | 12 | 4 | 48 | Login, Register, Add to Cart, Checkout, Cancel, Feedback, Top-up, Create User/Category/Item/Slot/Coupon |
| **External Outputs (EO)** | 6 | 5 | 30 | Printable Invoice, QR PNG, Sales Charts, CSV Export, Audit Log Table, Low-Stock Alert |
| **External Inquiries (EQ)** | 5 | 4 | 20 | Menu Search/Filter, Order Status Track, Staff Queue Filter, Profile View, Favourites |
| **Internal Logical Files (ILF)** | 13 | 7 | 91 | User, Wallet, Category, MenuItem, Favourite, TimeSlot, Coupon, Order, OrderItem, Payment, Feedback, Notification, AuditLog |
| **External Interface Files (EIF)** | 1 | 5 | 5 | Simulated Email / Chart.js CDN |
| **Total UFP** | | | **194** | |

### Value Adjustment Factor (VAF)
Assuming moderate complexity across 14 General System Characteristics ($\sum F_i = 38$):
$$\text{VAF} = 0.65 + (0.01 \times 38) = 1.03$$
$$\text{FP} = \text{UFP} \times \text{VAF} = 194 \times 1.03 \approx \mathbf{200\text{ FP}}$$

### Converting FP to SLOC (Python)
Using industry average ~30 SLOC per Function Point for Python/Flask:
$$\text{Estimated Size} = 200 \times 30 = 6,000\text{ LOC} = \mathbf{6.0\text{ KLOC}}$$

---

## 3.2 Basic COCOMO Estimation (Organic Mode)
CampusBite is an Organic-mode project (small 4-student team, familiar web stack, well-understood requirements).

Constants for **Organic** mode:
- $a_b = 2.4$, $b_b = 1.05$, $c_b = 2.5$, $d_b = 0.38$

1. **Effort ($E$):**
   $$E = 2.4 \times (6.0)^{1.05} = 2.4 \times 6.564 \approx \mathbf{15.75\text{ Person-Months}}$$
   *(Note: In an academic setting with a 4-student team over 8 weeks = 2 months, this aligns with ~4 students working part-time/sprint-based using modern frameworks like Flask + Bootstrap that reduce boilerplate).*

2. **Development Time ($D$):**
   $$D = 2.5 \times (15.75)^{0.38} = 2.5 \times 2.852 \approx \mathbf{7.13\text{ Months}}$$
   *(Compressed to 4 two-week sprints = 8 weeks in academic schedule via reusable Bootstrap/SQLAlchemy libraries).*

3. **Average Staff Size ($SS$):**
   $$SS = \frac{E}{D} = \frac{15.75}{7.13} \approx \mathbf{2.2\text{ Persons}}$$ (4-student team provides comfortable buffer for documentation, testing, and viva prep).
