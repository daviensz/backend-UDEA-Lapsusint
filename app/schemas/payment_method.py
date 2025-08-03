from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class PaymentMethodBase(BaseModel):
    user_id: str
    method_type: str
    card_number: Optional[str] = None
    card_holder: Optional[str] = None
    expiry_date: Optional[str] = None
    cvv: Optional[str] = None
    paypal_email: Optional[str] = None
    is_default: bool = False

class PaymentMethodCreate(PaymentMethodBase):
    pass

class PaymentMethodUpdate(BaseModel):
    method_type: Optional[str] = None
    card_number: Optional[str] = None
    card_holder: Optional[str] = None
    expiry_date: Optional[str] = None
    cvv: Optional[str] = None
    paypal_email: Optional[str] = None
    is_default: Optional[bool] = None

class PaymentMethod(PaymentMethodBase):
    payment_id: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True 