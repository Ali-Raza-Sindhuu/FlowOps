"""Central model registry for Alembic and application imports."""

from app.modules.accounts.models import Account, AccountTransfer
from app.modules.auth.models import RefreshToken
from app.modules.expenses.models import Expense, ExpenseCategory
from app.modules.income.models import Income
from app.modules.notifications.models import Notification, NotificationAction
from app.modules.savings.models import SavingsContribution, SavingsGoal
from app.modules.spaces.models import Space, SpaceMember
from app.modules.users.models import User

__all__ = [
    "Account",
    "AccountTransfer",
    "Expense",
    "ExpenseCategory",
    "Income",
    "Notification",
    "NotificationAction",
    "RefreshToken",
    "SavingsContribution",
    "SavingsGoal",
    "Space",
    "SpaceMember",
    "User",
]
