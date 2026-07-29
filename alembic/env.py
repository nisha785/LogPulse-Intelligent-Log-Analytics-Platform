"""
alembic/env.py
───────────────
Alembic migration environment.

Key behaviours:
  - Reads the database URL from the .env file (via app.core.config).
  - Imports all ORM models so that autogenerate can detect schema changes.
  - Supports both offline (SQL script) and online (direct DB) migration modes.
"""

from __future__ import annotations

import os
import sys
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

# ── Make the project root importable ─────────────────────────────────────────
# This allows `from app.xxx import ...` to work when Alembic is run from the
# project root directory.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# ── Load settings & models ────────────────────────────────────────────────────
from app.core.config import settings          # noqa: E402
from app.database.base import Base            # noqa: E402
import app.models                             # noqa: E402, F401 – registers all models

# ── Alembic config object ─────────────────────────────────────────────────────
config = context.config

# Override sqlalchemy.url with the value from our settings.
config.set_main_option("sqlalchemy.url", settings.database_url)

# Set up Python logging from alembic.ini [loggers] section.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadata for autogenerate support.
target_metadata = Base.metadata


# ── Migration helpers ─────────────────────────────────────────────────────────

def run_migrations_offline() -> None:
    """
    Run migrations in "offline" mode (no live DB connection).

    Generates a SQL script instead of executing it.  Useful for review or
    applying migrations in environments without direct DB access.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Run migrations in "online" mode (live DB connection).

    Creates a real connection and applies migrations directly.
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


# ── Entry point ────────────────────────────────────────────────────────────────
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
