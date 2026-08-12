"""API layer for the learning assistant."""

from .fastapp import create_app
from .routes import router

__all__ = ["create_app", "router"]