"""Users, roles, and authentication."""

from __future__ import annotations

import hashlib
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError, ValidationError
from berth.models import Role, User
from berth.timeutil import utcnow

DEFAULT_PERMISSIONS = {
    "admin": [
        "carriers:write",
        "docks:write",
        "appointments:write",
        "gate:write",
        "invoices:write",
        "rates:write",
        "users:write",
        "reports:read",
    ],
    "dispatcher": [
        "carriers:read",
        "appointments:write",
        "gate:write",
        "yards:read",
    ],
    "finance": ["invoices:write", "rates:read", "reports:read"],
    "warehouse": ["receiving:write", "shipping:write", "inventory:write"],
}


def list_roles(db: Session) -> list[Role]:
    return list(db.scalars(select(Role).order_by(Role.name)))


def get_role(db: Session, role_id: int) -> Role:
    role = db.get(Role, role_id)
    if role is None:
        raise NotFoundError(f"Role {role_id} not found")
    return role


def get_role_by_name(db: Session, name: str) -> Role | None:
    return db.scalar(select(Role).where(Role.name == name))


def create_role(
    db: Session, *, name: str, description: str = "", permissions: list[str] | None = None
) -> Role:
    if get_role_by_name(db, name) is not None:
        raise ConflictError(f"Role {name} already exists")
    role = Role(name=name, description=description)
    role.permissions = list(permissions or DEFAULT_PERMISSIONS.get(name, []))
    db.add(role)
    db.flush()
    return role


def list_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.username)))


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError(f"User {user_id} not found")
    return user


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username))


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.sha256(f"{salt}:{password}".encode()).hexdigest()
    return f"{salt}:{digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash or ":" not in stored_hash:
        return False
    salt, digest = stored_hash.split(":", 1)
    candidate = hashlib.sha256(f"{salt}:{password}".encode()).hexdigest()
    return secrets.compare_digest(candidate, digest)


def create_user(
    db: Session,
    *,
    username: str,
    password: str = "",
    email: str = "",
    display_name: str = "",
    role_id: int | None = None,
    active: bool = True,
) -> User:
    if get_user_by_username(db, username) is not None:
        raise ConflictError(f"Username {username} already exists")
    if role_id is not None:
        get_role(db, role_id)
    user = User(
        username=username,
        email=email,
        display_name=display_name,
        password_hash=hash_password(password) if password else "",
        role_id=role_id,
        active=active,
    )
    db.add(user)
    db.flush()
    return user


def set_password(db: Session, user_id: int, new_password: str) -> User:
    if not new_password:
        raise ValidationError("password must be non-empty")
    user = get_user(db, user_id)
    user.password_hash = hash_password(new_password)
    return user


def authenticate(db: Session, username: str, password: str) -> User:
    user = get_user_by_username(db, username)
    if user is None or not user.active:
        raise ValidationError("Invalid credentials")
    if user.password_hash and not verify_password(password, user.password_hash):
        raise ValidationError("Invalid credentials")
    if not user.password_hash and password:
        raise ValidationError("Invalid credentials")
    user.last_login_at = utcnow()
    return user


def user_has_permission(db: Session, user_id: int, permission: str) -> bool:
    user = get_user(db, user_id)
    return user.has_permission(permission)


def change_role(db: Session, user_id: int, role_id: int) -> User:
    """Assign a different role to a user."""
    user = get_user(db, user_id)
    get_role(db, role_id)
    user.role_id = role_id
    return user


def set_user_active(db: Session, user_id: int, active: bool) -> User:
    """Activate or deactivate a user account."""
    user = get_user(db, user_id)
    user.active = active
    return user


def list_active_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).where(User.active.is_(True)).order_by(User.username)))


def count_users(db: Session) -> int:
    from sqlalchemy import func

    return db.execute(select(func.count()).select_from(User)).scalar_one()


def user_permissions(db: Session, user_id: int) -> list[str]:
    """Return the effective permission list for a user."""
    user = get_user(db, user_id)
    if user.role is None:
        return []
    return list(user.role.permissions)
