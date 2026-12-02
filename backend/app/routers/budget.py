"""Budget tracker routes: add, edit, delete and list expenses.

Every query filters on `Expense.user_id == user.id`. Asking for another
student's expense id gives 404, exactly as if it did not exist.
"""

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Expense, User
from app.schemas import ExpenseIn, ExpenseOut, SpendingSummary
from app.services.budget import CATEGORIES, monthly_summary
from app.timeutil import month_bounds, today_local

router = APIRouter(prefix="/expenses", tags=["budget"])


def _parse_month(month: str | None) -> date:
    """'2026-11' -> date(2026, 11, 1). No value means the current month."""
    if month is None:
        return today_local().replace(day=1)
    try:
        year, month_number = month.split("-")
        return date(int(year), int(month_number), 1)
    except ValueError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "month must look like 2026-11")


def _validate(body: ExpenseIn) -> None:
    if body.category not in CATEGORIES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"category must be one of: {', '.join(CATEGORIES)}")
    if body.spent_on > today_local() + timedelta(days=1):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The date cannot be in the future")


def _own_expense_or_404(db: Session, user: User, expense_id: int) -> Expense:
    expense = db.scalar(select(Expense).where(Expense.id == expense_id, Expense.user_id == user.id))
    if expense is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Expense not found")
    return expense


@router.get("/categories", response_model=list[str])
def list_categories(user: User = Depends(get_current_user)) -> list[str]:
    return CATEGORIES


@router.get("/summary", response_model=SpendingSummary)
def spending_summary(
    month: str | None = Query(default=None, description="YYYY-MM, defaults to this month"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SpendingSummary:
    return monthly_summary(db, user.id, _parse_month(month))


@router.get("", response_model=list[ExpenseOut])
def list_expenses(
    month: str | None = Query(default=None, description="YYYY-MM, defaults to this month"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Expense]:
    start, end = month_bounds(_parse_month(month))
    return list(
        db.scalars(
            select(Expense)
            .where(Expense.user_id == user.id, Expense.spent_on >= start, Expense.spent_on < end)
            .order_by(Expense.spent_on.desc(), Expense.id.desc())
        )
    )


@router.post("", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def add_expense(
    body: ExpenseIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Expense:
    _validate(body)
    expense = Expense(user_id=user.id, **body.model_dump())
    db.add(expense)
    db.commit()
    return expense


@router.put("/{expense_id}", response_model=ExpenseOut)
def edit_expense(
    expense_id: int,
    body: ExpenseIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Expense:
    _validate(body)
    expense = _own_expense_or_404(db, user, expense_id)
    expense.amount_paise = body.amount_paise
    expense.category = body.category
    expense.spent_on = body.spent_on
    expense.note = body.note
    expense.is_sample = False  # once a student edits a sample row, it is their data
    db.commit()
    return expense


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> None:
    expense = _own_expense_or_404(db, user, expense_id)
    db.delete(expense)
    db.commit()
