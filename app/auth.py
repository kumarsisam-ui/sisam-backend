# app/auth.py

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .database import get_db
from . import models
import hashlib

"""
DEV-FRIENDLY AUTH FOR SISAM

- "Token" is just the username (string).
- Backend will NEVER return 401 because of auth.
- If a username from the token doesn't exist, we create the user on the fly.
"""

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/users/login")


# ---------------- PASSWORD HELPERS ---------------- #

def hash_password(password: str) -> str:
    """Return a SHA256 hash of the password (for storing only)."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Compare plain password with hashed password."""
    return hash_password(plain_password) == hashed_password


# ---------------- TOKEN + USER HELPERS ---------------- #

def create_access_token(username: str) -> str:
    """
    Very simple "token": just the username itself.
    """
    return username


def get_username_from_token(token: str) -> str:
    """
    Helper kept for backwards compatibility with older code.

    In this dev setup, the token *is* the username, so we simply return it.
    If you later switch to JWTs, decode the username here.
    """
    return token


def get_or_create_user(username: str, db: Session) -> models.User:
    """
    Ensure a user with this username exists.
    If not, create it with a dummy password.
    """
    user = db.query(models.User).filter(models.User.username == username).first()
    if not user:
        user = models.User(
            username=username,
            email=f"{username}@sisam.local",
            password_hash=hash_password("devpassword"),
            full_name=username,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def verify_token(token: str, db: Session) -> models.User:
    """
    Given a token (username), always return a valid User.
    Auto-creates the user if missing.
    """
    username = get_username_from_token(token)
    return get_or_create_user(username, db)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> models.User:
    """
    FastAPI dependency used by protected endpoints.
    NEVER raises 401 – always returns a User object.
    """
    return verify_token(token, db)
