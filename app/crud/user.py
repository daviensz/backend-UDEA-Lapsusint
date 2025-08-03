from typing import List, Optional
import boto3
from boto3.dynamodb.conditions import Key
import uuid
from datetime import datetime
from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserUpdate
from app.core.config import settings
from app.core.security import get_password_hash, verify_password

class UserCRUD:
    def __init__(self):
        print("Initializing UserCRUD...")
        if settings.ENV == "development" and settings.DYNAMODB_ENDPOINT_URL:
            # Use local DynamoDB for development
            print(f"Using local DynamoDB: {settings.DYNAMODB_ENDPOINT_URL}")
            self.dynamodb = boto3.resource(
                'dynamodb', 
                region_name=settings.DYNAMODB_REGION,
                endpoint_url=settings.DYNAMODB_ENDPOINT_URL,
                aws_access_key_id='dummy',
                aws_secret_access_key='dummy'
            )
        else:
            # Use AWS DynamoDB for production
            print("Using AWS DynamoDB")
            self.dynamodb = boto3.resource('dynamodb', region_name=settings.DYNAMODB_REGION)
        
        self.table = self.dynamodb.Table("Users")
        print(f"Using table: {self.table.name}")
        
        # Verificar que la tabla existe
        try:
            self.table.load()
            print("Users table exists and is accessible")
        except Exception as e:
            print(f"Error accessing Users table: {e}")
            print("Table might not exist, will be created on startup")

    async def create(self, user_in: UserCreate) -> dict:
        user_id = str(uuid.uuid4())
        user_data = user_in.model_dump(exclude={"password"})
        user_data["user_id"] = user_id
        user_data["hashed_password"] = get_password_hash(user_in.password)
        user_data["create_at"] = datetime.utcnow().isoformat()
        user_data["update_at"] = datetime.utcnow().isoformat()
        
        self.table.put_item(Item=user_data)
        return user_data

    async def get(self, user_id: str) -> Optional[dict]:
        try:
            print(f"Getting user with user_id: {user_id}")
            response = self.table.get_item(Key={"user_id": user_id})
            item = response.get("Item")
            print(f"User found: {item is not None}")
            return item
        except Exception as e:
            print(f"Error getting user {user_id}: {e}")
            return None

    async def get_by_email(self, email: str) -> Optional[dict]:
        try:
            response = self.table.scan(
                FilterExpression=Key("email").eq(email)
            )
            items = response.get("Items", [])
            return items[0] if items else None
        except Exception as e:
            print(f"Error getting user by email {email}: {e}")
            return None

    async def get_by_username(self, username: str) -> Optional[dict]:
        try:
            print(f"Searching for user with username: {username}")
            response = self.table.scan(
                FilterExpression=Key("username").eq(username)
            )
            items = response.get("Items", [])
            print(f"Found {len(items)} users with username: {username}")
            result = items[0] if items else None
            if result:
                print(f"User found: {result['username']} (ID: {result['user_id']})")
            else:
                print(f"No user found with username: {username}")
            return result
        except Exception as e:
            print(f"Error getting user by username {username}: {e}")
            return None

    async def get_multi(self, skip: int = 0, limit: int = 10) -> List[dict]:
        try:
            print(f"Getting users with skip={skip}, limit={limit}")
            response = self.table.scan(Limit=limit)
            items = response.get("Items", [])
            print(f"Found {len(items)} users in total")
            result = items[skip:skip+limit]
            print(f"Returning {len(result)} users after skip/limit")
            return result
        except Exception as e:
            print(f"Error in get_multi: {e}")
            return []

    async def update(self, user_id: str, user_in: UserUpdate) -> Optional[dict]:
        update_data = user_in.model_dump(exclude_unset=True)
        update_data["update_at"] = datetime.utcnow().isoformat()
        
        update_expression = "SET "
        expression_attribute_values = {}
        expression_attribute_names = {}
        
        for key, value in update_data.items():
            if key != "user_id":
                update_expression += f"#{key} = :{key}, "
                expression_attribute_values[f":{key}"] = value
                expression_attribute_names[f"#{key}"] = key
        
        update_expression = update_expression.rstrip(", ")
        
        try:
            response = self.table.update_item(
                Key={"user_id": user_id},
                UpdateExpression=update_expression,
                ExpressionAttributeValues=expression_attribute_values,
                ExpressionAttributeNames=expression_attribute_names,
                ReturnValues="ALL_NEW"
            )
            return response.get("Attributes")
        except Exception as e:
            print(f"Error updating user: {e}")
            return None

    async def delete(self, user_id: str) -> bool:
        try:
            print(f"=== DELETE USER ===")
            print(f"Deleting user with ID: {user_id}")
            
            # Verificar que el usuario existe antes de eliminarlo
            existing_user = await self.get(user_id)
            if not existing_user:
                print(f"❌ User not found: {user_id}")
                return False
            
            print(f"✅ User found: {existing_user.get('username', 'Unknown')}")
            
            # Eliminar el usuario
            self.table.delete_item(Key={"user_id": user_id})
            print(f"✅ User deleted successfully from DynamoDB")
            
            return True
        except Exception as e:
            print(f"❌ Error deleting user: {e}")
            return False

    async def authenticate(self, username: str, password: str) -> Optional[dict]:
        print(f"Authenticating user by username: {username}")
        user = await self.get_by_username(username)
        print(f"User found by username: {user is not None}")
        if not user:
            return None
        print(f"Verifying password for user: {username}")
        if not verify_password(password, user["hashed_password"]):
            print(f"Password verification failed for user: {username}")
            return None
        print(f"Authentication successful for user: {username}")
        return user

    async def authenticate_by_email(self, email: str, password: str) -> Optional[dict]:
        print(f"Authenticating user by email: {email}")
        user = await self.get_by_email(email)
        print(f"User found by email: {user is not None}")
        if not user:
            return None
        print(f"Verifying password for user: {email}")
        if not verify_password(password, user["hashed_password"]):
            print(f"Password verification failed for user: {email}")
            return None
        print(f"Authentication successful for user: {email}")
        return user

user_crud = UserCRUD() 