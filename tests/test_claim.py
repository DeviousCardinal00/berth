"""Tests for the cargo damage claims domain."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, NotFoundError
from berth.schemas.claim import DamageClaimCreate, DamageClaimUpdate
from berth.services import claim as svc


def test_create_claim(db_session):
    claim = svc.create_claim(db_session, DamageClaimCreate(claim_number="CLM-0001"))
    db_session.commit()
    assert claim.id is not None
    assert claim.claim_number == "CLM-0001"
    assert claim.status == "open"
    assert claim.filed_at is not None


def test_duplicate_claim_number_conflict(db_session):
    svc.create_claim(db_session, DamageClaimCreate(claim_number="CLM-DUP"))
    db_session.commit()
    with pytest.raises(ConflictError):
        svc.create_claim(db_session, DamageClaimCreate(claim_number="CLM-DUP"))


def test_get_claim_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.get_claim(db_session, 9999)


def test_get_claim_by_number(db_session):
    svc.create_claim(db_session, DamageClaimCreate(claim_number="CLM-LOOKUP"))
    db_session.commit()
    assert svc.get_claim_by_number(db_session, "CLM-LOOKUP") is not None
    assert svc.get_claim_by_number(db_session, "NOPE") is None


def test_update_claim(db_session):
    claim = svc.create_claim(db_session, DamageClaimCreate(claim_number="CLM-UPD"))
    db_session.commit()
    svc.update_claim(db_session, claim.id, DamageClaimUpdate(damage_type="torn"))
    db_session.commit()
    assert svc.get_claim(db_session, claim.id).damage_type == "torn"


def test_resolve_claim_sets_resolved_at(db_session):
    claim = svc.create_claim(db_session, DamageClaimCreate(claim_number="CLM-RES"))
    db_session.commit()
    svc.resolve_claim(db_session, claim.id, "reimbursed in full")
    db_session.commit()
    resolved = svc.get_claim(db_session, claim.id)
    assert resolved.status == "resolved"
    assert resolved.resolution == "reimbursed in full"
    assert resolved.resolved_at is not None


def test_add_photo(db_session):
    claim = svc.create_claim(db_session, DamageClaimCreate(claim_number="CLM-PIC"))
    db_session.commit()
    photo = svc.add_photo(db_session, claim.id, "https://s3/dmg1.jpg", "corner dent")
    db_session.commit()
    assert photo.id is not None
    assert photo.claim_id == claim.id
    assert photo.taken_at is not None


def test_add_photo_unknown_claim(db_session):
    with pytest.raises(NotFoundError):
        svc.add_photo(db_session, 9999, "url", "caption")


def test_list_photos(db_session):
    claim = svc.create_claim(db_session, DamageClaimCreate(claim_number="CLM-LP"))
    db_session.commit()
    svc.add_photo(db_session, claim.id, "a.jpg", "one")
    svc.add_photo(db_session, claim.id, "b.jpg", "two")
    db_session.commit()
    photos = svc.list_photos(db_session, claim.id)
    assert len(photos) == 2


def test_counts_by_status(db_session):
    svc.create_claim(db_session, DamageClaimCreate(claim_number="C1"))
    svc.create_claim(db_session, DamageClaimCreate(claim_number="C2"))
    svc.create_claim(db_session, DamageClaimCreate(claim_number="C3", status="resolved"))
    db_session.commit()
    counts = svc.claim_counts_by_status(db_session)
    assert counts["open"] == 2
    assert counts["resolved"] == 1


def test_total_estimated_cost(db_session):
    svc.create_claim(db_session, DamageClaimCreate(claim_number="T1", estimated_cost_minor=100))
    svc.create_claim(db_session, DamageClaimCreate(claim_number="T2", estimated_cost_minor=250))
    db_session.commit()
    assert svc.total_estimated_cost(db_session) == 350
