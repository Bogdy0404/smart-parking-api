from datetime import UTC, datetime, timedelta

import pytest

from smart_parking_api.schemas import normalize_plate
from smart_parking_api.service import calculate_fee


@pytest.mark.parametrize(
    ("minutes", "is_whitelisted", "expected_fee"),
    [
        (0, False, 0.0),
        (10, False, 0.0),
        (15, False, 0.0),
        (16, False, 5.0),
        (60, False, 5.0),
        (61, False, 10.0),
        (180, True, 0.0),
    ],
)
def test_calculate_fee(
    minutes: int, is_whitelisted: bool, expected_fee: float
) -> None:
    entry = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
    exit_time = entry + timedelta(minutes=minutes)

    duration, fee = calculate_fee(
        entry,
        exit_time,
        is_whitelisted=is_whitelisted,
        hourly_rate_ron=5.0,
        grace_period_minutes=15,
    )

    assert duration == minutes
    assert fee == expected_fee


def test_normalize_plate_valid() -> None:
    assert normalize_plate(" b-123 abc ") == "B123ABC"


def test_normalize_plate_too_short() -> None:
    with pytest.raises(ValueError, match="cel puțin 4 caractere"):
        normalize_plate("B 1")
