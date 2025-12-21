"""
Zlecenie.net - Order model
"""
import uuid
from datetime import datetime, date
from typing import Optional, List
from sqlalchemy import (
    Column, String, Boolean, Integer, Numeric, DateTime, Date,
    Text, Enum as SQLEnum, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class OrderStatus(str, enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ACCEPTING_OFFERS = "accepting_offers"
    IN_PROGRESS = "in_progress"
    PENDING_APPROVAL = "pending_approval"
    COMPLETED = "completed"
    DISPUTED = "disputed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class EscrowStatus(str, enum.Enum):
    PENDING = "pending"
    FUNDED = "funded"
    PARTIAL_RELEASE = "partial_release"
    RELEASED = "released"
    REFUNDED = "refunded"
    DISPUTED = "disputed"


class Order(Base):
    __tablename__ = "orders"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    reference_number = Column(String(20), unique=True, index=True)
    
    # Creator
    client_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Content
    title = Column(String(300), nullable=False)
    description = Column(Text, nullable=False)
    requirements = Column(Text)
    
    # AI-generated
    ai_summary = Column(Text)
    ai_category_suggestion = Column(UUID(as_uuid=True), ForeignKey("categories.id"))
    ai_price_suggestion = Column(Numeric(10, 2))
    quality_score = Column(Integer, default=0)  # 0-100
    
    # Category
    category_id = Column(UUID(as_uuid=True), ForeignKey("categories.id"))
    subcategory_id = Column(UUID(as_uuid=True), ForeignKey("categories.id"))
    
    # Pricing
    budget_min = Column(Numeric(10, 2))
    budget_max = Column(Numeric(10, 2))
    budget_type = Column(String(20), default="fixed")  # fixed, hourly, negotiable
    currency = Column(String(3), default="PLN")
    
    # Location
    location_type = Column(String(20), default="remote")  # remote, onsite, hybrid
    address = Column(Text)
    city = Column(String(100), index=True)
    postal_code = Column(String(10))
    latitude = Column(Numeric(10, 8))
    longitude = Column(Numeric(11, 8))
    radius_km = Column(Integer)
    
    # Timing
    deadline = Column(Date)
    start_date = Column(Date)
    estimated_duration = Column(String(50))
    urgency = Column(String(20), default="normal")  # low, normal, high, urgent
    
    # Status
    status = Column(SQLEnum(OrderStatus), default=OrderStatus.DRAFT, index=True)
    published_at = Column(DateTime(timezone=True))
    expires_at = Column(DateTime(timezone=True))
    
    # Requirements
    requires_business = Column(Boolean, default=False)
    requires_verified = Column(Boolean, default=False)
    min_rating = Column(Numeric(3, 2))
    
    # Stats
    attachments_count = Column(Integer, default=0)
    views_count = Column(Integer, default=0)
    offers_count = Column(Integer, default=0)
    
    # Accepted offer
    accepted_offer_id = Column(UUID(as_uuid=True), ForeignKey("offers.id", use_alter=True, name="fk_orders_accepted_offer_id"))
    contractor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # Escrow
    escrow_amount = Column(Numeric(10, 2))
    escrow_status = Column(SQLEnum(EscrowStatus))
    
    # Completion
    completed_at = Column(DateTime(timezone=True))
    cancelled_at = Column(DateTime(timezone=True))
    cancellation_reason = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    client = relationship("User", back_populates="orders_as_client", foreign_keys=[client_id])
    contractor = relationship("User", back_populates="orders_as_contractor", foreign_keys=[contractor_id])
    category = relationship("Category", foreign_keys=[category_id])
    offers = relationship("Offer", back_populates="order", foreign_keys="Offer.order_id")
    questions = relationship("OrderQuestion", back_populates="order")
    milestones = relationship("Milestone", back_populates="order")
    
    @property
    def is_active(self) -> bool:
        return self.status in [
            OrderStatus.PUBLISHED, 
            OrderStatus.ACCEPTING_OFFERS,
            OrderStatus.IN_PROGRESS
        ]
    
    @property
    def can_receive_offers(self) -> bool:
        return self.status in [OrderStatus.PUBLISHED, OrderStatus.ACCEPTING_OFFERS]
    
    @property
    def budget_display(self) -> str:
        if self.budget_min and self.budget_max:
            if self.budget_min == self.budget_max:
                return f"{self.budget_min} {self.currency}"
            return f"{self.budget_min} - {self.budget_max} {self.currency}"
        elif self.budget_max:
            return f"do {self.budget_max} {self.currency}"
        elif self.budget_min:
            return f"od {self.budget_min} {self.currency}"
        return "Do uzgodnienia"


class OrderQuestion(Base):
    """AI-driven form questions for order."""
    __tablename__ = "order_questions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    
    question = Column(Text, nullable=False)
    answer = Column(Text)
    question_type = Column(String(20), default="text")  # text, choice, date, number, file
    options = Column(Text)  # JSON for choice questions
    is_required = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    
    # Relationships
    order = relationship("Order", back_populates="questions")


class Category(Base):
    __tablename__ = "categories"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("categories.id"))
    name = Column(String(200), nullable=False)
    slug = Column(String(200), unique=True, nullable=False, index=True)
    description = Column(Text)
    icon = Column(String(50))
    color = Column(String(7))
    
    # Stats
    orders_count = Column(Integer, default=0)
    active_orders = Column(Integer, default=0)
    avg_price = Column(Numeric(10, 2))
    
    # Order
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    parent = relationship("Category", remote_side=[id])
    subcategories = relationship("Category")
