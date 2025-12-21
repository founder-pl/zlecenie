"""
Zlecenie.net - Pydantic Schemas
"""
from datetime import datetime, date
from typing import Optional, List, Any
from uuid import UUID
from decimal import Decimal
from pydantic import BaseModel, EmailStr, Field, validator
import re


# =====================================================
# BASE SCHEMAS
# =====================================================

class BaseSchema(BaseModel):
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat(),
            UUID: lambda v: str(v),
            Decimal: lambda v: float(v)
        }


# =====================================================
# AUTH SCHEMAS
# =====================================================

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    first_name: str = Field(..., min_length=2, max_length=100)
    last_name: str = Field(..., min_length=2, max_length=100)
    phone: Optional[str] = None
    user_type: str = "private"  # private, business
    
    # Business fields (optional)
    company_name: Optional[str] = None
    nip: Optional[str] = None
    
    @validator("nip")
    def validate_nip(cls, v, values):
        if values.get("user_type") == "business" and not v:
            raise ValueError("NIP jest wymagany dla kont firmowych")
        if v:
            # Remove dashes and spaces
            v = re.sub(r"[\s-]", "", v)
            if len(v) != 10 or not v.isdigit():
                raise ValueError("Nieprawidłowy format NIP")
        return v
    
    @validator("password")
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError("Hasło musi mieć minimum 8 znaków")
        if not any(c.isupper() for c in v):
            raise ValueError("Hasło musi zawierać wielką literę")
        if not any(c.islower() for c in v):
            raise ValueError("Hasło musi zawierać małą literę")
        if not any(c.isdigit() for c in v):
            raise ValueError("Hasło musi zawierać cyfrę")
        return v


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: "UserResponse"


class RefreshTokenRequest(BaseModel):
    refresh_token: str


# =====================================================
# USER SCHEMAS
# =====================================================

class UserResponse(BaseSchema):
    id: UUID
    email: str
    first_name: Optional[str]
    last_name: Optional[str]
    display_name: Optional[str]
    avatar_url: Optional[str]
    bio: Optional[str]
    user_type: str
    status: str
    verification_status: str
    
    # Business info (if business)
    company_name: Optional[str]
    nip: Optional[str]
    company_city: Optional[str]
    
    # Stats
    rating_as_client: float
    rating_as_contractor: float
    reviews_count: int
    orders_completed: int
    
    created_at: datetime


class UserProfileUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=2, max_length=100)
    last_name: Optional[str] = Field(None, min_length=2, max_length=100)
    display_name: Optional[str] = Field(None, max_length=200)
    bio: Optional[str] = Field(None, max_length=2000)
    phone: Optional[str] = None
    
    # Business info
    company_name: Optional[str] = None
    company_address: Optional[str] = None
    company_city: Optional[str] = None
    company_postal_code: Optional[str] = None
    
    # Settings
    email_notifications: Optional[bool] = None
    sms_notifications: Optional[bool] = None


class UserPublicProfile(BaseSchema):
    id: UUID
    display_name: str
    avatar_url: Optional[str]
    bio: Optional[str]
    user_type: str
    verification_status: str
    company_name: Optional[str]
    company_city: Optional[str]
    rating_as_contractor: float
    reviews_count: int
    orders_completed: int
    created_at: datetime


# =====================================================
# CATEGORY SCHEMAS
# =====================================================

class CategoryResponse(BaseSchema):
    id: UUID
    name: str
    slug: str
    description: Optional[str]
    icon: Optional[str]
    color: Optional[str]
    orders_count: int
    active_orders: int
    parent_id: Optional[UUID]


class CategoryListResponse(BaseModel):
    categories: List[CategoryResponse]
    total: int


# =====================================================
# ORDER SCHEMAS
# =====================================================

class OrderCreate(BaseModel):
    title: str = Field(..., min_length=10, max_length=300)
    description: str = Field(..., min_length=50)
    requirements: Optional[str] = None
    
    category_id: Optional[UUID] = None
    
    budget_min: Optional[Decimal] = Field(None, ge=0)
    budget_max: Optional[Decimal] = Field(None, ge=0)
    budget_type: str = "fixed"  # fixed, hourly, negotiable
    
    location_type: str = "remote"  # remote, onsite, hybrid
    city: Optional[str] = None
    postal_code: Optional[str] = None
    address: Optional[str] = None
    
    deadline: Optional[date] = None
    start_date: Optional[date] = None
    estimated_duration: Optional[str] = None
    urgency: str = "normal"  # low, normal, high, urgent
    
    requires_business: bool = False
    requires_verified: bool = False
    min_rating: Optional[Decimal] = None
    
    @validator("budget_max")
    def validate_budget(cls, v, values):
        if v and values.get("budget_min") and v < values["budget_min"]:
            raise ValueError("Maksymalny budżet nie może być mniejszy od minimalnego")
        return v


class OrderUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=10, max_length=300)
    description: Optional[str] = Field(None, min_length=50)
    requirements: Optional[str] = None
    category_id: Optional[UUID] = None
    budget_min: Optional[Decimal] = None
    budget_max: Optional[Decimal] = None
    budget_type: Optional[str] = None
    location_type: Optional[str] = None
    city: Optional[str] = None
    deadline: Optional[date] = None
    urgency: Optional[str] = None


class OrderResponse(BaseSchema):
    id: UUID
    reference_number: Optional[str] = None
    title: str
    description: str
    requirements: Optional[str]
    
    # AI
    ai_summary: Optional[str]
    quality_score: int
    
    # Category
    category: Optional[CategoryResponse]
    
    # Pricing
    budget_min: Optional[Decimal]
    budget_max: Optional[Decimal]
    budget_type: str
    currency: str
    
    # Location
    location_type: str
    city: Optional[str]
    
    # Timing
    deadline: Optional[date]
    start_date: Optional[date]
    estimated_duration: Optional[str]
    urgency: str
    
    # Status
    status: str
    published_at: Optional[datetime]
    expires_at: Optional[datetime]
    
    # Requirements
    requires_business: bool
    requires_verified: bool
    
    # Stats
    views_count: int
    offers_count: int
    
    # Client
    client: UserPublicProfile
    
    # Timestamps
    created_at: datetime
    updated_at: datetime


class OrderListResponse(BaseModel):
    orders: List[OrderResponse]
    total: int
    page: int
    per_page: int
    pages: int


class OrderFilters(BaseModel):
    category_id: Optional[UUID] = None
    category_slug: Optional[str] = None
    city: Optional[str] = None
    location_type: Optional[str] = None
    budget_min: Optional[Decimal] = None
    budget_max: Optional[Decimal] = None
    urgency: Optional[str] = None
    requires_business: Optional[bool] = None
    min_quality_score: Optional[int] = None
    search: Optional[str] = None
    sort_by: str = "created_at"
    sort_order: str = "desc"


# =====================================================
# OFFER SCHEMAS
# =====================================================

class MilestoneProposal(BaseModel):
    title: str = Field(..., min_length=5, max_length=200)
    description: Optional[str] = None
    amount: Decimal = Field(..., gt=0)
    estimated_days: int = Field(..., gt=0)


class OfferCreate(BaseModel):
    message: str = Field(..., min_length=50)
    proposed_price: Decimal = Field(..., gt=0)
    price_type: str = "fixed"  # fixed, hourly
    
    proposed_start_date: Optional[date] = None
    proposed_duration: Optional[str] = None
    proposed_deadline: Optional[date] = None
    
    milestones: Optional[List[MilestoneProposal]] = None
    
    @validator("milestones")
    def validate_milestones(cls, v, values):
        if v:
            total = sum(m.amount for m in v)
            if total != values.get("proposed_price"):
                raise ValueError("Suma etapów musi być równa zaproponowanej cenie")
        return v


class OfferResponse(BaseSchema):
    id: UUID
    order_id: UUID
    
    message: str
    proposed_price: Decimal
    price_type: str
    currency: str
    
    proposed_start_date: Optional[date]
    proposed_duration: Optional[str]
    proposed_deadline: Optional[date]
    
    status: str
    milestones: Optional[List[dict]]
    
    contractor: UserPublicProfile
    
    client_response: Optional[str]
    responded_at: Optional[datetime]
    
    created_at: datetime
    expires_at: Optional[datetime]


class OfferListResponse(BaseModel):
    offers: List[OfferResponse]
    total: int


# =====================================================
# ESCROW SCHEMAS
# =====================================================

class EscrowFundRequest(BaseModel):
    order_id: UUID
    amount: Decimal = Field(..., gt=0)
    payment_method: str  # card, bank_transfer


class EscrowReleaseRequest(BaseModel):
    milestone_id: UUID
    notes: Optional[str] = None


class EscrowResponse(BaseSchema):
    id: UUID
    order_id: UUID
    milestone_id: Optional[UUID]
    amount: Decimal
    currency: str
    status: str
    platform_fee: Decimal
    funded_at: Optional[datetime]
    released_at: Optional[datetime]


# =====================================================
# AI SCHEMAS
# =====================================================

class AIOrderAnalysis(BaseModel):
    """AI analysis of order for quality scoring and categorization."""
    suggested_category_id: Optional[UUID]
    suggested_category_name: Optional[str]
    quality_score: int = Field(..., ge=0, le=100)
    quality_issues: List[str]
    suggested_improvements: List[str]
    price_estimate_min: Optional[Decimal]
    price_estimate_max: Optional[Decimal]
    summary: str


class AIOrderQuestion(BaseModel):
    """AI-generated question to improve order quality."""
    question: str
    question_type: str  # text, choice, date, number
    options: Optional[List[str]] = None
    is_required: bool = False
    reason: str  # Why this question is important


class AIConversationMessage(BaseModel):
    role: str  # user, assistant
    content: str


class AIOrderAssistantRequest(BaseModel):
    """Request for AI order creation assistant."""
    messages: List[AIConversationMessage]
    current_order_data: Optional[dict] = None


class AIOrderAssistantResponse(BaseModel):
    """Response from AI order creation assistant."""
    message: str
    suggested_fields: Optional[dict] = None
    questions: Optional[List[AIOrderQuestion]] = None
    is_complete: bool = False
    quality_score: Optional[int] = None


# =====================================================
# PAGINATION
# =====================================================

class PaginationParams(BaseModel):
    page: int = Field(1, ge=1)
    per_page: int = Field(20, ge=1, le=100)


# =====================================================
# GENERIC RESPONSES
# =====================================================

class MessageResponse(BaseModel):
    message: str
    success: bool = True


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    code: Optional[str] = None


# Update forward references
TokenResponse.model_rebuild()
