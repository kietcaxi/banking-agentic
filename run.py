"""Entrypoint: chạy FastAPI server bằng uvicorn."""

import uvicorn

from app.core.settings import settings


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=False,
    )
