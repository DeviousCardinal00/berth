"""Carrier service: business logic for carrier and contact management."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError
from berth.models import AuditLog, Carrier, CarrierContact
from berth.schemas.carrier import CarrierCreate, CarrierUpdate


def list_carriers(db: Session, *, active_only: bool = False) -> list[Carrier]:
    stmt = select(Carrier).order_by(Carrier.name)
    if active_only:
        stmt = stmt.where(Carrier.active.is_(True))
    return list(db.scalars(stmt))


def get_carrier(db: Session, carrier_id: int) -> Carrier:
    carrier = db.get(Carrier, carrier_id)
    if carrier is None:
        raise NotFoundError(f"Carrier {carrier_id} not found")
    return carrier


def get_carrier_by_scac(db: Session, scac: str) -> Carrier | None:
    return db.scalar(select(Carrier).where(Carrier.scac == scac.upper()))


def create_carrier(db: Session, data: CarrierCreate, *, user_id: int | None = None) -> Carrier:
    if get_carrier_by_scac(db, data.scac) is not None:
        raise ConflictError(f"SCAC {data.scac} already registered")
    carrier = Carrier(
        name=data.name,
        scac=data.scac.upper(),
        contact_email=data.contact_email,
        contact_phone=data.contact_phone,
        address_line1=data.address_line1,
        address_city=data.address_city,
        address_state=data.address_state,
        address_postal=data.address_postal,
        active=data.active,
    )
    for c in data.contacts:
        carrier.contacts.append(
            CarrierContact(name=c.name, email=c.email, phone=c.phone, role=c.role)
        )
    db.add(carrier)
    db.flush()
    _audit(db, "create", Carrier.__tablename__, carrier.id, user_id, {"scac": carrier.scac})
    return carrier


def update_carrier(
    db: Session, carrier_id: int, data: CarrierUpdate, *, user_id: int | None = None
) -> Carrier:
    carrier = get_carrier(db, carrier_id)
    changes: dict = {}
    for field in (
        "name",
        "contact_email",
        "contact_phone",
        "address_line1",
        "address_city",
        "address_state",
        "address_postal",
        "active",
    ):
        value = getattr(data, field)
        if value is not None:
            old = getattr(carrier, field)
            if value != old:
                setattr(carrier, field, value)
                changes[field] = {"from": old, "to": value}
    if changes:
        _audit(db, "update", Carrier.__tablename__, carrier.id, user_id, changes)
    return carrier


def set_carrier_active(
    db: Session, carrier_id: int, active: bool, *, user_id: int | None = None
) -> Carrier:
    carrier = get_carrier(db, carrier_id)
    carrier.active = active
    _audit(db, "set_active", Carrier.__tablename__, carrier.id, user_id, {"active": active})
    return carrier


def delete_carrier(db: Session, carrier_id: int, *, user_id: int | None = None) -> None:
    carrier = get_carrier(db, carrier_id)
    _audit(db, "delete", Carrier.__tablename__, carrier.id, user_id, {"scac": carrier.scac})
    db.delete(carrier)


def add_contact(
    db: Session,
    carrier_id: int,
    *,
    name: str,
    email: str,
    phone: str,
    role: str,
    user_id: int | None = None,
) -> CarrierContact:
    carrier = get_carrier(db, carrier_id)
    contact = CarrierContact(carrier_id=carrier.id, name=name, email=email, phone=phone, role=role)
    db.add(contact)
    db.flush()
    _audit(db, "add_contact", Carrier.__tablename__, carrier.id, user_id, {"contact": name})
    return contact


def remove_contact(
    db: Session, carrier_id: int, contact_id: int, *, user_id: int | None = None
) -> None:
    get_carrier(db, carrier_id)
    contact = db.get(CarrierContact, contact_id)
    if contact is None or contact.carrier_id != carrier_id:
        raise NotFoundError(f"Contact {contact_id} not found on carrier {carrier_id}")
    db.delete(contact)
    _audit(
        db, "remove_contact", Carrier.__tablename__, carrier_id, user_id, {"contact_id": contact_id}
    )


def _audit(
    db: Session, action: str, entity_type: str, entity_id: int, user_id: int | None, changes: dict
) -> None:
    log = AuditLog(entity_type=entity_type, entity_id=entity_id, action=action, user_id=user_id)
    log.set_changes(changes)
    db.add(log)


def search_carriers(db: Session, query: str) -> list[Carrier]:
    """Search carriers by name or SCAC prefix (case-insensitive)."""
    like = f"%{query.lower()}%"
    stmt = (
        select(Carrier)
        .where(Carrier.name.ilike(like) | Carrier.scac.ilike(like))
        .order_by(Carrier.name)
    )
    return list(db.scalars(stmt))


def carrier_summary(db: Session, carrier_id: int) -> dict:
    """Aggregate operational statistics for a carrier."""
    from sqlalchemy import func

    from berth.models import Appointment, Invoice

    carrier = get_carrier(db, carrier_id)
    appointment_count = db.execute(
        select(func.count()).where(Appointment.carrier_id == carrier_id)
    ).scalar_one()
    invoice_total = db.execute(
        select(func.coalesce(func.sum(Invoice.total_minor), 0)).where(
            Invoice.carrier_id == carrier_id
        )
    ).scalar_one()
    return {
        "id": carrier.id,
        "name": carrier.name,
        "scac": carrier.scac,
        "active": carrier.active,
        "appointment_count": appointment_count,
        "invoice_total_minor": int(invoice_total),
    }


def count_active_carriers(db: Session) -> int:
    from sqlalchemy import func

    return db.execute(select(func.count()).where(Carrier.active.is_(True))).scalar_one()
