"""Backward-compatible re-export; use ``app.routes.auth_routes``."""

from app.routes.auth_routes import router

__all__ = ["router"]
