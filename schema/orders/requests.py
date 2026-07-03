from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class CreateOrderItem(BaseModel):
    product_id: str = Field(..., description="Unique product identifier")
    name: str = Field(..., description="Product name")
    quantity: int = Field(..., gt=0, description="Quantity ordered")
    unit_price: float = Field(..., ge=0, description="Price per unit")
    description: Optional[str] = Field(None, description="Optional product description")


class CreateOrderRequest(BaseModel):
    customer_id: str = Field(..., description="Unique customer identifier")
    currency: str = Field("USD", min_length=3, max_length=3, description="ISO currency code")
    items: List[CreateOrderItem] = Field(..., description="Line items for the new order")
    shipping_address: Optional[str] = Field(None, description="Shipping address for the order")
    metadata: Optional[Dict[str, str]] = Field(default_factory=dict, description="Optional metadata for the request")
    notify_customer: bool = Field(True, description="Whether the customer should be notified after order creation")

class UpdateOrderStatusRequest(BaseModel):
    status: str = Field(..., description="New status for the order")
    notify_customer: bool = Field(True, description="Whether the customer should be notified after status update")
