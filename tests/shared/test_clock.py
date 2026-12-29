from datetime import datetime, timedelta, timezone

from src.shared import normalize_utc, utc_now


def test_utc_now_is_timezone_aware_utc() -> None:
    now = utc_now()
    assert now.tzinfo == timezone.utc


def test_normalize_utc_handles_naive_utc_and_offset() -> None:
    naive = datetime(2025, 3, 1, 14, 0, 0)
    assert normalize_utc(naive) == datetime(2025, 3, 1, 14, 0, 0, tzinfo=timezone.utc)

    utc_dt = datetime(2025, 3, 1, 14, 0, 0, tzinfo=timezone.utc)
    assert normalize_utc(utc_dt) == utc_dt

    offset_dt = datetime(2025, 3, 1, 16, 0, 0, tzinfo=timezone(timedelta(hours=2)))
    assert normalize_utc(offset_dt) == datetime(
        2025, 3, 1, 14, 0, 0, tzinfo=timezone.utc
    )
