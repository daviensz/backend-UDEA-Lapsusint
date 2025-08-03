import boto3
from typing import List, Optional, Dict, Any
from app.db.dynamodb import dynamodb
from app.schemas.payment_method import PaymentMethodCreate, PaymentMethodUpdate
import uuid
from datetime import datetime

class PaymentMethodCRUD:
    def __init__(self):
        self.table = None
    
    def _get_table(self):
        if self.table is None:
            # Inicializar DynamoDB si no está inicializado
            if dynamodb.resource is None:
                dynamodb.connect_to_dynamodb()
            self.table = dynamodb.resource.Table("PaymentMethods")
        return self.table

    async def create(self, payment_method_in: PaymentMethodCreate) -> Dict[str, Any]:
        """Create a new payment method"""
        payment_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        
        payment_data = {
            "payment_id": payment_id,
            "user_id": payment_method_in.user_id,
            "method_type": payment_method_in.method_type,
            "card_number": payment_method_in.card_number,
            "card_holder": payment_method_in.card_holder,
            "expiry_date": payment_method_in.expiry_date,
            "cvv": payment_method_in.cvv,
            "paypal_email": payment_method_in.paypal_email,
            "is_default": payment_method_in.is_default,
            "created_at": now,
            "updated_at": now
        }
        
        # If this is the first payment method or marked as default, update others
        if payment_method_in.is_default:
            await self._unset_default_for_user(payment_method_in.user_id)
        
        self._get_table().put_item(Item=payment_data)
        return payment_data

    async def get(self, payment_id: str) -> Optional[Dict[str, Any]]:
        """Get a payment method by ID"""
        try:
            response = self._get_table().get_item(Key={"payment_id": payment_id})
            return response.get("Item")
        except Exception as e:
            print(f"Error getting payment method {payment_id}: {e}")
            return None

    async def get_by_user(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all payment methods for a user"""
        try:
            response = self._get_table().query(
                IndexName="user_id-index",
                KeyConditionExpression="user_id = :user_id",
                ExpressionAttributeValues={":user_id": user_id}
            )
            return response.get("Items", [])
        except Exception as e:
            print(f"Error getting payment methods for user {user_id}: {e}")
            return []

    async def get_default_for_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get the default payment method for a user"""
        try:
            response = self._get_table().query(
                IndexName="user_id-index",
                KeyConditionExpression="user_id = :user_id",
                FilterExpression="is_default = :is_default",
                ExpressionAttributeValues={
                    ":user_id": user_id,
                    ":is_default": True
                }
            )
            items = response.get("Items", [])
            return items[0] if items else None
        except Exception as e:
            print(f"Error getting default payment method for user {user_id}: {e}")
            return None

    async def get_multi(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """Get multiple payment methods with pagination"""
        try:
            response = self._get_table().scan(
                Limit=limit,
                ExclusiveStartKey={"payment_id": str(skip)} if skip > 0 else None
            )
            return response.get("Items", [])
        except Exception as e:
            print(f"Error getting payment methods: {e}")
            return []

    async def update(self, payment_id: str, payment_method_in: PaymentMethodUpdate) -> Optional[Dict[str, Any]]:
        """Update a payment method"""
        try:
            # Get current payment method
            current_payment = await self.get(payment_id)
            if not current_payment:
                return None
            
            # Prepare update data
            update_data = {}
            for field, value in payment_method_in.model_dump(exclude_unset=True).items():
                if value is not None:
                    update_data[field] = value
            
            if update_data:
                update_data["updated_at"] = datetime.utcnow().isoformat()
                
                # If setting as default, unset others
                if update_data.get("is_default"):
                    await self._unset_default_for_user(current_payment["user_id"])
                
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
                    Key={"payment_id": payment_id},
                    UpdateExpression=update_expression,
                    ExpressionAttributeValues=expression_values,
                    ExpressionAttributeNames=expression_names
                )
            
            # Return updated payment method
            return await self.get(payment_id)
        except Exception as e:
            print(f"Error updating payment method {payment_id}: {e}")
            return None

    async def delete(self, payment_id: str) -> bool:
        """Delete a payment method"""
        try:
            self._get_table().delete_item(Key={"payment_id": payment_id})
            return True
        except Exception as e:
            print(f"Error deleting payment method {payment_id}: {e}")
            return False

    async def _unset_default_for_user(self, user_id: str):
        """Unset default flag for all payment methods of a user"""
        try:
            payment_methods = await self.get_by_user(user_id)
            for payment in payment_methods:
                if payment.get("is_default"):
                    self._get_table().update_item(
                        Key={"payment_id": payment["payment_id"]},
                        UpdateExpression="SET is_default = :is_default, updated_at = :updated_at",
                        ExpressionAttributeValues={
                            ":is_default": False,
                            ":updated_at": datetime.utcnow().isoformat()
                        }
                    )
        except Exception as e:
            print(f"Error unsetting default payment methods for user {user_id}: {e}")

payment_method_crud = PaymentMethodCRUD() 