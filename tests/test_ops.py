"""Tests for audit log, notifications, and reports."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from berth.errors import NotFoundError, ValidationError
from berth.schemas.appointment import AppointmentCreate
from berth.services import appointment as appt_svc
from berth.services import audit as audit_svc
from berth.services import notification as notification_svc
from berth.services import report as report_svc
from tests.conftest import make_carrier, make_dock


def test_audit_record_and_list(db_session):
    audit_svc.record(
        db_session, action="create", entity_type="carriers", entity_id=1, changes={"a": 1}
    )
    db_session.commit()
    logs = audit_svc.list_logs(db_session, entity_type="carriers")
    assert len(logs) == 1
    assert logs[0].action == "create"


def test_audit_filter_by_action(db_session):
    audit_svc.record(db_session, action="create", entity_type="x", entity_id=1)
    audit_svc.record(db_session, action="delete", entity_type="x", entity_id=2)
    db_session.commit()
    creates = audit_svc.list_logs(db_session, action="create")
    assert len(creates) == 1


def test_notification_enqueue_and_sent(db_session):
    note = notification_svc.enqueue(db_session, recipient="a@b.com", subject="S", body="B")
    db_session.commit()
    assert note.status == "pending"
    notification_svc.mark_sent(db_session, note.id)
    db_session.commit()
    pending = notification_svc.list_pending(db_session)
    assert len(pending) == 0


def test_notification_failed_and_requeue(db_session):
    note = notification_svc.enqueue(db_session, recipient="a@b.com", subject="S", body="B")
    db_session.commit()
    notification_svc.mark_failed(db_session, note.id)
    db_session.commit()
    count = notification_svc.requeue_failed(db_session)
    db_session.commit()
    assert count == 1
    assert len(notification_svc.list_pending(db_session)) == 1


def test_notification_mark_sent_unknown(db_session):
    with pytest.raises(NotFoundError):
        notification_svc.mark_sent(db_session, 9999)


def test_appointments_by_status(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session)
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id,
            dock_id=dock.id,
            scheduled_start=start,
            scheduled_end=start.replace(hour=9),
        ),
    )
    db_session.commit()
    counts = report_svc.appointments_by_status(db_session)
    assert counts.get("requested", 0) == 1


def test_on_site_count(db_session):
    # empty database yields zero
    assert report_svc.on_site_count(db_session) == 0


def test_export_appointments_csv(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session)
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id,
            dock_id=dock.id,
            scheduled_start=start,
            scheduled_end=start.replace(hour=9),
        ),
    )
    db_session.commit()
    csv_text = report_svc.export_appointments_csv(db_session)
    assert csv_text.startswith("id,carrier_id,operation")
    assert "receiving" in csv_text


def test_export_unknown_entity(db_session):
    with pytest.raises(ValidationError):
        report_svc.export_csv(db_session, "nonsense")
