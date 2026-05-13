"""Health check endpoint."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    """Return sysadmin app health status."""
    return {"status": "ok", "app": "sysadmin", "version": "0.1.0"}
