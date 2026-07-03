from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class ExternalOrderItem(BaseModel):
    product_id: str = Field(..., description="Unique product identifier")
    name: str = Field(..., description="Product name")
    quantity: int = Field(..., gt=0, description="Quantity ordered")
    unit_price: float = Field(..., ge=0, description="Price per unit")
    total_price: float = Field(..., ge=0, description="Computed total price for this item")
    description: Optional[str] = Field(None, description="Optional product description")


class ExternalOrder(BaseModel):
    order_id: str = Field(..., description="Unique order identifier")
    customer_id: str = Field(..., description="Unique customer identifier")
    status: str = Field(..., description="Current order status")
    currency: str = Field(..., min_length=3, max_length=3, description="ISO currency code")
    total_amount: float = Field(..., ge=0, description="Total amount for the order")
    items: List[ExternalOrderItem] = Field(..., description="Line items included in the order")
    created_at: datetime = Field(..., description="Timestamp when the order was created")
    updated_at: Optional[datetime] = Field(None, description="Timestamp when the order was last updated")
    shipping_address: Optional[str] = Field(None, description="Shipping address for the order")
    metadata: Optional[Dict[str, str]] = Field(default_factory=dict, description="Optional metadata for the order")


class ExternalOrderNotificationPayload(BaseModel):
    order: ExternalOrder = Field(..., description="External-facing order payload")
    notify_customer: bool = Field(True, description="Whether the customer should be notified")
