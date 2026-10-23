"""Central model registry for Alembic and application imports."""

from app.modules.activities.models import ActivityEvent
from app.modules.areas.models import LifeArea
from app.modules.auth.models import RefreshToken
from app.modules.goals.models import Goal, Milestone
from app.modules.habits.models import Habit, HabitLog
from app.modules.schedules.models import ScheduleEntry
from app.modules.spaces.models import Space, SpaceMember
from app.modules.tasks.models import Task
from app.modules.users.models import User

__all__ = [
    "ActivityEvent",
    "Goal",
    "Habit",
    "HabitLog",
    "LifeArea",
    "Milestone",
    "RefreshToken",
    "ScheduleEntry",
    "Space",
    "SpaceMember",
    "Task",
    "User",
]
