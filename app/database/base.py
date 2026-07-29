"""
app/database/base.py
─────────────────────
Declarative base that all SQLAlchemy models inherit from.

Import this module (not the models themselves) in alembic/env.py so that
Alembic can discover all tables via ``Base.metadata``.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """
    Project-wide SQLAlchemy declarative base.

    All model classes should inherit from this class::

        from app.database.base import Base

        class User(Base):
            __tablename__ = "users"
            ...
    """
