from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.activities.router import router as activities_router
from app.modules.analytics.router import router as analytics_router
from app.modules.areas.router import router as areas_router
from app.modules.auth.router import router as auth_router
from app.modules.goals.router import router as goals_router
from app.modules.habits.router import router as habits_router
from app.modules.schedules.router import router as schedules_router
from app.modules.spaces.router import router as spaces_router
from app.modules.tasks.router import router as tasks_router
from app.modules.users.router import router as users_router

app = FastAPI(
    title="FlowOps API",
    version="1.0.0",
    description="Private personal life operating system API",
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
app.include_router(areas_router, prefix="/api/v1")
app.include_router(goals_router, prefix="/api/v1")
app.include_router(tasks_router, prefix="/api/v1")
app.include_router(habits_router, prefix="/api/v1")
app.include_router(schedules_router, prefix="/api/v1")
app.include_router(activities_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")
