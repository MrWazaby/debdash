from datetime import datetime

from debdash.util import (
    format_clock,
    format_date,
    format_date_short,
    format_duration,
    format_hhmm,
    format_weekday,
)


def test_format_clock_without_seconds():
    assert format_clock(datetime(2026, 3, 9, 7, 5, 59)) == "07:05"


def test_format_clock_with_seconds():
    assert format_clock(datetime(2026, 3, 9, 7, 5, 9), show_seconds=True) == "07:05:09"


def test_format_date():
    assert format_date(datetime(2026, 3, 9, 7, 5)) == "Monday, 9 March"


def test_format_weekday_and_short_date_uppercased():
    dt = datetime(2026, 3, 9, 7, 5)
    assert format_weekday(dt) == "MONDAY"
    assert format_date_short(dt) == "9 MARCH"


def test_format_hhmm():
    assert format_hhmm(9 * 3600 + 41 * 60) == "09:41"
    assert format_hhmm(-5) == "00:00"


def test_format_duration():
    assert format_duration(0) == "0:00"
    assert format_duration(87) == "1:27"
    assert format_duration(243) == "4:03"
    assert format_duration(3600) == "60:00"
