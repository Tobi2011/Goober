"""Recipe management endpoints."""
from fastapi import APIRouter
from core.database import db

router = APIRouter()


@router.get("/recipes")
async def list_recipes() -> list:
    """Return all active recipes."""
    return await db.fetchall(
        "SELECT * FROM suggestable_recipes LIMIT 50"
    )


@router.get("/recipes/{recipe_id}")
async def get_recipe(recipe_id: int) -> dict | None:
    """Return a specific recipe with full details."""
    return await db.fetchone(
        "SELECT * FROM recipes WHERE id=?", (recipe_id,)
    )


@router.post("/recipes/{recipe_id}/rate")
async def rate_recipe(recipe_id: int, rating: dict) -> dict:
    """Rate a recipe 1-5."""
    score = max(1, min(5, int(rating.get("rating", 3))))
    await db.execute(
        "UPDATE recipes SET rating=?, times_made=times_made+1 WHERE id=?",
        (score, recipe_id)
    )
    await db.commit()
    return {"status": "ok"}


@router.post("/recipes/{recipe_id}/ban")
async def ban_recipe(recipe_id: int, reason: dict) -> dict:
    """Ban a recipe from future suggestions."""
    await db.execute(
        "UPDATE recipes SET status='banned', ban_reason=? WHERE id=?",
        (reason.get("reason", ""), recipe_id)
    )
    await db.commit()
    return {"status": "ok"}
