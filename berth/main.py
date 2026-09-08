"""FastAPI application factory and global exception handling."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from berth.db import init_db
from berth.errors import (
    AuthorizationError,
    BusinessRuleError,
    ConflictError,
    DomainError,
    NotFoundError,
    ValidationError,
)
from berth.routers import (
    analytics,
    appointments,
    billing,
    carriers,
    claim,
    cost,
    detention,
    dispatch,
    docks,
    driver,
    edi,
    equipment,
    forecast,
    gate,
    health,
    iam,
    inventory,
    invoices,
    location,
    ops,
    pallets,
    rates,
    receiving,
    schedule,
    shipping,
    yards,
)


def _status_for(exc: DomainError) -> int:
    mapping = {
        NotFoundError: 404,
        ConflictError: 409,
        ValidationError: 422,
        AuthorizationError: 403,
        BusinessRuleError: 422,
    }
    for cls, code in mapping.items():
        if isinstance(exc, cls):
            return code
    return 400


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="berth", version="0.1.0", lifespan=lifespan)

    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError):
        return JSONResponse(
            status_code=_status_for(exc),
            content={"error": exc.code, "message": exc.message, "detail": exc.detail},
        )

    app.include_router(carriers.router)
    app.include_router(docks.router)
    app.include_router(yards.router)
    app.include_router(equipment.router)
    app.include_router(driver.router)
    app.include_router(location.router)
    app.include_router(claim.router)
    app.include_router(billing.router)
    app.include_router(dispatch.router)
    app.include_router(forecast.router)
    app.include_router(cost.router)
    app.include_router(edi.router)
    app.include_router(appointments.router)
    app.include_router(gate.router)
    app.include_router(detention.router)
    app.include_router(receiving.router)
    app.include_router(shipping.router)
    app.include_router(pallets.router)
    app.include_router(inventory.router)
    app.include_router(analytics.router)
    app.include_router(rates.router)
    app.include_router(invoices.router)
    app.include_router(schedule.router)
    app.include_router(iam.router)
    app.include_router(ops.router)
    app.include_router(health.router)
    return app


app = create_app()
