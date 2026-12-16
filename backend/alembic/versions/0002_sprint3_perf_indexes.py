"""Add Sprint 3 performance indexes for sync pull & PR queries

Revision ID: 0002_sprint3_perf_indexes
Revises: 0001_initial_schema
Create Date: 2026-12-16 08:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002_sprint3_perf_indexes"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_INDEX_SPECS: tuple[tuple[str, str, list[str]], ...] = (
    ("ix_biometric_user_updated", "biometric_logs", ["user_id", "updated_at"]),
    ("ix_daily_health_user_updated", "daily_health_logs", ["user_id", "updated_at"]),
    ("ix_supplement_user_updated", "supplement_schedules", ["user_id", "updated_at"]),
    ("ix_meal_user_updated", "meal_logs", ["user_id", "updated_at"]),
    ("ix_routine_user_updated", "workout_routines", ["user_id", "updated_at"]),
    ("ix_session_user_updated", "workout_sessions", ["user_id", "updated_at"]),
    ("ix_set_exercise_pr", "workout_sets", ["exercise_id", "is_pr"]),
)


def upgrade() -> None:
    for index_name, table_name, columns in _INDEX_SPECS:
        op.create_index(
            index_name,
            table_name,
            columns,
            unique=False,
            if_not_exists=True,
        )


def downgrade() -> None:
    for index_name, table_name, _ in reversed(_INDEX_SPECS):
        op.drop_index(index_name, table_name=table_name, if_exists=True)
