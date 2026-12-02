"""Expenses: enforce a positive amount in the database, and index the monthly query.

Why a second migration: the API already rejects zero or negative amounts, but a
rule that matters should also hold in the database, where no bug or script can
bypass it. The index matches the query every expense screen runs:
"this student's expenses in this month".

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-16
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_check_constraint("ck_expenses_amount_positive", "expenses", "amount_paise > 0")
    op.create_index("ix_expenses_user_month", "expenses", ["user_id", "spent_on"])


def downgrade() -> None:
    op.drop_index("ix_expenses_user_month", table_name="expenses")
    op.drop_constraint("ck_expenses_amount_positive", "expenses", type_="check")
