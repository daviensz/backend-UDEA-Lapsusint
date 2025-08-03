import hashlib
import secrets
import string
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

def generate_license_key(license_type: str = "one_month") -> str:
    """
    Genera una clave de licencia con el formato específico:
    - 4 números + 22 caracteres
    - Incluye 'LAPSUSINT' mezclado con otros caracteres
    - Formato: XXXX-XXXX-XXXX-XXXX-XXXX-XXXX
    """
    # Caracteres disponibles
    chars = string.ascii_uppercase + string.digits
    
    # Crear la base con 'LAPSUSINT' mezclado
    lapsusint = "LAPSUSINT"
    remaining_chars = [c for c in chars if c not in lapsusint]
    
    # Generar 4 números al inicio
    numbers = ''.join(secrets.choice(string.digits) for _ in range(4))
    
    # Crear el resto de la key mezclando LAPSUSINT con otros caracteres
    key_parts = []
    
    # Primera parte: 4 caracteres
    part1 = ''.join(secrets.choice(lapsusint + ''.join(secrets.choice(remaining_chars) for _ in range(3))) for _ in range(4))
    key_parts.append(part1)
    
    # Segunda parte: 4 caracteres
    part2 = ''.join(secrets.choice(lapsusint + ''.join(secrets.choice(remaining_chars) for _ in range(3))) for _ in range(4))
    key_parts.append(part2)
    
    # Tercera parte: 4 caracteres
    part3 = ''.join(secrets.choice(lapsusint + ''.join(secrets.choice(remaining_chars) for _ in range(3))) for _ in range(4))
    key_parts.append(part3)
    
    # Cuarta parte: 4 caracteres
    part4 = ''.join(secrets.choice(lapsusint + ''.join(secrets.choice(remaining_chars) for _ in range(3))) for _ in range(4))
    key_parts.append(part4)
    
    # Quinta parte: 4 caracteres
    part5 = ''.join(secrets.choice(lapsusint + ''.join(secrets.choice(remaining_chars) for _ in range(3))) for _ in range(4))
    key_parts.append(part5)
    
    # Sexta parte: 2 caracteres
    part6 = ''.join(secrets.choice(lapsusint + ''.join(secrets.choice(remaining_chars) for _ in range(1))) for _ in range(2))
    key_parts.append(part6)
    
    # Combinar todo
    full_key = numbers + '-' + '-'.join(key_parts)
    
    return full_key

def hash_password(password: str) -> str:
    """Hash a password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return hash_password(password) == hashed_password

def calculate_expiry_date(license_type: str) -> datetime:
    """Calculate expiry date based on license type"""
    now = datetime.utcnow()
    
    if license_type == "one_week":
        return now + timedelta(weeks=1)
    elif license_type == "one_month":
        return now + timedelta(days=30)
    elif license_type == "three_months":
        return now + timedelta(days=90)
    elif license_type == "lifetime":
        return now + timedelta(days=36500)  # 100 years
    else:
        return now + timedelta(days=30)  # Default to one month

def is_license_expired(expiry_date: str) -> bool:
    """Check if a license is expired"""
    try:
        expiry = datetime.fromisoformat(expiry_date.replace('Z', '+00:00'))
        return datetime.utcnow() > expiry
    except:
        return True

def get_days_until_expiry(expiry_date: str) -> Optional[int]:
    """Get days until license expires"""
    try:
        expiry = datetime.fromisoformat(expiry_date.replace('Z', '+00:00'))
        delta = expiry - datetime.utcnow()
        return max(0, delta.days)
    except:
        return None 

def get_license_duration(license_type: str) -> Dict[str, Any]:
    """
    Obtiene la duración de la licencia según el tipo
    """
    durations = {
        "one_week": {"days": 7, "description": "1 semana"},
        "one_month": {"days": 30, "description": "1 mes"},
        "three_months": {"days": 90, "description": "3 meses"},
        "lifetime": {"days": None, "description": "De por vida"}
    }
    
    return durations.get(license_type, durations["one_month"]) 