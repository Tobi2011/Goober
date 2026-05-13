"""Kitchen app — FastAPI entry point."""
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pathlib import Path

from core.config import settings
from core.database import db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Goober Kitchen", version="0.1.0")

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.allowed_hosts.split(",") + ["*"]
)

from kitchen.api.routes import health, auth, pantry, shopping, recipes, suggestions, chat
app.include_router(health.router)
app.include_router(auth.router, prefix="/auth")
app.include_router(pantry.router, prefix="/api/kitchen")
app.include_router(shopping.router, prefix="/api/kitchen")
app.include_router(recipes.router, prefix="/api/kitchen")
app.include_router(suggestions.router, prefix="/api/kitchen")
app.include_router(chat.router, prefix="/api/kitchen")

dist_path = Path(__file__).parent / "app" / "dist"
if dist_path.exists():
    app.mount("/", StaticFiles(directory=str(dist_path), html=True), name="static")


@app.on_event("startup")
async def startup() -> None:
    """Initialize on startup."""
    await db.connect()
    logger.info("Kitchen app started on port %s", settings.kitchen_port)


@app.on_event("shutdown")
async def shutdown() -> None:
    """Clean up on shutdown."""
    await db.close()


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.kitchen_port,
        reload=False,
        log_level="info"
    )
