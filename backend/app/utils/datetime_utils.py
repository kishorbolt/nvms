"""Timezone-aware UTC storage and Asia/Kolkata display datetime utilities."""

from datetime import datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DISPLAY_TIMEZONE_NAME = "Asia/Kolkata"

try:
    IST_TIMEZONE = ZoneInfo(DISPLAY_TIMEZONE_NAME)
except ZoneInfoNotFoundError:
    IST_TIMEZONE = timezone(timedelta(hours=5, minutes=30), name=DISPLAY_TIMEZONE_NAME)


def utc_now() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """Normalize any datetime into a timezone-aware UTC datetime.

    Naive datetimes are interpreted in Asia/Kolkata before conversion to UTC so
    naive datetime comparisons never occur.
    """
    if dt is None:
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=IST_TIMEZONE)
    return dt.astimezone(timezone.utc)


def to_ist(dt: Optional[datetime]) -> Optional[datetime]:
    """Convert a datetime into timezone-aware Asia/Kolkata time."""
    utc_dt = ensure_utc(dt)
    if utc_dt is None:
        return None
    return utc_dt.astimezone(IST_TIMEZONE)


def format_ist_iso(dt: Optional[datetime]) -> Optional[str]:
    """Return an ISO-8601 string in Asia/Kolkata (+05:30) for display."""
    ist_dt = to_ist(dt)
    return ist_dt.isoformat() if ist_dt is not None else None


def format_ist_human(dt: Optional[datetime]) -> Optional[str]:
    """Return a human-readable Asia/Kolkata date-time string."""
    ist_dt = to_ist(dt)
    if ist_dt is None:
        return None
    return ist_dt.strftime("%d %b %Y, %I:%M %p IST")
