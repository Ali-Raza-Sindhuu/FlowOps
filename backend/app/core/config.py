import os


class Settings:
    database_url: str = os.environ["DATABASE_URL"]
    jwt_secret: str = os.environ.get("JWT_SECRET", "")
    access_token_minutes: int = int(os.environ.get("ACCESS_TOKEN_MINUTES", "15"))
    refresh_token_days: int = int(os.environ.get("REFRESH_TOKEN_DAYS", "30"))


settings = Settings()
if not settings.jwt_secret:
    raise RuntimeError("JWT_SECRET must be configured")
