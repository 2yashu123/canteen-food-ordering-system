"""Seed script to populate the database with sample users, menu items, slots, coupons, and orders.

Run with:
    python seed.py
"""

from app import create_app
from extensions import db
from models.user import User, Wallet, utcnow
from models.menu import Category
from models.order import TimeSlot, Order, OrderItem, Payment
from models.engagement import Coupon, Feedback, Notification
from patterns.factory import MenuItemFactory


def seed_database():
    """Reset and populate database with realistic college canteen demo data."""
    app = create_app("development")
    with app.app_context():
        db.drop_all()
        db.create_all()

        # 1. Users & Wallets
        admin = User(name="Dr. Priya Sharma (Admin)", email="admin@college.edu", role="admin")
        admin.set_password("Admin@123")

        staff = User(name="Ramesh Kumar (Staff)", email="staff@college.edu", role="staff")
        staff.set_password("Staff@123")

        student1 = User(name="Aarav Patel", email="aarav@college.edu", role="student")
        student1.set_password("Student@123")

        student2 = User(name="Sneha Verma", email="sneha@college.edu", role="student")
        student2.set_password("Student@123")

        db.session.add_all([admin, staff, student1, student2])
        db.session.flush()

        db.session.add_all([
            Wallet(user_id=admin.id, balance=0.0),
            Wallet(user_id=staff.id, balance=0.0),
            Wallet(user_id=student1.id, balance=500.0),
            Wallet(user_id=student2.id, balance=250.0),
        ])

        # 2. Categories
        cat_breakfast = Category(name="Breakfast", description="Morning specials served fresh", display_order=1)
        cat_lunch = Category(name="Lunch & Meals", description="Hearty thalis and rice bowls", display_order=2)
        cat_snacks = Category(name="Snacks", description="Quick bites between lectures", display_order=3)
        cat_beverages = Category(name="Beverages", description="Hot and cold refreshments", display_order=4)
        cat_desserts = Category(
            name="Desserts & Bakery", description="Sweet treats and freshly baked bites", display_order=5
        )
        db.session.add_all([cat_breakfast, cat_lunch, cat_snacks, cat_beverages, cat_desserts])
        db.session.flush()

        # 3. Menu Items (via Factory Pattern, each with its own static/img/ filename)
        items = [
            MenuItemFactory.create_item(
                "regular", category_id=cat_breakfast.id, name="Masala Dosa",
                price=50.0, description="Crispy dosa with potato masala, sambar & chutney",
                image_filename="masala-dosa.jpg", stock_qty=25
            ),
            MenuItemFactory.create_item(
                "regular", category_id=cat_breakfast.id, name="Poha & Sev",
                price=30.0, description="Light flattened rice tempered with peanuts and lemon",
                image_filename="poha-sev.jpg", stock_qty=30
            ),
            MenuItemFactory.create_item(
                "regular", category_id=cat_breakfast.id, name="Idli Sambar (3 pcs)",
                price=35.0, description="Steamed fluffy rice cakes served hot with lentil sambar & coconut chutney",
                image_filename="idli-sambar.jpg", stock_qty=30
            ),
            MenuItemFactory.create_item(
                "regular", category_id=cat_breakfast.id, name="Aloo Paratha & Curd",
                price=55.0, description="Golden whole-wheat stuffed potato flatbread with fresh curd & pickle",
                image_filename="aloo-paratha.jpg", stock_qty=22
            ),
            MenuItemFactory.create_item(
                "combo", category_id=cat_lunch.id, name="Student Veg Thali",
                price=90.0, description="2 Rotis, Dal, Paneer Curry, Rice & Sweet",
                image_filename="student-veg-thali.jpg", stock_qty=20
            ),
            MenuItemFactory.create_item(
                "regular", category_id=cat_lunch.id, name="Rajma Chawal Bowl",
                price=70.0, description="Classic North Indian kidney beans with steamed rice",
                image_filename="rajma-chawal.jpg", stock_qty=18
            ),
            MenuItemFactory.create_item(
                "regular", category_id=cat_lunch.id, name="Paneer Butter Masala Bowl",
                price=95.0, description="Creamy tomato-butter paneer gravy served with fragrant jeera rice",
                image_filename="paneer-bowl.jpg", stock_qty=16
            ),
            MenuItemFactory.create_item(
                "combo", category_id=cat_lunch.id, name="Veg Fried Rice & Manchurian",
                price=85.0, description="Wok-tossed veg fried rice paired with crispy veg Manchurian balls",
                image_filename="fried-rice-manchurian.jpg", stock_qty=18
            ),
            MenuItemFactory.create_item(
                "combo", category_id=cat_lunch.id, name="Chole Bhature (2 pcs)",
                price=75.0, description="Spiced Punjabi chickpea curry with two fluffy golden bhaturas",
                image_filename="chole-bhature.jpg", stock_qty=15
            ),
            MenuItemFactory.create_item(
                "snack", category_id=cat_snacks.id, name="Samosa (2 pcs)",
                price=25.0, description="Hot crispy potato samosas with tamarind chutney",
                image_filename="samosa.jpg", stock_qty=40
            ),
            MenuItemFactory.create_item(
                "snack", category_id=cat_snacks.id, name="Veg Grilled Sandwich",
                price=45.0, description="Toasted sandwich with cheese, tomato & mint chutney",
                image_filename="veg-grilled-sandwich.jpg", stock_qty=4
            ),
            MenuItemFactory.create_item(
                "snack", category_id=cat_snacks.id, name="Pav Bhaji",
                price=60.0, description="Buttery spiced vegetable mash served with two toasted pav buns",
                image_filename="pav-bhaji.jpg", stock_qty=24
            ),
            MenuItemFactory.create_item(
                "snack", category_id=cat_snacks.id, name="Paneer Kathi Roll",
                price=65.0, description="Flaky paratha wrap filled with smoky spiced paneer & mint mayo",
                image_filename="paneer-roll.jpg", stock_qty=20
            ),
            MenuItemFactory.create_item(
                "snack", category_id=cat_snacks.id, name="Masala Maggi",
                price=35.0, description="Campus classic hot noodles cooked with mixed veggies and spices",
                image_filename="masala-maggi.jpg", stock_qty=35
            ),
            MenuItemFactory.create_item(
                "beverage", category_id=cat_beverages.id, name="Masala Chai",
                price=15.0, description="Freshly brewed spiced Indian tea",
                image_filename="masala-chai.jpg", stock_qty=50
            ),
            MenuItemFactory.create_item(
                "beverage", category_id=cat_beverages.id, name="Cold Coffee",
                price=40.0, description="Chilled blended coffee with ice cream",
                image_filename="cold-coffee.jpg", stock_qty=20
            ),
            MenuItemFactory.create_item(
                "beverage", category_id=cat_beverages.id, name="Mango Lassi",
                price=45.0, description="Thick chilled Alphonso mango & yogurt smoothie topped with pistachios",
                image_filename="mango-lassi.jpg", stock_qty=25
            ),
            MenuItemFactory.create_item(
                "beverage", category_id=cat_beverages.id, name="Fresh Lime Soda",
                price=25.0, description="Sparkling chilled nimbu soda with fresh lime and mint leaves",
                image_filename="fresh-lime-soda.jpg", stock_qty=40
            ),
            MenuItemFactory.create_item(
                "snack", category_id=cat_desserts.id, name="Gulab Jamun (2 pcs)",
                price=35.0, description="Warm melt-in-mouth khoya dumplings soaked in cardamom rose syrup",
                image_filename="gulab-jamun.jpg", stock_qty=25
            ),
            MenuItemFactory.create_item(
                "snack", category_id=cat_desserts.id, name="Chocolate Brownie",
                price=50.0, description="Rich fudgy dark-chocolate brownie square baked fresh daily",
                image_filename="chocolate-brownie.jpg", stock_qty=15
            ),
        ]
        db.session.add_all(items)
        db.session.flush()

        # 4. Pickup Time Slots
        slots = [
            TimeSlot(label="09:00 AM - 09:30 AM", start_time="09:00", end_time="09:30", max_capacity=15),
            TimeSlot(label="12:30 PM - 01:00 PM", start_time="12:30", end_time="13:00", max_capacity=20),
            TimeSlot(label="01:00 PM - 01:30 PM", start_time="13:00", end_time="13:30", max_capacity=20),
            TimeSlot(label="04:00 PM - 04:30 PM", start_time="16:00", end_time="16:30", max_capacity=15),
        ]
        db.session.add_all(slots)
        db.session.flush()

        # 5. Coupons
        coupons = [
            Coupon(code="CAMPUS10", discount_type="percentage", discount_value=10.0, min_order_amount=50.0),
            Coupon(code="FLAT20", discount_type="flat", discount_value=20.0, min_order_amount=100.0),
            Coupon(code="STUDENT15", discount_type="student_special", discount_value=15.0, min_order_amount=80.0),
        ]
        db.session.add_all(coupons)
        db.session.flush()

        # 6. Sample Orders (one Collected with Feedback, one Preparing)
        order1 = Order(
            token_number="CAN-DEMO-1001",
            user_id=student1.id,
            slot_id=slots[1].id,
            status="Collected",
            subtotal=105.0,
            discount_amount=0.0,
            tax_amount=5.25,
            total_amount=110.25,
            notes="Less spicy please",
        )
        db.session.add(order1)
        db.session.flush()
        db.session.add(
            OrderItem(
                order_id=order1.id, menu_item_id=items[2].id, quantity=1, unit_price=90.0, line_total=90.0
            )
        )
        db.session.add(
            OrderItem(
                order_id=order1.id, menu_item_id=items[6].id, quantity=1, unit_price=15.0, line_total=15.0
            )
        )
        db.session.add(
            Payment(order_id=order1.id, method="wallet", status="Paid", amount=110.25, paid_at=utcnow())
        )
        db.session.add(
            Feedback(order_id=order1.id, user_id=student1.id, rating=5, comment="Hot thali and quick pickup!")
        )

        order2 = Order(
            token_number="CAN-DEMO-1002",
            user_id=student2.id,
            slot_id=slots[2].id,
            status="Preparing",
            subtotal=65.0,
            discount_amount=0.0,
            tax_amount=3.25,
            total_amount=68.25,
        )
        db.session.add(order2)
        db.session.flush()
        db.session.add(
            OrderItem(
                order_id=order2.id, menu_item_id=items[0].id, quantity=1, unit_price=50.0, line_total=50.0
            )
        )
        db.session.add(
            OrderItem(
                order_id=order2.id, menu_item_id=items[6].id, quantity=1, unit_price=15.0, line_total=15.0
            )
        )
        db.session.add(Payment(order_id=order2.id, method="counter", status="Pending", amount=68.25))
        db.session.add(
            Notification(
                user_id=student2.id, order_id=order2.id, message="Order CAN-DEMO-1002 is now being prepared!"
            )
        )

        db.session.commit()
        print("Database seeded successfully!")
        print("Demo accounts:")
        print("  Admin  : admin@college.edu   / Admin@123")
        print("  Staff  : staff@college.edu   / Staff@123")
        print("  Student: aarav@college.edu   / Student@123 (Wallet: Rs. 500)")
        print("  Student: sneha@college.edu   / Student@123 (Wallet: Rs. 250)")
        print("Coupons: CAMPUS10 (10% off), FLAT20 (Rs.20 off), STUDENT15 (15% + Rs.5 bonus)")


if __name__ == "__main__":
    seed_database()
