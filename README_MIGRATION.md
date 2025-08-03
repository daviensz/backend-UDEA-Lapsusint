# 🚀 Migración al Backend de tu Amigo

Este documento explica cómo hemos migrado tu backend actual al backend de tu amigo que está diseñado específicamente para AWS.

## 📋 Lo que se ha migrado

### ✅ **Estructura del Backend de tu Amigo**
- **Arquitectura modular** (api/, models/, schemas/, crud/, db/)
- **DynamoDB nativo** con configuración profesional
- **Sistema de roles** (admin, dev, user) ya implementado
- **Configuración por entorno** (development/production)

### ✅ **Funcionalidades de tu Backend Actual**
- **Modelos completos**: Product, Order, PaymentMethod, License
- **CRUD operations** para todas las entidades
- **Sistema de autenticación** con roles
- **Utilidades importantes** (generación de licencias, hash de passwords, etc.)

### ✅ **Nuevas Tablas DynamoDB**
- `Users` - Usuarios con roles
- `Products` - Productos de la tienda
- `Orders` - Pedidos de usuarios
- `PaymentMethods` - Métodos de pago
- `Licenses` - Licencias de productos

## 🛠️ Cómo usar el nuevo backend

### 1. **Instalar dependencias**
```bash
cd lapsusint-store-backend-main
pip install -r requirements.txt
```

### 2. **Configurar variables de entorno**
Crea un archivo `.env` en la raíz del proyecto:
```env
ENV=development
DYNAMODB_REGION=us-east-1
DYNAMODB_TABLE=Licenses
DYNAMODB_ENDPOINT_URL=http://localhost:8000  # Para desarrollo local
SECRET_KEY=tu_secret_key_aqui
AWS_ACCESS_KEY_ID=tu_access_key
AWS_SECRET_ACCESS_KEY=tu_secret_key
AWS_S3_BUCKET=lapsusint-static-files
```

### 3. **Ejecutar migración de datos**
```bash
python scripts/migrate_data.py
```

### 4. **Iniciar el servidor**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 📚 Endpoints disponibles

### **Autenticación**
- `POST /auth/login` - Login de usuarios
- `POST /auth/register` - Registro de usuarios

### **Usuarios**
- `GET /users/` - Listar usuarios (admin/dev)
- `POST /users/` - Crear usuario
- `GET /users/{user_id}` - Obtener usuario
- `PUT /users/{user_id}` - Actualizar usuario
- `DELETE /users/{user_id}` - Eliminar usuario

### **Productos**
- `GET /products/` - Listar productos
- `POST /products/` - Crear producto (admin/dev)
- `GET /products/{product_id}` - Obtener producto
- `PUT /products/{product_id}` - Actualizar producto (admin/dev)
- `DELETE /products/{product_id}` - Eliminar producto (admin/dev)

### **Licencias**
- `GET /licenses/` - Listar licencias
- `POST /licenses/` - Crear licencia
- `GET /licenses/{license_id}` - Obtener licencia
- `PUT /licenses/{license_id}` - Actualizar licencia
- `DELETE /licenses/{license_id}` - Eliminar licencia

## 🔧 Características importantes

### **Sistema de Roles**
- **admin**: Acceso completo a todas las funciones
- **dev**: Puede crear/editar productos y ver estadísticas
- **user**: Usuario normal, puede comprar y gestionar sus licencias

### **Gestión de Archivos**
- **S3 Integration**: Las imágenes se suben automáticamente a S3
- **URLs públicas**: Las imágenes son accesibles públicamente

### **Seguridad**
- **Password hashing**: SHA-256 para las contraseñas
- **JWT tokens**: Autenticación basada en tokens
- **Role-based access**: Control de acceso basado en roles

## 🚀 Próximos pasos

### **Para completar la migración:**

1. **Crear routers para Orders y PaymentMethods**
2. **Implementar endpoints de checkout**
3. **Migrar el frontend** para usar los nuevos endpoints
4. **Configurar AWS** para producción

### **Para desplegar en AWS:**

1. **Configurar credenciales AWS** reales
2. **Crear tablas DynamoDB** en AWS
3. **Configurar S3 bucket** para archivos
4. **Desplegar en EC2/Lambda/Elastic Beanstalk**

## 📝 Notas importantes

- **Datos migrados**: El script `migrate_data.py` crea usuarios y productos de ejemplo
- **Compatibilidad**: Los endpoints mantienen la misma estructura que tu backend original
- **Escalabilidad**: El nuevo backend está diseñado para escalar en AWS
- **Mantenimiento**: La arquitectura modular facilita el mantenimiento

¿Necesitas ayuda con algún paso específico de la migración? 