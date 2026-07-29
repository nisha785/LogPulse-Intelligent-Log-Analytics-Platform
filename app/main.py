"""
app/main.py
────────────
LogPulse FastAPI application factory.

Responsibilities:
  - Initialise logging before anything else.
  - Create the FastAPI application instance.
  - Register CORS, global exception handlers, and lifespan events.
  - Mount the versioned API router.
  - Expose a root redirect to the interactive docs.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from jose import JWTError

from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import LogPulseException
from app.core.logging import setup_logging
from app.database.session import check_db_connection, engine
from app.database.base import Base

# ── Bootstrap logging immediately ─────────────────────────────────────────────
setup_logging()
logger = logging.getLogger(__name__)


# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan handler (replaces deprecated on_event decorators).

    Startup:
      - Verify database connectivity.
      - Create tables that do not yet exist (development convenience).

    Shutdown:
      - Dispose the connection pool gracefully.
    """
    # ── Startup ──────────────────────────────────────────────────────────
    logger.info("=" * 51)
    logger.info(" %s v%s  (%s) starting up ...", settings.app_name, settings.app_version, settings.app_env)
    logger.info("=" * 51)

    if check_db_connection():
        logger.info("Database connection established.")
        # In development, auto-create tables.
        # In production, rely solely on Alembic migrations.
        if settings.app_env == "development":
            # Import models so Base.metadata knows about them
            import app.models  # noqa: F401
            Base.metadata.create_all(bind=engine)
            logger.info("Tables ensured via Base.metadata.create_all().")
    else:
        logger.critical(
            "Cannot reach the database at startup! "
            "Check DB_HOST / DB_PORT / DB_NAME in your .env file."
        )

    yield  # ← application runs here

    # ── Shutdown ─────────────────────────────────────────────────────────
    # Phase 3: stop the PySpark session if it was started
    try:
        from app.analytics.spark_engine import stop_spark
        stop_spark()
    except Exception:
        pass  # Safe: Spark may never have been initialised

    engine.dispose()
    logger.info("%s shut down cleanly.", settings.app_name)


# ── Application factory ────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "**LogPulse** – Intelligent Log Analytics Platform\n\n"
            "Phase 1: Foundation — authentication, file upload, and metadata storage."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── CORS ─────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Global exception handlers ─────────────────────────────────────────
    @app.exception_handler(LogPulseException)
    async def logpulse_exception_handler(
        request: Request, exc: LogPulseException
    ) -> JSONResponse:
        logger.error("LogPulseException on %s: %s", request.url.path, exc.message)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": exc.message},
        )

    @app.exception_handler(JWTError)
    async def jwt_exception_handler(
        request: Request, exc: JWTError
    ) -> JSONResponse:
        logger.warning("Unhandled JWTError on %s: %s", request.url.path, exc)
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Invalid or expired token."},
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Unhandled exception on %s", request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An unexpected internal server error occurred."},
        )

    # ── Routers ───────────────────────────────────────────────────────────
    app.include_router(api_router)

    # ── Root redirect ─────────────────────────────────────────────────────
    @app.get("/", include_in_schema=False)
    async def root() -> RedirectResponse:
        return RedirectResponse(url="/docs")

    return app


# ── WSGI/ASGI entry point ────────────────────────────────────────────────────
app: FastAPI = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
