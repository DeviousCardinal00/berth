"""EDI entities: inbound/outbound documents and their transaction sets.

An ``EdiDocument`` is a single EDI interchange (e.g. ASN 856, PO 850, or
invoice 810) received from or sent to a trading partner. Each document is
broken down into one or more ``EdiTransaction`` records capturing individual
transaction sets with their sequence order and payload.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class EdiDocument(Base):
    __tablename__ = "edi_documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    doc_number: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    doc_type: Mapped[str] = mapped_column(String(20), default="")
    sender_id: Mapped[str] = mapped_column(String(80), default="")
    receiver_id: Mapped[str] = mapped_column(String(80), default="")
    raw_payload: Mapped[str] = mapped_column(String(20000), default="")
    status: Mapped[str] = mapped_column(String(20), default="received")
    received_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    processed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    error_message: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )

    transactions: Mapped[list[EdiTransaction]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class EdiTransaction(Base):
    """A single transaction set within an EDI document."""

    __tablename__ = "edi_transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("edi_documents.id"), nullable=False
    )
    transaction_set: Mapped[str] = mapped_column(String(40), default="")
    sequence: Mapped[int] = mapped_column(default=0)
    payload: Mapped[str] = mapped_column(String(20000), default="")
    status: Mapped[str] = mapped_column(String(20), default="pending")

    document: Mapped[EdiDocument] = relationship(back_populates="transactions")
