from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import enum

class OrderStatus(enum.Enum):
    pending = "pending"
    completed = "completed"
    cancelled = "cancelled"

class Order(BaseModel):
    order_id: Optional[str] = None
    user_id: str
    product_id: str
    license_key: Optional[str] = None
    amount: int
    currency: str = "USD"
    status: OrderStatus = OrderStatus.pending
    payment_method: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    completed_at: Optional[str] = None 