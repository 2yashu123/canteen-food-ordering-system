"""Factory Pattern for creating MenuItem objects by item_type."""

from models.menu import MenuItem


class BaseMenuItemCreator:
    """Base creator defining default attributes for a menu item."""

    item_type = "regular"
    default_stock = 25

    def create(
        self,
        *,
        category_id: int,
        name: str,
        price: float,
        description: str = "",
        image_filename: str = "default-dish.jpg",
        stock_qty: int | None = None,
        is_available: bool = True,
    ) -> MenuItem:
        return MenuItem(
            category_id=category_id,
            name=name,
            description=description,
            price=round(float(price), 2),
            image_filename=image_filename or "default-dish.jpg",
            item_type=self.item_type,
            stock_qty=stock_qty if stock_qty is not None else self.default_stock,
            is_available=is_available,
            is_sold_out=(stock_qty == 0) if stock_qty is not None else False,
        )


class RegularItemCreator(BaseMenuItemCreator):
    item_type = "regular"
    default_stock = 30


class ComboMealCreator(BaseMenuItemCreator):
    item_type = "combo"
    default_stock = 15

    def create(self, **kwargs) -> MenuItem:
        desc = kwargs.get("description") or ""
        if "[Combo Meal]" not in desc:
            kwargs["description"] = f"[Combo Meal] {desc}".strip()
        return super().create(**kwargs)


class BeverageItemCreator(BaseMenuItemCreator):
    item_type = "beverage"
    default_stock = 40


class SnackItemCreator(BaseMenuItemCreator):
    item_type = "snack"
    default_stock = 35


class MenuItemFactory:
    """Factory that selects the appropriate creator based on item_type."""

    _creators = {
        "regular": RegularItemCreator(),
        "combo": ComboMealCreator(),
        "beverage": BeverageItemCreator(),
        "snack": SnackItemCreator(),
    }

    @classmethod
    def supported_types(cls) -> list[str]:
        return list(cls._creators.keys())

    @classmethod
    def create_item(cls, item_type: str = "regular", **kwargs) -> MenuItem:
        creator = cls._creators.get(item_type, cls._creators["regular"])
        return creator.create(**kwargs)
