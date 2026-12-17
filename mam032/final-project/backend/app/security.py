"""Salted PBKDF2 passwords and signed, expiring bearer sessions."""

import base64
import hashlib
import hmac
import secrets
import time

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import User, UserRole

_PBKDF2_ROUNDS = 600_000
_ALGORITHM = "HS256"

bearer_scheme = HTTPBearer(auto_error=False)


# --------------------------------------------------------------------------- #
# passwords
# --------------------------------------------------------------------------- #
def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _b64d(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _PBKDF2_ROUNDS)
    return f"pbkdf2_sha256${_PBKDF2_ROUNDS}${_b64e(salt)}${_b64e(digest)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, rounds, salt_b64, digest_b64 = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), _b64d(salt_b64), int(rounds)
        )
        return hmac.compare_digest(digest, _b64d(digest_b64))
    except Exception:  # noqa: BLE001
        return False


# --------------------------------------------------------------------------- #
# tokens
# --------------------------------------------------------------------------- #
def create_access_token(user: User) -> str:
    now = int(time.time())
    return jwt.encode(
        {"sub": str(user.id), "iat": now, "exp": now + settings.TOKEN_EXPIRE_MINUTES * 60},
        settings.SECRET_KEY,
        algorithm=_ALGORITHM,
    )


def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[_ALGORITHM],
            options={"require": ["sub", "iat", "exp"]},
        )
        if not 0 < int(payload["sub"]) <= 2147483647:
            raise ValueError("Invalid user ID")
        return payload
    except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired session. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


# --------------------------------------------------------------------------- #
# dependencies
# --------------------------------------------------------------------------- #
def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_token(credentials.credentials)
    user = db.query(User).filter(User.id == int(payload.get("sub", 0))).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Account no longer exists"
        )
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.admin.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access only",
        )
    return user


def require_staff(user: User = Depends(get_current_user)) -> User:
    if user.role not in (UserRole.admin.value, UserRole.staff.value):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Maintenance staff access only",
        )
    return user


def is_admin(user: User) -> bool:
    return user.role == UserRole.admin.value


def can_manage(user: User) -> bool:
    return user.role in (UserRole.admin.value, UserRole.staff.value)
