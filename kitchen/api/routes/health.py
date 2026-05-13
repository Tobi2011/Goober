"""Kitchen health check endpoint."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    """Return kitchen app health status."""
    return {"status": "ok", "app": "kitchen", "version": "0.1.0"}
