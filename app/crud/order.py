import boto3
from typing import List, Optional, Dict, Any
from app.db.dynamodb import dynamodb
from app.schemas.order import OrderCreate, OrderUpdate
from app.models.order import OrderStatus
import uuid
from datetime import datetime
from decimal import Decimal

class OrderCRUD:
    def __init__(self):
        self.table = None
    
    def _get_table(self):
        if self.table is None:
            # Inicializar DynamoDB si no está inicializado
            if dynamodb.resource is None:
                dynamodb.connect_to_dynamodb()
            self.table = dynamodb.resource.Table("Orders")
        return self.table

    async def create(self, order_data: dict) -> Dict[str, Any]:
        """Create a new order"""
        try:
            print(f"=== CREATE ORDER CRUD ===")
            print(f"Input order data: {order_data}")
            
            order_id = str(uuid.uuid4())
            now = datetime.utcnow().isoformat()
            
            # Asegurarse de que los campos requeridos existan
            order_data["order_id"] = order_id
            order_data["created_at"] = now
            order_data["updated_at"] = now
            
            # Valores por defecto si faltan
            order_data.setdefault("status", "pending")
            
            # Convertir todos los float a Decimal (incluyendo listas)
            for key, value in order_data.items():
                if isinstance(value, float):
                    order_data[key] = Decimal(str(value))
                elif isinstance(value, list):
                    order_data[key] = [Decimal(str(v)) if isinstance(v, float) else v for v in value]
            
            print(f"Final order data: {order_data}")
            
            self._get_table().put_item(Item=order_data)
            print(f"Order saved to DynamoDB successfully")
            
            return order_data
        except Exception as e:
            print(f"Error creating order: {e}")
            raise e

    async def get(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Get an order by ID"""
        try:
            response = self._get_table().get_item(Key={"order_id": order_id})
            return response.get("Item")
        except Exception as e:
            print(f"Error getting order {order_id}: {e}")
            return None

    async def get_by_user(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all orders for a user"""
        try:
            response = self._get_table().query(
                IndexName="user_id-index",
                KeyConditionExpression="user_id = :user_id",
                ExpressionAttributeValues={":user_id": user_id}
            )
            return response.get("Items", [])
        except Exception as e:
            print(f"Error getting orders for user {user_id}: {e}")
            return []

    async def get_multi(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """Get multiple orders with pagination"""
        try:
            response = self._get_table().scan(
                Limit=limit,
                ExclusiveStartKey={"order_id": str(skip)} if skip > 0 else None
            )
            return response.get("Items", [])
        except Exception as e:
            print(f"Error getting orders: {e}")
            return []

    async def update(self, order_id: str, order_in: OrderUpdate) -> Optional[Dict[str, Any]]:
        """Update an order"""
        try:
            # Get current order
            current_order = await self.get(order_id)
            if not current_order:
                return None
            
            # Prepare update data
            update_data = {}
            for field, value in order_in.model_dump(exclude_unset=True).items():
                if value is not None:
                    if field == "status" and isinstance(value, OrderStatus):
                        update_data[field] = value.value
                    else:
                        update_data[field] = value
            
            if update_data:
                update_data["updated_at"] = datetime.utcnow().isoformat()
                
                # If status is completed, set completed_at
                if update_data.get("status") == OrderStatus.completed.value:
                    update_data["completed_at"] = datetime.utcnow().isoformat()
                
                # Build update expression
                update_expression = "SET "
                expression_values = {}
                expression_names = {}
                
                for key, value in update_data.items():
                    update_expression += f"#{key} = :{key}, "
                    expression_values[f":{key}"] = value
                    expression_names[f"#{key}"] = key
                
                update_expression = update_expression.rstrip(", ")
                
                self._get_table().update_item(
                    Key={"order_id": order_id},
                    UpdateExpression=update_expression,
                    ExpressionAttributeValues=expression_values,
                    ExpressionAttributeNames=expression_names
                )
            
            # Return updated order
            return await self.get(order_id)
        except Exception as e:
            print(f"Error updating order {order_id}: {e}")
            return None

    async def delete(self, order_id: str) -> bool:
        """Delete an order"""
        try:
            self._get_table().delete_item(Key={"order_id": order_id})
            return True
        except Exception as e:
            print(f"Error deleting order {order_id}: {e}")
            return False

order_crud = OrderCRUD() 