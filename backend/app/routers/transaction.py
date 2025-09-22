from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract, desc
from typing import List, Optional
from datetime import datetime, date
from .. import schemas, crud, auth, models
from ..database import get_db

router = APIRouter()

@router.post("/", response_model=schemas.TransactionResponse)
def create_transaction(
    transaction: schemas.TransactionCreate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new transaction"""
    # Verify category belongs to user
    category = crud.get_category_by_id(db, category_id=transaction.category_id, user_id=current_user.id)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found"
        )
    
    # Validate transaction type
    if transaction.transaction_type not in ["income", "expense"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transaction type must be 'income' or 'expense'"
        )
    
    return crud.create_transaction(db=db, transaction=transaction, user_id=current_user.id)

@router.get("/", response_model=List[schemas.TransactionResponse])
def get_transactions(
    skip: int = Query(0, ge=0, description="Number of transactions to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of transactions to return"),
    transaction_type: Optional[str] = Query(None, regex="^(income|expense)$"),
    category_id: Optional[int] = Query(None, gt=0),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    search: Optional[str] = Query(None, min_length=1),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Get user transactions with filtering options"""
    return crud.get_user_transactions(
        db=db,
        user_id=current_user.id,
        skip=skip,
        limit=limit,
        transaction_type=transaction_type,
        category_id=category_id,
        start_date=start_date,
        end_date=end_date,
        search=search
    )

@router.get("/{transaction_id}", response_model=schemas.TransactionResponse)
def get_transaction(
    transaction_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific transaction"""
    transaction = crud.get_transaction_by_id(db, transaction_id=transaction_id, user_id=current_user.id)
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction

@router.put("/{transaction_id}", response_model=schemas.TransactionResponse)
def update_transaction(
    transaction_id: int,
    transaction_update: schemas.TransactionUpdate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Update a transaction"""
    # If category_id is being updated, verify it belongs to user
    if transaction_update.category_id:
        category = crud.get_category_by_id(db, category_id=transaction_update.category_id, user_id=current_user.id)
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found"
            )
    
    # Validate transaction type if provided
    if transaction_update.transaction_type and transaction_update.transaction_type not in ["income", "expense"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transaction type must be 'income' or 'expense'"
        )
    
    updated_transaction = crud.update_transaction(
        db=db,
        transaction_id=transaction_id,
        user_id=current_user.id,
        transaction_update=transaction_update
    )
    
    if not updated_transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return updated_transaction

@router.delete("/{transaction_id}")
def delete_transaction(
    transaction_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a transaction"""
    success = crud.delete_transaction(db=db, transaction_id=transaction_id, user_id=current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"message": "Transaction deleted successfully"}

@router.get("/summary/overview", response_model=schemas.TransactionSummary)
def get_transaction_summary(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Get transaction summary (total income, expenses, balance)"""
    return crud.get_transaction_summary(
        db=db,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date
    )

@router.get("/summary/by-category", response_model=List[schemas.CategorySummary])
def get_summary_by_category(
    transaction_type: Optional[str] = Query(None, regex="^(income|expense)$"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Get transaction summary grouped by category"""
    return crud.get_summary_by_category(
        db=db,
        user_id=current_user.id,
        transaction_type=transaction_type,
        start_date=start_date,
        end_date=end_date
    )

@router.get("/summary/monthly", response_model=List[schemas.MonthlySummary])
def get_monthly_summary(
    year: Optional[int] = Query(None, ge=2000, le=3000),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Get monthly transaction summary for a year"""
    if not year:
        year = datetime.now().year
    
    return crud.get_monthly_summary(db=db, user_id=current_user.id, year=year)

@router.get("/recent/", response_model=List[schemas.TransactionResponse])
def get_recent_transactions(
    limit: int = Query(10, ge=1, le=50),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Get recent transactions"""
    return crud.get_user_transactions(
        db=db,
        user_id=current_user.id,
        skip=0,
        limit=limit
    )

@router.post("/bulk-delete")
def bulk_delete_transactions(
    transaction_ids: schemas.BulkDeleteRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Delete multiple transactions at once"""
    if len(transaction_ids.ids) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete more than 100 transactions at once"
        )
    
    deleted_count = crud.bulk_delete_transactions(
        db=db,
        transaction_ids=transaction_ids.ids,
        user_id=current_user.id
    )
    
    return {"message": f"Successfully deleted {deleted_count} transactions"}

@router.get("/export/csv")
def export_transactions_csv(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    transaction_type: Optional[str] = Query(None, regex="^(income|expense)$"),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """Export transactions to CSV format"""
    from fastapi.responses import StreamingResponse
    import csv
    from io import StringIO
    
    transactions = crud.get_user_transactions(
        db=db,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
        transaction_type=transaction_type,
        limit=10000  # Large limit for export
    )
    
    output = StringIO()
    writer = csv.writer(output)
    
    # Write headers
    writer.writerow([
        'Date', 'Title', 'Description', 'Amount', 'Type', 'Category', 'Created At'
    ])
    
    # Write data
    for transaction in transactions:
        writer.writerow([
            transaction.date.strftime('%Y-%m-%d'),
            transaction.title,
            transaction.description or '',
            transaction.amount,
            transaction.transaction_type,
            transaction.category.name,
            transaction.created_at.strftime('%Y-%m-%d %H:%M:%S')
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=transactions.csv"}
    )