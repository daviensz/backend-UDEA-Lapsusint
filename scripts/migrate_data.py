#!/usr/bin/env python3
"""
Script para migrar datos del backend actual al nuevo backend de tu amigo
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import boto3
from datetime import datetime
from app.db.dynamodb import dynamodb
from app.core.utils import hash_password, generate_license_key, calculate_expiry_date
from app.models.user import UserRole

# Configuración de DynamoDB
dynamodb_client = boto3.client(
    'dynamodb', 
    region_name='us-east-1',
    endpoint_url='http://localhost:8002',
    aws_access_key_id='dummy',
    aws_secret_access_key='dummy'
)

async def migrate_users():
    """Migrar usuarios del backend actual al nuevo"""
    print("🔄 Migrando usuarios...")
    
    # Datos de ejemplo de usuarios (puedes agregar más)
    users_data = [
        {
            "username": "admin",
            "email": "admin@lapsusint.com",
            "password": "admin123",
            "role": UserRole.admin,
            "display_name": "Administrador",
            "is_active": True
        },
        {
            "username": "dev",
            "email": "dev@lapsusint.com", 
            "password": "dev123",
            "role": UserRole.dev,
            "display_name": "Desarrollador",
            "is_active": True
        },
        {
            "username": "user",
            "email": "user@lapsusint.com",
            "password": "user123", 
            "role": UserRole.user,
            "display_name": "Usuario Normal",
            "is_active": True
        }
    ]
    
    users_table = dynamodb.resource.Table("Users")
    
    for user_data in users_data:
        try:
            # Verificar si el usuario ya existe
            response = users_table.query(
                IndexName="username-index",
                KeyConditionExpression="username = :username",
                ExpressionAttributeValues={":username": user_data["username"]}
            )
            
            if not response.get("Items"):
                # Crear nuevo usuario
                user_id = str(uuid.uuid4())
                now = datetime.utcnow().isoformat()
                
                new_user = {
                    "user_id": user_id,
                    "username": user_data["username"],
                    "email": user_data["email"],
                    "hashed_password": hash_password(user_data["password"]),
                    "role": user_data["role"].value,
                    "display_name": user_data["display_name"],
                    "is_active": user_data["is_active"],
                    "create_at": now,
                    "update_at": now
                }
                
                users_table.put_item(Item=new_user)
                print(f"✅ Usuario creado: {user_data['username']}")
            else:
                print(f"⏭️  Usuario ya existe: {user_data['username']}")
                
        except Exception as e:
            print(f"❌ Error creando usuario {user_data['username']}: {e}")

async def migrate_products():
    """Migrar productos del backend actual al nuevo"""
    print("🔄 Migrando productos...")
    
    # Datos de ejemplo de productos (puedes agregar más)
    products_data = [
        {
            "name": "Counter-Strike 2 Cheat",
            "short_description": "Aimbot, ESP, Wallhack para CS2",
            "details": "Características avanzadas para Counter-Strike 2",
            "requirements": "Windows 10/11, 8GB RAM",
            "version": "2.1.0",
            "platform": "Windows",
            "description": "Cheat completo para CS2",
            "price": 5000,
            "price_one_week": 1500,
            "price_one_month": 5000,
            "price_three_months": 12000,
            "price_lifetime": 25000,
            "image": "/static/counter-strike.png"
        },
        {
            "name": "Fortnite Cheat",
            "short_description": "Aimbot y ESP para Fortnite",
            "details": "Funciones premium para Fortnite",
            "requirements": "Windows 10/11, 16GB RAM",
            "version": "1.8.5",
            "platform": "Windows",
            "description": "Cheat para Fortnite",
            "price": 4000,
            "price_one_week": 1200,
            "price_one_month": 4000,
            "price_three_months": 10000,
            "price_lifetime": 20000,
            "image": "/static/fortnite.png"
        }
    ]
    
    products_table = dynamodb.resource.Table("Products")
    
    for product_data in products_data:
        try:
            # Verificar si el producto ya existe por nombre
            response = products_table.scan(
                FilterExpression="#n = :name",
                ExpressionAttributeValues={":name": product_data["name"]},
                ExpressionAttributeNames={"#n": "name"}
            )
            
            if not response.get("Items"):
                # Crear nuevo producto
                product_id = str(uuid.uuid4())
                now = datetime.utcnow().isoformat()
                
                new_product = {
                    "product_id": product_id,
                    **product_data,
                    "created_at": now,
                    "updated_at": now
                }
                
                products_table.put_item(Item=new_product)
                print(f"✅ Producto creado: {product_data['name']}")
            else:
                print(f"⏭️  Producto ya existe: {product_data['name']}")
                
        except Exception as e:
            print(f"❌ Error creando producto {product_data['name']}: {e}")

async def migrate_licenses():
    """Migrar licencias del backend actual al nuevo"""
    print("🔄 Migrando licencias...")
    
    # Obtener usuarios y productos para crear licencias
    users_table = dynamodb.resource.Table("Users")
    products_table = dynamodb.resource.Table("Products")
    licenses_table = dynamodb.resource.Table("Licenses")
    
    # Obtener usuarios
    users_response = users_table.scan()
    users = users_response.get("Items", [])
    
    # Obtener productos
    products_response = products_table.scan()
    products = products_response.get("Items", [])
    
    if not users or not products:
        print("⚠️  No hay usuarios o productos para crear licencias")
        return
    
    # Crear algunas licencias de ejemplo
    license_types = ["one_week", "one_month", "three_months", "lifetime"]
    
    for i, user in enumerate(users[:2]):  # Solo para los primeros 2 usuarios
        for j, product in enumerate(products[:2]):  # Solo para los primeros 2 productos
            try:
                license_type = license_types[i % len(license_types)]
                expiry_date = calculate_expiry_date(license_type)
                
                license_data = {
                    "license_id": str(uuid.uuid4()),
                    "user_id": user["user_id"],
                    "product_id": product["product_id"],
                    "license_key": generate_license_key(),
                    "license_type": license_type,
                    "expiry_date": expiry_date.isoformat(),
                    "is_active": True,
                    "created_at": datetime.utcnow().isoformat(),
                    "updated_at": datetime.utcnow().isoformat()
                }
                
                licenses_table.put_item(Item=license_data)
                print(f"✅ Licencia creada para {user['username']} - {product['name']}")
                
            except Exception as e:
                print(f"❌ Error creando licencia: {e}")

async def main():
    """Función principal de migración"""
    print("🚀 Iniciando migración de datos...")
    
    # Conectar a DynamoDB
    dynamodb.connect_to_dynamodb()
    dynamodb.create_tables()
    
    # Migrar datos
    await migrate_users()
    await migrate_products()
    await migrate_licenses()
    
    print("✅ Migración completada!")

if __name__ == "__main__":
    import uuid
    asyncio.run(main()) 