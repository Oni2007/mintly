"""Calendar helpers. "Today" means today in India, not in the server's time zone."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.config import get_settings


def today_local() -> date:
    return datetime.now(ZoneInfo(get_settings().app_timezone)).date()


def month_bounds(day: date) -> tuple[date, date]:
    """First day of `day`'s month and first day of the next month."""
    start = day.replace(day=1)
    if start.month == 12:
        end = start.replace(year=start.year + 1, month=1)
    else:
        end = start.replace(month=start.month + 1)
    return start, end
