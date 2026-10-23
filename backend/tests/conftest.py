import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker


@pytest.fixture(scope="session")
def client():
    test_url = os.environ.get("FLOWOPS_TEST_DATABASE_URL")
    if not test_url:
        pytest.skip("Set FLOWOPS_TEST_DATABASE_URL to the isolated PostgreSQL test database")
    if make_url(test_url).database != "flowops_test":
        pytest.fail("Refusing to migrate a test URL unless its database is named flowops_test")

    os.environ["DATABASE_URL"] = test_url
    os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-tests"
    engine = create_engine(test_url)
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))

    backend_dir = Path(__file__).resolve().parents[1]
    config = Config(str(backend_dir / "alembic.ini"))
    command.upgrade(config, "head")

    from app.core.database import get_db
    from app.main import app

    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()
