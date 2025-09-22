from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from .. import schemas, crud, auth, models
from ..database import get_db

router = APIRouter()

@router.post("/", response_model=schemas.CategoryResponse)
def create_category(
    category: schemas.CategoryCreate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new category"""
    # Check if category name already exists for this user
    existing_category = crud.get_category_by_name(db, name=category.name, user_id=current_user.id)
    if existing_category:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Category with this name already exists"
        )
    
    return crud.create_category(db=db, category=category, user_id=current_user.id)

@router.get("/", response_model=List[schemas.CategoryResponse])
def get_categories(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = Query(None, min_length=1),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Get user categories"""
    return crud.get_user_categories(
        db=db,
        user_id=current_user.id,
        skip=skip,
        limit=limit,
        search=search
    )

@router.get("/{category_id}", response_model=schemas.CategoryResponse)
def get_category(
    category_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific category"""
    category = crud.get_category_by_id(db, category_id=category_id, user_id=current_user.id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category

@router.put("/{category_id}", response_model=schemas.CategoryResponse)
def update_category(
    category_id: int,
    category_update: schemas.CategoryUpdate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Update a category"""
    # If name is being updated, check if it already exists
    if category_update.name:
        existing_category = crud.get_category_by_name(
            db, name=category_update.name, user_id=current_user.id
        )
        if existing_category and existing_category.id != category_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category with this name already exists"
            )
    
    updated_category = crud.update_category(
        db=db,
        category_id=category_id,
        user_id=current_user.id,
        category_update=category_update
    )
    
    if not updated_category:
        raise HTTPException(status_code=404, detail="Category not found")
    return updated_category

@router.delete("/{category_id}")
def delete_category(
    category_id: int,
    force: bool = Query(False, description="Force delete even if category has transactions"),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a category"""
    # Check if category has transactions
    transaction_count = crud.get_category_transaction_count(
        db=db, category_id=category_id, user_id=current_user.id
    )
    
    if transaction_count > 0 and not force:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete category with {transaction_count} transactions. Use force=true to delete anyway."
        )
    
    success = crud.delete_category(db=db, category_id=category_id, user_id=current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Category not found")
    
    return {"message": "Category deleted successfully"}

@router.get("/{category_id}/transactions", response_model=List[schemas.TransactionResponse])
def get_category_transactions(
    category_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Get all transactions for a specific category"""
    # Verify category belongs to user
    category = crud.get_category_by_id(db, category_id=category_id, user_id=current_user.id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    return crud.get_transactions_by_category(
        db=db,
        category_id=category_id,
        user_id=current_user.id,
        skip=skip,
        limit=limit
    )

@router.get("/{category_id}/summary", response_model=schemas.CategoryTransactionSummary)
def get_category_summary(
    category_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Get summary statistics for a category"""
    # Verify category belongs to user
    category = crud.get_category_by_id(db, category_id=category_id, user_id=current_user.id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    return crud.get_category_summary(
        db=db,
        category_id=category_id,
        user_id=current_user.id
    )

@router.post("/bulk-delete")
def bulk_delete_categories(
    category_ids: schemas.BulkDeleteRequest,
    force: bool = Query(False, description="Force delete even if categories have transactions"),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Delete multiple categories at once"""
    if len(category_ids.ids) > 50:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete more than 50 categories at once"
        )
    
    # Check for transactions if not forcing
    if not force:
        categories_with_transactions = crud.get_categories_with_transactions(
            db=db, category_ids=category_ids.ids, user_id=current_user.id
        )
        if categories_with_transactions:
            category_names = [cat.name for cat in categories_with_transactions]
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Categories have transactions: {', '.join(category_names)}. Use force=true to delete anyway."
            )
    
    deleted_count = crud.bulk_delete_categories(
        db=db,
        category_ids=category_ids.ids,
        user_id=current_user.id
    )
    
    return {"message": f"Successfully deleted {deleted_count} categories"}

@router.get("/usage/stats", response_model=List[schemas.CategoryUsageStats])
def get_category_usage_stats(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Get usage statistics for all categories"""
    return crud.get_category_usage_stats(db=db, user_id=current_user.id)