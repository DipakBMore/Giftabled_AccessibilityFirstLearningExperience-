from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from backend.app.core.config import settings

def database_driver_url(url: str) -> str:
    # Neon commonly supplies a PostgreSQL URL without a SQLAlchemy driver.
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url


database_url = database_driver_url(settings.database_url)
connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
engine: Engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)
