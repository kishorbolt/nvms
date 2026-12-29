"""Timezone-aware UTC storage and configurable display datetime utilities."""

from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_DISPLAY_TIMEZONE = "Asia/Kolkata"
DISPLAY_TIMEZONE_NAME = DEFAULT_DISPLAY_TIMEZONE


@lru_cache(maxsize=8)
def _load_zoneinfo(tz_name: str):
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        if tz_name == "Asia/Kolkata":
            return timezone(timedelta(hours=5, minutes=30), name=tz_name)
        return timezone.utc


def get_display_timezone_name() -> str:
    """Return the configured display timezone name (defaults to Asia/Kolkata)."""
    try:
        from app.core.config import get_settings

        return get_settings().DISPLAY_TIMEZONE or DEFAULT_DISPLAY_TIMEZONE
    except Exception:
        return DEFAULT_DISPLAY_TIMEZONE


def get_display_timezone():
    """Return a cached tzinfo object for the configured display timezone."""
    return _load_zoneinfo(get_display_timezone_name())


try:
    IST_TIMEZONE = ZoneInfo(DEFAULT_DISPLAY_TIMEZONE)
except ZoneInfoNotFoundError:
    IST_TIMEZONE = timezone(timedelta(hours=5, minutes=30), name=DEFAULT_DISPLAY_TIMEZONE)


def utc_now() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """Normalize any datetime into a timezone-aware UTC datetime.

    Naive datetimes are interpreted in the configured display timezone before
    conversion to UTC so naive datetime comparisons never occur.
    """
    if dt is None:
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=get_display_timezone())
    return dt.astimezone(timezone.utc)


def to_ist(dt: Optional[datetime]) -> Optional[datetime]:
    """Convert a datetime into the configured display timezone."""
    utc_dt = ensure_utc(dt)
    if utc_dt is None:
        return None
    return utc_dt.astimezone(get_display_timezone())


def format_ist_iso(dt: Optional[datetime]) -> Optional[str]:
    """Return an ISO-8601 string in the configured display timezone."""
    display_dt = to_ist(dt)
    return display_dt.isoformat() if display_dt is not None else None


def format_ist_human(dt: Optional[datetime]) -> Optional[str]:
    """Return a human-readable date-time string in the configured display timezone."""
    display_dt = to_ist(dt)
    if display_dt is None:
        return None
    tz_label = display_dt.tzname() or get_display_timezone_name()
    return display_dt.strftime(f"%d %b %Y, %I:%M %p {tz_label}")
