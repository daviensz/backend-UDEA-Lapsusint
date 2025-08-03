from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import enum

class PaymentMethod(BaseModel):
    payment_id: Optional[str] = None
    user_id: str
    method_type: str  # "card", "paypal", etc.
    card_number: Optional[str] = None
    card_holder: Optional[str] = None
    expiry_date: Optional[str] = None
    cvv: Optional[str] = None
    paypal_email: Optional[str] = None
    is_default: bool = False
    created_at: Optional[str] = None
    updated_at: Optional[str] = None 