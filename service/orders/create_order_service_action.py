"""
Service layer: orchestrates use cases.
 
Rules:
- Calls domain actions to create/validate domain objects
- Calls repositories for persistence
- Calls mappers to translate between layers
- No HTTP knowledge (no Request/Response from FastAPI)
- No SQL knowledge (no session, no query strings)
- Raises domain-level exceptions — routers translate these to HTTP status codes
"""
import logging
from domain.order_domain_action import Order, OrderStatus
from schema.orders.requests import CreateOrderRequest, UpdateOrderStatusRequest
from schema.orders.responses import CreateOrderResponse, OrderStatusResponse
from adapter.mappers.order_mapper import to_domain_items, to_create_response, to_status_response
 
logger = logging.getLogger(__name__)
 
 
class OrderNotFoundError(Exception):
    pass
 
 
class InvalidStatusTransitionError(Exception):
    pass
 
 
class OrderService:
    def __init__(self, order_repo, outbox_repo):
        # Repos are injected — service never constructs its own dependencies
        self.order_repo = order_repo
        self.outbox_repo = outbox_repo
 
    async def create_order(self, request: CreateOrderRequest) -> CreateOrderResponse:
        """
        Use case: create a new order and emit order.created event.
 
        Key decision: order write + outbox write happen in ONE transaction.
        This is the durability guarantee — if we crash after returning 201,
        the event still exists in the outbox. The fanout worker picks it up.
        """
        # 1. Map external → internal inputs (no system fields yet)
        items = to_domain_items(request)
 
        # 2. Domain action fills all system-controlled fields
        #    order_id, status=CREATED, version=1, timestamps all set here
        order = Order.create(customer_id=request.customer_id, items=items)
 
        # 3. Persist order + outbox event atomically
        #    If this transaction rolls back, no event is emitted — no ghost deliveries
        await self.order_repo.save_with_outbox_event(order, self.outbox_repo)
 
        logger.info(
            "order_created",
            extra={"order_id": order.order_id, "customer_id": order.customer_id}
        )
 
        # 4. Map internal → external response
        return to_create_response(order)
 
    async def update_status(
        self, order_id: str, request: UpdateOrderStatusRequest
    ) -> OrderStatusResponse:
        """
        Use case: update order status with optimistic locking.
 
        Key decision: domain validates the transition — service doesn't
        contain transition logic, it just asks the domain if it's valid.
        """
        # 1. Load current state
        order = await self.order_repo.get_by_id(order_id)
        if not order:
            raise OrderNotFoundError(f"Order {order_id} not found")
 
        # 2. Validate transition — domain rule, not service rule
        new_status = OrderStatus(request.status)
        if not order.can_transition_to(new_status):
            raise InvalidStatusTransitionError(
                f"Cannot transition from {order.status} to {new_status}"
            )
 
        # 3. Apply transition
        from datetime import datetime
        order.status = new_status
        order.updated_at = datetime.utcnow()
 
        # 4. Persist with optimistic lock check + outbox event atomically
        #    version mismatch raises a ConcurrentModificationError from the repo
        await self.order_repo.update_status_with_outbox_event(order, self.outbox_repo)
 
        logger.info(
            "order_status_updated",
            extra={"order_id": order_id, "new_status": new_status.value}
        )
 
        return to_status_response(order)