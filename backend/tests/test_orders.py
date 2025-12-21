"""
Zlecenie.net - Orders Tests
"""
import pytest
from httpx import AsyncClient
from uuid import uuid4

from app.core.config import settings
from app.models import Order, OrderStatus


@pytest.mark.asyncio
class TestOrderCreation:
    """Test order creation."""
    
    async def test_create_order(self, client: AsyncClient, auth_headers, test_category, test_data):
        """Test creating a new order."""
        order_data = test_data.order_data(str(test_category.id))
        
        response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        result = response.json()
        
        assert result["title"] == order_data["title"]
        assert result["status"] == "draft"
        assert result["reference_number"] is not None
        assert result["quality_score"] >= 0
    
    async def test_create_order_unauthorized(self, client: AsyncClient, test_data):
        """Test creating order without auth."""
        response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=test_data.order_data()
        )
        
        assert response.status_code == 401
    
    async def test_create_order_short_title(self, client: AsyncClient, auth_headers, test_data):
        """Test that short title is rejected."""
        order_data = test_data.order_data()
        order_data["title"] = "Short"
        
        response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        
        assert response.status_code == 422
    
    async def test_create_order_short_description(self, client: AsyncClient, auth_headers, test_data):
        """Test that short description is rejected."""
        order_data = test_data.order_data()
        order_data["description"] = "Too short"
        
        response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        
        assert response.status_code == 422


@pytest.mark.asyncio
class TestOrderListing:
    """Test order listing and filtering."""
    
    async def test_list_orders_empty(self, client: AsyncClient):
        """Test listing orders when empty."""
        response = await client.get(f"{settings.API_V1_PREFIX}/orders")
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["orders"] == []
        assert result["total"] == 0
    
    async def test_list_orders_with_filters(self, client: AsyncClient, test_category):
        """Test listing orders with filters."""
        response = await client.get(
            f"{settings.API_V1_PREFIX}/orders",
            params={
                "category_slug": test_category.slug,
                "location_type": "remote",
                "page": 1,
                "per_page": 10
            }
        )
        
        assert response.status_code == 200
        result = response.json()
        
        assert "orders" in result
        assert "total" in result
        assert "page" in result
    
    async def test_list_orders_pagination(self, client: AsyncClient):
        """Test orders pagination."""
        response = await client.get(
            f"{settings.API_V1_PREFIX}/orders",
            params={"page": 1, "per_page": 5}
        )
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["page"] == 1
        assert result["per_page"] == 5


@pytest.mark.asyncio
class TestOrderOperations:
    """Test order CRUD operations."""
    
    async def test_get_order(self, client: AsyncClient, auth_headers, test_category, test_data, db_session):
        """Test getting a single order."""
        # Create order first
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        # Get order
        response = await client.get(f"{settings.API_V1_PREFIX}/orders/{order_id}")
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["id"] == order_id
        assert result["title"] == order_data["title"]
    
    async def test_get_order_not_found(self, client: AsyncClient):
        """Test getting non-existent order."""
        fake_id = str(uuid4())
        response = await client.get(f"{settings.API_V1_PREFIX}/orders/{fake_id}")
        
        assert response.status_code == 404
    
    async def test_update_order(self, client: AsyncClient, auth_headers, test_category, test_data):
        """Test updating an order."""
        # Create order
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        # Update order
        update_data = {"title": "Updated title for the order request"}
        response = await client.patch(
            f"{settings.API_V1_PREFIX}/orders/{order_id}",
            json=update_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        assert response.json()["title"] == update_data["title"]
    
    async def test_update_order_unauthorized(self, client: AsyncClient, auth_headers, business_auth_headers, test_category, test_data):
        """Test updating order by non-owner."""
        # Create order as regular user
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        # Try to update as different user
        response = await client.patch(
            f"{settings.API_V1_PREFIX}/orders/{order_id}",
            json={"title": "Hacked title"},
            headers=business_auth_headers
        )
        
        assert response.status_code == 403


@pytest.mark.asyncio
class TestOrderPublishing:
    """Test order publishing flow."""
    
    async def test_publish_order(self, client: AsyncClient, auth_headers, test_category, test_data):
        """Test publishing a draft order."""
        # Create order
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        # Publish order
        response = await client.post(
            f"{settings.API_V1_PREFIX}/orders/{order_id}/publish",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        assert response.json()["status"] == "published"
        assert response.json()["published_at"] is not None
    
    async def test_cancel_order(self, client: AsyncClient, auth_headers, test_category, test_data):
        """Test cancelling an order."""
        # Create and publish order
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        # Cancel order
        response = await client.post(
            f"{settings.API_V1_PREFIX}/orders/{order_id}/cancel",
            params={"reason": "Changed my mind"},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        assert "anulowane" in response.json()["message"]


@pytest.mark.asyncio
class TestOrderAnalysis:
    """Test AI order analysis."""
    
    async def test_analyze_order(self, client: AsyncClient, auth_headers, test_category, test_data):
        """Test getting AI analysis for order."""
        # Create order
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        # Get analysis
        response = await client.get(
            f"{settings.API_V1_PREFIX}/orders/{order_id}/analyze",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        result = response.json()
        
        assert "quality_score" in result
        assert "quality_issues" in result
        assert "suggested_improvements" in result
