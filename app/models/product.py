from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import enum

class Product(BaseModel):
    product_id: Optional[str] = None
    name: str
    short_description: Optional[str] = ""
    details: Optional[str] = ""
    requirements: Optional[str] = ""
    version: Optional[str] = ""
    platform: Optional[str] = ""
    description: Optional[str] = ""  # Legacy field
    price: int
    price_one_week: int = 0
    price_one_month: int = 0
    price_three_months: int = 0
    price_lifetime: int = 0
    image: Optional[str] = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None 