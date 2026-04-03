"""Tests for audit summary, notification delivery, and rate lookup helpers."""

from __future__ import annotations

import pytest

from berth.errors import NotFoundError
from berth.services import audit as audit_svc
from berth.services import notification as notification_svc
from berth.services import rate as rate_svc


def test_audit_recent(db_session):
    for i in range(5):
        audit_svc.record(db_session, action="create", entity_type="x", entity_id=i)
    db_session.commit()
    recent = audit_svc.recent(db_session, limit=3)
    assert len(recent) == 3
    # newest first
    assert recent[0].entity_id == 4


def test_audit_actions_summary(db_session):
    audit_svc.record(db_session, action="create", entity_type="x", entity_id=1)
    audit_svc.record(db_session, action="create", entity_type="x", entity_id=2)
    audit_svc.record(db_session, action="delete", entity_type="x", entity_id=3)
    db_session.commit()
    summary = audit_svc.actions_summary(db_session)
    assert summary["create"] == 2
    assert summary["delete"] == 1


def test_notification_deliver_all(db_session):
    notification_svc.enqueue(db_session, recipient="a@b.com", subject="s", body="b")
    notification_svc.enqueue(db_session, recipient="c@b.com", subject="s", body="b")
    db_session.commit()
    assert notification_svc.pending_count(db_session) == 2
    delivered = notification_svc.deliver_all(db_session)
    db_session.commit()
    assert delivered == 2
    assert notification_svc.pending_count(db_session) == 0


def test_rate_apply_flat(db_session):
    rate_svc.create_rate(db_session, code="FLATX", rate_type="flat", amount_minor=4200)
    db_session.commit()
    assert rate_svc.apply_flat_rate(db_session, "FLATX") == 4200


def test_rate_apply_flat_unknown(db_session):
    with pytest.raises(NotFoundError):
        rate_svc.apply_flat_rate(db_session, "NOPE")


def test_rate_codes(db_session):
    rate_svc.create_rate(db_session, code="C1", rate_type="flat", amount_minor=1)
    rate_svc.create_rate(db_session, code="C2", rate_type="flat", amount_minor=2)
    db_session.commit()
    assert rate_svc.rate_codes(db_session) == ["C1", "C2"]
