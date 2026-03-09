"""User, role schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RoleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = ""
    permissions: list[str] = []


class RoleRead(BaseModel):
    id: int
    name: str
    description: str
    permissions: list[str]

    @classmethod
    def from_role(cls, role) -> RoleRead:
        return cls(
            id=role.id,
            name=role.name,
            description=role.description,
            permissions=role.permissions,
        )


class UserCreate(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    email: str = ""
    display_name: str = ""
    password: str = ""
    role_id: int | None = None
    active: bool = True


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    display_name: str
    role_id: int | None
    active: bool
    last_login_at: datetime | None
    created_at: datetime
