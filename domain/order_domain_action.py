from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import List
import uuid
 
 
class OrderStatus(str, Enum):
    CREATED = "created"
    PAID = "paid"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"
 
 
# Domain rule: valid status transitions live here, not in the service.
# The service doesn't decide what's valid — the domain does.
VALID_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.CREATED:   {OrderStatus.PAID, OrderStatus.CANCELLED},
    OrderStatus.PAID:      {OrderStatus.SHIPPED, OrderStatus.CANCELLED},
    OrderStatus.SHIPPED:   set(),
    OrderStatus.CANCELLED: set(),
}
 
 
@dataclass
class OrderItem:
    product_id: str
    quantity: int
    unit_price: float
 
 
@dataclass
class Order:
    order_id: str
    customer_id: str
    items: List[OrderItem]
    status: OrderStatus
    version: int
    created_at: datetime
    updated_at: datetime
 
    @classmethod
    def create(cls, customer_id: str, items: List[OrderItem]) -> "Order":
        """
        Domain action: the ONLY way to construct a valid new Order.
 
        Every system-controlled field is set here — order_id, status,
        version, timestamps. The service passes customer data in; the
        domain guarantees invariants hold on the way out. No caller can
        forget to set status=CREATED because there is no other path.
        """
        now = datetime.utcnow()
        return cls(
            order_id=str(uuid.uuid4()),
            customer_id=customer_id,
            items=items,
            status=OrderStatus.CREATED,
            version=1,
            created_at=now,
            updated_at=now,
        )
 
    def can_transition_to(self, new_status: OrderStatus) -> bool:
        """
        Domain rule for status updates. Called by the service before
        persisting — if False, the service raises a 409 conflict.
        Business rule stays here; HTTP concern (which status code to
        return) stays in the router.
        """
        return new_status in VALID_TRANSITIONS[self.status]
 