from pydantic import BaseModel
from typing import Optional, Union
from datetime import datetime

class LicenseBase(BaseModel):
    product_name: str
    description: Optional[str] = None
    price: float
    price_one_week: Optional[float] = None
    price_one_month: Optional[float] = None
    price_three_months: Optional[float] = None
    price_lifetime: Optional[float] = None
    supported_platforms: Optional[str] = None
    supported_launchers: Optional[str] = None
    recommendations: Optional[str] = None
    product_version: Optional[str] = None
    has_spoofer: Optional[bool] = False
    language: Optional[str] = None
    stock_quantity: Optional[int] = 0
    is_active: Optional[bool] = True
    image_url: Optional[str] = None
    category: Optional[str] = None

class LicenseCreate(LicenseBase):
    pass

class LicenseUpdate(LicenseBase):
    pass

class LicenseInDBBase(LicenseBase):
    license_id: str
    create_at: Optional[Union[str, datetime]] = None
    update_at: Optional[Union[str, datetime]] = None

    class Config:
        from_attributes = True
        # Permitir campos extra para mayor compatibilidad
        extra = "ignore"

class License(LicenseInDBBase):
    pass 

class LicenseResponse(BaseModel):
    license_id: str
    product_name: str
    description: Optional[str] = None
    price: float
    price_one_week: Optional[float] = None
    price_one_month: Optional[float] = None
    price_three_months: Optional[float] = None
    price_lifetime: Optional[float] = None
    supported_platforms: Optional[str] = None
    supported_launchers: Optional[str] = None
    recommendations: Optional[str] = None
    product_version: Optional[str] = None
    has_spoofer: Optional[bool] = False
    language: Optional[str] = None
    stock_quantity: Optional[int] = 0
    is_active: Optional[bool] = True
    image_url: Optional[str] = None
    category: Optional[str] = None
    license_key: Optional[str] = None
    user_id: Optional[str] = None
    status: Optional[str] = None
    license_type: Optional[str] = None
    expires_at: Optional[str] = None
    order_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    create_at: Optional[str] = None
    update_at: Optional[str] = None

    class Config:
        from_attributes = True

class UserLicenseCreate(BaseModel):
    user_id: str
    product_id: str
    license_key: str
    license_type: str = "one_month"
    status: str = "active"
    expires_at: Optional[str] = None
    product_name: str = "Unknown Product"
    price: float = 0.0

class UserLicenseUpdate(BaseModel):
    product_name: Optional[str] = None
    price: Optional[float] = None
    status: Optional[str] = None
    expires_at: Optional[str] = None 