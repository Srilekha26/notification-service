"""
HTTP layer: FastAPI route handlers.
 
Rules:
- Receives HTTP requests, returns HTTP responses
- Delegates ALL logic to the service layer
- Translates domain exceptions → HTTP status codes
- No business logic, no SQL, no domain object construction
"""
import logging
from fastapi import APIRouter, Depends, HTTPException
from schema.orders.requests import CreateOrderRequest, UpdateOrderStatusRequest
from schema.orders.responses import CreateOrderResponse, OrderStatusResponse
from service.orders.create_order_service_action import OrderService, OrderNotFoundError, InvalidStatusTransitionError
 
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/orders", tags=["orders"])
 
 
def get_order_service() -> OrderService:
    """
    Dependency injection factory.
    In a real app this would use FastAPI's dependency system with
    a request-scoped DB session. For now, wired inline.
    """
    from repositories.models import OrderRepository, OutboxRepository
    
    from db import get_session
    session = get_session()
    return OrderService(
        order_repo=OrderRepository(session),
        outbox_repo=OutboxRepository(session),
    )
 
 
@router.post("/", response_model=CreateOrderResponse, status_code=201)
async def create_order(
    request: CreateOrderRequest,
    service: OrderService = Depends(get_order_service),
) -> CreateOrderResponse:
    """
    POST /orders
    Creates a new order and queues an order.created event for fanout.
    Returns 201 with the created order — event delivery is async.
    """
    # HTTP layer has one job: call service, handle exceptions
    return await service.create_order(request)
 
 
@router.patch("/{order_id}/status", response_model=OrderStatusResponse)
async def update_order_status(
    order_id: str,
    request: UpdateOrderStatusRequest,
    service: OrderService = Depends(get_order_service),
) -> OrderStatusResponse:
    """
    PATCH /orders/{order_id}/status
    Updates order status. Validates transition rules.
    Returns 409 for invalid transitions, 404 if order not found.
    """
    try:
        return await service.update_status(order_id, request)
    except OrderNotFoundError as e:
        # Domain exception → HTTP 404. Translation lives here, not in the service.
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidStatusTransitionError as e:
        # Domain exception → HTTP 409. Service doesn't know what 409 means.
        raise HTTPException(status_code=409, detail=str(e))
    except ValueError as e:
        # Invalid status string that doesn't match OrderStatus enum
        raise HTTPException(status_code=422, detail=f"Invalid status: {e}")
 