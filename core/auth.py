"""Shared authentication utilities — bcrypt hashing and JWT tokens."""
import logging
from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt

from core.config import settings

logger = logging.getLogger(__name__)
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Hash a plain text password with bcrypt."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    """Verify a plain text password against a bcrypt hash."""
    return bcrypt.checkpw(password.encode(), hashed.encode())


def hash_pin(pin: str) -> str:
    """Hash a PIN with bcrypt."""
    return hash_password(pin)


def verify_pin(pin: str, hashed: str) -> bool:
    """Verify a PIN against a bcrypt hash."""
    return verify_password(pin, hashed)


def create_jwt(data: dict, expire_hours: int | None = None) -> str:
    """Create a signed JWT token."""
    payload = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(
        hours=expire_hours or settings.session_expire_hours
    )
    payload["exp"] = expire
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def verify_jwt(token: str) -> dict | None:
    """Verify and decode a JWT token. Returns payload or None."""
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except JWTError as e:
        logger.warning("JWT verification failed: %s", e)
        return None
