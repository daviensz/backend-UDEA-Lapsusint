from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ProductBase(BaseModel):
    name: str
    short_description: Optional[str] = ""
    details: Optional[str] = ""
    requirements: Optional[str] = ""
    version: Optional[str] = ""
    platform: Optional[str] = ""
    description: Optional[str] = ""
    price: int
    price_one_week: int = 0
    price_one_month: int = 0
    price_three_months: int = 0
    price_lifetime: int = 0
    image: Optional[str] = ""

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    short_description: Optional[str] = None
    details: Optional[str] = None
    requirements: Optional[str] = None
    version: Optional[str] = None
    platform: Optional[str] = None
    description: Optional[str] = None
    price: Optional[int] = None
    price_one_week: Optional[int] = None
    price_one_month: Optional[int] = None
    price_three_months: Optional[int] = None
    price_lifetime: Optional[int] = None
    image: Optional[str] = None

class Product(ProductBase):
    product_id: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True 