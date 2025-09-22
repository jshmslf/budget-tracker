from pydantic import BaseModel, EmailStr, field_validator
from datetime import datetime, date
from typing import Optional

class UserBase(BaseModel):
    email: EmailStr
    username: str
    
class UserCreate(UserBase):
    password: str
    
    @field_validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v
    
class UserUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    
class UserResponse(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True
        
class ChangePassword(BaseModel):
    current_password: str
    new_password: str
    
    @field_validator('new_password')
    def validate_new_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v
    
class DeleteAccount(BaseModel):
    password: str
        
class CategoryBase(BaseModel):
    name: str   
    description: Optional[str] = None
    color: Optional[str] = "#3B82F6"
    
class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    color: Optional[str] = None
    
    @field_validator('name')
    def validate_name(cls, v):
        if v is not None and len(v.strip()) < 1:
            raise ValueError('Category name cannot be empty')
        return v.strip() if v else v
    
    @field_validator('color')
    def validate_color(cls, v):
        if v and not v.startswith('#'):
            raise ValueError('Color must be a hex color code starting with #')
        return v

class CategoryResponse(CategoryBase):
    id: int
    user_id: int
    created_at: datetime
    
    class Config:
        from_attributes = True
        
class CategoryTransactionSummary(BaseModel):
    category: CategoryResponse
    total_transactions: int
    total_amount: float
    avg_amount: float
    last_transaction_date: Optional[datetime]
    
class CategoryUsageStats(BaseModel):
    category: CategoryResponse
    transaction_count: int
    total_income: float
    total_expense: float
    percentage_of_total: float
        
class TransactionBase(BaseModel):
    title: str
    description: Optional[str] = None
    amount: float
    transaction_type: str  # 'income' or 'expense'
    date: datetime
    category_id: int
    
    @field_validator('title')
    def validate_title(cls, v):
        if len(v.strip()) < 1:
            raise ValueError('Transaction title cannot be empty')
        return v.strip()
    
    @field_validator('amount')
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Amount must be greater than 0')
        return round(v, 2)
    
    @field_validator('transaction_type')
    def validate_transaction_type(cls, v):
        if v not in ['income', 'expense']:
            raise ValueError('Transaction type must be "income" or "expense"')
        return v
    
class TransactionCreate(TransactionBase):
    pass

class TransactionUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    amount: Optional[float] = None
    transaction_type: Optional[str] = None
    date: Optional[datetime] = None
    category_id: Optional[int] = None
    
    @field_validator('title')
    def validate_title(cls, v):
        if v is not None and len(v.strip()) < 1:
            raise ValueError('Transaction title cannot be empty')
        return v.strip() if v else v
    
    @field_validator('amount')
    def validate_amount(cls, v):
        if v is not None and v <= 0:
            raise ValueError('Amount must be greater than 0')
        return round(v, 2) if v is not None else v
    
    @field_validator('transaction_type')
    def validate_transaction_type(cls, v):
        if v is not None and v not in ['income', 'expense']:
            raise ValueError('Transaction type must be "income" or "expense"')
        return v
    
class TransactionResponse(TransactionBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime]
    category: CategoryResponse
    
    class Config:
        from_attributes = True
        
# Summary Schemas
class TransactionSummary(BaseModel):
    total_income: float
    total_expense: float
    net_balance: float
    transaction_count: int
    income_count: int
    expense_count: int
    period_start: Optional[date]
    period_end: Optional[date]

class CategorySummary(BaseModel):
    category: CategoryResponse
    total_amount: float
    transaction_count: int
    percentage: float
    avg_amount: float

class MonthlySummary(BaseModel):
    year: int
    month: int
    month_name: str
    total_income: float
    total_expense: float
    net_balance: float
    transaction_count: int
        
class Token(BaseModel):
    access_token: str
    token_type: str
    
class TokenData(BaseModel):
    email: Optional[int] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class BulkDeleteRequest(BaseModel):
    ids: list[int]
    
    @field_validator('ids')
    def validate_ids(cls, v):
        if not v or len(v) == 0:
            raise ValueError('IDs list cannot be empty')
        if any(i <= 0 for i in v):
            raise ValueError('All IDs must be positive integers')
        return v

class BulkUpdateCategoryRequest(BaseModel):
    ids: list[int]
    category_id: int
    
    @field_validator('ids')
    def validate_ids(cls, v):
        if not v or len(v) == 0:
            raise ValueError('IDs list cannot be empty')
        if any(i <= 0 for i in v):
            raise ValueError('All IDs must be positive integers')
        return v
    
    @field_validator('category_id')
    def validate_category_id(cls, v):
        if v <= 0:
            raise ValueError('Category ID must be a positive integer')
        return v

# Pagination and Filters
class Pagination(BaseModel):
    skip: int = 0
    limit: int = 10
    
    @field_validator('skip', 'limit')
    def validate_positive(cls, v):
        if v < 0:
            raise ValueError('Skip and limit must be non-negative')
        return v

class TransactionFilter(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None
    category_ids: Optional[int] = None
    transaction_types: Optional[str] = None
    
    @field_validator('transaction_types')
    def validate_transaction_types(cls, v):
        if v is None:
            return v
        for item in v:
            if item not in ['income', 'expense']:
                raise ValueError('Transaction type must be "income" or "expense"')
        return v

    @field_validator('min_amount', 'max_amount')
    def validate_amount_range(cls, v):
        if v is not None and v < 0:
            raise ValueError('Amount cannot be negative')
        return v

class CategoryFilter(BaseModel):
    user_id: Optional[int] = None
    name_contains: Optional[str] = None

# Optional: Response wrapper for paginated results
class PaginatedResponse(BaseModel):
    total: int
    items: list

    class Config:
        arbitrary_types_allowed = True