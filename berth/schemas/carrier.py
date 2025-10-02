"""Carrier schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CarrierContactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: str
    role: str


class CarrierContactCreate(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    role: str = ""


class CarrierCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    scac: str = Field(pattern=r"^[A-Za-z0-9]{2,4}$")
    contact_email: str = ""
    contact_phone: str = ""
    address_line1: str = ""
    address_city: str = ""
    address_state: str = ""
    address_postal: str = ""
    active: bool = True
    contacts: list[CarrierContactCreate] = []


class CarrierUpdate(BaseModel):
    name: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
    address_line1: str | None = None
    address_city: str | None = None
    address_state: str | None = None
    address_postal: str | None = None
    active: bool | None = None


class CarrierRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    scac: str
    contact_email: str
    contact_phone: str
    address_line1: str
    address_city: str
    address_state: str
    address_postal: str
    active: bool
    created_at: datetime
    updated_at: datetime
    contacts: list[CarrierContactRead] = []
