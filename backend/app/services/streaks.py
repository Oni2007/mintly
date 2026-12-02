"""Learning streak: how many days in a row the student has been active.

"Active" means the student opened a lesson, submitted any quiz, or asked the
tutor a question on that day. Each active day is one row in `activity_days`
(the primary key (user_id, day) makes a second visit on the same day a no-op).
"""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import ActivityDay
from app.timeutil import today_local


def record_activity(db: Session, user_id: int, day: date | None = None) -> None:
    """Mark today as an active day. Does nothing if it is already marked."""
    statement = (
        insert(ActivityDay)
        .values(user_id=user_id, day=day or today_local())
        .on_conflict_do_nothing()
    )
    db.execute(statement)
    db.commit()


def compute_streak(active_days: set[date], today: date) -> int:
    """Count consecutive active days, walking backwards from today.

    The streak is still alive if the student has not been active yet today but
    was active yesterday. They have until midnight to keep it going. So:

        active today, yesterday, day before      -> 3
        not yet today, but yesterday, day before -> 2   (still alive)
        last active two days ago                 -> 0   (broken)
    """
    if today in active_days:
        cursor = today
    elif today - timedelta(days=1) in active_days:
        cursor = today - timedelta(days=1)
    else:
        return 0

    streak = 0
    while cursor in active_days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def get_streak(db: Session, user_id: int) -> tuple[int, bool]:
    """Return (streak length in days, whether the student was active today)."""
    days = set(db.scalars(select(ActivityDay.day).where(ActivityDay.user_id == user_id)))
    today = today_local()
    return compute_streak(days, today), today in days
