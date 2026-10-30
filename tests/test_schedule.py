"""Tests for holidays, opening hours, and time zones."""

from __future__ import annotations

from datetime import UTC, date, datetime, time

import pytest

from berth.errors import ConflictError, NotFoundError, ValidationError
from berth.services import holiday as holiday_svc
from berth.services import timezone as tz_svc


def test_add_holiday(db_session):
    holiday = holiday_svc.add_holiday(
        db_session, name="Independence Day", holiday_date=date(2026, 7, 4)
    )
    db_session.commit()
    assert holiday.name == "Independence Day"
    assert holiday_svc.is_holiday(db_session, date(2026, 7, 4)) is True


def test_duplicate_holiday(db_session):
    holiday_svc.add_holiday(db_session, name="X", holiday_date=date(2026, 1, 1))
    db_session.commit()
    with pytest.raises(ConflictError):
        holiday_svc.add_holiday(db_session, name="Y", holiday_date=date(2026, 1, 1))


def test_remove_holiday(db_session):
    holiday = holiday_svc.add_holiday(db_session, name="X", holiday_date=date(2026, 1, 1))
    db_session.commit()
    holiday_svc.remove_holiday(db_session, holiday.id)
    db_session.commit()
    assert holiday_svc.is_holiday(db_session, date(2026, 1, 1)) is False


def test_list_holidays_filter_year(db_session):
    holiday_svc.add_holiday(db_session, name="A", holiday_date=date(2026, 5, 1))
    holiday_svc.add_holiday(db_session, name="B", holiday_date=date(2027, 5, 1))
    db_session.commit()
    result = holiday_svc.list_holidays(db_session, year=2026)
    assert len(result) == 1
    assert result[0].name == "A"


def test_set_opening_hours(db_session):
    hours = holiday_svc.set_opening_hours(
        db_session, day_of_week=0, open_time=time(8, 0), close_time=time(17, 0)
    )
    db_session.commit()
    assert hours.open_time == time(8, 0)


def test_invalid_day_of_week(db_session):
    with pytest.raises(NotFoundError):
        holiday_svc.set_opening_hours(db_session, day_of_week=7)


def test_is_open(db_session):
    holiday_svc.set_opening_hours(
        db_session, day_of_week=0, open_time=time(8, 0), close_time=time(17, 0)
    )
    db_session.commit()
    monday_noon = datetime(2026, 3, 2, 12, 0, tzinfo=UTC)
    assert holiday_svc.is_open(db_session, monday_noon) is True


def test_is_closed_on_holiday(db_session):
    holiday_svc.set_opening_hours(
        db_session, day_of_week=0, open_time=time(8, 0), close_time=time(17, 0)
    )
    holiday_svc.add_holiday(db_session, name="H", holiday_date=date(2026, 3, 2))
    db_session.commit()
    monday = datetime(2026, 3, 2, 12, 0, tzinfo=UTC)
    assert holiday_svc.is_open(db_session, monday) is False


def test_create_timezone(db_session):
    config = tz_svc.create_config(db_session, code="chi", iana_name="America/Chicago")
    db_session.commit()
    assert config.iana_name == "America/Chicago"


def test_invalid_timezone(db_session):
    with pytest.raises(ValidationError):
        tz_svc.create_config(db_session, code="bad", iana_name="Not/AZone")


def test_convert_timezone(db_session):
    tz_svc.create_config(db_session, code="chi", iana_name="America/Chicago")
    db_session.commit()
    dt = datetime(2026, 3, 2, 12, 0, tzinfo=UTC)
    local = tz_svc.convert(db_session, "chi", dt)
    # Chicago is UTC-6 in March (CST), so noon UTC == 6am local
    assert local.hour == 6
