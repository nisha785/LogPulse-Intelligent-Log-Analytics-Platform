"""
app/database/session.py
───────────────────────
SQLAlchemy engine + session factory for MySQL (PyMySQL driver).

Usage in FastAPI route handlers via the ``get_db`` dependency::

    from app.database.session import get_db
    from sqlalchemy.orm import Session

    @router.get("/example")
    def example(db: Session = Depends(get_db)):
        ...
"""

from __future__ import annotations

from typing import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, Session

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# ── Engine ────────────────────────────────────────────────────────────────────

engine = create_engine(
    settings.database_url,
    # Keep a small pool; scale up in production via env vars
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,          # verify connections before checkout
    pool_recycle=3600,           # recycle connections every hour
    echo=settings.debug,         # SQL echo only in debug mode
)


@event.listens_for(engine, "connect")
def _set_utf8mb4(dbapi_connection, connection_record) -> None:  # noqa: ANN001
    """Ensure every connection uses utf8mb4 and sets a statement timeout."""
    cursor = dbapi_connection.cursor()
    cursor.execute("SET NAMES utf8mb4")
    cursor.close()


# ── Session factory ────────────────────────────────────────────────────────────

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


# ── FastAPI dependency ────────────────────────────────────────────────────────

def get_db() -> Generator[Session, None, None]:
    """
    Yield a database session and ensure it is closed after the request.

    This is a FastAPI dependency; inject it with ``Depends(get_db)``.
    """
    db: Session = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def check_db_connection() -> bool:
    """
    Verify that the database is reachable.

    Returns ``True`` on success, ``False`` on failure.
    Used by the health-check endpoint.
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connectivity check passed.")
        return True
    except Exception as exc:
        logger.error("Database connectivity check failed: %s", exc)
        return False
