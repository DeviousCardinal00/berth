"""Tests for users, roles, and API keys."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, ValidationError
from berth.services import apikey as apikey_svc
from berth.services import user as user_svc


def test_create_role_with_default_permissions(db_session):
    role = user_svc.create_role(db_session, name="dispatcher")
    db_session.commit()
    assert role.name == "dispatcher"
    assert "appointments:write" in role.permissions


def test_create_role_duplicate(db_session):
    user_svc.create_role(db_session, name="admin")
    db_session.commit()
    with pytest.raises(ConflictError):
        user_svc.create_role(db_session, name="admin")


def test_create_user_and_hash(db_session):
    user = user_svc.create_user(db_session, username="alice", password="secret")
    db_session.commit()
    assert user.password_hash != "secret"
    assert ":" in user.password_hash


def test_duplicate_username(db_session):
    user_svc.create_user(db_session, username="bob")
    db_session.commit()
    with pytest.raises(ConflictError):
        user_svc.create_user(db_session, username="bob")


def test_authenticate_success(db_session):
    user_svc.create_user(db_session, username="carol", password="pw123")
    db_session.commit()
    user = user_svc.authenticate(db_session, "carol", "pw123")
    assert user.username == "carol"
    assert user.last_login_at is not None


def test_authenticate_wrong_password(db_session):
    user_svc.create_user(db_session, username="dave", password="right")
    db_session.commit()
    with pytest.raises(ValidationError):
        user_svc.authenticate(db_session, "dave", "wrong")


def test_authenticate_unknown_user(db_session):
    with pytest.raises(ValidationError):
        user_svc.authenticate(db_session, "nobody", "x")


def test_set_password(db_session):
    user = user_svc.create_user(db_session, username="eve", password="old")
    db_session.commit()
    user_svc.set_password(db_session, user.id, "new")
    db_session.commit()
    assert user_svc.authenticate(db_session, "eve", "new").id == user.id


def test_role_permission_check(db_session):
    role = user_svc.create_role(db_session, name="finance")
    db_session.commit()
    user = user_svc.create_user(db_session, username="fred", role_id=role.id)
    db_session.commit()
    assert user.has_permission("invoices:write") is True
    assert user.has_permission("carriers:write") is False


def test_apikey_generate_and_validate(db_session):
    key, raw = apikey_svc.create_key(db_session, label="integration")
    db_session.commit()
    assert key.key_prefix == raw[:12]
    validated = apikey_svc.validate_key(db_session, raw)
    assert validated is not None
    assert validated.id == key.id


def test_apikey_invalid(db_session):
    assert apikey_svc.validate_key(db_session, "bogus_key") is None


def test_apikey_revoke(db_session):
    key, raw = apikey_svc.create_key(db_session)
    db_session.commit()
    apikey_svc.revoke_key(db_session, key.id)
    db_session.commit()
    assert apikey_svc.validate_key(db_session, raw) is None
