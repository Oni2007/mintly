"""Budget tracker logic: categories, the monthly summary, and spending insights.

The insights are the "plain-language explanation of spending patterns". They
are written by rules, not by an LLM, on purpose: every sentence is arithmetic
on the student's own numbers, so it can never be invented, it works offline,
and each rule is one `if` that is easy to test and to explain.
"""

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Expense
from app.schemas import CategoryTotal, SpendingSummary
from app.timeutil import month_bounds

CATEGORIES = ["Food", "Travel", "Rent", "Phone/Internet", "Study", "Fun", "Other"]

# For the 50/30/20 comparison. "Other" cannot be classified, so it is left out.
NEEDS = {"Food", "Travel", "Rent", "Phone/Internet", "Study"}
WANTS = {"Fun"}

SMALL_SPEND_PAISE = 200_00  # ₹200: the "small spends add up" line from Lesson 1


def format_inr(paise: int) -> str:
    """125050 -> '₹1,250.50', 12345600 -> '₹1,23,456' (Indian digit grouping)."""
    rupees, remainder = divmod(abs(paise), 100)
    digits = str(rupees)
    if len(digits) > 3:
        head, tail = digits[:-3], digits[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        groups.insert(0, head)
        digits = ",".join(groups) + "," + tail
    text = f"₹{digits}" + (f".{remainder:02d}" if remainder else "")
    return f"-{text}" if paise < 0 else text


def monthly_summary(db: Session, user_id: int, any_day_in_month: date) -> SpendingSummary:
    """Total spending per category for one calendar month, for ONE student."""
    start, end = month_bounds(any_day_in_month)
    in_month = (Expense.user_id == user_id, Expense.spent_on >= start, Expense.spent_on < end)

    rows = db.execute(
        select(Expense.category, func.sum(Expense.amount_paise), func.count())
        .where(*in_month)
        .group_by(Expense.category)
    ).all()
    totals = {category: int(total) for category, total, _ in rows}

    has_sample = db.scalar(select(Expense.id).where(*in_month, Expense.is_sample.is_(True)).limit(1)) is not None

    # Always return every category, in a fixed order, so the chart is stable.
    return SpendingSummary(
        month=start.strftime("%Y-%m"),
        total_paise=sum(totals.values()),
        count=sum(count for _, _, count in rows),
        by_category=[CategoryTotal(category=c, total_paise=totals.get(c, 0)) for c in CATEGORIES],
        has_sample_data=has_sample,
    )


def explain_spending(
    current: SpendingSummary,
    previous: SpendingSummary,
    today: date,
    small_spend_count: int = 0,
    small_spend_total_paise: int = 0,
) -> list[str]:
    """Turn this month's numbers into a few plain sentences. Pure function.

    `current` is the month containing `today`; `previous` is the month before.
    Returns an empty list when nothing has been logged.
    """
    total = current.total_paise
    if total == 0:
        return []

    insights: list[str] = []
    by_category = {row.category: row.total_paise for row in current.by_category}

    # 1. The biggest category and its share.
    top_category = max(by_category, key=by_category.get)
    share = round(100 * by_category[top_category] / total)
    insights.append(
        f"Your biggest category is {top_category}: {format_inr(by_category[top_category])}, "
        f"which is {share}% of what you have spent this month."
    )

    # 2. Daily average so far.
    daily = total // today.day
    insights.append(
        f"You have spent {format_inr(total)} in {today.day} "
        f"{'day' if today.day == 1 else 'days'}, about {format_inr(daily)} a day."
    )

    # 3. Compared with the whole of last month.
    if previous.total_paise > 0:
        _, next_month = month_bounds(today)
        days_left = (next_month - today).days - 1
        insights.append(
            f"Last month you spent {format_inr(previous.total_paise)} in total. "
            f"This month you are at {format_inr(total)} with {days_left} "
            f"{'day' if days_left == 1 else 'days'} to go."
        )

    # 4. Needs and wants, linking back to the 50/30/20 lesson.
    wants = sum(by_category.get(category, 0) for category in WANTS)
    needs = sum(by_category.get(category, 0) for category in NEEDS)
    if wants or needs:
        insights.append(
            f"Needs (food, travel, rent, phone, study) are {round(100 * needs / total)}% of your "
            f"spending and Fun is {round(100 * wants / total)}%. The 50/30/20 rule compares these "
            f"with your income, so check them against what you receive each month."
        )

    # 5. Small spends add up (Lesson 1).
    if small_spend_count >= 3:
        insights.append(
            f"{small_spend_count} of your {current.count} expenses were under "
            f"{format_inr(SMALL_SPEND_PAISE)}. Together they add up to {format_inr(small_spend_total_paise)}."
        )

    return insights


def spending_insights(db: Session, user_id: int, today: date) -> list[str]:
    """Load what `explain_spending` needs for one student, then call it."""
    start, end = month_bounds(today)
    current = monthly_summary(db, user_id, today)
    previous = monthly_summary(db, user_id, start - timedelta(days=1))

    small_count, small_total = db.execute(
        select(func.count(), func.coalesce(func.sum(Expense.amount_paise), 0)).where(
            Expense.user_id == user_id,
            Expense.spent_on >= start,
            Expense.spent_on < end,
            Expense.amount_paise < SMALL_SPEND_PAISE,
        )
    ).one()

    return explain_spending(current, previous, today, int(small_count), int(small_total))
