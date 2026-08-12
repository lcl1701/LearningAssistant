"""FastAPI application factory."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from src.api.routes import router
from src.config.settings import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — setup and teardown."""
    logger.info(f"Starting grill-me in {settings.app_env} mode")
    yield
    logger.info("Shutting down grill-me")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Grill Me - 学习助手",
        description="文章整理与知识库构建 Agent API",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router)

    # Include test routes in development mode
    if settings.app_env == "development":
        from src.api.routes_test import test_router

        app.include_router(test_router)
        logger.info("Test routes enabled (development mode)")

    return app