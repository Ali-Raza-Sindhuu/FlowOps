from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.accounts.router import router as accounts_router
from app.modules.auth.router import router as auth_router
from app.modules.expenses.router import router as expenses_router
from app.modules.income.router import router as income_router
from app.modules.notifications.router import router as notifications_router
from app.modules.savings.router import router as savings_router
from app.modules.spaces.router import router as spaces_router
from app.modules.users.router import router as users_router

app = FastAPI(
    title="FlowOps API",
    version="2.0.0",
    description="Private personal expenses, income and savings tracker",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "service": "flowops-backend"}


@app.get("/health/db")
def database_health(db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "postgresql"}
    except Exception as exc:
        raise HTTPException(503, "Database unavailable") from exc


app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(spaces_router, prefix="/api/v1")
app.include_router(expenses_router, prefix="/api/v1")
app.include_router(income_router, prefix="/api/v1")
app.include_router(savings_router, prefix="/api/v1")
app.include_router(accounts_router, prefix="/api/v1")
app.include_router(notifications_router, prefix="/api/v1")
