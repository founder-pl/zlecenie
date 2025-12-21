"""
Zlecenie.net - User model
"""
import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, String, Boolean, Integer, Numeric, DateTime,
    Text, ForeignKey, Enum as SQLEnum
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class UserType(str, enum.Enum):
    PRIVATE = "private"
    BUSINESS = "business"
    PREMIUM = "premium"
    
    def __str__(self):
        return self.value


class UserStatus(str, enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    BANNED = "banned"
    
    def __str__(self):
        return self.value


class VerificationStatus(str, enum.Enum):
    NONE = "none"
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    
    def __str__(self):
        return self.value


class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    phone = Column(String(20))
    phone_verified = Column(Boolean, default=False)
    
    # Profile
    first_name = Column(String(100))
    last_name = Column(String(100))
    display_name = Column(String(200))
    avatar_url = Column(String(500))
    bio = Column(Text)
    
    # Type & Status - use values_callable to get lowercase values for PostgreSQL
    user_type = Column(
        SQLEnum(UserType, name='user_type', create_type=False, values_callable=lambda x: [e.value for e in x]),
        default=UserType.PRIVATE
    )
    status = Column(
        SQLEnum(UserStatus, name='user_status', create_type=False, values_callable=lambda x: [e.value for e in x]),
        default=UserStatus.PENDING
    )
    verification_status = Column(
        SQLEnum(VerificationStatus, name='verification_status', create_type=False, values_callable=lambda x: [e.value for e in x]),
        default=VerificationStatus.NONE
    )
    
    # Business Info
    company_name = Column(String(300))
    nip = Column(String(13), index=True)
    regon = Column(String(14))
    krs = Column(String(10))
    company_address = Column(Text)
    company_city = Column(String(100))
    company_postal_code = Column(String(10))
    
    # Settings
    email_notifications = Column(Boolean, default=True)
    sms_notifications = Column(Boolean, default=False)
    preferred_contact = Column(String(20), default="email")
    
    # Stats
    orders_created = Column(Integer, default=0)
    orders_completed = Column(Integer, default=0)
    offers_made = Column(Integer, default=0)
    offers_accepted = Column(Integer, default=0)
    total_earned = Column(Numeric(12, 2), default=0)
    total_spent = Column(Numeric(12, 2), default=0)
    rating_as_client = Column(Numeric(3, 2), default=0)
    rating_as_contractor = Column(Numeric(3, 2), default=0)
    reviews_count = Column(Integer, default=0)
    
    # Security
    last_login_at = Column(DateTime(timezone=True))
    last_login_ip = Column(String(45))
    failed_login_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime(timezone=True))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    email_verified_at = Column(DateTime(timezone=True))
    deleted_at = Column(DateTime(timezone=True))
    
    # Relationships
    orders_as_client = relationship("Order", back_populates="client", foreign_keys="Order.client_id")
    orders_as_contractor = relationship("Order", back_populates="contractor", foreign_keys="Order.contractor_id")
    offers = relationship("Offer", back_populates="contractor")
    
    @property
    def full_name(self) -> str:
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.display_name or self.email.split("@")[0]
    
    @property
    def is_business(self) -> bool:
        return self.user_type in [UserType.BUSINESS, UserType.PREMIUM]
    
    @property
    def is_verified(self) -> bool:
        return self.verification_status == VerificationStatus.VERIFIED
    
    @property
    def is_active(self) -> bool:
        return self.status == UserStatus.ACTIVE
    
    def get_commission_rate(self) -> float:
        """Get platform commission rate based on subscription."""
        from app.core.config import settings
        if self.user_type == UserType.PREMIUM:
            return settings.PLATFORM_FEE_BUSINESS
        elif self.user_type == UserType.BUSINESS:
            return settings.PLATFORM_FEE_PRO
        return settings.PLATFORM_FEE_FREE
