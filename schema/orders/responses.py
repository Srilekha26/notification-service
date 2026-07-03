from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from .orders import ExternalOrder


class CreateOrderResponse(BaseModel):
    order_id: str = Field(..., description="Unique order identifier")
    status: str = Field(..., description="Resulting order status")
    success: bool = Field(..., description="Whether the order creation was successful")
    message: Optional[str] = Field(None, description="Optional informational message")
    order: Optional[ExternalOrder] = Field(None, description="Full external order payload when available")
    created_at: datetime = Field(..., description="Timestamp when the response was generated")

class OrderStatusResponse(BaseModel):
    order_id: str = Field(..., description="Unique order identifier")
    status: str = Field(..., description="Current order status")
    success: bool = Field(..., description="Whether the status update was successful")
    message: Optional[str] = Field(None, description="Optional informational message")
    updated_at: Optional[str] = Field(None, description="Timestamp when the status was last updated")

class OrderItemResponse(BaseModel):
    product_id: str = Field(..., description="Unique product identifier")
    quantity: int = Field(..., gt=0, description="Quantity ordered")
    unit_price: float = Field(..., ge=0, description="Price per unit")
    total_price: float = Field(..., ge=0, description="Computed total price for this item")
    description: Optional[str] = Field(None, description="Optional product description")