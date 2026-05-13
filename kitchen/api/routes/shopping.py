"""Shopping list endpoints."""
from pathlib import Path
from fastapi import APIRouter
from core.config import settings

router = APIRouter()


def _shopping_path() -> Path:
    """Return path to SHOPPING.md."""
    return Path(settings.kitchen_workspace) / "SHOPPING.md"


@router.get("/shopping")
async def get_shopping_list() -> dict:
    """Return current shopping list."""
    path = _shopping_path()
    if not path.exists():
        return {"content": "", "path": str(path)}
    return {"content": path.read_text(), "path": str(path)}


@router.post("/shopping/add")
async def add_to_shopping_list(item: dict) -> dict:
    """Add an item to the shopping list."""
    path = _shopping_path()
    current = path.read_text() if path.exists() else ""
    item_name = item.get("name", "").strip()
    if item_name and f"- {item_name}" not in current:
        new_line = f"\n- [ ] {item_name}"
        path.write_text(current + new_line)
    return {"status": "ok"}
