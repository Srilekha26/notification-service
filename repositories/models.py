"""
ORM models: SQLAlchemy table definitions.
 
These are NOT your domain objects. They exist purely to talk to the DB.
Domain objects don't know SQLAlchemy exists. ORM models don't know
business rules exist. The repository is the only thing that knows both.
 
This separation means your domain tests never need a DB session.
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, DateTime, JSON, Boolean, UniqueConstraint
from sqlalchemy.orm import declarative_base
 
Base = declarative_base()
 
 
class OrderModel(Base):
    __tablename__ = "orders"
 
    order_id    = Column(String, primary_key=True)
    customer_id = Column(String, nullable=False)
    items       = Column(JSON, nullable=False)       # stored as JSON blob
    status      = Column(String, nullable=False)
    version     = Column(Integer, nullable=False, default=1)
    created_at  = Column(DateTime, nullable=False)
    updated_at  = Column(DateTime, nullable=False)
 
 
class OutboxModel(Base):
    __tablename__ = "outbox"
 
    event_id    = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    order_id    = Column(String, nullable=False, index=True)
    event_type  = Column(String, nullable=False)
    payload     = Column(JSON, nullable=False)
    sequence    = Column(Integer, nullable=False)   # per-order sequence for ordering guarantee
    created_at  = Column(DateTime, nullable=False, default=datetime.utcnow)
    processed   = Column(Boolean, nullable=False, default=False)
 
 
class SubscriberModel(Base):
    __tablename__ = "subscribers"
 
    subscriber_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    url           = Column(String, nullable=False)
    event_types   = Column(JSON, nullable=False)    # list of strings e.g. ["order.created", "order.paid"]
    created_at    = Column(DateTime, nullable=False, default=datetime.utcnow)
 
 
class DeliveryModel(Base):
    __tablename__ = "deliveries"
 
    delivery_id      = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    event_id         = Column(String, nullable=False, index=True)
    subscriber_id    = Column(String, nullable=False)
    idempotency_id   = Column(String, nullable=False)   # stable across retries
    delivery_status  = Column(String, nullable=False, default="pending")
    attempt_count    = Column(Integer, nullable=False, default=0)
    sequence         = Column(Integer, nullable=False)   # mirrors outbox sequence
    last_attempted_at = Column(DateTime, nullable=True)
    created_at       = Column(DateTime, nullable=False, default=datetime.utcnow)
 
    # prevents double-expansion: if two workers race to expand the same
    # (event_id, subscriber_id) pair, only one insert succeeds
    __table_args__ = (
        UniqueConstraint("event_id", "subscriber_id", name="uq_delivery_event_subscriber"),
    )
 