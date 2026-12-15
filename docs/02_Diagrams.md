# 2. System Design Diagrams

## 2.1 Use Case Diagram
```mermaid
flowchart LR
  Student(["Student"])
  Staff(["Canteen Staff"])
  Admin(["Admin"])

  UC1["Register / Login / Reset Password"]
  UC2["Browse & Search Menu / Favourites"]
  UC3["Manage Cart & Place Order"]
  UC4["Cancel Order (Placed only) / Reorder"]
  UC5["View Printable Bill & QR Token"]
  UC6["Update Order Status & Sold-Out"]
  UC7["Manage Menu, Slots, Coupons, Users"]
  UC8["View Reports, Charts & Audit Logs"]

  Student --> UC1
  Student --> UC2
  Student --> UC3
  Student --> UC4
  Student --> UC5

  Staff --> UC1
  Staff --> UC6
  Staff --> UC5

  Admin --> UC1
  Admin --> UC7
  Admin --> UC8
```

## 2.2 Class Diagram (Core Models & Design Patterns)
```mermaid
classDiagram
  class User {
    +int id
    +str name
    +str email
    +str role
    +set_password(pw)
    +check_password(pw)
  }
  class Wallet {
    +int id
    +float balance
    +credit(amount)
    +debit(amount)
  }
  class MenuItem {
    +int id
    +str name
    +float price
    +str item_type
    +int stock_qty
    +bool is_sold_out
  }
  class Order {
    +int id
    +str token_number
    +str status
    +float total_amount
    +can_transition_to(status)
  }
  class BillingCalculator {
    +DiscountStrategy discount_strategy
    +TaxStrategy tax_strategy
    +compute(subtotal)
  }
  class MenuItemFactory {
    +create_item(item_type, kwargs)
  }
  class OrderSubject {
    +attach(observer)
    +notify(order, msg)
  }

  User "1" -- "1" Wallet
  User "1" -- "*" Order
  BillingCalculator ..> Order : computes totals
  MenuItemFactory ..> MenuItem : creates
  OrderSubject ..> Order : observes
```

## 2.3 Sequence Diagram (Place Order)
```mermaid
sequenceDiagram
  actor S as Student
  participant R as cart_orders Blueprint
  participant ST as BillingCalculator (Strategy)
  participant DB as SQLite (SQLAlchemy)
  participant OB as OrderSubject (Observer)

  S->>R: POST /checkout (slot_id, coupon, payment_method)
  R->>DB: Check TimeSlot capacity & MenuItem stock
  R->>ST: compute(subtotal) with DiscountStrategy + TaxStrategy
  ST-->>R: {subtotal, discount, tax, total}
  alt Wallet Payment
    R->>DB: Wallet.debit(total)
  end
  R->>DB: Insert Order, OrderItems, Payment; deduct stock
  R->>OB: notify_order_event(order, "Placed")
  OB->>DB: Insert Notification
  R-->>S: Redirect to Order Detail + QR Token
```

## 2.4 Entity-Relationship (ER) Diagram (3NF)
```mermaid
erDiagram
  USERS ||--|| WALLETS : owns
  USERS ||--o{ ORDERS : places
  USERS ||--o{ NOTIFICATIONS : receives
  USERS ||--o{ FAVOURITES : marks
  USERS ||--o{ AUDIT_LOGS : performs
  CATEGORIES ||--o{ MENU_ITEMS : contains
  MENU_ITEMS ||--o{ ORDER_ITEMS : included_in
  MENU_ITEMS ||--o{ FAVOURITES : favourited_by
  TIME_SLOTS ||--o{ ORDERS : schedules
  COUPONS ||--o{ ORDERS : applied_to
  ORDERS ||--|{ ORDER_ITEMS : has
  ORDERS ||--|| PAYMENTS : settled_by
  ORDERS ||--o| FEEDBACKS : rated_by
```

## 2.5 Data Flow Diagrams (DFD Level 0 & Level 1)

### DFD Level 0 (Context Diagram)
```mermaid
flowchart LR
  Student["Student"] -->|Order, Payment, Feedback| System(("CampusBite System"))
  System -->|Menu, Bill, QR Token, Notifications| Student
  Staff["Canteen Staff"] -->|Status Updates, Sold-Out| System
  System -->|Kitchen Queue| Staff
  Admin["Admin"] -->|Menu, Slots, Coupons, Users| System
  System -->|Sales Charts, CSV, Audit Logs| Admin
```

### DFD Level 1 (Order & Billing Process)
```mermaid
flowchart TD
  S["Student"] -->|1. Search/Add| P1(("1.0 Menu & Cart"))
  P1 -->|Read Items| D1[("D1: MenuItems")]
  S -->|2. Select Slot & Coupon| P2(("2.0 Order Placement"))
  P2 -->|Check Capacity| D2[("D2: TimeSlots")]
  P2 -->|Compute Tax/Discount| P3(("3.0 Billing & Wallet"))
  P3 -->|Update Balance| D3[("D3: Wallets")]
  P2 -->|Save Order| D4[("D4: Orders & Payments")]
  P2 -->|Emit Event| P4(("4.0 Notification Service"))
  P4 -->|Store Alert| D5[("D5: Notifications")]
```
