"""
Zlecenie.net - Authentication Tests
"""
import pytest
from httpx import AsyncClient

from app.core.config import settings


@pytest.mark.asyncio
class TestRegistration:
    """Test user registration."""
    
    async def test_register_private_user(self, client: AsyncClient, test_data):
        """Test registering a private user."""
        data = test_data.user_registration_data()
        
        response = await client.post(
            f"{settings.API_V1_PREFIX}/auth/register",
            json=data
        )
        
        assert response.status_code == 201
        result = response.json()
        
        assert "access_token" in result
        assert "refresh_token" in result
        assert result["user"]["email"] == data["email"]
        assert result["user"]["user_type"] == "private"
    
    async def test_register_business_user(self, client: AsyncClient, test_data):
        """Test registering a business user."""
        data = test_data.business_registration_data()
        
        response = await client.post(
            f"{settings.API_V1_PREFIX}/auth/register",
            json=data
        )
        
        assert response.status_code == 201
        result = response.json()
        
        assert result["user"]["user_type"] == "business"
        assert result["user"]["company_name"] == data["company_name"]
    
    async def test_register_duplicate_email(self, client: AsyncClient, test_user, test_data):
        """Test that duplicate email registration fails."""
        data = test_data.user_registration_data()
        data["email"] = test_user.email
        
        response = await client.post(
            f"{settings.API_V1_PREFIX}/auth/register",
            json=data
        )
        
        assert response.status_code == 400
        assert "już zarejestrowany" in response.json()["detail"]
    
    async def test_register_weak_password(self, client: AsyncClient, test_data):
        """Test that weak password is rejected."""
        data = test_data.user_registration_data()
        data["password"] = "weak"
        
        response = await client.post(
            f"{settings.API_V1_PREFIX}/auth/register",
            json=data
        )
        
        assert response.status_code == 422
    
    async def test_register_invalid_nip(self, client: AsyncClient, test_data):
        """Test that invalid NIP is rejected."""
        data = test_data.business_registration_data()
        data["nip"] = "1234567899"  # Invalid checksum
        
        response = await client.post(
            f"{settings.API_V1_PREFIX}/auth/register",
            json=data
        )
        
        assert response.status_code == 400
        assert "NIP" in response.json()["detail"]


@pytest.mark.asyncio
class TestLogin:
    """Test user login."""
    
    async def test_login_success(self, client: AsyncClient, test_user):
        """Test successful login."""
        response = await client.post(
            f"{settings.API_V1_PREFIX}/auth/login",
            json={
                "email": test_user.email,
                "password": "TestPassword123!"
            }
        )
        
        assert response.status_code == 200
        result = response.json()
        
        assert "access_token" in result
        assert "refresh_token" in result
        assert result["user"]["email"] == test_user.email
    
    async def test_login_wrong_password(self, client: AsyncClient, test_user):
        """Test login with wrong password."""
        response = await client.post(
            f"{settings.API_V1_PREFIX}/auth/login",
            json={
                "email": test_user.email,
                "password": "WrongPassword123!"
            }
        )
        
        assert response.status_code == 401
        assert "Nieprawidłowy" in response.json()["detail"]
    
    async def test_login_nonexistent_user(self, client: AsyncClient):
        """Test login with non-existent email."""
        response = await client.post(
            f"{settings.API_V1_PREFIX}/auth/login",
            json={
                "email": "nonexistent@example.com",
                "password": "Password123!"
            }
        )
        
        assert response.status_code == 401


@pytest.mark.asyncio
class TestTokenRefresh:
    """Test token refresh."""
    
    async def test_refresh_token(self, client: AsyncClient, test_user):
        """Test refreshing access token."""
        # First login to get tokens
        login_response = await client.post(
            f"{settings.API_V1_PREFIX}/auth/login",
            json={
                "email": test_user.email,
                "password": "TestPassword123!"
            }
        )
        refresh_token = login_response.json()["refresh_token"]
        
        # Refresh token
        response = await client.post(
            f"{settings.API_V1_PREFIX}/auth/refresh",
            json={"refresh_token": refresh_token}
        )
        
        assert response.status_code == 200
        result = response.json()
        assert "access_token" in result
        assert "refresh_token" in result
    
    async def test_refresh_invalid_token(self, client: AsyncClient):
        """Test refresh with invalid token."""
        response = await client.post(
            f"{settings.API_V1_PREFIX}/auth/refresh",
            json={"refresh_token": "invalid_token"}
        )
        
        assert response.status_code == 401


@pytest.mark.asyncio
class TestCurrentUser:
    """Test current user endpoint."""
    
    async def test_get_current_user(self, client: AsyncClient, test_user, auth_headers):
        """Test getting current user info."""
        response = await client.get(
            f"{settings.API_V1_PREFIX}/auth/me",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        result = response.json()
        
        assert result["email"] == test_user.email
        assert result["first_name"] == test_user.first_name
    
    async def test_get_current_user_unauthorized(self, client: AsyncClient):
        """Test getting current user without auth."""
        response = await client.get(f"{settings.API_V1_PREFIX}/auth/me")
        
        assert response.status_code == 401
    
    async def test_get_current_user_invalid_token(self, client: AsyncClient):
        """Test getting current user with invalid token."""
        response = await client.get(
            f"{settings.API_V1_PREFIX}/auth/me",
            headers={"Authorization": "Bearer invalid_token"}
        )
        
        assert response.status_code == 401
