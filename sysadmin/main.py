"""Sysadmin dashboard — FastAPI entry point."""
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pathlib import Path

from core.config import settings
from core.database import db
from core.message_bus import message_bus

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Goober Sysadmin", version="0.1.0")

# Middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.allowed_hosts.split(",") + ["*"]
)

# Routes
from sysadmin.api.routes import health, auth, metrics, approvals
app.include_router(health.router)
app.include_router(auth.router, prefix="/auth")
app.include_router(metrics.router, prefix="/api")
app.include_router(approvals.router, prefix="/api")

# Static files
dist_path = Path(__file__).parent / "dashboard" / "dist"
if dist_path.exists():
    app.mount("/", StaticFiles(directory=str(dist_path), html=True), name="static")


@app.on_event("startup")
async def startup() -> None:
    """Initialize services on startup."""
    await db.connect()
    logger.info("Sysadmin dashboard started on port %s", settings.sysadmin_port)


@app.on_event("shutdown")
async def shutdown() -> None:
    """Clean up on shutdown."""
    await db.close()
    logger.info("Sysadmin dashboard shutting down")


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.sysadmin_port,
        reload=False,
        log_level="info"
    )
