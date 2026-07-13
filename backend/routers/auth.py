"""Milestone 5: JWT auth — register / login / me."""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.routers.deps import get_current_user
from backend.schemas.core import TokenOut, UserCreate, UserOut
from database.models import User
from database.session import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


def hash_password(password: str, salt: bytes | None = None) -> str:
    """PBKDF2-HMAC-SHA256 (stdlib — no extra deps, still a real KDF)."""
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return salt.hex() + "$" + digest.hex()


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split("$", 1)
    except ValueError:
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(),
                                    bytes.fromhex(salt_hex), 200_000)
    return hmac.compare_digest(candidate.hex(), digest_hex)


def make_token(user: User) -> str:
    from jose import jwt
    s = get_settings()
    exp = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=s.access_token_expire_minutes)
    return jwt.encode({"sub": str(user.id), "exp": exp}, s.secret_key, algorithm=s.algorithm)


@router.post("/register", response_model=UserOut, status_code=201)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    if len(payload.password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters")
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(409, "Email already registered")
    user = User(email=payload.email, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenOut)
def login(payload: UserCreate, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")
    try:
        return TokenOut(access_token=make_token(user))
    except ImportError:
        raise HTTPException(500, "python-jose not installed: pip install python-jose")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
