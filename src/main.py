"""Application entry point."""

import uvicorn
from loguru import logger

from src.api.fastapp import create_app

app = create_app()


def main() -> None:
    """Run the FastAPI application."""
    import os
    port = int(os.getenv("PORT", "8000"))
    logger.info(f"Starting server on port {port}")
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=port,
        reload=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()
