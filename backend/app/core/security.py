"""
Security utilities for authentication and encryption
"""
from datetime import datetime, timedelta
from typing import Optional, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from cryptography.fernet import Fernet
import base64
import os
import logging

# Password hashing context (using pbkdf2_sha256 to avoid bcrypt initialization issues)
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# Encryption key for credentials (load from environment only)
def _get_encryption_key():
    """Get or generate encryption key"""
    key = os.getenv("ENCRYPTION_KEY")
    
    if not key:
        # Generate a new key for development
        key = Fernet.generate_key().decode()
        logger = logging.getLogger(__name__)
        logger.warning(f"No ENCRYPTION_KEY in environment, generated temporary key. Set ENCRYPTION_KEY in production!")
        return key
    
    # Check if key is valid format (32 bytes base64)
    try:
        # Test if key is valid
        test_fernet = Fernet(key.encode() if isinstance(key, str) else key)
        return key
    except (ValueError, Exception) as e:
        # Generate a new key if invalid
        key = Fernet.generate_key().decode()
        logger = logging.getLogger(__name__)
        logger.warning(f"Invalid ENCRYPTION_KEY format ({e}), generated temporary key. Set valid ENCRYPTION_KEY in production!")
        return key

ENCRYPTION_KEY = _get_encryption_key()
fernet = Fernet(ENCRYPTION_KEY.encode() if isinstance(ENCRYPTION_KEY, str) else ENCRYPTION_KEY)

# Import settings after encryption is initialized (avoid circular issues at module load)
from app.core.config import settings


# Password hashing functions
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password for storage"""
    return pwd_context.hash(password)


# JWT token functions
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def create_refresh_token(data: dict) -> str:
    """Create a JWT refresh token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[dict]:
    """Decode and verify a JWT token"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None


# Credential encryption functions
def encrypt_credential(value: str) -> str:
    """Encrypt a credential value (password, API key, etc.)"""
    if not value:
        return ""
    encrypted = fernet.encrypt(value.encode())
    return encrypted.decode()


def decrypt_credential(encrypted_value: str) -> str:
    """Decrypt a credential value"""
    if not encrypted_value:
        return ""
    try:
        decrypted = fernet.decrypt(encrypted_value.encode())
        return decrypted.decode()
    except Exception:
        return ""


def generate_encryption_key() -> str:
    """Generate a new encryption key"""
    return Fernet.generate_key().decode()
