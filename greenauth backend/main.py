"""Application entrypoint for ASGI servers (uvicorn, gunicorn)."""

from app.main import app

__all__ = ["app"]
