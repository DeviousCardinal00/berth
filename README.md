# berth

A freight dock scheduling back office for a warehouse operator. Carriers book
dock appointments, trucks check in at the gate, docks are assigned, loads are
received or shipped, and detention / demurrage is billed.

## Stack

- Python 3.11+
- FastAPI, Pydantic v2, SQLAlchemy 2 (SQLite), pytest, ruff

## Layout

```
berth/
  models/      SQLAlchemy ORM models, one module per domain area
  services/    Business logic, one module per domain area
  routers/     Thin FastAPI routers, one per domain area
  schemas/     Pydantic request/response schemas
  db.py        engine, session factory, Base
  money.py     integer-minor-unit money helpers
  timeutil.py  timezone-aware UTC datetime helpers
tests/          pytest suite, one file per domain area
```

## Domains

Model areas (one module each under `berth/models/`): apikey, appointment,
audit, billing, carrier, claim, cost, detention, dispatch, dock, driver, edi,
equipment, forecast, holiday, inventory, invoice, location, notification,
pallet, rate, receiving, shipping, timezone, user, yard.

## Conventions

- Money is stored as integer minor units (cents).
- Time is stored as timezone-aware UTC.
- Every state-changing action writes an audit log entry.

## Running

```sh
pip install -e .[dev]
uvicorn berth.main:app --reload
```

## Testing

```sh
./scripts/ci.sh
```

This runs `ruff check berth tests` and `pytest -q`, exiting non-zero on failure.
