"""
Repository layer: the ONLY place that knows both domain objects and ORM models.
 
Rules:
- Speaks domain objects to the service layer above it
- Speaks SQLAlchemy models to the DB below it
- Handles all transaction boundaries
- No business logic — that's the domain's job
"""
import uuid
import logging
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from domain.order_domain_action import Order, OrderItem, OrderStatus
from repositories.models import OrderModel, OutboxModel
 
logger = logging.getLogger(__name__)
 
 
class ConcurrentModificationError(Exception):
    """Raised when optimistic lock fails — another writer updated this row first."""
    pass
 
 
def _to_order_model(order: Order) -> OrderModel:
    """Domain Order → ORM OrderModel. Pure translation, no logic."""
    return OrderModel(
        order_id=order.order_id,
        customer_id=order.customer_id,
        items=[
            {"product_id": i.product_id, "quantity": i.quantity, "unit_price": i.unit_price}
            for i in order.items
        ],
        status=order.status.value,
        version=order.version,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )
 
 
def _to_domain_order(model: OrderModel) -> Order:
    """ORM OrderModel → Domain Order. Pure translation, no logic."""
    return Order(
        order_id=model.order_id,
        customer_id=model.customer_id,
        items=[
            OrderItem(
                product_id=i["product_id"],
                quantity=i["quantity"],
                unit_price=i["unit_price"],
            )
            for i in model.items
        ],
        status=OrderStatus(model.status),
        version=model.version,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )
 
 
def _build_outbox_event(order: Order, event_type: str, sequence: int) -> OutboxModel:
    """Builds an outbox row for the given order event."""
    return OutboxModel(
        event_id=str(uuid.uuid4()),
        order_id=order.order_id,
        event_type=event_type,
        payload={
            "order_id": order.order_id,
            "customer_id": order.customer_id,
            "status": order.status.value,
            "items": [
                {"product_id": i.product_id, "quantity": i.quantity, "unit_price": i.unit_price}
                for i in order.items
            ],
        },
        sequence=sequence,
        created_at=datetime.utcnow(),
    )
 
 
class OrderRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
 
    async def get_by_id(self, order_id: str) -> Order | None:
        result = await self.session.execute(
            select(OrderModel).where(OrderModel.order_id == order_id)
        )
        model = result.scalar_one_or_none()
        return _to_domain_order(model) if model else None
 
    async def save_with_outbox_event(self, order: Order) -> None:
        """
        Writes the order row AND an outbox event in ONE transaction.
 
        This is the durability guarantee: if the process crashes after
        returning 201, the event still exists. The fanout worker will
        find it on the next poll. There is no window where the order
        exists but the event does not.
 
        Sequence = 1 for order.created since it's always the first event.
        """
        async with self.session.begin():
            # 1. Write order
            self.session.add(_to_order_model(order))
 
            # 2. Write outbox event in the same transaction
            self.session.add(
                _build_outbox_event(order, event_type="order.created", sequence=1)
            )
            # Both committed together. If either fails, both roll back.
 
    async def update_status_with_outbox_event(self, order: Order) -> None:
        """
        Updates order status with optimistic locking + outbox event, atomically.
 
        Optimistic lock: we UPDATE WHERE version = current_version.
        If rows_affected == 0, someone else updated first — raise conflict.
        The caller (service) decides what to do with that (retry or 409).
 
        Sequence: we use MAX(sequence) + 1 for this order to maintain ordering.
        """
        async with self.session.begin():
            # 1. Optimistic lock: only update if version matches what we read
            current_version = order.version
            new_version = current_version + 1
 
            result = await self.session.execute(
                update(OrderModel)
                .where(
                    OrderModel.order_id == order.order_id,
                    OrderModel.version == current_version,   # <-- the lock
                )
                .values(
                    status=order.status.value,
                    version=new_version,
                    updated_at=order.updated_at,
                )
            )
 
            if result.rowcount == 0:
                # Another writer updated the row between our read and write
                raise ConcurrentModificationError(
                    f"Order {order.order_id} was modified concurrently. "
                    f"Expected version {current_version}."
                )
 
            # 2. Get next sequence number for this order
            seq_result = await self.session.execute(
                select(OutboxModel.sequence)
                .where(OutboxModel.order_id == order.order_id)
                .order_by(OutboxModel.sequence.desc())
                .limit(1)
            )
            last_sequence = seq_result.scalar_one_or_none() or 0
 
            # 3. Write outbox event with next sequence — same transaction
            event_type = f"order.{order.status.value}"
            self.session.add(
                _build_outbox_event(order, event_type=event_type, sequence=last_sequence + 1)
            )
 