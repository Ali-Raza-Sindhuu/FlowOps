"""Enforce allowed states and schedule boundaries in PostgreSQL.

Revision ID: d91c73a0f24b
Revises: c41e6a2d8b70
"""

from alembic import op

revision = "d91c73a0f24b"
down_revision = "c41e6a2d8b70"
branch_labels = None
depends_on = None

CHECKS = (
    ("spaces", "ck_spaces_kind", "kind IN ('personal', 'shared')"),
    ("space_members", "ck_space_members_role", "role IN ('owner', 'member')"),
    ("goals", "ck_goals_status", "status IN ('active', 'completed', 'paused')"),
    ("goals", "ck_goals_current_value", "current_value >= 0"),
    ("goals", "ck_goals_target_value", "target_value IS NULL OR target_value > 0"),
    (
        "tasks",
        "ck_tasks_status",
        "status IN ('todo', 'in_progress', 'completed', 'cancelled')",
    ),
    ("tasks", "ck_tasks_priority", "priority BETWEEN 1 AND 4"),
    ("habits", "ck_habits_recurrence", "recurrence IN ('daily', 'weekly')"),
    ("habit_logs", "ck_habit_logs_status", "status IN ('completed', 'skipped')"),
    ("schedule_entries", "ck_schedule_entries_time_order", "ends_at > starts_at"),
)


def upgrade() -> None:
    for table, name, expression in CHECKS:
        op.create_check_constraint(name, table, expression)


def downgrade() -> None:
    for table, name, _ in reversed(CHECKS):
        op.drop_constraint(name, table, type_="check")
