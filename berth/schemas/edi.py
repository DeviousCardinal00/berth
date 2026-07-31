"""EDI schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EdiDocumentCreate(BaseModel):
    doc_number: str
    doc_type: str = ""
    sender_id: str = ""
    receiver_id: str = ""
    raw_payload: str = ""
    status: str = "received"


class EdiDocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    doc_number: str
    doc_type: str
    sender_id: str
    receiver_id: str
    raw_payload: str
    status: str
    received_at: datetime
    processed_at: datetime | None
    error_message: str
    created_at: datetime
    updated_at: datetime


class EdiTransactionCreate(BaseModel):
    document_id: int
    transaction_set: str = ""
    payload: str = ""
    status: str = "pending"


class EdiTransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    transaction_set: str
    sequence: int
    payload: str
    status: str
