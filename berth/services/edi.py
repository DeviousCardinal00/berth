"""EDI service: business logic for EDI document and transaction processing."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError
from berth.models import AuditLog, EdiDocument, EdiTransaction
from berth.schemas.edi import EdiDocumentCreate, EdiTransactionCreate
from berth.timeutil import utcnow


def list_documents(
    db: Session,
    *,
    doc_type: str | None = None,
    status: str | None = None,
) -> list[EdiDocument]:
    stmt = select(EdiDocument).order_by(EdiDocument.received_at.desc())
    if doc_type:
        stmt = stmt.where(EdiDocument.doc_type == doc_type)
    if status:
        stmt = stmt.where(EdiDocument.status == status)
    return list(db.scalars(stmt))


def get_document(db: Session, document_id: int) -> EdiDocument:
    document = db.get(EdiDocument, document_id)
    if document is None:
        raise NotFoundError(f"EDI document {document_id} not found")
    return document


def get_document_by_number(db: Session, doc_number: str) -> EdiDocument | None:
    return db.scalar(
        select(EdiDocument).where(EdiDocument.doc_number == doc_number)
    )


def create_document(
    db: Session, data: EdiDocumentCreate, *, user_id: int | None = None
) -> EdiDocument:
    if get_document_by_number(db, data.doc_number) is not None:
        raise ConflictError(f"EDI document {data.doc_number} already exists")
    document = EdiDocument(
        doc_number=data.doc_number,
        doc_type=data.doc_type,
        sender_id=data.sender_id,
        receiver_id=data.receiver_id,
        raw_payload=data.raw_payload,
        status=data.status,
    )
    db.add(document)
    db.flush()
    _audit(db, "create", "edi_document", document.id, user_id, {"doc_number": document.doc_number})
    return document


def mark_processed(
    db: Session, document_id: int, *, user_id: int | None = None
) -> EdiDocument:
    document = get_document(db, document_id)
    document.status = "processed"
    document.processed_at = utcnow()
    _audit(db, "mark_processed", "edi_document", document.id, user_id, {"status": "processed"})
    return document


def mark_failed(
    db: Session, document_id: int, error: str, *, user_id: int | None = None
) -> EdiDocument:
    document = get_document(db, document_id)
    document.status = "failed"
    document.error_message = error
    _audit(db, "mark_failed", "edi_document", document.id, user_id, {"error": error})
    return document


def add_transaction(
    db: Session, data: EdiTransactionCreate, *, user_id: int | None = None
) -> EdiTransaction:
    document = get_document(db, data.document_id)
    max_seq = db.scalar(
        select(func.max(EdiTransaction.sequence)).where(
            EdiTransaction.document_id == document.id
        )
    )
    sequence = (max_seq or 0) + 1
    transaction = EdiTransaction(
        document_id=document.id,
        transaction_set=data.transaction_set,
        sequence=sequence,
        payload=data.payload,
        status=data.status,
    )
    db.add(transaction)
    db.flush()
    _audit(
        db,
        "add_transaction",
        "edi_document",
        document.id,
        user_id,
        {"transaction_set": data.transaction_set, "sequence": sequence},
    )
    return transaction


def document_counts_by_status(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(EdiDocument.status, func.count()).group_by(EdiDocument.status)
    ).all()
    return {status: count for status, count in rows}


def documents_by_type(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(EdiDocument.doc_type, func.count()).group_by(EdiDocument.doc_type)
    ).all()
    return {doc_type: count for doc_type, count in rows}


def _audit(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: int,
    user_id: int | None,
    changes: dict,
) -> None:
    log = AuditLog(
        entity_type=entity_type, entity_id=entity_id, action=action, user_id=user_id
    )
    log.set_changes(changes)
    db.add(log)
