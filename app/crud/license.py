from typing import List, Optional
import boto3
from boto3.dynamodb.conditions import Key
import uuid
from datetime import datetime
from app.models.license import License
from app.schemas.license import LicenseCreate, LicenseUpdate
from app.core.config import settings

class LicenseCRUD:
    def __init__(self):
        if settings.ENV == "development" and settings.DYNAMODB_ENDPOINT_URL:
            # Use local DynamoDB for development
            self.dynamodb = boto3.resource(
                'dynamodb', 
                region_name=settings.DYNAMODB_REGION,
                endpoint_url=settings.DYNAMODB_ENDPOINT_URL,
                aws_access_key_id='dummy',
                aws_secret_access_key='dummy'
            )
        else:
            # Use AWS DynamoDB for production
            self.dynamodb = boto3.resource('dynamodb', region_name=settings.DYNAMODB_REGION)
        
        self.table = self.dynamodb.Table(settings.DYNAMODB_TABLE)

    async def create(self, license_in: LicenseCreate) -> dict:
        license_id = str(uuid.uuid4())
        license_data = license_in.model_dump()
        license_data["license_id"] = license_id
        license_data["create_at"] = datetime.utcnow().isoformat()
        license_data["update_at"] = datetime.utcnow().isoformat()

        # Convertir todos los float a Decimal (incluyendo listas)
        from decimal import Decimal
        for key, value in license_data.items():
            if isinstance(value, float):
                license_data[key] = Decimal(str(value))
            elif isinstance(value, list):
                # Si la lista contiene floats, convertirlos
                license_data[key] = [Decimal(str(v)) if isinstance(v, float) else v for v in value]

        self.table.put_item(Item=license_data)
        return license_data

    async def create_user_license(self, license_data: dict) -> dict:
        """Create a user license with simple dict data"""
        license_id = str(uuid.uuid4())
        license_data["license_id"] = license_id
        license_data["create_at"] = datetime.utcnow().isoformat()
        license_data["update_at"] = datetime.utcnow().isoformat()

        # Convertir todos los float a Decimal
        from decimal import Decimal
        for key, value in license_data.items():
            if isinstance(value, float):
                license_data[key] = Decimal(str(value))

        self.table.put_item(Item=license_data)
        return license_data

    async def update_user_license(self, license_id: str, update_data: dict) -> Optional[dict]:
        """Update a user license with simple dict data"""
        update_data["update_at"] = datetime.utcnow().isoformat()
        
        # Convertir todos los float a Decimal
        from decimal import Decimal
        for key, value in update_data.items():
            if isinstance(value, float):
                update_data[key] = Decimal(str(value))
        
        update_expression = "SET "
        expression_attribute_values = {}
        expression_attribute_names = {}
        
        for key, value in update_data.items():
            if key != "license_id":
                update_expression += f"#{key} = :{key}, "
                expression_attribute_values[f":{key}"] = value
                expression_attribute_names[f"#{key}"] = key
        
        update_expression = update_expression.rstrip(", ")
        
        try:
            response = self.table.update_item(
                Key={"license_id": license_id},
                UpdateExpression=update_expression,
                ExpressionAttributeValues=expression_attribute_values,
                ExpressionAttributeNames=expression_attribute_names,
                ReturnValues="ALL_NEW"
            )
            return response.get("Attributes")
        except Exception as e:
            print(f"Error updating user license: {e}")
            return None

    async def get(self, license_id: str) -> Optional[dict]:
        print(f"Buscando licencia con ID: {license_id}")
        print(f"Tipo de license_id: {type(license_id)}")
        response = self.table.get_item(Key={"license_id": license_id})
        print(f"Respuesta de DynamoDB: {response}")
        item = response.get("Item")
        print(f"Item encontrado: {item}")
        return item

    async def get_multi(self, skip: int = 0, limit: int = 10) -> List[dict]:
        response = self.table.scan(Limit=limit)
        items = response.get("Items", [])
        return items[skip:skip+limit]

    async def update(self, license_id: str, license_in: LicenseUpdate) -> Optional[dict]:
        print(f"Actualizando licencia con ID: {license_id}")
        update_data = license_in.model_dump(exclude_unset=True)
        print(f"Datos de actualización originales: {update_data}")
        update_data["update_at"] = datetime.utcnow().isoformat()
        
        # Convertir todos los float a Decimal
        from decimal import Decimal
        for key, value in update_data.items():
            if isinstance(value, float):
                update_data[key] = Decimal(str(value))
                print(f"{key} convertido a Decimal: {update_data[key]}")
        print(f"Datos de actualización finales: {update_data}")
        
        update_expression = "SET "
        expression_attribute_values = {}
        expression_attribute_names = {}
        
        for key, value in update_data.items():
            if key != "license_id":
                update_expression += f"#{key} = :{key}, "
                expression_attribute_values[f":{key}"] = value
                expression_attribute_names[f"#{key}"] = key
        
        update_expression = update_expression.rstrip(", ")
        print(f"Update expression: {update_expression}")
        print(f"Expression attribute values: {expression_attribute_values}")
        print(f"Expression attribute names: {expression_attribute_names}")
        
        try:
            response = self.table.update_item(
                Key={"license_id": license_id},
                UpdateExpression=update_expression,
                ExpressionAttributeValues=expression_attribute_values,
                ExpressionAttributeNames=expression_attribute_names,
                ReturnValues="ALL_NEW"
            )
            print(f"Respuesta de update_item: {response}")
            return response.get("Attributes")
        except Exception as e:
            print(f"Error updating license: {e}")
            print(f"Tipo de error: {type(e)}")
            return None

    async def delete(self, license_id: str) -> bool:
        try:
            self.table.delete_item(Key={"license_id": license_id})
            return True
        except Exception as e:
            print(f"Error deleting license: {e}")
            return False

    async def get_by_key(self, license_key: str) -> Optional[dict]:
        """Get a license by its license key"""
        try:
            # Buscar por license_key usando scan (ya que license_key no es la clave primaria)
            response = self.table.scan(
                FilterExpression="license_key = :license_key",
                ExpressionAttributeValues={":license_key": license_key}
            )
            items = response.get("Items", [])
            return items[0] if items else None
        except Exception as e:
            print(f"Error getting license by key: {e}")
            return None

    async def get_by_user(self, user_id: str) -> List[dict]:
        """Get all licenses for a specific user"""
        try:
            print(f"=== GET BY USER ===")
            print(f"Buscando licencias para user_id: {user_id}")
            print(f"Tipo de user_id: {type(user_id)}")
            
            response = self.table.scan(
                FilterExpression="user_id = :user_id",
                ExpressionAttributeValues={":user_id": user_id}
            )
            
            items = response.get("Items", [])
            print(f"Licencias encontradas: {len(items)}")
            
            if items:
                print(f"Primera licencia: {items[0]}")
            
            return items
        except Exception as e:
            print(f"❌ Error getting licenses for user: {e}")
            return []

license_crud = LicenseCRUD() 