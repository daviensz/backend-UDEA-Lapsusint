from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any
from app.api.deps import get_current_user
from app.schemas.user import User
from app.crud.user import user_crud
from app.crud.license import license_crud
from app.crud.product import product_crud
from app.crud.order import order_crud

router = APIRouter(prefix="/dev", tags=["development"])

@router.get("/users")
async def get_all_users_dev(current_user: User = Depends(get_current_user)):
    """Get all users (dev/admin only)"""
    if current_user.role.value not in ["admin", "dev"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo admins y devs pueden ver todos los usuarios"
        )
    
    users = await user_crud.get_multi()
    return users

@router.get("/statistics")
async def get_system_statistics(current_user: User = Depends(get_current_user)):
    """Get system statistics (dev/admin only)"""
    if current_user.role.value not in ["admin", "dev"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo admins y devs pueden ver estadísticas"
        )
    
    # Obtener estadísticas básicas
    users = await user_crud.get_multi()
    products = await product_crud.get_multi()
    licenses = await license_crud.get_multi()
    orders = await order_crud.get_multi()
    
    stats = {
        "total_users": len(users),
        "total_products": len(products),
        "total_licenses": len(licenses),
        "total_orders": len(orders),
        "active_licenses": len([l for l in licenses if l.get("is_active", False)]),
        "pending_orders": len([o for o in orders if o.get("status") == "pending"])
    }
    
    return stats

@router.get("/users/{user_id}/details")
async def get_user_details(
    user_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get detailed user information (dev/admin only)"""
    if current_user.role.value not in ["admin", "dev"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo admins y devs pueden ver detalles de usuarios"
        )
    
    user = await user_crud.get(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )
    
    # Obtener licencias del usuario
    user_licenses = await license_crud.get_by_user(user_id)
    user_orders = await order_crud.get_by_user(user_id)
    
    return {
        "user": user,
        "licenses": user_licenses,
        "orders": user_orders
    }

@router.delete("/users/{user_id}")
async def delete_user_dev(
    user_id: str,
    current_user: User = Depends(get_current_user)
):
    """Delete a user (dev/admin only)"""
    if current_user.role.value not in ["admin", "dev"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo admins y devs pueden eliminar usuarios"
        )
    
    success = await user_crud.delete(user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )
    
    return {"message": "Usuario eliminado exitosamente"}

@router.delete("/licenses/{license_id}")
async def delete_license_dev(
    license_id: str,
    current_user: User = Depends(get_current_user)
):
    """Delete a license (dev/admin only)"""
    if current_user.role.value not in ["admin", "dev"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo admins y devs pueden eliminar licencias"
        )
    
    success = await license_crud.delete(license_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Licencia no encontrada"
        )
    
    return {"message": "Licencia eliminada exitosamente"} 