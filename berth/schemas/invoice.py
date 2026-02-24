"""Invoice schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class InvoiceLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    description: str
    quantity: int
    unit_price_minor: int
    amount_minor: int


class InvoiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    invoice_number: str
    carrier_id: int
    status: str
    currency: str
    subtotal_minor: int
    tax_minor: int
    total_minor: int
    issued_at: datetime | None
    due_at: datetime | None
    paid_at: datetime | None
    created_at: datetime
    lines: list[InvoiceLineRead] = []


class InvoiceCreate(BaseModel):
    carrier_id: int
    currency: str = "USD"


class InvoiceLineCreate(BaseModel):
    description: str
    quantity: int
    unit_price_minor: int


class CreditNoteCreate(BaseModel):
    invoice_id: int | None = None
    carrier_id: int
    amount_minor: int
    reason: str = ""


class CreditNoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    credit_number: str
    invoice_id: int | None
    carrier_id: int
    amount_minor: int
    reason: str
    status: str
    created_at: datetime
