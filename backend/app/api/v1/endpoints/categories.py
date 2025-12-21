"""
Zlecenie.net - Categories Endpoints
"""
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models import Category
from app.schemas import CategoryResponse, CategoryListResponse

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", response_model=CategoryListResponse)
async def list_categories(
    parent_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db)
):
    """List all categories, optionally filtered by parent."""
    query = select(Category).where(Category.is_active == True)
    
    if parent_id:
        query = query.where(Category.parent_id == parent_id)
    else:
        # Top-level categories only
        query = query.where(Category.parent_id.is_(None))
    
    query = query.order_by(Category.sort_order, Category.name)
    
    result = await db.execute(query)
    categories = result.scalars().all()
    
    return CategoryListResponse(
        categories=[CategoryResponse.model_validate(c) for c in categories],
        total=len(categories)
    )


@router.get("/{category_id}", response_model=CategoryResponse)
async def get_category(
    category_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get category by ID."""
    result = await db.execute(
        select(Category).where(Category.id == category_id)
    )
    category = result.scalar_one_or_none()
    
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kategoria nie znaleziona"
        )
    
    return CategoryResponse.model_validate(category)


@router.get("/slug/{slug}", response_model=CategoryResponse)
async def get_category_by_slug(
    slug: str,
    db: AsyncSession = Depends(get_db)
):
    """Get category by slug."""
    result = await db.execute(
        select(Category).where(Category.slug == slug)
    )
    category = result.scalar_one_or_none()
    
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kategoria nie znaleziona"
        )
    
    return CategoryResponse.model_validate(category)


@router.get("/{category_id}/subcategories", response_model=CategoryListResponse)
async def list_subcategories(
    category_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """List subcategories of a category."""
    result = await db.execute(
        select(Category)
        .where(Category.parent_id == category_id, Category.is_active == True)
        .order_by(Category.sort_order, Category.name)
    )
    categories = result.scalars().all()
    
    return CategoryListResponse(
        categories=[CategoryResponse.model_validate(c) for c in categories],
        total=len(categories)
    )
