"""Observer Pattern for order lifecycle events -> in-app notifications."""

from abc import ABC, abstractmethod
from extensions import db
from models.engagement import Notification


class OrderObserver(ABC):
    """Observer interface notified when an order is created or changes status."""

    @abstractmethod
    def update(self, order, event_message: str) -> None:
        """Handle order event notification."""


class InAppNotificationObserver(OrderObserver):
    """Persists an in-app Notification row for the order's student."""

    def update(self, order, event_message: str) -> None:
        notification = Notification(
            user_id=order.user_id,
            order_id=order.id,
            message=event_message[:250],
        )
        db.session.add(notification)


class OrderSubject:
    """Subject maintaining registered observers and broadcasting order events."""

    def __init__(self):
        self._observers: list[OrderObserver] = []

    def attach(self, observer: OrderObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: OrderObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, order, event_message: str) -> None:
        for observer in self._observers:
            observer.update(order, event_message)


# Shared subject pre-wired with the InAppNotificationObserver
order_subject = OrderSubject()
order_subject.attach(InAppNotificationObserver())


def notify_order_event(order, status: str) -> None:
    """Helper to broadcast a human-readable notification for an order status."""
    messages = {
        "Placed": f"Order {order.token_number} placed for {order.slot.label}.",
        "Preparing": f"Order {order.token_number} is now being prepared!",
        "Ready": f"Order {order.token_number} is READY for pickup at the counter!",
        "Collected": f"Order {order.token_number} marked as Collected. Enjoy your meal!",
        "Cancelled": f"Order {order.token_number} was cancelled.",
    }
    msg = messages.get(status, f"Order {order.token_number} status updated to {status}.")
    order_subject.notify(order, msg)
