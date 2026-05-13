"""Pantry management endpoints."""
from pathlib import Path
from fastapi import APIRouter
from core.config import settings

router = APIRouter()


def _pantry_path() -> Path:
    """Return path to PANTRY.md."""
    return Path(settings.kitchen_workspace) / "PANTRY.md"


@router.get("/pantry")
async def get_pantry() -> dict:
    """Return current pantry contents."""
    path = _pantry_path()
    if not path.exists():
        return {"content": "", "path": str(path)}
    return {"content": path.read_text(), "path": str(path)}


@router.post("/pantry")
async def update_pantry(content: dict) -> dict:
    """Update pantry contents."""
    path = _pantry_path()
    path.write_text(content.get("content", ""))
    return {"status": "ok"}
