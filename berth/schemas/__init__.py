"""Pydantic schemas, grouped by domain."""

from berth.schemas.apikey import APIKeyCreate, APIKeyRead
from berth.schemas.appointment import (
    AppointmentCreate,
    AppointmentRead,
    AppointmentStatusRead,
    AppointmentUpdate,
)
from berth.schemas.carrier import CarrierContactRead, CarrierCreate, CarrierRead, CarrierUpdate
from berth.schemas.dock import DockAssignmentRuleRead, DockCreate, DockRead, DockUpdate
from berth.schemas.user import RoleCreate, RoleRead, UserCreate, UserRead
from berth.schemas.yard import YardBayRead, YardCreate, YardRead

__all__ = [
    "APIKeyCreate",
    "APIKeyRead",
    "AppointmentCreate",
    "AppointmentRead",
    "AppointmentStatusRead",
    "AppointmentUpdate",
    "CarrierContactRead",
    "CarrierCreate",
    "CarrierRead",
    "CarrierUpdate",
    "DockAssignmentRuleRead",
    "DockCreate",
    "DockRead",
    "DockUpdate",
    "RoleCreate",
    "RoleRead",
    "UserCreate",
    "UserRead",
    "YardBayRead",
    "YardCreate",
    "YardRead",
]
