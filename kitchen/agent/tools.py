"""Kitchen agent tools — file operations and recipe search."""
import logging
from pathlib import Path
from core.config import settings

logger = logging.getLogger(__name__)


def _workspace_path(filename: str) -> Path:
    """Return absolute path to a workspace file."""
    return Path(settings.kitchen_workspace) / filename


async def read_pantry() -> str:
    """Read and return contents of PANTRY.md."""
    path = _workspace_path("PANTRY.md")
    if not path.exists():
        return "# PANTRY.md\n\n_Empty pantry_"
    return path.read_text()


async def write_pantry(content: str) -> bool:
    """Write updated contents to PANTRY.md."""
    path = _workspace_path("PANTRY.md")
    path.write_text(content)
    logger.info("PANTRY.md updated")
    return True


async def read_shopping_list() -> str:
    """Read and return contents of SHOPPING.md."""
    path = _workspace_path("SHOPPING.md")
    if not path.exists():
        return "# Shopping List\n"
    return path.read_text()


async def add_to_shopping_list(item: str) -> bool:
    """Append an item to SHOPPING.md."""
    path = _workspace_path("SHOPPING.md")
    current = path.read_text() if path.exists() else "# Shopping List\n"
    if f"- {item}" not in current:
        path.write_text(current.rstrip() + f"\n- [ ] {item}\n")
    logger.info("Added to shopping list: %s", item)
    return True


async def read_recipes() -> str:
    """Read and return contents of RECIPES.md."""
    path = _workspace_path("RECIPES.md")
    if not path.exists():
        return "# Saved Recipes\n"
    return path.read_text()
