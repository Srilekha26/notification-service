"""
Unit tests: service layer.
 
Here we mock the repository (DB boundary) but use the real domain.
This tests that the SERVICE correctly orchestrates domain + repo,
without needing a real DB.
 
Key pattern: mock the repo's interface, not its implementation.
If your mock gets complex, it's a sign the service is doing too much.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from service.orders import OrderService, OrderNotFoundError, InvalidStatusTransitionError
from routers.orders_router import CreateOrderRequest, OrderItemRequest, UpdateOrderStatusRequest
from domain.order_domain_action import Order, OrderItem, OrderStatus
 
 
def make_create_request():
    return CreateOrderRequest(
        customer_id="cust-123",
        items=[OrderItemRequest(product_id="SKU-001", quantity=2, unit_price=49.99)]
    )
 
 
def make_service():
    """Builds a service with fully mocked repos."""
    order_repo = AsyncMock()
    outbox_repo = AsyncMock()
    return OrderService(order_repo=order_repo, outbox_repo=outbox_repo), order_repo, outbox_repo
 
 
class TestCreateOrder:
    @pytest.mark.asyncio
    async def test_returns_response_with_created_status(self):
        service, order_repo, _ = make_service()
        order_repo.save_with_outbox_event = AsyncMock()
 
        response = await service.create_order(make_create_request())
 
        assert response.status == "created"
        assert response.customer_id == "cust-123"
        assert response.order_id is not None
 
    @pytest.mark.asyncio
    async def test_calls_repo_save_exactly_once(self):
        service, order_repo, _ = make_service()
        order_repo.save_with_outbox_event = AsyncMock()
 
        await service.create_order(make_create_request())
 
        order_repo.save_with_outbox_event.assert_called_once()
 
    @pytest.mark.asyncio
    async def test_repo_receives_domain_order_not_request(self):
        """
        The repo should receive an Order domain object, not the raw request.
        This verifies the mapping happened before persistence.
        """
        service, order_repo, _ = make_service()
        order_repo.save_with_outbox_event = AsyncMock()
 
        await service.create_order(make_create_request())
 
        saved_order = order_repo.save_with_outbox_event.call_args[0][0]
        assert isinstance(saved_order, Order)
        assert saved_order.status == OrderStatus.CREATED
 
 
class TestUpdateStatus:
    def _make_existing_order(self):
        return Order.create("cust-123", [OrderItem("SKU-001", 2, 49.99)])
 
    @pytest.mark.asyncio
    async def test_raises_not_found_when_order_missing(self):
        service, order_repo, _ = make_service()
        order_repo.get_by_id = AsyncMock(return_value=None)
 
        with pytest.raises(OrderNotFoundError):
            await service.update_status("nonexistent", UpdateOrderStatusRequest(status="paid"))
 
    @pytest.mark.asyncio
    async def test_raises_invalid_transition_for_bad_status_change(self):
        """Cannot go from CREATED to SHIPPED — domain rule."""
        service, order_repo, _ = make_service()
        order_repo.get_by_id = AsyncMock(return_value=self._make_existing_order())
 
        with pytest.raises(InvalidStatusTransitionError):
            await service.update_status("order-123", UpdateOrderStatusRequest(status="shipped"))
 
    @pytest.mark.asyncio
    async def test_valid_transition_calls_repo_update(self):
        service, order_repo, _ = make_service()
        order_repo.get_by_id = AsyncMock(return_value=self._make_existing_order())
        order_repo.update_status_with_outbox_event = AsyncMock()
 
        response = await service.update_status(
            "order-123", UpdateOrderStatusRequest(status="paid")
        )
 
        assert response.status == "paid"
        order_repo.update_status_with_outbox_event.assert_called_once()
 