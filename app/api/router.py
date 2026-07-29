"""
app/api/router.py
──────────────────
Central API router that aggregates all feature routers under a versioned prefix.

Mount this in ``app/main.py`` with::

    from app.api.router import api_router
    app.include_router(api_router)
"""

from fastapi import APIRouter

from app.api.routes.auth import router as auth_router
from app.api.routes.health import router as health_router
from app.api.routes.upload import router as upload_router
from app.api.routes.log_parser import router as log_parser_router    # Phase 2
from app.api.routes.analytics import router as analytics_router      # Phase 3
from app.api.routes.system import router as system_router            # Phase 4
from app.api.routes.reports import router as reports_router          # Phase 4

# All routes are served under /api/v1
api_router = APIRouter(prefix="/api/v1")

api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(upload_router)
api_router.include_router(log_parser_router)   # Phase 2
api_router.include_router(analytics_router)    # Phase 3
api_router.include_router(system_router)       # Phase 4
api_router.include_router(reports_router)      # Phase 4


