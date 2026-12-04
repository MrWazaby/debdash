"""Pure formatting helpers (no GTK imports, unit-testable)."""

from datetime import datetime


def format_clock(dt: datetime, show_seconds: bool = False) -> str:
    base = f"{dt.hour:02d}:{dt.minute:02d}"
    if show_seconds:
        base += f":{dt.second:02d}"
    return base


def format_date(dt: datetime) -> str:
    return f"{dt:%A}, {dt.day} {dt:%B}"


def format_weekday(dt: datetime) -> str:
    return f"{dt:%A}".upper()


def format_date_short(dt: datetime) -> str:
    return f"{dt.day} {dt:%B}".upper()


def format_hhmm(timestamp: float) -> str:
    total = max(0, int(timestamp))
    return f"{total // 3600:02d}:{(total % 3600) // 60:02d}"


def format_duration(seconds: float) -> str:
    s = max(0, int(seconds))
    return f"{s // 60}:{s % 60:02d}"
