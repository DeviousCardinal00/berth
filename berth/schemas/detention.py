"""Detention/demurrage schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DetentionCompute(BaseModel):
    free_minutes: int = 0
    rate_per_minute_minor: int = 0
    end_at: datetime | None = None


class DemurrageCompute(BaseModel):
    carrier_id: int
    free_days: int = 0
    rate_per_day_minor: int = 0
    start_at: datetime
    end_at: datetime | None = None


class DetentionRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    appointment_id: int
    carrier_id: int
    kind: str
    start_at: datetime
    end_at: datetime
    free_minutes: int
    billable_minutes: int
    rate_per_minute_minor: int
    amount_minor: int
    invoiced: bool
    invoice_id: int | None
    created_at: datetime
