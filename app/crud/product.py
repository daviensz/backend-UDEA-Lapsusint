import boto3
from typing import List, Optional, Dict, Any
from app.db.dynamodb import dynamodb
from app.schemas.product import ProductCreate, ProductUpdate
import uuid
from datetime import datetime
from decimal import Decimal

class ProductCRUD:
    def __init__(self):
        self.table = None
    
    def _get_table(self):
        if self.table is None:
            # Inicializar DynamoDB si no está inicializado
            if dynamodb.resource is None:
                dynamodb.connect_to_dynamodb()
            self.table = dynamodb.resource.Table("Products")
        return self.table

    async def create(self, product_in: ProductCreate | dict) -> Dict[str, Any]:
        """Create a new product - SIMPLIFIED VERSION"""
        try:
            print(f"=== CREATE PRODUCT CRUD (SIMPLIFIED) ===")
            print(f"Input data: {product_in}")
            
            product_id = str(uuid.uuid4())
            now = datetime.utcnow().isoformat()
            
            # Handle both ProductCreate and dict inputs
            if isinstance(product_in, dict):
                product_data = {
                    "product_id": product_id,
                    "created_at": now,
                    "updated_at": now,
                    **product_in
                }
            else:
                product_data = {
                    "product_id": product_id,
                    "name": product_in.name,
                    "short_description": product_in.short_description,
                    "details": product_in.details,
                    "requirements": product_in.requirements,
                    "version": product_in.version,
                    "platform": product_in.platform,
                    "description": product_in.description,
                    "price": product_in.price,
                    "price_one_week": product_in.price_one_week,
                    "price_one_month": product_in.price_one_month,
                    "price_three_months": product_in.price_three_months,
                    "price_lifetime": product_in.price_lifetime,
                    "image": product_in.image,
                    "created_at": now,
                    "updated_at": now
                }
            
            # Asegurar que los campos requeridos estén presentes
            if "name" not in product_data or not product_data["name"]:
                raise ValueError("Product name is required")
            
            if "price" not in product_data or product_data["price"] is None:
                raise ValueError("Product price is required")
            
            # Asegurar que los precios sean Decimal (no float)
            try:
                product_data["price"] = Decimal(str(product_data["price"]))
                if "price_one_week" in product_data:
                    product_data["price_one_week"] = Decimal(str(product_data["price_one_week"]))
                if "price_one_month" in product_data:
                    product_data["price_one_month"] = Decimal(str(product_data["price_one_month"]))
                if "price_three_months" in product_data:
                    product_data["price_three_months"] = Decimal(str(product_data["price_three_months"]))
                if "price_lifetime" in product_data:
                    product_data["price_lifetime"] = Decimal(str(product_data["price_lifetime"]))
            except (ValueError, TypeError) as e:
                print(f"Error converting prices to Decimal: {e}")
                raise ValueError(f"Invalid price format: {e}")
            
            print(f"Final product data to save: {product_data}")
            
            # Guardar en DynamoDB
            self._get_table().put_item(Item=product_data)
            print(f"Product saved to DynamoDB successfully")
            
            return product_data
            
        except Exception as e:
            print(f"Error creating product: {e}")
            print(f"Error type: {type(e)}")
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            raise e

    async def get(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get a product by ID"""
        try:
            response = self._get_table().get_item(Key={"product_id": product_id})
            return response.get("Item")
        except Exception as e:
            print(f"Error getting product {product_id}: {e}")
            return None

    async def get_multi(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """Get multiple products with pagination"""
        try:
            scan_params = {"Limit": limit}
            
            # Solo agregar ExclusiveStartKey si skip > 0 y tenemos un valor válido
            if skip > 0:
                scan_params["ExclusiveStartKey"] = {"product_id": str(skip)}
            
            response = self._get_table().scan(**scan_params)
            products = response.get("Items", [])
            
            # Log para depuración
            print(f"Retrieved {len(products)} products from database")
            for product in products:
                print(f"Product: {product.get('name', 'Unknown')} - ID: {product.get('product_id', 'No ID')}")
                print(f"  Prices: base={product.get('price')}, week={product.get('price_one_week')}, month={product.get('price_one_month')}, 3months={product.get('price_three_months')}, lifetime={product.get('price_lifetime')}")
            
            return products
        except Exception as e:
            print(f"Error getting products: {e}")
            return []

    async def update(self, product_id: str, product_in: ProductUpdate | dict) -> Optional[Dict[str, Any]]:
        """Update a product"""
        try:
            print(f"=== UPDATE PRODUCT CRUD ===")
            print(f"Product ID: {product_id}")
            print(f"Update data: {product_in}")
            
            # Get current product
            current_product = await self.get(product_id)
            if not current_product:
                print(f"Product not found: {product_id}")
                return None
            
            print(f"Current product: {current_product}")
            
            # Prepare update data
            update_data = {}
            
            # Handle both ProductUpdate and dict inputs
            if isinstance(product_in, dict):
                update_data = {k: v for k, v in product_in.items() if v is not None and v != ""}
            else:
                for field, value in product_in.model_dump(exclude_unset=True).items():
                    if value is not None and value != "":
                        update_data[field] = value
            
            print(f"Filtered update data: {update_data}")
            
            # Asegurar que los precios sean Decimal (no float)
            for price_field in ["price", "price_one_week", "price_one_month", "price_three_months", "price_lifetime"]:
                if price_field in update_data:
                    try:
                        update_data[price_field] = Decimal(str(update_data[price_field])) if update_data[price_field] is not None else Decimal("0")
                    except (ValueError, TypeError):
                        update_data[price_field] = Decimal("0")
            
            # Si se actualiza el precio base, recalcular precios específicos si no se proporcionan
            if "price" in update_data and update_data["price"] > Decimal("0"):
                base_price = update_data["price"]
                if not update_data.get("price_one_week") or update_data.get("price_one_week") == Decimal("0"):
                    update_data["price_one_week"] = Decimal(str(base_price * Decimal("0.33")))
                if not update_data.get("price_one_month") or update_data.get("price_one_month") == Decimal("0"):
                    update_data["price_one_month"] = base_price
                if not update_data.get("price_three_months") or update_data.get("price_three_months") == Decimal("0"):
                    update_data["price_three_months"] = Decimal(str(base_price * Decimal("1.67")))
                if not update_data.get("price_lifetime") or update_data.get("price_lifetime") == Decimal("0"):
                    update_data["price_lifetime"] = Decimal(str(base_price * Decimal("2.5")))
            
            if update_data:
                update_data["updated_at"] = datetime.utcnow().isoformat()
                
                # Build update expression
                update_expression = "SET "
                expression_values = {}
                expression_names = {}
                
                for key, value in update_data.items():
                    update_expression += f"#{key} = :{key}, "
                    expression_values[f":{key}"] = value
                    expression_names[f"#{key}"] = key
                
                update_expression = update_expression.rstrip(", ")
                
                print(f"Update expression: {update_expression}")
                print(f"Expression values: {expression_values}")
                print(f"Expression names: {expression_names}")
                
                self._get_table().update_item(
                    Key={"product_id": product_id},
                    UpdateExpression=update_expression,
                    ExpressionAttributeValues=expression_values,
                    ExpressionAttributeNames=expression_names
                )
                
                print(f"Product updated successfully")
            else:
                print(f"No data to update")
            
            # Return updated product
            updated_product = await self.get(product_id)
            print(f"Updated product: {updated_product}")
            return updated_product
            
        except Exception as e:
            print(f"Error updating product {product_id}: {e}")
            raise e

    async def delete(self, product_id: str) -> bool:
        """Delete a product"""
        try:
            print(f"=== DELETE PRODUCT CRUD ===")
            print(f"Product ID: {product_id}")
            
            # Verificar que el producto existe antes de eliminarlo
            existing_product = await self.get(product_id)
            if not existing_product:
                print(f"Product not found for deletion: {product_id}")
                return False
            
            print(f"Product found, proceeding with deletion")
            
            self._get_table().delete_item(Key={"product_id": product_id})
            print(f"Product deleted successfully")
            return True
        except Exception as e:
            print(f"Error deleting product {product_id}: {e}")
            return False

product_crud = ProductCRUD() 