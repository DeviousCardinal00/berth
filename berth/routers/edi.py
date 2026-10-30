"""EDI API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.edi import (
    EdiDocumentCreate,
    EdiDocumentRead,
    EdiTransactionCreate,
    EdiTransactionRead,
)
from berth.services import edi as svc

router = APIRouter(prefix="/edi", tags=["edi"])


@router.get("", response_model=list[EdiDocumentRead])
def list_documents(
    doc_type: str | None = Query(None, alias="doc_type"),
    status_: str | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    return svc.list_documents(db, doc_type=doc_type, status=status_)


@router.get("/counts")
def document_counts(db: Session = Depends(get_db)):
    return {
        "by_status": svc.document_counts_by_status(db),
        "by_type": svc.documents_by_type(db),
    }


@router.get("/{document_id}", response_model=EdiDocumentRead)
def get_document(document_id: int, db: Session = Depends(get_db)):
    return svc.get_document(db, document_id)


@router.post("", response_model=EdiDocumentRead, status_code=status.HTTP_201_CREATED)
def create_document(data: EdiDocumentCreate, db: Session = Depends(get_db)):
    document = svc.create_document(db, data)
    db.commit()
    return document


@router.post("/{document_id}/process", response_model=EdiDocumentRead)
def mark_processed(document_id: int, db: Session = Depends(get_db)):
    document = svc.mark_processed(db, document_id)
    db.commit()
    return document


@router.post("/{document_id}/fail", response_model=EdiDocumentRead)
def mark_failed(
    document_id: int, error: str = Query(..., alias="error"), db: Session = Depends(get_db)
):
    document = svc.mark_failed(db, document_id, error)
    db.commit()
    return document


@router.post(
    "/transactions", response_model=EdiTransactionRead, status_code=status.HTTP_201_CREATED
)
def add_transaction(data: EdiTransactionCreate, db: Session = Depends(get_db)):
    transaction = svc.add_transaction(db, data)
    db.commit()
    return transaction
