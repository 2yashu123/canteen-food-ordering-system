"""SEPM Refactoring Example (Before & After) for Mentor/Viva Review.

This module documents a concrete refactoring performed on the checkout billing
calculation: moving from hardcoded if/elif branching inside the route handler
to the Strategy Pattern in `patterns/strategy.py`.
"""


# ============================================================================
# BEFORE REFACTORING (Code Smell: Long Method & Conditional Complexity)
# ============================================================================
def calculate_order_total_before(subtotal: float, coupon_type: str | None, coupon_val: float, tax_rate: float) -> dict:
    """Hardcoded if/elif branches mixed discount and tax logic together.

    Problems:
    1. Violates Open/Closed Principle: adding a new coupon type requires editing this function.
    2. Difficult to unit-test discount rules independently.
    3. Duplicated rounding/guard logic across branches.
    """
    discount = 0.0
    if coupon_type == "percentage":
        discount = subtotal * (coupon_val / 100.0)
        if discount > subtotal:
            discount = subtotal
    elif coupon_type == "flat":
        discount = coupon_val
        if discount > subtotal:
            discount = subtotal
    elif coupon_type == "student_special":
        discount = subtotal * (coupon_val / 100.0)
        if subtotal >= 100.0:
            discount += 5.0
        if discount > subtotal:
            discount = subtotal

    discount = round(discount, 2)
    taxable = round(subtotal - discount, 2)
    tax = round(taxable * tax_rate, 2)
    total = round(taxable + tax, 2)
    return {"subtotal": subtotal, "discount": discount, "tax": tax, "total": total}


# ============================================================================
# AFTER REFACTORING (Strategy Pattern via `patterns/strategy.py`)
# ============================================================================
# Each discount rule is encapsulated in its own small class implementing
# `DiscountStrategy.calculate_discount(subtotal)`, and `BillingCalculator`
# composes any `DiscountStrategy` with any `TaxStrategy`.
#
# Benefits:
# 1. Open/Closed Principle: new coupon strategies require zero changes to checkout.
# 2. Single Responsibility: each strategy is 5-8 lines and independently testable.
# 3. Clean route handler in `blueprints/cart_orders.py`:
#
#    calculator = BillingCalculator(
#        discount_strategy=get_discount_strategy(coupon),
#        tax_strategy=StandardTaxStrategy(tax_rate),
#    )
#    totals = calculator.compute(subtotal)
