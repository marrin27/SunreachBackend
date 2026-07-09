import pytest

from app.utils import compatibilidad_tiempos as ct


def test_parse_iso_date_basic():
    assert ct._parse_iso_date("2023-07-01").isoformat() == "2023-07-01"


def test_parse_iso_date_with_time_z():
    assert ct._parse_iso_date("2023-07-01T12:00:00Z").isoformat() == "2023-07-01"


def test_parse_iso_date_invalid():
    with pytest.raises(ValueError):
        ct._parse_iso_date("not-a-date")


def test_now_spain_naive():
    dt = ct.now_spain()
    assert dt.tzinfo is None
