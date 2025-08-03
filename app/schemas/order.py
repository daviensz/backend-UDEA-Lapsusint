from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class OrderStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class OrderCreate(BaseModel):
    product_id: str
    quantity: int = 1
    total_amount: float
    payment_method_id: Optional[str] = None
    notes: Optional[str] = None

class OrderUpdate(BaseModel):
    status: Optional[OrderStatus] = None
    payment_method_id: Optional[str] = None
    notes: Optional[str] = None
    total_amount: Optional[float] = None

class OrderResponse(BaseModel):
    order_id: str
    user_id: str
    product_id: str
    quantity: int
    total_amount: float
    status: OrderStatus
    payment_method_id: Optional[str] = None
    notes: Optional[str] = None
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True 