"""Time-zone aware datetime helpers.

All persisted timestamps are timezone-aware UTC. Naive datetimes supplied by
callers are interpreted as UTC. Conversion utilities map UTC to warehouse-local
time (typically America/Chicago for a freight operator) and back.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

UTC_TZ = UTC


def utcnow() -> datetime:
    """Return the current time as a timezone-aware UTC datetime."""
    return datetime.now(UTC)


def ensure_aware(dt: datetime) -> datetime:
    """Coerce a datetime to timezone-aware; naive values are treated as UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def as_utc(dt: datetime | None) -> datetime | None:
    """Normalize a datetime to UTC, or return None."""
    if dt is None:
        return None
    return ensure_aware(dt).astimezone(UTC)


def local_now(tz: str) -> datetime:
    """Return the current time in the given IANA time zone."""
    return datetime.now(ZoneInfo(tz))


def to_local(dt: datetime, tz: str) -> datetime:
    """Convert a UTC datetime to the given IANA time zone."""
    aware = ensure_aware(dt)
    return aware.astimezone(ZoneInfo(tz))


def from_local(dt: datetime, tz: str) -> datetime:
    """Convert a naive local datetime (in tz) to UTC."""
    local_tz = ZoneInfo(tz)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=local_tz).astimezone(UTC)
    return dt.astimezone(UTC)


def parse_iso(value: str) -> datetime:
    """Parse an ISO-8601 string into a UTC-aware datetime."""
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return ensure_aware(dt)


def isoformat(dt: datetime | None) -> str | None:
    """Serialize a datetime to ISO-8601 UTC string."""
    if dt is None:
        return None
    return as_utc(dt).isoformat()


def within_window(dt: datetime, start: datetime, end: datetime) -> bool:
    """Return True if dt falls within [start, end), inclusive of start."""
    d = ensure_aware(dt)
    s = ensure_aware(start)
    e = ensure_aware(end)
    return s <= d < e


def add_business_day(dt: datetime) -> datetime:
    """Add one business day, skipping weekends, in UTC."""
    d = ensure_aware(dt)
    nxt = d + timedelta(days=1)
    while nxt.weekday() >= 5:
        nxt += timedelta(days=1)
    return nxt


def business_days_between(start: datetime, end: datetime) -> int:
    """Count whole business days between two datetimes."""
    s = ensure_aware(start).date()
    e = ensure_aware(end).date()
    days = 0
    cur = s
    while cur < e:
        if cur.weekday() < 5:
            days += 1
        cur += timedelta(days=1)
    return days


def utc_midnight(dt: datetime) -> datetime:
    """Truncate a datetime to UTC midnight."""
    return datetime(*ensure_aware(dt).astimezone(UTC).timetuple()[:3], tzinfo=UTC)


def is_weekend(dt: datetime) -> bool:
    """Return True if dt falls on Saturday or Sunday."""
    return ensure_aware(dt).weekday() >= 5


def now_utc_naive_iso() -> str:
    """Return the current UTC timestamp as an ISO string."""
    return utcnow().isoformat()


# Expose a re-exported timezone for convenience
__all__ = [
    "UTC_TZ",
    "utcnow",
    "ensure_aware",
    "as_utc",
    "local_now",
    "to_local",
    "from_local",
    "parse_iso",
    "isoformat",
    "within_window",
    "add_business_day",
    "business_days_between",
    "utc_midnight",
    "is_weekend",
    "now_utc_naive_iso",
    "timezone",
]
