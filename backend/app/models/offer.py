"""
Zlecenie.net - Offer, Contract, Milestone models
"""
import uuid
from datetime import datetime, date
from typing import Optional
from sqlalchemy import (
    Column, String, Boolean, Integer, Numeric, DateTime, Date,
    Text, Enum as SQLEnum, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class OfferStatus(str, enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"
    EXPIRED = "expired"


class MilestoneStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REVISION_REQUESTED = "revision_requested"
    DISPUTED = "disputed"


class Offer(Base):
    __tablename__ = "offers"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    contractor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Content
    message = Column(Text, nullable=False)
    proposed_price = Column(Numeric(10, 2), nullable=False)
    price_type = Column(String(20), default="fixed")  # fixed, hourly
    currency = Column(String(3), default="PLN")
    
    # Timeline
    proposed_start_date = Column(Date)
    proposed_duration = Column(String(50))
    proposed_deadline = Column(Date)
    
    # Status
    status = Column(SQLEnum(OfferStatus), default=OfferStatus.PENDING, index=True)
    
    # Milestones proposal (JSON)
    milestones = Column(JSONB)  # Array of {title, description, amount, estimated_days}
    
    # Attachments
    attachments_count = Column(Integer, default=0)
    
    # Response from client
    client_response = Column(Text)
    responded_at = Column(DateTime(timezone=True))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    expires_at = Column(DateTime(timezone=True))
    
    # Relationships
    order = relationship("Order", back_populates="offers", foreign_keys=[order_id])
    contractor = relationship("User", back_populates="offers")
    
    @property
    def is_pending(self) -> bool:
        return self.status == OfferStatus.PENDING
    
    @property
    def can_be_accepted(self) -> bool:
        if self.status != OfferStatus.PENDING:
            return False
        if self.expires_at:
            # Handle both timezone-aware and naive datetimes
            now = datetime.utcnow()
            expires = self.expires_at.replace(tzinfo=None) if self.expires_at.tzinfo else self.expires_at
            if expires < now:
                return False
        return True


class Contract(Base):
    __tablename__ = "contracts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    offer_id = Column(UUID(as_uuid=True), ForeignKey("offers.id"), nullable=False)
    
    client_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    contractor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Terms
    total_amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="PLN")
    payment_terms = Column(Text)
    scope_of_work = Column(Text)
    
    # Legal
    contract_number = Column(String(50), unique=True)
    signed_by_client_at = Column(DateTime(timezone=True))
    signed_by_contractor_at = Column(DateTime(timezone=True))
    contract_pdf_url = Column(String(500))
    
    # Status
    is_active = Column(Boolean, default=True)
    terminated_at = Column(DateTime(timezone=True))
    termination_reason = Column(Text)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    order = relationship("Order")
    offer = relationship("Offer")
    client = relationship("User", foreign_keys=[client_id])
    contractor = relationship("User", foreign_keys=[contractor_id])
    milestones = relationship("Milestone", back_populates="contract")


class Milestone(Base):
    __tablename__ = "milestones"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contract_id = Column(UUID(as_uuid=True), ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    
    # Content
    title = Column(String(200), nullable=False)
    description = Column(Text)
    sort_order = Column(Integer, default=0)
    
    # Financials
    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="PLN")
    
    # Status
    status = Column(SQLEnum(MilestoneStatus), default=MilestoneStatus.PENDING)
    
    # Dates
    estimated_start = Column(Date)
    estimated_end = Column(Date)
    actual_start = Column(Date)
    actual_end = Column(Date)
    due_date = Column(Date)
    
    # Approval
    submitted_at = Column(DateTime(timezone=True))
    approved_at = Column(DateTime(timezone=True))
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    revision_notes = Column(Text)
    
    # Escrow
    escrow_funded = Column(Boolean, default=False)
    escrow_released = Column(Boolean, default=False)
    released_at = Column(DateTime(timezone=True))
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    contract = relationship("Contract", back_populates="milestones")
    order = relationship("Order", back_populates="milestones")
    approver = relationship("User", foreign_keys=[approved_by])
    
    @property
    def is_completed(self) -> bool:
        return self.status == MilestoneStatus.APPROVED
    
    @property
    def can_be_submitted(self) -> bool:
        return self.status in [MilestoneStatus.PENDING, MilestoneStatus.IN_PROGRESS, MilestoneStatus.REVISION_REQUESTED]
