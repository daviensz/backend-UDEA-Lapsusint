from fastapi import FastAPI, HTTPException, status, Depends, File, UploadFile, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from app.api import license_router, user_router, auth_router, stats_router
from app.db.dynamodb import dynamodb
from app.core.config import settings
from app.api.deps import get_current_user
from app.models.user import User
from app.crud.user import user_crud
from app.schemas.user import UserUpdate
import os
import uuid
from datetime import datetime

app = FastAPI(title="LapsusINt Store Backend", version="1.0.0")

# Middleware personalizado para CORS
@app.middleware("http")
async def add_cors_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS, PATCH"
    response.headers["Access-Control-Allow-Headers"] = "Accept, Accept-Language, Content-Language, Content-Type, Authorization, X-Requested-With, Origin, Access-Control-Request-Method, Access-Control-Request-Headers"
    response.headers["Access-Control-Allow-Credentials"] = "true"
    return response

# Configure CORS - CORREGIDO
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "*"  # Fallback para desarrollo
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=[
        "Accept",
        "Accept-Language",
        "Content-Language",
        "Content-Type",
        "Authorization",
        "X-Requested-With",
        "Origin",
        "Access-Control-Request-Method",
        "Access-Control-Request-Headers"
    ],
    expose_headers=["*"],
    max_age=86400,
)

# Solo incluir routers esenciales
app.include_router(license_router)  # Maneja productos, pedidos y licencias
app.include_router(user_router)     # Gestión básica de usuarios
app.include_router(auth_router)     # Autenticación
app.include_router(stats_router)    # Estadísticas básicas

# Mount static files
try:
    app.mount("/static", StaticFiles(directory="static"), name="static")
except Exception as e:
    print(f"Warning: Could not mount static files: {e}")

@app.on_event("startup")
async def startup_db_client():
    """Initialize database connection on startup"""
    try:
        print("=== STARTING UP BACKEND ===")
        print("1. Initializing DynamoDB...")
        dynamodb.connect_to_dynamodb()
        
        print("2. Creating tables...")
        dynamodb.create_tables()

        print("3. Backend startup complete!")
    except Exception as e:
        print(f"Error during startup: {e}")
        import traceback
        print(f"Startup traceback: {traceback.format_exc()}")

@app.get("/")
async def root():
    return {"message": "LapsusINt Store Backend API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "Backend is running"}

@app.get("/profile")
async def get_profile(current_user: dict = Depends(get_current_user)):
    """Get current user profile"""
    try:
        print(f"Profile endpoint called for user_id: {current_user['user_id']}")
        user = await user_crud.get(current_user['user_id'])
        print(f"User found: {user is not None}")
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        return user
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in profile endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting user profile: {str(e)}"
        )

@app.put("/profile")
async def update_profile(
    display_name: str = Form(None),
    email: str = Form(None),
    new_password: str = Form(None),
    profile_pic: UploadFile = File(None),
    profile_pic_url: str = Form(None),
    current_user: dict = Depends(get_current_user)
):
    """Update current user profile"""
    try:
        print(f"Update profile called for user_id: {current_user['user_id']}")
        print(f"Profile pic URL: {profile_pic_url}")
        
        # Convertir los datos del formulario a UserUpdate
        update_data = {}
        if display_name:
            update_data['username'] = display_name
        if email:
            update_data['email'] = email
        if new_password:
            update_data['password'] = new_password
        
        # Manejar la imagen de perfil - priorizar URL de S3 si está disponible
        if profile_pic_url:
            print(f"Using provided S3 URL: {profile_pic_url}")
            update_data['profile_pic'] = profile_pic_url
        elif profile_pic:
            print(f"Processing profile picture: {profile_pic.filename}")
            
            try:
                # Subir imagen a S3
                from app.services.s3_service import s3_service
                
                # Generar nombre único para el archivo
                file_extension = profile_pic.filename.split('.')[-1] if '.' in profile_pic.filename else 'jpg'
                filename = f"profile_pics/{current_user['username']}_{uuid.uuid4().hex[:8]}.{file_extension}"
                
                print(f"Uploading to S3: {filename}")
                
                # Subir a S3
                s3_url = s3_service.upload_image(
                    profile_pic.file, 
                    filename=filename, 
                    content_type=profile_pic.content_type
                )
                
                print(f"Profile picture uploaded to S3: {s3_url}")
                
                # Actualizar la URL de la imagen en el perfil
                update_data['profile_pic'] = s3_url
                
            except Exception as e:
                print(f"Error uploading profile picture to S3: {e}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Error uploading profile picture to S3: {str(e)}"
                )
        
        if update_data:
            user_update = UserUpdate(**update_data)
            updated_user = await user_crud.update(current_user['user_id'], user_update)
            
            if not updated_user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            
            return updated_user
        else:
            # Si no hay datos para actualizar, devolver el usuario actual
            return await user_crud.get(current_user['user_id'])
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error updating profile: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating user profile: {str(e)}"
        )

@app.post("/upload-profile-pic", summary="Sube una foto de perfil a S3 y retorna la URL pública")
async def upload_profile_pic(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user)
):
    """Sube una foto de perfil a S3"""
    try:
        print(f"=== UPLOAD PROFILE PICTURE ===")
        print(f"User: {current_user['username']}")
        print(f"File: {file.filename}")
        print(f"Content type: {file.content_type}")
        
        # Validar que es una imagen
        if not file.content_type or not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="Solo se permiten archivos de imagen")
        
        # Validar tamaño del archivo (máximo 5MB)
        content = await file.read()
        if len(content) > 5 * 1024 * 1024:  # 5MB
            raise HTTPException(status_code=400, detail="El archivo es demasiado grande. Máximo 5MB")
        
        # Generar nombre único
        file_extension = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
        filename = f"profile_pics/{current_user['username']}_{uuid.uuid4().hex[:8]}.{file_extension}"
        
        print(f"Uploading to S3: {filename}")
        
        # Subir a S3
        from app.services.s3_service import s3_service
        
        # Resetear el archivo para la lectura
        file.file.seek(0)
        
        s3_url = s3_service.upload_image(
            file.file,
            filename=filename,
            content_type=file.content_type
        )
        
        print(f"Profile picture uploaded successfully: {s3_url}")
        
        return {"url": s3_url}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error uploading profile picture: {e}")
        raise HTTPException(status_code=500, detail=f"Error uploading profile picture: {str(e)}")

@app.get("/debug/users")
async def debug_users():
    """Debug endpoint to list all users"""
    try:
        from app.crud.user import user_crud
        users = await user_crud.get_multi(skip=0, limit=100)
        return {"users": users, "count": len(users)}
    except Exception as e:
        return {"error": str(e)}

@app.delete("/users/{user_id}")
async def delete_user_endpoint(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a user (admin only)"""
    try:
        print(f"=== DELETE USER ENDPOINT ===")
        print(f"User ID to delete: {user_id}")
        print(f"Current user: {current_user}")
        
        # Verificar que solo admin puede eliminar usuarios
        if current_user["role"] != "admin":
            print(f"Access denied for user role: {current_user['role']}")
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Verificar que el usuario existe
        user_to_delete = await user_crud.get(user_id)
        if not user_to_delete:
            print(f"User not found: {user_id}")
            raise HTTPException(status_code=404, detail="User not found")
        
        print(f"User found: {user_to_delete}")
        
        # No permitir que un admin se elimine a sí mismo
        if user_id == current_user["user_id"]:
            print(f"Admin trying to delete themselves")
            raise HTTPException(status_code=400, detail="Cannot delete your own account")
        
        # Eliminar el usuario
        success = await user_crud.delete(user_id)
        if not success:
            print(f"Failed to delete user")
            raise HTTPException(status_code=500, detail="Failed to delete user")
        
        print(f"User deleted successfully")
        return {"message": "User deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting user: {e}")
        raise HTTPException(status_code=500, detail=f"Error deleting user: {str(e)}")

@app.get("/dev/users/{user_id}/details")
async def get_user_details_endpoint(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get detailed information about a user including licenses (admin only)"""
    try:
        print(f"=== GET USER DETAILS ENDPOINT ===")
        print(f"User ID to get details: {user_id}")
        print(f"Current user: {current_user}")
        print(f"Current user role: {current_user.get('role')}")
        print(f"Current user ID: {current_user.get('user_id')}")
        
        # Verificar que solo admin puede ver detalles de usuarios
        if current_user["role"] != "admin":
            print(f"Access denied for user role: {current_user['role']}")
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Verificar que el usuario existe
        user = await user_crud.get(user_id)
        if not user:
            print(f"User not found: {user_id}")
            raise HTTPException(status_code=404, detail="User not found")
        
        print(f"User found: {user}")
        
        # Obtener licencias del usuario
        from app.crud.license import license_crud
        user_licenses = await license_crud.get_by_user(user_id)
        print(f"User licenses found: {len(user_licenses)}")
        
        # Obtener órdenes del usuario (si existe el CRUD)
        user_orders = []
        try:
            from app.crud.order import order_crud
            user_orders = await order_crud.get_by_user(user_id)
            print(f"User orders found: {len(user_orders)}")
        except Exception as e:
            print(f"Could not get user orders: {e}")
        
        # Calcular total gastado
        total_spent = 0
        for order in user_orders:
            try:
                print(f"Processing order: {order.get('order_id')}")
                print(f"Order status: {order.get('status')}")
                print(f"Order total_amount: {order.get('total_amount')} (type: {type(order.get('total_amount'))})")
                amount = float(order.get("total_amount", 0))
                total_spent += amount
                print(f"Added {amount} to total_spent. New total: {total_spent}")
            except (ValueError, TypeError) as e:
                print(f"Invalid total_amount in order: {order.get('total_amount')} - Error: {e}")
        
        print(f"Final total_spent: {total_spent}")
        
        # Preparar respuesta
        response = {
            "user": user,
            "licenses": user_licenses,
            "orders": user_orders,
            "licenses_count": len(user_licenses),
            "orders_count": len(user_orders),
            "total_spent": total_spent
        }
        
        print(f"Response prepared successfully")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting user details: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Error getting user details: {str(e)}")

@app.get("/debug/current-user-info")
async def debug_current_user_info(current_user: dict = Depends(get_current_user)):
    """Debug endpoint to get current user info"""
    try:
        print(f"=== DEBUG CURRENT USER INFO ===")
        print(f"Current user: {current_user}")
        
        # Obtener información completa del usuario actual
        user_info = await user_crud.get(current_user["user_id"])
        
        response = {
            "current_user": current_user,
            "user_info": user_info,
            "has_admin_role": current_user["role"] == "admin",
            "user_id": current_user["user_id"]
        }
        
        print(f"Response: {response}")
        return response
        
    except Exception as e:
        print(f"Error in debug_current_user_info: {e}")
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@app.get("/debug/user-details/{user_id}")
async def debug_user_details_simple(user_id: str):
    """Debug endpoint to get user details without authentication"""
    try:
        print(f"=== DEBUG USER DETAILS SIMPLE ===")
        print(f"User ID: {user_id}")
        
        # Verificar que el usuario existe
        user = await user_crud.get(user_id)
        if not user:
            print(f"User not found: {user_id}")
            return {"error": "User not found", "user_id": user_id}
        
        print(f"User found: {user}")
        
        # Obtener licencias del usuario
        from app.crud.license import license_crud
        user_licenses = await license_crud.get_by_user(user_id)
        print(f"User licenses found: {len(user_licenses)}")
        
        # Preparar respuesta simple
        response = {
            "user": user,
            "licenses": user_licenses,
            "licenses_count": len(user_licenses),
            "total_spent": 0
        }
        
        print(f"Response: {response}")
        return response
        
    except Exception as e:
        print(f"Error in debug_user_details_simple: {e}")
        return {"error": str(e), "user_id": user_id}

@app.get("/debug/user-orders/{user_id}")
async def debug_user_orders(user_id: str):
    """Debug endpoint to get user orders without authentication"""
    try:
        print(f"=== DEBUG USER ORDERS ===")
        print(f"User ID: {user_id}")
        
        # Obtener órdenes del usuario
        from app.crud.order import order_crud
        user_orders = await order_crud.get_by_user(user_id)
        print(f"User orders found: {len(user_orders)}")
        
        if user_orders:
            print(f"First order: {user_orders[0]}")
            print(f"Order fields: {list(user_orders[0].keys())}")
            
            # Calcular total gastado
            total_spent = 0
            for order in user_orders:
                try:
                    print(f"Processing order: {order.get('order_id')}")
                    print(f"Order status: {order.get('status')}")
                    print(f"Order total_amount: {order.get('total_amount')} (type: {type(order.get('total_amount'))})")
                    amount = float(order.get("total_amount", 0))
                    total_spent += amount
                    print(f"Added {amount} to total_spent. New total: {total_spent}")
                except (ValueError, TypeError) as e:
                    print(f"Invalid total_amount in order: {order.get('total_amount')} - Error: {e}")
            
            print(f"Final total_spent: {total_spent}")
        
        return {
            "user_id": user_id,
            "orders": user_orders,
            "orders_count": len(user_orders),
            "total_spent": total_spent if user_orders else 0
        }
        
    except Exception as e:
        print(f"Error in debug_user_orders: {e}")
        return {"error": str(e), "user_id": user_id}

@app.delete("/dev/licenses/{license_id}")
async def delete_user_license_endpoint(
    license_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a user license (admin only)"""
    try:
        print(f"=== DELETE USER LICENSE ENDPOINT ===")
        print(f"License ID to delete: {license_id}")
        print(f"Current user: {current_user}")
        
        # Verificar que solo admin puede eliminar licencias
        if current_user["role"] != "admin":
            print(f"Access denied for user role: {current_user['role']}")
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Verificar que la licencia existe
        from app.crud.license import license_crud
        existing_license = await license_crud.get(license_id)
        if not existing_license:
            print(f"License not found: {license_id}")
            raise HTTPException(status_code=404, detail="License not found")
        
        print(f"License found: {existing_license}")
        
        # Eliminar la licencia
        success = await license_crud.delete(license_id)
        if not success:
            print(f"Failed to delete license")
            raise HTTPException(status_code=500, detail="Failed to delete license")
        
        print(f"License deleted successfully")
        return {"message": "License deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting license: {e}")
        raise HTTPException(status_code=500, detail=f"Error deleting license: {str(e)}")

@app.get("/debug/token")
async def debug_token(current_user: dict = Depends(get_current_user)):
    """Debug endpoint to see token data"""
    return {
        "user_id": current_user["user_id"],
        "username": current_user["username"],
        "role": current_user["role"]
    } 

@app.post("/debug/create-test-user")
async def create_test_user():
    """Create a test user if none exists"""
    try:
        from app.crud.user import user_crud
        from app.schemas.user import UserCreate
        
        # Verificar si ya existe un usuario
        users = await user_crud.get_multi(skip=0, limit=1)
        if users:
            return {"message": "Users already exist", "count": len(users)}
        
        # Crear usuario de prueba
        test_user = UserCreate(
            username="testuser",
            email="test@example.com",
            password="testpass",
            role="user"
        )
        
        created_user = await user_crud.create(test_user)
        return {
            "message": "Test user created successfully",
            "user": {
                "username": created_user["username"],
                "email": created_user["email"],
                "role": created_user["role"]
            }
        }
    except Exception as e:
        return {"error": str(e)} 

@app.get("/debug/products")
async def debug_products():
    """Debug endpoint to list all products"""
    try:
        from app.crud.product import product_crud
        products = await product_crud.get_multi(skip=0, limit=100)
        return {"products": products, "count": len(products)}
    except Exception as e:
        return {"error": str(e)}

@app.post("/debug/update-product-prices")
async def update_product_prices():
    """Update existing products with specific prices if they don't have them"""
    try:
        from app.crud.product import product_crud
        from app.schemas.product import ProductUpdate
        
        products = await product_crud.get_multi(skip=0, limit=100)
        updated_count = 0
        
        for product in products:
            needs_update = False
            update_data = {}
            base_price = product.get("price", 0)
            
            # Verificar si faltan campos de precio específicos
            if not product.get("price_one_week"):
                update_data["price_one_week"] = int(base_price * 0.33)  # 33% del precio base
                needs_update = True
            
            if not product.get("price_one_month"):
                update_data["price_one_month"] = base_price  # Precio base
                needs_update = True
            
            if not product.get("price_three_months"):
                update_data["price_three_months"] = int(base_price * 1.67)  # 167% del precio base
                needs_update = True
            
            if not product.get("price_lifetime"):
                update_data["price_lifetime"] = int(base_price * 2.5)  # 250% del precio base
                needs_update = True
            
            if needs_update:
                product_update = ProductUpdate(**update_data)
                await product_crud.update(product["product_id"], product_update)
                updated_count += 1
        
        return {
            "message": f"Updated {updated_count} products with specific prices",
            "total_products": len(products),
            "updated_products": updated_count
        }
    except Exception as e:
        return {"error": str(e)} 

@app.get("/debug/product/{product_id}")
async def debug_product(product_id: str):
    """Debug endpoint to get a specific product and its prices"""
    try:
        from app.crud.product import product_crud
        product = await product_crud.get(product_id)
        if not product:
            return {"error": "Product not found"}
        
        return {
            "product": product,
            "prices": {
                "base_price": product.get("price"),
                "price_one_week": product.get("price_one_week"),
                "price_one_month": product.get("price_one_month"),
                "price_three_months": product.get("price_three_months"),
                "price_lifetime": product.get("price_lifetime")
            }
        }
    except Exception as e:
        return {"error": str(e)} 

@app.post("/debug/update-fortnite-prices")
async def update_fortnite_prices():
    """Update Fortnite product with the specific prices you configured"""
    try:
        from app.crud.product import product_crud
        from app.schemas.product import ProductUpdate
        
        products = await product_crud.get_multi(skip=0, limit=100)
        
        # Buscar el producto de Fortnite
        fortnite_product = None
        for product in products:
            product_name = (product.get("name", "") + product.get("product_name", "")).lower()
            if "fortnite" in product_name:
                fortnite_product = product
                break
        
        if not fortnite_product:
            return {"error": "Fortnite product not found"}
        
        # Actualizar con los precios que configuraste
        update_data = {
            "price_one_week": 50000,
            "price_one_month": 150000,
            "price_three_months": 250000,
            "price_lifetime": 375000
        }
        
        product_update = ProductUpdate(**update_data)
        updated_product = await product_crud.update(fortnite_product["product_id"], product_update)
        
        return {
            "message": "Fortnite product prices updated successfully",
            "product_id": fortnite_product["product_id"],
            "updated_prices": update_data,
            "product": updated_product
        }
    except Exception as e:
        return {"error": str(e)} 

@app.post("/debug/fix-all-product-prices")
async def fix_all_product_prices():
    """Fix all products to have specific prices based on their base price"""
    try:
        from app.crud.product import product_crud
        
        products = await product_crud.get_multi(skip=0, limit=100)
        updated_count = 0
        
        for product in products:
            base_price = product.get("price", 0)
            if base_price <= 0:
                continue
                
            # Calcular precios específicos basados en el precio base
            update_data = {
                "price_one_week": int(base_price * 0.33),      # 33% del precio base
                "price_one_month": base_price,                 # 100% del precio base
                "price_three_months": int(base_price * 1.67),  # 167% del precio base
                "price_lifetime": int(base_price * 2.5)        # 250% del precio base
            }
            
            # Actualizar el producto
            updated_product = await product_crud.update(product["product_id"], update_data)
            if updated_product:
                updated_count += 1
                print(f"Updated product {product['name']} with prices: {update_data}")
        
        return {
            "message": f"Successfully updated {updated_count} products with specific prices",
            "total_products": len(products),
            "updated_products": updated_count
        }
    except Exception as e:
        return {"error": str(e)} 

@app.post("/debug/fix-all-products")
async def fix_all_products():
    """Fix all products to ensure they have proper IDs and prices"""
    try:
        from app.crud.product import product_crud
        
        products = await product_crud.get_multi(skip=0, limit=100)
        updated_count = 0
        fixed_products = []
        
        for product in products:
            base_price = product.get("price", 0)
            if base_price <= 0:
                continue
                
            # Asegurar que el producto tenga un product_id válido
            if not product.get("product_id"):
                print(f"Product without ID found: {product.get('name', 'Unknown')}")
                continue
                
            # Calcular precios específicos basados en el precio base
            update_data = {
                "price_one_week": int(base_price * 0.33),      # 33% del precio base
                "price_one_month": base_price,                 # 100% del precio base
                "price_three_months": int(base_price * 1.67),  # 167% del precio base
                "price_lifetime": int(base_price * 2.5)        # 250% del precio base
            }
            
            # Actualizar el producto
            updated_product = await product_crud.update(product["product_id"], update_data)
            if updated_product:
                updated_count += 1
                fixed_products.append({
                    "product_id": updated_product["product_id"],
                    "name": updated_product.get("name", "Unknown"),
                    "prices": {
                        "base": updated_product.get("price"),
                        "one_week": updated_product.get("price_one_week"),
                        "one_month": updated_product.get("price_one_month"),
                        "three_months": updated_product.get("price_three_months"),
                        "lifetime": updated_product.get("price_lifetime")
                    }
                })
                print(f"Updated product {updated_product.get('name', 'Unknown')} with prices: {update_data}")
        
        return {
            "message": f"Successfully updated {updated_count} products",
            "total_products": len(products),
            "updated_products": updated_count,
            "fixed_products": fixed_products
        }
    except Exception as e:
        return {"error": str(e)} 

@app.post("/debug/create-test-product")
async def create_test_product():
    """Create a test product for debugging"""
    try:
        from app.crud.product import product_crud
        
        test_data = {
            "name": "Test Product",
            "short_description": "Test description",
            "details": "Test details",
            "requirements": "Test requirements",
            "version": "1.0",
            "platform": "Windows",
            "description": "Test product for debugging",
            "price": 100000,
            "price_one_week": 33000,
            "price_one_month": 100000,
            "price_three_months": 167000,
            "price_lifetime": 250000
        }
        
        result = await product_crud.create(test_data)
        return {
            "success": True,
            "product": result,
            "message": "Test product created successfully"
        }
    except Exception as e:
        return {"error": str(e)} 

@app.post("/debug/create-simple-product")
async def create_simple_product():
    """Create a simple product for testing without authentication"""
    try:
        from app.crud.product import product_crud
        from decimal import Decimal
        
        simple_data = {
            "name": "Test Product Simple",
            "price": Decimal("100000"),
            "description": "Simple test product"
        }
        
        result = await product_crud.create(simple_data)
        return {
            "success": True,
            "product": result,
            "message": "Simple test product created successfully"
        }
    except Exception as e:
        return {"error": str(e), "traceback": str(e.__traceback__)}

@app.get("/test")
async def test_endpoint():
    """Test endpoint to verify backend is working"""
    return {
        "message": "Backend is working!",
        "cors_enabled": True,
        "timestamp": datetime.utcnow().isoformat()
    }

@app.get("/test-cors")
async def test_cors():
    """Test CORS specifically"""
    return {
        "message": "CORS test successful",
        "headers": {
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "*",
            "Access-Control-Allow-Headers": "*"
        }
    } 

@app.options("/{full_path:path}")
async def options_handler(request: Request):
    """Handle OPTIONS requests for CORS preflight"""
    return JSONResponse(
        content={"message": "CORS preflight successful"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS, PATCH",
            "Access-Control-Allow-Headers": "Accept, Accept-Language, Content-Language, Content-Type, Authorization, X-Requested-With, Origin, Access-Control-Request-Method, Access-Control-Request-Headers",
            "Access-Control-Allow-Credentials": "true",
            "Access-Control-Max-Age": "86400"
        }
    ) 

@app.get("/debug/current-user")
async def debug_current_user(current_user: dict = Depends(get_current_user)):
    """Debug endpoint to check current user and role"""
    return {
        "user_id": current_user.get("user_id"),
        "username": current_user.get("username"),
        "email": current_user.get("email"),
        "role": current_user.get("role"),
        "is_active": current_user.get("is_active"),
        "full_user": current_user
    }

@app.post("/debug/make-admin/{user_id}")
async def make_user_admin(user_id: str):
    """Make a user admin for testing purposes"""
    try:
        user = await user_crud.get(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        update_data = {"role": "admin"}
        updated_user = await user_crud.update(user_id, update_data)
        return {"message": "User made admin", "user": updated_user}
    except Exception as e:
        return {"error": str(e)} 

@app.get("/debug/products/{product_id}")
async def debug_product(product_id: str):
    """Debug endpoint to get specific product details"""
    try:
        from app.crud.product import product_crud
        product = await product_crud.get(product_id)
        if not product:
            return {"error": "Product not found", "product_id": product_id}
        return {
            "product": product,
            "product_id": product_id,
            "has_product_id": "product_id" in product,
            "has_id": "id" in product
        }
    except Exception as e:
        return {"error": str(e)}

@app.post("/debug/test-update/{product_id}")
async def test_update_product(product_id: str, test_data: dict):
    """Test endpoint to update a product"""
    try:
        from app.crud.product import product_crud
        result = await product_crud.update(product_id, test_data)
        return {
            "success": result is not None,
            "result": result,
            "test_data": test_data
        }
    except Exception as e:
        return {"error": str(e)} 

@app.post("/debug/test-dynamodb")
async def test_dynamodb():
    """Test DynamoDB connection and basic operations"""
    try:
        from app.crud.product import product_crud
        from app.db.dynamodb import dynamodb
        from decimal import Decimal
        
        print("=== TESTING DYNAMODB ===")
        
        # Test 1: Check if DynamoDB is connected
        print("1. Testing DynamoDB connection...")
        if dynamodb.resource is None:
            dynamodb.connect_to_dynamodb()
        
        # Test 2: Check if Products table exists
        print("2. Testing Products table...")
        table = dynamodb.resource.Table("Products")
        table.load()
        print("Products table exists and is accessible")
        
        # Test 3: Create a simple test product
        print("3. Creating test product...")
        test_data = {
            "name": "DynamoDB Test Product",
            "price": Decimal("100000"),
            "description": "Test product for DynamoDB verification"
        }
        
        result = await product_crud.create(test_data)
        print(f"Test product created: {result}")
        
        return {
            "success": True,
            "message": "DynamoDB test successful",
            "test_product": result
        }
        
    except Exception as e:
        print(f"DynamoDB test failed: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__
        } 

@app.get("/debug/test-checkout")
async def test_checkout():
    """Test endpoint for checkout debugging"""
    try:
        return {
            "success": True,
            "message": "Checkout test endpoint working",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        } 

@app.post("/debug/fix-user-licenses/{user_id}")
async def fix_user_licenses(user_id: str):
    """Debug endpoint to fix user licenses with correct product data"""
    try:
        print(f"=== FIX USER LICENSES ===")
        print(f"User ID: {user_id}")
        
        # Obtener licencias del usuario
        from app.crud.license import license_crud
        user_licenses = await license_crud.get_by_user(user_id)
        print(f"User licenses found: {len(user_licenses)}")
        
        fixed_count = 0
        
        for license in user_licenses:
            print(f"Processing license: {license.get('license_id')}")
            
            # Si la licencia no tiene product_name o tiene "Unknown Product"
            if not license.get('product_name') or license.get('product_name') == 'Unknown Product':
                product_id = license.get('product_id')
                if product_id:
                    print(f"Getting product data for product_id: {product_id}")
                    
                    # Obtener datos del producto
                    from app.crud.product import product_crud
                    product_data = await product_crud.get(product_id)
                    
                    if product_data:
                        print(f"Product found: {product_data.get('name')}")
                        
                        # Actualizar la licencia con los datos correctos
                        update_data = {
                            "product_name": product_data.get('name', 'Unknown Product'),
                            "description": product_data.get('description', 'No description available'),
                            "image_url": product_data.get('image_url')
                        }
                        
                        success = await license_crud.update_user_license(license.get('license_id'), update_data)
                        if success:
                            fixed_count += 1
                            print(f"✅ License {license.get('license_id')} updated successfully")
                        else:
                            print(f"❌ Failed to update license {license.get('license_id')}")
                    else:
                        print(f"❌ Product not found for product_id: {product_id}")
                else:
                    print(f"❌ License {license.get('license_id')} has no product_id")
            else:
                print(f"✅ License {license.get('license_id')} already has correct product_name: {license.get('product_name')}")
        
        print(f"Fixed {fixed_count} licenses out of {len(user_licenses)}")
        
        return {
            "user_id": user_id,
            "total_licenses": len(user_licenses),
            "fixed_licenses": fixed_count,
            "message": f"Fixed {fixed_count} licenses"
        }
        
    except Exception as e:
        print(f"Error in fix_user_licenses: {e}")
        return {"error": str(e), "user_id": user_id} 

@app.get("/debug/user-details-auth/{user_id}")
async def debug_user_details_with_auth(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Debug endpoint to get user details with authentication and detailed logging"""
    try:
        print(f"=== DEBUG USER DETAILS WITH AUTH ===")
        print(f"User ID to get details: {user_id}")
        print(f"Current user: {current_user}")
        print(f"Current user role: {current_user.get('role')}")
        print(f"Current user ID: {current_user.get('user_id')}")
        
        # Verificar que solo admin puede ver detalles de usuarios
        if current_user["role"] != "admin":
            print(f"Access denied for user role: {current_user['role']}")
            return {"error": "Admin access required", "user_role": current_user["role"]}
        
        # Verificar que el usuario existe
        user = await user_crud.get(user_id)
        if not user:
            print(f"User not found: {user_id}")
            return {"error": "User not found", "user_id": user_id}
        
        print(f"User found: {user}")
        
        # Obtener licencias del usuario
        from app.crud.license import license_crud
        user_licenses = await license_crud.get_by_user(user_id)
        print(f"User licenses found: {len(user_licenses)}")
        
        # Obtener órdenes del usuario
        user_orders = []
        try:
            from app.crud.order import order_crud
            user_orders = await order_crud.get_by_user(user_id)
            print(f"User orders found: {len(user_orders)}")
        except Exception as e:
            print(f"Could not get user orders: {e}")
        
        # Calcular total gastado
        total_spent = 0
        for order in user_orders:
            try:
                amount = float(order.get("total_amount", 0))
                total_spent += amount
            except (ValueError, TypeError) as e:
                print(f"Invalid total_amount in order: {order.get('total_amount')} - Error: {e}")
        
        # Preparar respuesta
        response = {
            "user": user,
            "licenses": user_licenses,
            "orders": user_orders,
            "licenses_count": len(user_licenses),
            "orders_count": len(user_orders),
            "total_spent": total_spent
        }
        
        print(f"Response prepared successfully")
        return response
        
    except Exception as e:
        print(f"Error in debug_user_details_with_auth: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return {"error": str(e), "user_id": user_id} 

@app.post("/debug/licenses/{license_id}/delete")
async def debug_delete_user_license(license_id: str):
    """Debug endpoint to delete a user license without authentication"""
    try:
        print(f"=== DEBUG DELETE USER LICENSE ===")
        print(f"License ID to delete: {license_id}")
        
        # Verificar que la licencia existe
        from app.crud.license import license_crud
        existing_license = await license_crud.get(license_id)
        if not existing_license:
            print(f"License not found: {license_id}")
            return {"error": "License not found", "license_id": license_id}
        
        print(f"License found: {existing_license}")
        
        # Eliminar la licencia
        success = await license_crud.delete(license_id)
        if not success:
            print(f"Failed to delete license")
            return {"error": "Failed to delete license", "license_id": license_id}
        
        print(f"License deleted successfully")
        return {"message": "License deleted successfully", "license_id": license_id}
        
    except Exception as e:
        print(f"Error deleting license: {e}")
        return {"error": str(e), "license_id": license_id} 

@app.get("/dev/statistics")
async def get_system_statistics(current_user: dict = Depends(get_current_user)):
    """Get system statistics (dev/admin only)"""
    try:
        print(f"=== GET SYSTEM STATISTICS ===")
        print(f"Current user: {current_user}")
        
        # Verificar que solo admin y dev pueden ver estadísticas
        if current_user["role"] not in ["admin", "dev"]:
            print(f"Access denied for user role: {current_user['role']}")
            raise HTTPException(status_code=403, detail="Admin or dev access required")
        
        # Obtener estadísticas básicas
        total_users = len(await user_crud.get_multi())
        
        # Obtener productos
        from app.crud.product import product_crud
        total_products = len(await product_crud.get_multi())
        
        # Obtener licencias
        from app.crud.license import license_crud
        all_licenses = await license_crud.get_multi()
        total_licenses = len(all_licenses)
        
        # Obtener órdenes
        from app.crud.order import order_crud
        all_orders = await order_crud.get_multi()
        total_orders = len(all_orders)
        
        # Calcular ingresos totales
        total_revenue = 0
        for order in all_orders:
            try:
                amount = float(order.get("total_amount", 0))
                total_revenue += amount
            except (ValueError, TypeError):
                pass
        
        # Estadísticas de productos por tipo
        products_by_type = {}
        for license in all_licenses:
            product_name = license.get("product_name", "Unknown")
            if product_name not in products_by_type:
                products_by_type[product_name] = {"count": 0}
            products_by_type[product_name]["count"] += 1
        
        # Estadísticas de pagos (simuladas)
        payments_by_type = {
            "stripe": {"count": total_orders, "amount": total_revenue},
            "paypal": {"count": 0, "amount": 0}
        }
        
        # Estadísticas de licencias
        licenses_stats = {
            "total": total_licenses,
            "sold": total_licenses,
            "pending": 0
        }
        
        statistics = {
            "total_users": total_users,
            "total_products": total_products,
            "total_licenses": total_licenses,
            "total_orders": total_orders,
            "licenses": licenses_stats,
            "payments": {
                "total_revenue": total_revenue,
                "by_type": payments_by_type
            },
            "products_by_type": products_by_type
        }
        
        print(f"Statistics calculated: {statistics}")
        return statistics
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting statistics: {str(e)}") 

@app.get("/debug/statistics")
async def debug_get_statistics():
    """Debug endpoint to get system statistics without authentication"""
    try:
        print(f"=== DEBUG GET STATISTICS ===")
        
        # Obtener estadísticas básicas
        total_users = len(await user_crud.get_multi())
        print(f"Total users: {total_users}")
        
        # Obtener productos
        from app.crud.product import product_crud
        total_products = len(await product_crud.get_multi())
        print(f"Total products: {total_products}")
        
        # Obtener licencias
        from app.crud.license import license_crud
        all_licenses = await license_crud.get_multi()
        total_licenses = len(all_licenses)
        print(f"Total licenses: {total_licenses}")
        
        # Obtener órdenes
        from app.crud.order import order_crud
        all_orders = await order_crud.get_multi()
        total_orders = len(all_orders)
        print(f"Total orders: {total_orders}")
        
        # Calcular ingresos totales
        total_revenue = 0
        for order in all_orders:
            try:
                amount = float(order.get("total_amount", 0))
                total_revenue += amount
            except (ValueError, TypeError):
                pass
        print(f"Total revenue: {total_revenue}")
        
        # Estadísticas de productos por tipo
        products_by_type = {}
        for license in all_licenses:
            product_name = license.get("product_name", "Unknown")
            if product_name not in products_by_type:
                products_by_type[product_name] = {"count": 0}
            products_by_type[product_name]["count"] += 1
        print(f"Products by type: {products_by_type}")
        
        # Estadísticas de pagos (simuladas)
        payments_by_type = {
            "stripe": {"count": total_orders, "amount": total_revenue},
            "paypal": {"count": 0, "amount": 0}
        }
        
        # Estadísticas de licencias
        licenses_stats = {
            "total": total_licenses,
            "sold": total_licenses,
            "pending": 0
        }
        
        statistics = {
            "total_users": total_users,
            "total_products": total_products,
            "total_licenses": total_licenses,
            "total_orders": total_orders,
            "licenses": licenses_stats,
            "payments": {
                "total_revenue": total_revenue,
                "by_type": payments_by_type
            },
            "products_by_type": products_by_type
        }
        
        print(f"Statistics calculated successfully: {statistics}")
        return statistics
        
    except Exception as e:
        print(f"Error in debug statistics: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return {"error": str(e), "traceback": traceback.format_exc()} 

@app.get("/debug/user-details/{user_id}")
async def debug_user_details_simple(user_id: str):
    """Debug endpoint to get user details without authentication"""
    try:
        print(f"=== DEBUG USER DETAILS SIMPLE ===")
        print(f"User ID: {user_id}")
        
        # Verificar que el usuario existe
        user = await user_crud.get(user_id)
        if not user:
            print(f"User not found: {user_id}")
            return {"error": "User not found", "user_id": user_id}
        
        print(f"User found: {user}")
        
        # Obtener licencias del usuario
        from app.crud.license import license_crud
        user_licenses = await license_crud.get_by_user(user_id)
        print(f"User licenses found: {len(user_licenses)}")
        
        # Preparar respuesta simple
        response = {
            "user": user,
            "licenses": user_licenses,
            "licenses_count": len(user_licenses),
            "total_spent": 0
        }
        
        print(f"Response: {response}")
        return response
        
    except Exception as e:
        print(f"Error in debug_user_details_simple: {e}")
        return {"error": str(e), "user_id": user_id}

@app.post("/debug/licenses/{license_id}/delete")
async def debug_delete_user_license(license_id: str):
    """Debug endpoint to delete a user license without authentication"""
    try:
        print(f"=== DEBUG DELETE USER LICENSE ===")
        print(f"License ID to delete: {license_id}")
        
        # Verificar que la licencia existe
        from app.crud.license import license_crud
        existing_license = await license_crud.get(license_id)
        if not existing_license:
            print(f"License not found: {license_id}")
            return {"error": "License not found", "license_id": license_id}
        
        print(f"License found: {existing_license}")
        
        # Eliminar la licencia
        success = await license_crud.delete(license_id)
        if not success:
            print(f"Failed to delete license")
            return {"error": "Failed to delete license", "license_id": license_id}
        
        print(f"License deleted successfully")
        return {"message": "License deleted successfully", "license_id": license_id}
        
    except Exception as e:
        print(f"Error deleting license: {e}")
        return {"error": str(e), "license_id": license_id} 

 