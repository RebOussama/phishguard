"""API key authentication helpers."""

from __future__ import annotations

import hashlib
import os
from typing import Set

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from backend.db import crud
from backend.db.session import get_db

DEV_KEYS: Set[str] = {
    key.strip()
    for key in os.getenv("API_KEYS", "demo-key-123,dev-key-123").split(",")
    if key.strip()
}
ADMIN_KEYS: Set[str] = {
    key.strip()
    for key in os.getenv("ADMIN_KEYS", "admin-key-456").split(",")
    if key.strip()
}


def hash_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


async def verify_api_key(
    x_api_key: str = Header(default="demo-key-123", alias="x-api-key"),
    db: Session = Depends(get_db),
) -> str:
    if x_api_key in DEV_KEYS:
        return x_api_key

    key_obj = crud.get_api_key_by_hash(db, hash_key(x_api_key))
    if not key_obj:
        raise HTTPException(status_code=401, detail="Invalid or inactive API key")

    crud.touch_api_key(db, key_obj.id)
    return x_api_key


async def verify_admin_key(
    x_api_key: str = Header(default="admin-key-456", alias="x-api-key"),
    db: Session = Depends(get_db),
) -> str:
    if x_api_key in ADMIN_KEYS:
        return x_api_key

    key_obj = crud.get_api_key_by_hash(db, hash_key(x_api_key))
    if not key_obj or key_obj.role != "admin":
        raise HTTPException(status_code=403, detail="Admin privileges required")

    return x_api_key