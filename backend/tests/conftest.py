"""
Zlecenie.net - Test Configuration and Fixtures
"""
import asyncio
from typing import AsyncGenerator, Generator
from uuid import uuid4
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool

from app.main import app
from app.core.database import Base, get_db
from app.core.security import get_password_hash, create_token_pair
from app.models import User, UserType, UserStatus, VerificationStatus
from app.models import Category


# Test database URL - use postgres hostname in Docker, localhost outside
import os
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://zlecenie:zlecenie_secret@postgres:5432/zlecenie_test"
)

# Create test engine
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    poolclass=NullPool,
)

# Test session factory
TestAsyncSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


_tables_created = False

@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create test database session."""
    global _tables_created
    
    # Create tables only once
    if not _tables_created:
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        _tables_created = True
    
    async with TestAsyncSessionLocal() as session:
        yield session
        # Rollback any uncommitted changes
        await session.rollback()
    
    # Clean up data after each test (order matters due to foreign keys)
    async with test_engine.begin() as conn:
        # First clear foreign key references
        await conn.execute(sa.text("UPDATE orders SET accepted_offer_id = NULL"))
        await conn.execute(sa.text("DELETE FROM contracts"))
        await conn.execute(sa.text("DELETE FROM offers"))
        await conn.execute(sa.text("DELETE FROM orders"))
        await conn.execute(sa.text("DELETE FROM categories"))
        await conn.execute(sa.text("DELETE FROM users"))


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create test HTTP client."""
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Create a test user."""
    user = User(
        id=uuid4(),
        email="test@example.com",
        password_hash=get_password_hash("TestPassword123!"),
        first_name="Test",
        last_name="User",
        display_name="Test User",
        user_type=UserType.PRIVATE,
        status=UserStatus.ACTIVE,
        verification_status=VerificationStatus.NONE
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_business_user(db_session: AsyncSession) -> User:
    """Create a verified business user."""
    user = User(
        id=uuid4(),
        email="business@example.com",
        password_hash=get_password_hash("BusinessPass123!"),
        first_name="Business",
        last_name="Owner",
        display_name="Business Owner",
        user_type=UserType.BUSINESS,
        status=UserStatus.ACTIVE,
        verification_status=VerificationStatus.VERIFIED,
        company_name="Test Company Sp. z o.o.",
        nip="1234567890",
        company_city="Warszawa"
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_category(db_session: AsyncSession) -> Category:
    """Create a test category."""
    category = Category(
        id=uuid4(),
        name="IT i Programowanie",
        slug="it-programowanie",
        description="Usługi IT i programistyczne",
        icon="code",
        color="#3B82F6",
        is_active=True
    )
    db_session.add(category)
    await db_session.commit()
    await db_session.refresh(category)
    return category


@pytest_asyncio.fixture
async def auth_headers(test_user: User) -> dict:
    """Get authentication headers for test user."""
    token_pair = create_token_pair(
        user_id=str(test_user.id),
        email=test_user.email,
        user_type=test_user.user_type.value
    )
    return {"Authorization": f"Bearer {token_pair.access_token}"}


@pytest_asyncio.fixture
async def business_auth_headers(test_business_user: User) -> dict:
    """Get authentication headers for business user."""
    token_pair = create_token_pair(
        user_id=str(test_business_user.id),
        email=test_business_user.email,
        user_type=test_business_user.user_type.value
    )
    return {"Authorization": f"Bearer {token_pair.access_token}"}


# Sample test data factories
class TestDataFactory:
    """Factory for creating test data."""
    
    @staticmethod
    def order_data(category_id: str = None) -> dict:
        return {
            "title": "Potrzebuję strony internetowej dla firmy",
            "description": "Szukam wykonawcy do stworzenia profesjonalnej strony internetowej. " * 5,
            "budget_min": 2000,
            "budget_max": 5000,
            "budget_type": "fixed",
            "location_type": "remote",
            "urgency": "normal",
            "category_id": category_id
        }
    
    @staticmethod
    def offer_data() -> dict:
        return {
            "message": "Chętnie zrealizuję to zlecenie. Mam duże doświadczenie w tworzeniu stron. " * 3,
            "proposed_price": 3500,
            "price_type": "fixed",
            "proposed_duration": "2 tygodnie"
        }
    
    @staticmethod
    def user_registration_data() -> dict:
        return {
            "email": f"user_{uuid4().hex[:8]}@example.com",
            "password": "SecurePass123!",
            "first_name": "Jan",
            "last_name": "Kowalski",
            "user_type": "private"
        }
    
    @staticmethod
    def business_registration_data() -> dict:
        return {
            "email": f"company_{uuid4().hex[:8]}@example.com",
            "password": "SecurePass123!",
            "first_name": "Anna",
            "last_name": "Nowak",
            "user_type": "business",
            "company_name": "Nowa Firma Sp. z o.o.",
            "nip": "5213017228"  # Valid test NIP
        }


@pytest.fixture
def test_data() -> TestDataFactory:
    """Get test data factory."""
    return TestDataFactory()
