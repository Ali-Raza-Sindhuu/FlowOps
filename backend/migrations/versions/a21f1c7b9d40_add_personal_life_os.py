"""Create personal tracker tables with explicit PostgreSQL DDL.

Revision ID: a21f1c7b9d40
Revises: b9ea19e777d5
"""

from alembic import op

revision = "a21f1c7b9d40"
down_revision = "b9ea19e777d5"
branch_labels = None
depends_on = None


_STATEMENTS = (
    "CREATE TABLE users (\n\tid UUID NOT NULL, \n\temail VARCHAR(320) NOT NULL, \n\tpassword_hash VARCHAR(255) NOT NULL, \n\tdisplay_name VARCHAR(120) NOT NULL, \n\ttimezone VARCHAR(64) NOT NULL,  \n\tis_active BOOLEAN NOT NULL, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id)\n)",
    "CREATE UNIQUE INDEX ix_users_email ON users (email)",
    "CREATE TABLE refresh_tokens (\n\tid UUID NOT NULL, \n\tuser_id UUID NOT NULL, \n\ttoken_hash VARCHAR(64) NOT NULL, \n\texpires_at TIMESTAMP WITH TIME ZONE NOT NULL, \n\trevoked_at TIMESTAMP WITH TIME ZONE, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, \n\tUNIQUE (token_hash)\n)",
    "CREATE INDEX ix_refresh_tokens_user_id ON refresh_tokens (user_id)",
    "CREATE TABLE spaces (\n\tid UUID NOT NULL, \n\tname VARCHAR(150) NOT NULL, \n\tkind VARCHAR(16) NOT NULL, \n\towner_id UUID NOT NULL, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE CASCADE\n)",
    "CREATE INDEX ix_spaces_owner_id ON spaces (owner_id)",
    "CREATE TABLE activity_events (\n\tid UUID NOT NULL, \n\tspace_id UUID NOT NULL, \n\tuser_id UUID, \n\tentity_type VARCHAR(32) NOT NULL, \n\tentity_id UUID NOT NULL, \n\taction VARCHAR(32) NOT NULL, \n\tdetails JSONB NOT NULL, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(space_id) REFERENCES spaces (id) ON DELETE CASCADE, \n\tFOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL\n)",
    "CREATE INDEX ix_activity_events_space_id ON activity_events (space_id)",
    "CREATE INDEX ix_activity_space_created ON activity_events (space_id, created_at)",
    "CREATE TABLE life_areas (\n\tid UUID NOT NULL, \n\tspace_id UUID NOT NULL, \n\tname VARCHAR(100) NOT NULL, \n\tslug VARCHAR(100) NOT NULL, \n\ticon VARCHAR(64), \n\tsort_order INTEGER NOT NULL, \n\tarchived_at TIMESTAMP WITH TIME ZONE, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT uq_life_area_space_slug UNIQUE (space_id, slug), \n\tFOREIGN KEY(space_id) REFERENCES spaces (id) ON DELETE CASCADE\n)",
    "CREATE INDEX ix_life_areas_space_id ON life_areas (space_id)",
    "CREATE TABLE space_members (\n\tid UUID NOT NULL, \n\tspace_id UUID NOT NULL, \n\tuser_id UUID NOT NULL, \n\trole VARCHAR(16) NOT NULL, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT uq_space_member UNIQUE (space_id, user_id), \n\tFOREIGN KEY(space_id) REFERENCES spaces (id) ON DELETE CASCADE, \n\tFOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE\n)",
    "CREATE INDEX ix_space_members_space_id ON space_members (space_id)",
    "CREATE INDEX ix_space_members_user_id ON space_members (user_id)",
    "CREATE TABLE goals (\n\tid UUID NOT NULL, \n\tspace_id UUID NOT NULL, \n\tlife_area_id UUID, \n\ttitle VARCHAR(200) NOT NULL, \n\tdescription TEXT, \n\tstatus VARCHAR(16) NOT NULL, \n\ttarget_date DATE, \n\ttarget_value FLOAT, \n\tcurrent_value FLOAT NOT NULL, \n\tunit VARCHAR(32), \n\tarchived_at TIMESTAMP WITH TIME ZONE, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(space_id) REFERENCES spaces (id) ON DELETE CASCADE, \n\tFOREIGN KEY(life_area_id) REFERENCES life_areas (id) ON DELETE SET NULL\n)",
    "CREATE INDEX ix_goals_space_id ON goals (space_id)",
    "CREATE TABLE habits (\n\tid UUID NOT NULL, \n\tspace_id UUID NOT NULL, \n\tlife_area_id UUID, \n\tname VARCHAR(150) NOT NULL, \n\trecurrence VARCHAR(16) NOT NULL, \n\tweekdays JSONB NOT NULL, \n\tarchived_at TIMESTAMP WITH TIME ZONE, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(space_id) REFERENCES spaces (id) ON DELETE CASCADE, \n\tFOREIGN KEY(life_area_id) REFERENCES life_areas (id) ON DELETE SET NULL\n)",
    "CREATE INDEX ix_habits_space_active ON habits (space_id, archived_at)",
    "CREATE INDEX ix_habits_space_id ON habits (space_id)",
    "CREATE TABLE habit_logs (\n\tid UUID NOT NULL, \n\thabit_id UUID NOT NULL, \n\tlocal_date DATE NOT NULL, \n\tstatus VARCHAR(16) NOT NULL, \n\tnote TEXT, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT uq_habit_log_date UNIQUE (habit_id, local_date), \n\tFOREIGN KEY(habit_id) REFERENCES habits (id) ON DELETE CASCADE\n)",
    "CREATE INDEX ix_habit_logs_habit_id ON habit_logs (habit_id)",
    "CREATE TABLE milestones (\n\tid UUID NOT NULL, \n\tgoal_id UUID NOT NULL, \n\ttitle VARCHAR(200) NOT NULL, \n\tdue_date DATE, \n\tcompleted_at TIMESTAMP WITH TIME ZONE, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(goal_id) REFERENCES goals (id) ON DELETE CASCADE\n)",
    "CREATE INDEX ix_milestones_goal_id ON milestones (goal_id)",
    "CREATE TABLE tasks (\n\tid UUID NOT NULL, \n\tspace_id UUID NOT NULL, \n\tlife_area_id UUID, \n\tgoal_id UUID, \n\ttitle VARCHAR(250) NOT NULL, \n\tdescription TEXT, \n\tstatus VARCHAR(16) NOT NULL, \n\tpriority INTEGER NOT NULL, \n\tdue_at TIMESTAMP WITH TIME ZONE, \n\tcompleted_at TIMESTAMP WITH TIME ZONE, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(space_id) REFERENCES spaces (id) ON DELETE CASCADE, \n\tFOREIGN KEY(life_area_id) REFERENCES life_areas (id) ON DELETE SET NULL, \n\tFOREIGN KEY(goal_id) REFERENCES goals (id) ON DELETE SET NULL\n)",
    "CREATE INDEX ix_tasks_space_id ON tasks (space_id)",
    "CREATE INDEX ix_tasks_space_status_due ON tasks (space_id, status, due_at)",
    "CREATE TABLE schedule_entries (\n\tid UUID NOT NULL, \n\tspace_id UUID NOT NULL, \n\ttask_id UUID, \n\ttitle VARCHAR(200) NOT NULL, \n\tstarts_at TIMESTAMP WITH TIME ZONE NOT NULL, \n\tends_at TIMESTAMP WITH TIME ZONE NOT NULL, \n\ttimezone VARCHAR(64) NOT NULL, \n\tnotes TEXT, \n\tcreated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(space_id) REFERENCES spaces (id) ON DELETE CASCADE, \n\tFOREIGN KEY(task_id) REFERENCES tasks (id) ON DELETE SET NULL\n)",
    "CREATE INDEX ix_schedule_entries_space_id ON schedule_entries (space_id)",
    "CREATE INDEX ix_schedule_space_start ON schedule_entries (space_id, starts_at)",
)


def upgrade() -> None:
    for statement in _STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    # Preserve user data; rollback is intentionally a no-op.
    pass
