"""Invoices, invoice lines, and credit notes."""

from __future__ import annotations

from decimal import Decimal
from itertools import count

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import BusinessRuleError, NotFoundError, ValidationError
from berth.models import CreditNote, DetentionRecord, Invoice, InvoiceLine, InvoiceStatus
from berth.timeutil import utcnow

_invoice_counter = count(500001)
_credit_counter = count(900001)


def _next_invoice() -> str:
    return f"INV-{next(_invoice_counter)}"


def _next_credit() -> str:
    return f"CN-{next(_credit_counter)}"


def list_invoices(
    db: Session, *, carrier_id: int | None = None, status: str | None = None
) -> list[Invoice]:
    stmt = select(Invoice).order_by(Invoice.created_at)
    if carrier_id is not None:
        stmt = stmt.where(Invoice.carrier_id == carrier_id)
    if status is not None:
        stmt = stmt.where(Invoice.status == status)
    return list(db.scalars(stmt))


def get_invoice(db: Session, invoice_id: int) -> Invoice:
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise NotFoundError(f"Invoice {invoice_id} not found")
    return invoice


def get_invoice_by_number(db: Session, number: str) -> Invoice | None:
    return db.scalar(select(Invoice).where(Invoice.invoice_number == number))


def create_invoice(db: Session, *, carrier_id: int, currency: str = "USD") -> Invoice:
    invoice = Invoice(
        invoice_number=_next_invoice(),
        carrier_id=carrier_id,
        currency=currency.upper(),
        status=InvoiceStatus.DRAFT.value,
    )
    db.add(invoice)
    db.flush()
    return invoice


def add_line(
    db: Session,
    invoice_id: int,
    *,
    description: str,
    quantity: int,
    unit_price_minor: int,
) -> InvoiceLine:
    invoice = get_invoice(db, invoice_id)
    if invoice.status != InvoiceStatus.DRAFT.value:
        raise BusinessRuleError(f"Cannot add lines to invoice in status {invoice.status}")
    if quantity <= 0:
        raise ValidationError("quantity must be positive")
    if unit_price_minor < 0:
        raise ValidationError("unit_price_minor must be non-negative")
    line = InvoiceLine(
        invoice_id=invoice.id,
        description=description,
        quantity=quantity,
        unit_price_minor=unit_price_minor,
        amount_minor=quantity * unit_price_minor,
    )
    db.add(line)
    db.flush()
    _recalculate(invoice)
    return line


def invoice_detention(db: Session, carrier_id: int) -> Invoice:
    """Create an invoice from all uninvoiced detention/demurrage records."""
    records = db.scalars(
        select(DetentionRecord).where(
            DetentionRecord.carrier_id == carrier_id,
            DetentionRecord.invoiced.is_(False),
        )
    ).all()
    if not records:
        raise BusinessRuleError("No uninvoiced detention records for this carrier")
    invoice = create_invoice(db, carrier_id=carrier_id)
    for record in records:
        line = InvoiceLine(
            invoice_id=invoice.id,
            description=f"{record.kind.title()} for appointment {record.appointment_id}",
            quantity=record.billable_minutes or 1,
            unit_price_minor=record.rate_per_minute_minor or record.amount_minor,
            amount_minor=record.amount_minor,
        )
        db.add(line)
        record.invoiced = True
        record.invoice_id = invoice.id
    db.flush()
    _recalculate(invoice)
    return invoice


def apply_surcharge(db: Session, invoice_id: int, surcharge_id: int) -> Invoice:
    from berth.models import Surcharge

    invoice = get_invoice(db, invoice_id)
    if invoice.status != InvoiceStatus.DRAFT.value:
        raise BusinessRuleError("Cannot apply surcharges to a non-draft invoice")
    surcharge = db.get(Surcharge, surcharge_id)
    if surcharge is None:
        raise NotFoundError(f"Surcharge {surcharge_id} not found")
    from berth.services.rate import apply_surcharge as compute

    amount = compute(surcharge, invoice.subtotal_minor)
    line = InvoiceLine(
        invoice_id=invoice.id,
        description=f"Surcharge: {surcharge.name}",
        quantity=1,
        unit_price_minor=amount,
        amount_minor=amount,
    )
    db.add(line)
    db.flush()
    _recalculate(invoice)
    return invoice


def issue_invoice(db: Session, invoice_id: int, *, due_at=None) -> Invoice:
    invoice = get_invoice(db, invoice_id)
    if invoice.status != InvoiceStatus.DRAFT.value:
        raise BusinessRuleError(f"Cannot issue invoice in status {invoice.status}")
    invoice.status = InvoiceStatus.ISSUED.value
    invoice.issued_at = utcnow()
    invoice.due_at = due_at
    return invoice


def record_payment(db: Session, invoice_id: int, *, paid_at=None) -> Invoice:
    invoice = get_invoice(db, invoice_id)
    if invoice.status not in {InvoiceStatus.ISSUED.value, InvoiceStatus.OVERDUE.value}:
        raise BusinessRuleError(f"Cannot pay invoice in status {invoice.status}")
    invoice.status = InvoiceStatus.PAID.value
    invoice.paid_at = paid_at or utcnow()
    invoice.amount_paid_minor = invoice.total_minor
    return invoice


def record_partial_payment(
    db: Session, invoice_id: int, amount_minor: int, *, paid_at=None
) -> Invoice:
    """Record a partial payment toward the invoice total."""
    invoice = get_invoice(db, invoice_id)
    if invoice.status not in {InvoiceStatus.ISSUED.value, InvoiceStatus.OVERDUE.value}:
        raise BusinessRuleError(f"Cannot pay invoice in status {invoice.status}")
    if amount_minor <= 0:
        raise ValidationError("payment amount must be positive")
    if invoice.amount_paid_minor + amount_minor > invoice.total_minor:
        raise BusinessRuleError("Payment exceeds invoice balance")
    invoice.amount_paid_minor += amount_minor
    if invoice.amount_paid_minor >= invoice.total_minor:
        invoice.status = InvoiceStatus.PAID.value
        invoice.paid_at = paid_at or utcnow()
    return invoice


def outstanding_balance(invoice: Invoice) -> int:
    """Remaining balance due on an invoice."""
    return max(0, invoice.total_minor - invoice.amount_paid_minor)


def invoice_history(db: Session, carrier_id: int) -> list[Invoice]:
    """Chronological list of invoices for a carrier."""
    stmt = select(Invoice).where(Invoice.carrier_id == carrier_id).order_by(Invoice.created_at)
    return list(db.scalars(stmt))


def total_outstanding(db: Session, carrier_id: int) -> int:
    """Total outstanding balance across a carrier's unpaid invoices."""
    invoices = list_invoices(
        db,
        carrier_id=carrier_id,
        status=None,
    )
    unpaid = [
        inv
        for inv in invoices
        if inv.status in {InvoiceStatus.ISSUED.value, InvoiceStatus.OVERDUE.value}
    ]
    return sum(outstanding_balance(inv) for inv in unpaid)


def count_by_status(db: Session) -> dict[str, int]:
    """Count invoices grouped by status."""
    from sqlalchemy import func

    rows = db.execute(select(Invoice.status, func.count()).group_by(Invoice.status)).all()
    return {status: count for status, count in rows}


def void_invoice(db: Session, invoice_id: int) -> Invoice:
    invoice = get_invoice(db, invoice_id)
    if invoice.status == InvoiceStatus.PAID.value:
        raise BusinessRuleError("Cannot void a paid invoice; issue a credit note")
    invoice.status = InvoiceStatus.VOID.value
    return invoice


def mark_overdue(db: Session, invoice_id: int) -> Invoice:
    invoice = get_invoice(db, invoice_id)
    if invoice.status != InvoiceStatus.ISSUED.value:
        raise BusinessRuleError("Only issued invoices can be marked overdue")
    invoice.status = InvoiceStatus.OVERDUE.value
    return invoice


def create_credit_note(
    db: Session,
    *,
    invoice_id: int | None,
    carrier_id: int,
    amount_minor: int,
    reason: str = "",
) -> CreditNote:
    if amount_minor <= 0:
        raise ValidationError("amount_minor must be positive")
    note = CreditNote(
        credit_number=_next_credit(),
        invoice_id=invoice_id,
        carrier_id=carrier_id,
        amount_minor=amount_minor,
        reason=reason,
    )
    db.add(note)
    db.flush()
    return note


def list_credit_notes(db: Session, *, carrier_id: int | None = None) -> list[CreditNote]:
    stmt = select(CreditNote).order_by(CreditNote.created_at)
    if carrier_id is not None:
        stmt = stmt.where(CreditNote.carrier_id == carrier_id)
    return list(db.scalars(stmt))


def _recalculate(invoice: Invoice) -> None:
    lines = list(invoice.lines)
    subtotal = sum(line.amount_minor for line in lines)
    invoice.subtotal_minor = subtotal
    invoice.tax_minor = 0
    invoice.total_minor = subtotal


def set_tax(invoice: Invoice, rate_percentage: Decimal) -> Invoice:
    """Apply a tax percentage to the invoice subtotal."""
    if rate_percentage < 0:
        raise ValidationError("tax rate must be non-negative")
    invoice.tax_minor = int(Decimal(invoice.subtotal_minor) * rate_percentage / Decimal(100))
    invoice.total_minor = invoice.subtotal_minor + invoice.tax_minor
    return invoice


def apply_credit_to_invoice(db: Session, credit_id: int, invoice_id: int) -> Invoice:
    """Apply an open credit note to reduce an invoice balance."""
    credit = db.get(CreditNote, credit_id)
    if credit is None:
        raise NotFoundError(f"Credit note {credit_id} not found")
    if credit.status == "applied":
        raise BusinessRuleError("Credit note already applied")
    invoice = get_invoice(db, invoice_id)
    credit.invoice_id = invoice.id
    credit.status = "applied"
    invoice.total_minor = max(0, invoice.total_minor - credit.amount_minor)
    return invoice


def credit_note_balance(db: Session, carrier_id: int) -> int:
    """Total open (unapplied) credit note value for a carrier."""
    notes = list_credit_notes(db, carrier_id=carrier_id)
    return sum(n.amount_minor for n in notes if n.status == "open")


def remove_line(db: Session, invoice_id: int, line_id: int) -> Invoice:
    """Remove an invoice line and recalculate totals."""
    invoice = get_invoice(db, invoice_id)
    if invoice.status != InvoiceStatus.DRAFT.value:
        raise BusinessRuleError("Cannot remove lines from a non-draft invoice")
    line = db.get(InvoiceLine, line_id)
    if line is None or line.invoice_id != invoice.id:
        raise NotFoundError(f"Line {line_id} not found on invoice {invoice_id}")
    db.delete(line)
    db.flush()
    _recalculate(invoice)
    return invoice


def line_count(invoice: Invoice) -> int:
    """Number of lines on an invoice."""
    return len(list(invoice.lines))
