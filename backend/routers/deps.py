"""Shared router dependencies: current user (JWT optional in single-user mode)."""
from __future__ import annotations

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import get_settings
from database.models import User
from database.session import get_db

DEFAULT_EMAIL = "default@jobpilot.local"


def get_default_user(db: Session) -> User:
    user = db.scalar(select(User).where(User.email == DEFAULT_EMAIL))
    if user is None:
        user = User(email=DEFAULT_EMAIL, password_hash="", is_admin=True)
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """JWT if an Authorization header is present; otherwise the seeded
    single-user account. Keeps the app fully usable without login while making
    auth real when used."""
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth.removeprefix("Bearer ").strip()
        try:
            from jose import JWTError, jwt
            s = get_settings()
            payload = jwt.decode(token, s.secret_key, algorithms=[s.algorithm])
            user = db.get(User, int(payload.get("sub", 0)))
            if user is None:
                raise HTTPException(401, "Unknown user")
            return user
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(401, "Invalid token") from exc
    return get_default_user(db)
