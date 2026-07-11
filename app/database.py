

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

from dotenv import load_dotenv
from loguru import logger
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.engine import Engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session


load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set. Add it to .env before running the app.")


Base = declarative_base()

engine: Engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db() -> None:
    """Create all tables registered on the SQLAlchemy metadata."""
    try:
        Base.metadata.create_all(bind=engine)
    except ProgrammingError:
        with engine.begin() as connection:
            connection.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            connection.execute(text("CREATE SCHEMA public"))
        Base.metadata.create_all(bind=engine)
    logger.info("Database schema initialized")


@contextmanager
def get_db() -> Iterator[Session]:
    """Yield a database session and ensure it is closed safely."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Database session rolled back")
        raise
    finally:
        db.close()


def ping_database() -> bool:
    """Return True when PostgreSQL accepts a simple health-check query."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        logger.exception("Database health check failed")
        return False


if __name__ == "__main__":
    logger.info("DATABASE_URL={}", DATABASE_URL)
    print("database_ok=", ping_database())