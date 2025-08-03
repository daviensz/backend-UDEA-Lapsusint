from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from typing import List, Optional
from app.schemas.license import License, LicenseCreate, LicenseUpdate, LicenseResponse
from app.crud.license import license_crud
from app.crud.product import product_crud
from app.services.s3_service import s3_service
from app.api.deps import get_current_active_user, get_current_user
from app.models.user import User
from app.core.utils import generate_license_key, get_license_duration
from datetime import datetime, timedelta
import uuid
from decimal import Decimal

router = APIRouter(prefix="/licenses", tags=["licenses"])

# ===== PRODUCTOS =====
@router.get("/products", response_model=List[dict])
async def read_products(skip: int = 0, limit: int = 10):
    """Get all products"""
    products = await product_crud.get_multi(skip=skip, limit=limit)
    return products

@router.post("/products", response_model=dict)
async def create_product(
    name: str = Form(...),
    short_description: Optional[str] = Form(None),
    details: Optional[str] = Form(None),
    requirements: Optional[str] = Form(None),
    version: Optional[str] = Form(None),
    platform: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    price: float = Form(...),
    price_one_week: Optional[float] = Form(None),
    price_one_month: Optional[float] = Form(None),
    price_three_months: Optional[float] = Form(None),
    price_lifetime: Optional[float] = Form(None),
    image: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new product"""
    print(f"=== CREATE PRODUCT ENDPOINT ===")
    print(f"Current user: {current_user}")
    print(f"Form data: name={name}, price={price}")
    print(f"Price details: week={price_one_week}, month={price_one_month}, 3months={price_three_months}, lifetime={price_lifetime}")
    print(f"Image URL: {image_url}")
    
    # Verificación de rol - solo admin y dev pueden crear productos
    if current_user["role"] not in ["admin", "dev"]:
        raise HTTPException(status_code=403, detail="Admin or dev access required")
    
    try:
        # Limpiar datos - convertir strings vacíos a None
        def clean_value(value):
            if isinstance(value, str) and value.strip() == "":
                return None
            return value
        
        # Convertir precios a Decimal
        def to_decimal(value):
            if value is None or value == "":
                return None
            try:
                return Decimal(str(value))
            except (ValueError, TypeError):
                return None
        
        product_data = {
            "name": name,
            "short_description": clean_value(short_description),
            "details": clean_value(details),
            "requirements": clean_value(requirements),
            "version": clean_value(version),
            "platform": clean_value(platform),
            "description": clean_value(description),
            "price": Decimal(str(price)),
            "price_one_week": to_decimal(price_one_week),
            "price_one_month": to_decimal(price_one_month),
            "price_three_months": to_decimal(price_three_months),
            "price_lifetime": to_decimal(price_lifetime)
        }
        
        # Manejar imagen - priorizar image_url si está disponible
        if image_url:
            product_data["image_url"] = image_url
            print(f"Using provided image URL: {image_url}")
        elif image:
            try:
                url = s3_service.upload_image(image.file, content_type=image.content_type)
                product_data["image_url"] = url
                print(f"Image uploaded to S3: {url}")
            except Exception as e:
                print(f"Error uploading image: {e}")
                raise HTTPException(status_code=500, detail=f"Error uploading image: {str(e)}")
        
        print(f"Cleaned product data: {product_data}")
        
        created_product = await product_crud.create(product_data)
        print(f"Product created successfully: {created_product}")
        return created_product
        
    except Exception as e:
        print(f"Error creating product: {e}")
        raise HTTPException(status_code=500, detail=f"Error creating product: {str(e)}")

@router.get("/products/{product_id}", response_model=dict)
async def read_product(product_id: str):
    """Get a specific product by ID"""
    product_data = await product_crud.get(product_id)
    if not product_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    return product_data

@router.put("/products/{product_id}", response_model=dict)
async def update_product(
    product_id: str,
    name: Optional[str] = Form(None),
    short_description: Optional[str] = Form(None),
    details: Optional[str] = Form(None),
    requirements: Optional[str] = Form(None),
    version: Optional[str] = Form(None),
    platform: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    price: Optional[float] = Form(None),
    price_one_week: Optional[float] = Form(None),
    price_one_month: Optional[float] = Form(None),
    price_three_months: Optional[float] = Form(None),
    price_lifetime: Optional[float] = Form(None),
    image: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_active_user)
):
    """Update a product"""
    print(f"=== UPDATE PRODUCT ENDPOINT ===")
    print(f"Product ID: {product_id}")
    print(f"Current user: {current_user}")
    print(f"Image URL: {image_url}")
    
    # Verificación de rol - solo admin y dev pueden editar productos
    if current_user["role"] not in ["admin", "dev"]:
        raise HTTPException(status_code=403, detail="Admin or dev access required")
    
    try:
        # Limpiar datos - convertir strings vacíos a None
        def clean_value(value):
            if isinstance(value, str) and value.strip() == "":
                return None
            return value
        
        # Convertir precios a Decimal
        def to_decimal(value):
            if value is None or value == "":
                return None
            try:
                return Decimal(str(value))
            except (ValueError, TypeError):
                return None
        
        update_data = {}
        if name is not None:
            update_data["name"] = name
        if short_description is not None:
            update_data["short_description"] = clean_value(short_description)
        if details is not None:
            update_data["details"] = clean_value(details)
        if requirements is not None:
            update_data["requirements"] = clean_value(requirements)
        if version is not None:
            update_data["version"] = clean_value(version)
        if platform is not None:
            update_data["platform"] = clean_value(platform)
        if description is not None:
            update_data["description"] = clean_value(description)
        if price is not None:
            update_data["price"] = Decimal(str(price))
        if price_one_week is not None:
            update_data["price_one_week"] = to_decimal(price_one_week)
        if price_one_month is not None:
            update_data["price_one_month"] = to_decimal(price_one_month)
        if price_three_months is not None:
            update_data["price_three_months"] = to_decimal(price_three_months)
        if price_lifetime is not None:
            update_data["price_lifetime"] = to_decimal(price_lifetime)
        
        # Manejar imagen - priorizar image_url si está disponible
        if image_url:
            update_data["image_url"] = image_url
            print(f"Using provided image URL: {image_url}")
        elif image:
            try:
                url = s3_service.upload_image(image.file, content_type=image.content_type)
                update_data["image_url"] = url
                print(f"Image uploaded to S3: {url}")
            except Exception as e:
                print(f"Error uploading image: {e}")
                raise HTTPException(status_code=500, detail=f"Error uploading image: {str(e)}")
        
        print(f"Update data: {update_data}")
        
        updated_product = await product_crud.update(product_id, update_data)
        if not updated_product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        print(f"Product updated successfully: {updated_product}")
        return updated_product
        
    except Exception as e:
        print(f"Error updating product: {e}")
        raise HTTPException(status_code=500, detail=f"Error updating product: {str(e)}")

@router.delete("/products/{product_id}")
async def delete_product(
    product_id: str,
    current_user: dict = Depends(get_current_active_user)
):
    """Delete a product"""
    print(f"=== DELETE PRODUCT ENDPOINT ===")
    print(f"Product ID: {product_id}")
    print(f"Current user: {current_user}")
    
    # Verificación de rol - solo admin y dev pueden eliminar productos
    if current_user["role"] not in ["admin", "dev"]:
        print(f"Access denied for user role: {current_user['role']}")
        raise HTTPException(status_code=403, detail="Admin or dev access required")
    
    try:
        # Verificar que el producto existe
        existing_product = await product_crud.get(product_id)
        print(f"Existing product found: {existing_product is not None}")
        if not existing_product:
            print(f"Product not found with ID: {product_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )
        
        success = await product_crud.delete(product_id)
        print(f"Delete operation result: {success}")
        
        if not success:
            print(f"Failed to delete product")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete product"
            )
        return {"message": "Product deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Unexpected error in delete_product: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

# ===== PEDIDOS =====
@router.post("/orders", response_model=dict)
async def create_order(
    order_data: dict,
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new order"""
    from decimal import Decimal
    
    try:
        print(f"=== CREATE ORDER ENDPOINT ===")
        print(f"Received order data: {order_data}")
        print(f"Current user: {current_user}")
        
        # Extraer datos del JSON
        product_id = order_data.get("product_id")
        quantity = order_data.get("quantity", 1)
        total_amount = order_data.get("total_amount", 0.0)
        payment_method_id = order_data.get("payment_method_id", "card")
        
        print(f"Extracted data: product_id={product_id}, quantity={quantity}, total_amount={total_amount}, payment_method={payment_method_id}")
        
        # Validar datos requeridos
        if not product_id:
            raise HTTPException(status_code=422, detail="product_id is required")
        
        order_id = str(uuid.uuid4())
        final_order_data = {
            "order_id": order_id,
            "user_id": current_user["user_id"],
            "product_id": product_id,
            "quantity": quantity,
            "total_amount": Decimal(str(total_amount)),
            "payment_method_id": payment_method_id,
            "status": "pending",
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }

        print(f"Final order data: {final_order_data}")

        # Guardar orden en DynamoDB
        from app.crud.order import order_crud
        await order_crud.create(final_order_data)

        print(f"Order created successfully")
        return final_order_data
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error creating order: {e}")
        print(f"Error type: {type(e)}")
        print(f"Error details: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error creating order: {str(e)}"
        )

@router.post("/orders/{order_id}/complete", response_model=dict)
async def complete_order(
    order_id: str,
    current_user: dict = Depends(get_current_active_user)
):
    """Complete an order and generate license"""
    from app.crud.order import order_crud
    from decimal import Decimal

    try:
        print(f"=== COMPLETE ORDER ENDPOINT ===")
        print(f"Order ID: {order_id}")
        print(f"Current user: {current_user}")

        # Obtener la orden
        order = await order_crud.get(order_id)
        if not order:
            print(f"Order not found: {order_id}")
            raise HTTPException(status_code=404, detail="Order not found")

        print(f"Order found: {order}")

        if order.get("user_id") != current_user["user_id"]:
            print(f"User not authorized: {current_user['user_id']} vs {order.get('user_id')}")
            raise HTTPException(status_code=403, detail="Not authorized")

        # Obtener información del producto
        product_data = await product_crud.get(order["product_id"])
        if not product_data:
            print(f"Product not found: {order['product_id']}")
            raise HTTPException(status_code=404, detail="Product not found")

        print(f"Product found: {product_data}")

        product_name = product_data.get("name", "Unknown Product")
        product_price = product_data.get("price", Decimal("0"))

        # Convertir total_amount a Decimal para comparación
        total_amount = Decimal(str(order["total_amount"]))
        print(f"Total amount: {total_amount}")

        # Determinar el tipo de licencia basado en el precio
        license_type = "one_month"  # Por defecto
        if product_data:
            price_one_week = product_data.get("price_one_week")
            price_one_month = product_data.get("price_one_month")
            price_three_months = product_data.get("price_three_months")
            price_lifetime = product_data.get("price_lifetime")
            
            print(f"Price comparison: week={price_one_week}, month={price_one_month}, 3months={price_three_months}, lifetime={price_lifetime}")
            
            if price_one_week and total_amount == Decimal(str(price_one_week)):
                license_type = "one_week"
            elif price_one_month and total_amount == Decimal(str(price_one_month)):
                license_type = "one_month"
            elif price_three_months and total_amount == Decimal(str(price_three_months)):
                license_type = "three_months"
            elif price_lifetime and total_amount == Decimal(str(price_lifetime)):
                license_type = "lifetime"

        print(f"License type determined: {license_type}")

        # Generar clave de licencia
        license_key = generate_license_key(license_type)
        print(f"License key generated: {license_key}")

        # Calcular fecha de expiración
        expires_at = None
        if license_type != "lifetime":
            duration_info = get_license_duration(license_type)
            if duration_info["days"]:
                expires_at = (datetime.utcnow() + timedelta(days=duration_info["days"])).isoformat()

        print(f"Expires at: {expires_at}")

        # Crear la licencia
        license_data = {
            "user_id": current_user["user_id"],
            "product_id": order["product_id"],
            "order_id": order_id,  # Agregar el order_id
            "license_key": license_key,
            "license_type": license_type,
            "status": "active",
            "expires_at": expires_at,
            "product_name": product_name,
            "price": product_price
        }

        print(f"License data: {license_data}")

        new_license = await license_crud.create_user_license(license_data)
        print(f"License created: {new_license}")

        # Actualizar estado de la orden
        await order_crud.update(order_id, {"status": "completed"})
        print(f"Order status updated to completed")

        return {
            "message": "Order completed successfully",
            "license": new_license,
            "order_id": order_id
        }
        
    except HTTPException:
        # Re-lanzar HTTPExceptions sin modificar
        raise
    except Exception as e:
        print(f"Unexpected error in complete_order: {e}")
        print(f"Error type: {type(e)}")
        print(f"Error details: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Internal server error: {str(e)}"
        )

# ===== LICENCIAS DE USUARIO =====
@router.get("/user/licenses", response_model=List[LicenseResponse])
async def get_user_licenses(
    current_user: dict = Depends(get_current_user)
):
    """Get all licenses for the current user"""
    try:
        print(f"=== GET USER LICENSES ===")
        print(f"Current user: {current_user}")
        print(f"User ID: {current_user['user_id']}")
        
        licenses = await license_crud.get_by_user(current_user["user_id"])
        print(f"Licenses found: {len(licenses)}")
        print(f"Licenses data: {licenses}")
        
        # Log detallado de cada licencia
        for i, license in enumerate(licenses):
            print(f"License {i+1}: {license}")
        
        return licenses
    except Exception as e:
        print(f"Error getting user licenses: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting user licenses: {str(e)}"
        )

@router.post("/validate-license")
async def validate_license(license_key: str):
    """Validate a license key"""
    try:
        license_data = await license_crud.get_by_key(license_key)

        if not license_data:
            return {"valid": False, "message": "Licencia no encontrada"}

        if license_data.get("status") != "active":
            return {"valid": False, "license": license_data, "message": "Licencia inactiva"}

        return {"valid": True, "license": license_data, "message": "Licencia válida"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error validating license: {str(e)}"
        )

# ===== LICENCIAS ADMINISTRATIVAS =====
@router.get("/", response_model=List[License])
async def read_licenses(skip: int = 0, limit: int = 10):
    """Get all licenses with pagination"""
    licenses = await license_crud.get_multi(skip=skip, limit=limit)
    return [License(**license) for license in licenses]

@router.post("/", response_model=License)
async def create_license(
    product_name: str = Form(...),
    description: Optional[str] = Form(None),
    price: float = Form(...),
    price_one_week: Optional[float] = Form(None),
    price_one_month: Optional[float] = Form(None),
    price_three_months: Optional[float] = Form(None),
    price_lifetime: Optional[float] = Form(None),
    supported_platforms: Optional[str] = Form(None),
    supported_launchers: Optional[str] = Form(None),
    recommendations: Optional[str] = Form(None),
    product_version: Optional[str] = Form(None),
    has_spoofer: bool = Form(False),
    language: Optional[str] = Form(None),
    stock_quantity: int = Form(1),
    is_active: bool = Form(True),
    image_url: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new license (admin only)"""
    if current_user["role"] not in ["admin", "dev"]:
        raise HTTPException(status_code=403, detail="Admin or dev access required")

    license_data = {
        "product_name": product_name,
        "description": description,
        "price": price,
        "price_one_week": price_one_week,
        "price_one_month": price_one_month,
        "price_three_months": price_three_months,
        "price_lifetime": price_lifetime,
        "supported_platforms": supported_platforms,
        "supported_launchers": supported_launchers,
        "recommendations": recommendations,
        "product_version": product_version,
        "has_spoofer": has_spoofer,
        "language": language,
        "stock_quantity": stock_quantity,
        "is_active": is_active,
        "image_url": image_url,
        "category": category
    }

    if image:
        try:
            url = s3_service.upload_image(image.file, content_type=image.content_type)
            license_data["image_url"] = url
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error uploading image: {str(e)}")

    license_create = LicenseCreate(**license_data)
    created_license = await license_crud.create(license_create)
    return License(**created_license)

@router.put("/{license_id}", response_model=License)
async def update_license(
    license_id: str,
    product_name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    price: Optional[float] = Form(None),
    price_one_week: Optional[float] = Form(None),
    price_one_month: Optional[float] = Form(None),
    price_three_months: Optional[float] = Form(None),
    price_lifetime: Optional[float] = Form(None),
    supported_platforms: Optional[str] = Form(None),
    supported_launchers: Optional[str] = Form(None),
    recommendations: Optional[str] = Form(None),
    product_version: Optional[str] = Form(None),
    has_spoofer: Optional[bool] = Form(None),
    language: Optional[str] = Form(None),
    stock_quantity: Optional[int] = Form(None),
    is_active: Optional[bool] = Form(None),
    image_url: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    current_user: dict = Depends(get_current_active_user)
):
    """Update a license (admin only)"""
    if current_user["role"] not in ["admin", "dev"]:
        raise HTTPException(status_code=403, detail="Admin or dev access required")

    update_data = {}
    if product_name is not None: update_data["product_name"] = product_name
    if description is not None: update_data["description"] = description
    if price is not None: update_data["price"] = price
    if price_one_week is not None: update_data["price_one_week"] = price_one_week
    if price_one_month is not None: update_data["price_one_month"] = price_one_month
    if price_three_months is not None: update_data["price_three_months"] = price_three_months
    if price_lifetime is not None: update_data["price_lifetime"] = price_lifetime
    if supported_platforms is not None: update_data["supported_platforms"] = supported_platforms
    if supported_launchers is not None: update_data["supported_launchers"] = supported_launchers
    if recommendations is not None: update_data["recommendations"] = recommendations
    if product_version is not None: update_data["product_version"] = product_version
    if has_spoofer is not None: update_data["has_spoofer"] = has_spoofer
    if language is not None: update_data["language"] = language
    if stock_quantity is not None: update_data["stock_quantity"] = stock_quantity
    if is_active is not None: update_data["is_active"] = is_active
    if image_url is not None: update_data["image_url"] = image_url
    if category is not None: update_data["category"] = category

    if image:
        try:
            url = s3_service.upload_image(image.file, content_type=image.content_type)
            update_data["image_url"] = url
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error uploading image: {str(e)}")

    license_update = LicenseUpdate(**update_data)
    updated_license = await license_crud.update(license_id, license_update)
    if not updated_license:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="License not found"
        )
    return License(**updated_license)

@router.delete("/{license_id}")
async def delete_license(
    license_id: str,
    current_user: dict = Depends(get_current_active_user)
):
    """Delete a license (admin only)"""
    if current_user["role"] not in ["admin", "dev"]:
        raise HTTPException(status_code=403, detail="Admin or dev access required")

    success = await license_crud.delete(license_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="License not found"
        )
    return {"message": "License deleted successfully"} 

@router.post("/upload-image", summary="Sube una imagen a S3 y retorna la URL pública")
async def upload_license_image(
    file: UploadFile = File(...),
    current_user=Depends(get_current_active_user)
):
    try:
        url = s3_service.upload_image(file.file, content_type=file.content_type)
        return {"url": url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 

# ===== INFORMACIÓN DE DESCARGA =====
@router.get("/download/{order_id}", response_model=dict)
async def get_download_info(
    order_id: str,
    current_user: dict = Depends(get_current_active_user)
):
    """Get download information for a specific order"""
    from app.crud.order import order_crud
    
    print(f"=== GET DOWNLOAD INFO ===")
    print(f"Order ID: {order_id}")
    print(f"Current user: {current_user}")
    
    # Obtener la orden
    order = await order_crud.get(order_id)
    if not order:
        print(f"Order not found: {order_id}")
        raise HTTPException(status_code=404, detail="Order not found")
    
    print(f"Order found: {order}")
    
    if order.get("user_id") != current_user["user_id"]:
        print(f"User not authorized: {current_user['user_id']} vs {order.get('user_id')}")
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Obtener la licencia correspondiente
    licenses = await license_crud.get_by_user(current_user["user_id"])
    license = None
    
    for lic in licenses:
        if lic.get("order_id") == order_id:
            license = lic
            break
    
    if not license:
        print(f"License not found for order: {order_id}")
        raise HTTPException(status_code=404, detail="License not found")
    
    print(f"License found: {license}")
    
    # Obtener información del producto
    product_data = await product_crud.get(order["product_id"])
    product_name = product_data.get("name", "Unknown Product") if product_data else "Unknown Product"
    
    return {
        "order_id": order_id,
        "license_key": license.get("license_key"),
        "product_name": product_name,
        "license_type": license.get("license_type"),
        "download_url": "/download/app",  # URL simulada
        "expires_at": license.get("expires_at")
    } 