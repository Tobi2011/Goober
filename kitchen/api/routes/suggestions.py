"""Meal suggestion endpoints."""
from fastapi import APIRouter
from core.database import db

router = APIRouter()


@router.get("/suggestions")
async def get_suggestions() -> dict:
    """Return today's meal suggestions from saved recipes."""
    breakfast = await db.fetchall(
        "SELECT * FROM suggestable_recipes WHERE meal_type='breakfast' LIMIT 1"
    )
    lunch = await db.fetchall(
        "SELECT * FROM suggestable_recipes WHERE meal_type='lunch' LIMIT 1"
    )
    dinner = await db.fetchall(
        "SELECT * FROM suggestable_recipes WHERE meal_type='dinner' LIMIT 1"
    )
    return {
        "breakfast": breakfast[0] if breakfast else None,
        "lunch": lunch[0] if lunch else None,
        "dinner": dinner[0] if dinner else None,
    }
