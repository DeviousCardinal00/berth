"""Database engine, session factory, and declarative base."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from berth.config import settings


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def _make_engine(url: str):
    return create_engine(url, connect_args={"check_same_thread": False}, future=True)


_engine = _make_engine(settings.database_url)
SessionLocal = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False, future=True)


def get_engine():
    return _engine


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables."""
    from berth import models  # noqa: F401  (ensure models are imported)

    Base.metadata.create_all(bind=_engine)


def drop_db() -> None:
    """Drop all tables (used by tests)."""
    Base.metadata.drop_all(bind=_engine)


def new_session() -> Session:
    return SessionLocal()
