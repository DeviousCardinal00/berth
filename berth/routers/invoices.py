"""Invoice and credit note API routes."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.invoice import (
    CreditNoteCreate,
    CreditNoteRead,
    InvoiceCreate,
    InvoiceLineCreate,
    InvoiceLineRead,
    InvoiceRead,
)
from berth.services import invoice as svc

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.get("", response_model=list[InvoiceRead])
def list_invoices(
    carrier_id: int | None = None, invoice_status: str | None = None, db: Session = Depends(get_db)
):
    return svc.list_invoices(db, carrier_id=carrier_id, status=invoice_status)


@router.get("/{invoice_id}", response_model=InvoiceRead)
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    return svc.get_invoice(db, invoice_id)


@router.post("", response_model=InvoiceRead, status_code=status.HTTP_201_CREATED)
def create_invoice(data: InvoiceCreate, db: Session = Depends(get_db)):
    invoice = svc.create_invoice(db, carrier_id=data.carrier_id, currency=data.currency)
    db.commit()
    return invoice


@router.post(
    "/{invoice_id}/lines", response_model=InvoiceLineRead, status_code=status.HTTP_201_CREATED
)
def add_line(invoice_id: int, data: InvoiceLineCreate, db: Session = Depends(get_db)):
    line = svc.add_line(
        db,
        invoice_id,
        description=data.description,
        quantity=data.quantity,
        unit_price_minor=data.unit_price_minor,
    )
    db.commit()
    return line


@router.post("/{invoice_id}/surcharge/{surcharge_id}", response_model=InvoiceRead)
def apply_surcharge(invoice_id: int, surcharge_id: int, db: Session = Depends(get_db)):
    invoice = svc.apply_surcharge(db, invoice_id, surcharge_id)
    db.commit()
    return invoice


@router.post("/{invoice_id}/issue", response_model=InvoiceRead)
def issue(invoice_id: int, due_at: datetime | None = None, db: Session = Depends(get_db)):
    invoice = svc.issue_invoice(db, invoice_id, due_at=due_at)
    db.commit()
    return invoice


@router.post("/{invoice_id}/pay", response_model=InvoiceRead)
def pay(invoice_id: int, db: Session = Depends(get_db)):
    invoice = svc.record_payment(db, invoice_id)
    db.commit()
    return invoice


@router.post("/{invoice_id}/pay-partial", response_model=InvoiceRead)
def pay_partial(invoice_id: int, amount_minor: int, db: Session = Depends(get_db)):
    invoice = svc.record_partial_payment(db, invoice_id, amount_minor)
    db.commit()
    return invoice


@router.post("/{invoice_id}/void", response_model=InvoiceRead)
def void(invoice_id: int, db: Session = Depends(get_db)):
    invoice = svc.void_invoice(db, invoice_id)
    db.commit()
    return invoice


@router.post("/{invoice_id}/overdue", response_model=InvoiceRead)
def overdue(invoice_id: int, db: Session = Depends(get_db)):
    invoice = svc.mark_overdue(db, invoice_id)
    db.commit()
    return invoice


@router.post(
    "/from-detention/{carrier_id}", response_model=InvoiceRead, status_code=status.HTTP_201_CREATED
)
def invoice_detention(carrier_id: int, db: Session = Depends(get_db)):
    invoice = svc.invoice_detention(db, carrier_id)
    db.commit()
    return invoice


@router.post("/credit-notes", response_model=CreditNoteRead, status_code=status.HTTP_201_CREATED)
def create_credit_note(data: CreditNoteCreate, db: Session = Depends(get_db)):
    note = svc.create_credit_note(
        db,
        invoice_id=data.invoice_id,
        carrier_id=data.carrier_id,
        amount_minor=data.amount_minor,
        reason=data.reason,
    )
    db.commit()
    return note


@router.get("/credit-notes/list", response_model=list[CreditNoteRead])
def list_credit_notes(carrier_id: int | None = None, db: Session = Depends(get_db)):
    return svc.list_credit_notes(db, carrier_id=carrier_id)
