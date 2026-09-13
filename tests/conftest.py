"""Shared test fixtures: an isolated in-memory database and API client."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from berth.db import Base, get_db
from berth.main import create_app
from berth.schemas.carrier import CarrierCreate
from berth.schemas.dock import DockCreate
from berth.services import carrier as carrier_svc
from berth.services import dock as dock_svc


@pytest.fixture()
def db_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def db_session(db_engine):
    factory = sessionmaker(bind=db_engine, future=True)
    session = factory()
    yield session
    session.close()


@pytest.fixture()
def client(db_engine):
    app = create_app()
    factory = sessionmaker(bind=db_engine, future=True)

    def override_get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def make_carrier(db_session, *, name="C", scac="TEST"):
    carrier = carrier_svc.create_carrier(db_session, CarrierCreate(name=name, scac=scac))
    db_session.commit()
    return carrier


def make_dock(db_session, *, code="D1", dock_type="dual"):
    dock = dock_svc.create_dock(db_session, DockCreate(code=code, dock_type=dock_type))
    db_session.commit()
    return dock
