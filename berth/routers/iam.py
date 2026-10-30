"""User, role, and API key API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.apikey import APIKeyCreate, APIKeyCreated, APIKeyRead
from berth.schemas.user import RoleCreate, RoleRead, UserCreate, UserRead
from berth.services import apikey as apikey_svc
from berth.services import user as user_svc

router = APIRouter(tags=["iam"])


@router.get("/roles", response_model=list[RoleRead])
def list_roles(db: Session = Depends(get_db)):
    return [RoleRead.from_role(r) for r in user_svc.list_roles(db)]


@router.post("/roles", response_model=RoleRead, status_code=status.HTTP_201_CREATED)
def create_role(data: RoleCreate, db: Session = Depends(get_db)):
    role = user_svc.create_role(
        db, name=data.name, description=data.description, permissions=data.permissions
    )
    db.commit()
    return RoleRead.from_role(role)


@router.get("/users", response_model=list[UserRead])
def list_users(db: Session = Depends(get_db)):
    return user_svc.list_users(db)


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(data: UserCreate, db: Session = Depends(get_db)):
    user = user_svc.create_user(
        db,
        username=data.username,
        password=data.password,
        email=data.email,
        display_name=data.display_name,
        role_id=data.role_id,
        active=data.active,
    )
    db.commit()
    return user


@router.get("/users/{user_id}", response_model=UserRead)
def get_user(user_id: int, db: Session = Depends(get_db)):
    return user_svc.get_user(db, user_id)


@router.post("/api-keys", response_model=APIKeyCreated, status_code=status.HTTP_201_CREATED)
def create_api_key(data: APIKeyCreate, db: Session = Depends(get_db)):
    key, raw = apikey_svc.create_key(
        db, user_id=data.user_id, label=data.label, expires_at=data.expires_at
    )
    db.commit()
    return APIKeyCreated(id=key.id, label=key.label, key_prefix=key.key_prefix, api_key=raw)


@router.get("/api-keys", response_model=list[APIKeyRead])
def list_api_keys(user_id: int | None = None, db: Session = Depends(get_db)):
    return apikey_svc.list_keys(db, user_id=user_id)


@router.post("/api-keys/{key_id}/revoke", response_model=APIKeyRead)
def revoke_api_key(key_id: int, db: Session = Depends(get_db)):
    key = apikey_svc.revoke_key(db, key_id)
    db.commit()
    return key
