"""Common pagination helpers for list endpoints."""

from __future__ import annotations

from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from berth.config import settings


def paginate(
    db: Session,
    stmt: Select,
    *,
    page: int = 1,
    per_page: int | None = None,
) -> tuple[list[Any], int]:
    """Execute a statement with pagination; return (items, total_count)."""
    if per_page is None:
        per_page = settings.page_size_default
    per_page = max(1, min(per_page, settings.page_size_max))
    page = max(1, page)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()

    items = list(db.scalars(stmt.offset((page - 1) * per_page).limit(per_page)))
    return items, total


def pagination_meta(page: int, per_page: int, total: int) -> dict[str, int]:
    per_page = max(1, min(per_page, settings.page_size_max))
    pages = (total + per_page - 1) // per_page if total else 0
    return {
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": pages,
    }
