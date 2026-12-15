"""Strategy Pattern for Tax calculation and Coupon/Discount evaluation."""

from abc import ABC, abstractmethod


# --- Discount Strategies ---

class DiscountStrategy(ABC):
    """Abstract base strategy for calculating order discounts."""

    @abstractmethod
    def calculate_discount(self, subtotal: float) -> float:
        """Return the discount amount for the given subtotal."""


class NoDiscountStrategy(DiscountStrategy):
    def calculate_discount(self, subtotal: float) -> float:
        return 0.0


class PercentageDiscountStrategy(DiscountStrategy):
    """Applies a percentage discount (e.g., 10% off), capped at subtotal."""

    def __init__(self, percent: float):
        self.percent = max(0.0, min(percent, 100.0))

    def calculate_discount(self, subtotal: float) -> float:
        return round(min(subtotal, subtotal * (self.percent / 100.0)), 2)


class FlatDiscountStrategy(DiscountStrategy):
    """Applies a fixed rupee discount, never exceeding subtotal."""

    def __init__(self, amount: float):
        self.amount = max(0.0, amount)

    def calculate_discount(self, subtotal: float) -> float:
        return round(min(subtotal, self.amount), 2)


class StudentSpecialStrategy(DiscountStrategy):
    """Student special: percentage discount plus a Rs. 5 bonus on orders >= Rs. 100."""

    def __init__(self, percent: float):
        self.percent = max(0.0, min(percent, 100.0))

    def calculate_discount(self, subtotal: float) -> float:
        base = subtotal * (self.percent / 100.0)
        bonus = 5.0 if subtotal >= 100.0 else 0.0
        return round(min(subtotal, base + bonus), 2)


def get_discount_strategy(coupon) -> DiscountStrategy:
    """Resolve the right DiscountStrategy for a Coupon model instance."""
    if coupon is None:
        return NoDiscountStrategy()
    if coupon.discount_type == "percentage":
        return PercentageDiscountStrategy(coupon.discount_value)
    if coupon.discount_type == "flat":
        return FlatDiscountStrategy(coupon.discount_value)
    if coupon.discount_type == "student_special":
        return StudentSpecialStrategy(coupon.discount_value)
    return NoDiscountStrategy()


# --- Tax Strategies ---

class TaxStrategy(ABC):
    """Abstract base strategy for calculating tax on taxable amount."""

    @abstractmethod
    def calculate_tax(self, taxable_amount: float) -> float:
        """Return tax amount for the given post-discount subtotal."""


class StandardTaxStrategy(TaxStrategy):
    """Standard canteen GST strategy (default 5%)."""

    def __init__(self, rate: float = 0.05):
        self.rate = max(0.0, rate)

    def calculate_tax(self, taxable_amount: float) -> float:
        return round(max(0.0, taxable_amount) * self.rate, 2)


class ZeroTaxStrategy(TaxStrategy):
    """Tax-exempt strategy."""

    def calculate_tax(self, taxable_amount: float) -> float:
        return 0.0


class BillingCalculator:
    """Context class that combines DiscountStrategy and TaxStrategy."""

    def __init__(self, discount_strategy: DiscountStrategy, tax_strategy: TaxStrategy):
        self.discount_strategy = discount_strategy
        self.tax_strategy = tax_strategy

    def compute(self, subtotal: float) -> dict[str, float]:
        discount = self.discount_strategy.calculate_discount(subtotal)
        taxable = max(0.0, round(subtotal - discount, 2))
        tax = self.tax_strategy.calculate_tax(taxable)
        total = round(taxable + tax, 2)
        return {
            "subtotal": round(subtotal, 2),
            "discount": discount,
            "tax": tax,
            "total": total,
        }
