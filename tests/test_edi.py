"""Tests for EDI domain."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, NotFoundError
from berth.schemas.edi import EdiDocumentCreate, EdiTransactionCreate
from berth.services import edi as svc


def test_create_document(db_session):
    doc = svc.create_document(
        db_session, EdiDocumentCreate(doc_number="EDI-1001", doc_type="ASN_856")
    )
    db_session.commit()
    assert doc.id is not None
    assert doc.doc_number == "EDI-1001"
    assert doc.status == "received"
    assert doc.doc_type == "ASN_856"


def test_duplicate_doc_number_conflict(db_session):
    svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-DUP"))
    db_session.commit()
    with pytest.raises(ConflictError):
        svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-DUP"))


def test_get_document_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.get_document(db_session, 9999)


def test_get_document_by_number(db_session):
    svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-NUM"))
    db_session.commit()
    found = svc.get_document_by_number(db_session, "EDI-NUM")
    assert found is not None
    assert found.doc_number == "EDI-NUM"


def test_mark_processed_sets_processed_at(db_session):
    doc = svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-PROC"))
    db_session.commit()
    svc.mark_processed(db_session, doc.id)
    db_session.commit()
    result = svc.get_document(db_session, doc.id)
    assert result.status == "processed"
    assert result.processed_at is not None


def test_mark_failed_sets_error(db_session):
    doc = svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-FAIL"))
    db_session.commit()
    svc.mark_failed(db_session, doc.id, "malformed segment ISA")
    db_session.commit()
    result = svc.get_document(db_session, doc.id)
    assert result.status == "failed"
    assert result.error_message == "malformed segment ISA"


def test_add_transaction_sequences(db_session):
    doc = svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-TXN"))
    db_session.commit()
    t1 = svc.add_transaction(
        db_session, EdiTransactionCreate(document_id=doc.id, transaction_set="ST")
    )
    t2 = svc.add_transaction(
        db_session, EdiTransactionCreate(document_id=doc.id, transaction_set="SE")
    )
    db_session.commit()
    assert t1.sequence == 1
    assert t2.sequence == 2


def test_add_transaction_requires_document(db_session):
    with pytest.raises(NotFoundError):
        svc.add_transaction(
            db_session, EdiTransactionCreate(document_id=9999, transaction_set="ST")
        )


def test_counts_by_status(db_session):
    svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-S1"))
    svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-S2"))
    db_session.commit()
    by_status = svc.document_counts_by_status(db_session)
    assert by_status["received"] == 2


def test_documents_by_type(db_session):
    svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-T1", doc_type="ASN_856"))
    svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-T2", doc_type="ASN_856"))
    svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-T3", doc_type="PO_850"))
    db_session.commit()
    by_type = svc.documents_by_type(db_session)
    assert by_type["ASN_856"] == 2
    assert by_type["PO_850"] == 1


def test_list_documents_filters(db_session):
    svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-L1", doc_type="ASN_856"))
    svc.create_document(db_session, EdiDocumentCreate(doc_number="EDI-L2", doc_type="PO_850"))
    db_session.commit()
    asns = svc.list_documents(db_session, doc_type="ASN_856")
    assert len(asns) == 1
    assert asns[0].doc_number == "EDI-L1"
