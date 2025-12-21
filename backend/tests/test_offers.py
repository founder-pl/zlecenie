"""
Zlecenie.net - Offers Tests
"""
import pytest
from httpx import AsyncClient
from uuid import uuid4

from app.core.config import settings


@pytest.mark.asyncio
class TestOfferCreation:
    """Test offer creation."""
    
    async def test_create_offer(
        self, 
        client: AsyncClient, 
        auth_headers,
        business_auth_headers,
        test_category, 
        test_data
    ):
        """Test creating an offer on published order."""
        # Create and publish order as regular user
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        # Publish order
        await client.post(
            f"{settings.API_V1_PREFIX}/orders/{order_id}/publish",
            headers=auth_headers
        )
        
        # Create offer as business user
        offer_data = test_data.offer_data()
        response = await client.post(
            f"{settings.API_V1_PREFIX}/offers/order/{order_id}",
            json=offer_data,
            headers=business_auth_headers
        )
        
        assert response.status_code == 201
        result = response.json()
        
        assert result["proposed_price"] == offer_data["proposed_price"]
        assert result["status"] == "pending"
    
    async def test_create_offer_on_draft_order(
        self,
        client: AsyncClient,
        auth_headers,
        business_auth_headers,
        test_category,
        test_data
    ):
        """Test that offers can't be created on draft orders."""
        # Create order but don't publish
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        # Try to create offer
        offer_data = test_data.offer_data()
        response = await client.post(
            f"{settings.API_V1_PREFIX}/offers/order/{order_id}",
            json=offer_data,
            headers=business_auth_headers
        )
        
        assert response.status_code == 400
    
    async def test_create_offer_own_order(
        self,
        client: AsyncClient,
        auth_headers,
        test_category,
        test_data
    ):
        """Test that user can't create offer on own order."""
        # Create and publish order
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        await client.post(
            f"{settings.API_V1_PREFIX}/orders/{order_id}/publish",
            headers=auth_headers
        )
        
        # Try to create offer on own order
        offer_data = test_data.offer_data()
        response = await client.post(
            f"{settings.API_V1_PREFIX}/offers/order/{order_id}",
            json=offer_data,
            headers=auth_headers
        )
        
        assert response.status_code == 400
        assert "własne" in response.json()["detail"]


@pytest.mark.asyncio
class TestOfferListing:
    """Test offer listing."""
    
    async def test_list_offers_for_order(
        self,
        client: AsyncClient,
        auth_headers,
        business_auth_headers,
        test_category,
        test_data
    ):
        """Test listing offers for an order."""
        # Create, publish order and create offer
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        await client.post(
            f"{settings.API_V1_PREFIX}/orders/{order_id}/publish",
            headers=auth_headers
        )
        
        # Create offer
        offer_data = test_data.offer_data()
        await client.post(
            f"{settings.API_V1_PREFIX}/offers/order/{order_id}",
            json=offer_data,
            headers=business_auth_headers
        )
        
        # List offers (as order owner)
        response = await client.get(
            f"{settings.API_V1_PREFIX}/offers/order/{order_id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        result = response.json()
        
        assert len(result["offers"]) == 1
        assert result["total"] == 1
    
    async def test_list_my_offers(
        self,
        client: AsyncClient,
        auth_headers,
        business_auth_headers,
        test_category,
        test_data
    ):
        """Test listing user's own offers."""
        # Create order, publish, and create offer
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        await client.post(
            f"{settings.API_V1_PREFIX}/orders/{order_id}/publish",
            headers=auth_headers
        )
        
        offer_data = test_data.offer_data()
        await client.post(
            f"{settings.API_V1_PREFIX}/offers/order/{order_id}",
            json=offer_data,
            headers=business_auth_headers
        )
        
        # List my offers
        response = await client.get(
            f"{settings.API_V1_PREFIX}/offers/my",
            headers=business_auth_headers
        )
        
        assert response.status_code == 200
        assert len(response.json()["offers"]) >= 1


@pytest.mark.asyncio
class TestOfferActions:
    """Test offer acceptance and rejection."""
    
    async def test_accept_offer(
        self,
        client: AsyncClient,
        auth_headers,
        business_auth_headers,
        test_category,
        test_data
    ):
        """Test accepting an offer."""
        # Create, publish order and create offer
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        await client.post(
            f"{settings.API_V1_PREFIX}/orders/{order_id}/publish",
            headers=auth_headers
        )
        
        offer_data = test_data.offer_data()
        offer_response = await client.post(
            f"{settings.API_V1_PREFIX}/offers/order/{order_id}",
            json=offer_data,
            headers=business_auth_headers
        )
        offer_id = offer_response.json()["id"]
        
        # Accept offer
        response = await client.post(
            f"{settings.API_V1_PREFIX}/offers/{offer_id}/accept",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        assert "zaakceptowana" in response.json()["message"]
    
    async def test_reject_offer(
        self,
        client: AsyncClient,
        auth_headers,
        business_auth_headers,
        test_category,
        test_data
    ):
        """Test rejecting an offer."""
        # Create flow
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        await client.post(
            f"{settings.API_V1_PREFIX}/orders/{order_id}/publish",
            headers=auth_headers
        )
        
        offer_data = test_data.offer_data()
        offer_response = await client.post(
            f"{settings.API_V1_PREFIX}/offers/order/{order_id}",
            json=offer_data,
            headers=business_auth_headers
        )
        offer_id = offer_response.json()["id"]
        
        # Reject offer
        response = await client.post(
            f"{settings.API_V1_PREFIX}/offers/{offer_id}/reject",
            json={"reason": "Too expensive"},
            headers=auth_headers
        )
        
        assert response.status_code == 200
    
    async def test_withdraw_offer(
        self,
        client: AsyncClient,
        auth_headers,
        business_auth_headers,
        test_category,
        test_data
    ):
        """Test withdrawing own offer."""
        # Create flow
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        await client.post(
            f"{settings.API_V1_PREFIX}/orders/{order_id}/publish",
            headers=auth_headers
        )
        
        offer_data = test_data.offer_data()
        offer_response = await client.post(
            f"{settings.API_V1_PREFIX}/offers/order/{order_id}",
            json=offer_data,
            headers=business_auth_headers
        )
        offer_id = offer_response.json()["id"]
        
        # Withdraw offer (as contractor)
        response = await client.post(
            f"{settings.API_V1_PREFIX}/offers/{offer_id}/withdraw",
            headers=business_auth_headers
        )
        
        assert response.status_code == 200
        assert "wycofana" in response.json()["message"]


@pytest.mark.asyncio  
class TestOfferValidation:
    """Test offer validation rules."""
    
    async def test_offer_short_message(
        self,
        client: AsyncClient,
        auth_headers,
        business_auth_headers,
        test_category,
        test_data
    ):
        """Test that short message is rejected."""
        # Create and publish order
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        await client.post(
            f"{settings.API_V1_PREFIX}/orders/{order_id}/publish",
            headers=auth_headers
        )
        
        # Try to create offer with short message
        offer_data = test_data.offer_data()
        offer_data["message"] = "Too short"
        
        response = await client.post(
            f"{settings.API_V1_PREFIX}/offers/order/{order_id}",
            json=offer_data,
            headers=business_auth_headers
        )
        
        assert response.status_code == 422
    
    async def test_offer_zero_price(
        self,
        client: AsyncClient,
        auth_headers,
        business_auth_headers,
        test_category,
        test_data
    ):
        """Test that zero price is rejected."""
        # Create and publish order
        order_data = test_data.order_data(str(test_category.id))
        create_response = await client.post(
            f"{settings.API_V1_PREFIX}/orders",
            json=order_data,
            headers=auth_headers
        )
        order_id = create_response.json()["id"]
        
        await client.post(
            f"{settings.API_V1_PREFIX}/orders/{order_id}/publish",
            headers=auth_headers
        )
        
        # Try to create offer with zero price
        offer_data = test_data.offer_data()
        offer_data["proposed_price"] = 0
        
        response = await client.post(
            f"{settings.API_V1_PREFIX}/offers/order/{order_id}",
            json=offer_data,
            headers=business_auth_headers
        )
        
        assert response.status_code == 422
