"""
Adapter layer: maps external objects → internal domain objects
and internal domain objects → external response objects.
 
This is the ONLY place that knows about both sides.
The domain never imports from routers/schemas.
The routers never import from domain directly.
"""
from domain.order_domain_action import Order, OrderItem
from schema.orders.requests import CreateOrderRequest
from schema.orders.responses import CreateOrderResponse, OrderItemResponse, OrderStatusResponse
 
 
def to_domain_items(request: CreateOrderRequest) -> list[OrderItem]:
    """
    External OrderItemRequest → internal OrderItem.
    Pure data reshaping — no business logic here.
    Business logic (e.g. 'quantity must be positive') is already
    enforced by Pydantic on the request object before we get here.
    """
    return [
        OrderItem(
            product_id=item.product_id,
            quantity=item.quantity,
            unit_price=item.unit_price,
        )
        for item in request.items
    ]
 
 
def to_create_response(order: Order) -> CreateOrderResponse:
    """
    Internal Order → external CreateOrderResponse.
    We control what the client sees — system internals like
    version and updated_at are not exposed in this response.
    """
    return CreateOrderResponse(
        order_id=order.order_id,
        customer_id=order.customer_id,
        items=[
            OrderItemResponse(
                product_id=i.product_id,
                quantity=i.quantity,
                unit_price=i.unit_price,
            )
            for i in order.items
        ],
        status=order.status.value,
        created_at=order.created_at,
    )
 
 
def to_status_response(order: Order) -> OrderStatusResponse:
    """
    Internal Order → external OrderStatusResponse for PATCH calls.
    Exposes version so the client can do optimistic locking from
    their side if needed.
    """
    return OrderStatusResponse(
        order_id=order.order_id,
        status=order.status.value,
        version=order.version,
        updated_at=order.updated_at,
    )
 