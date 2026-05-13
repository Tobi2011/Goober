"""Weekly reports endpoints."""
from fastapi import APIRouter
from core.database import db

router = APIRouter()


@router.get("/reports")
async def list_reports() -> list:
    """Return all weekly reports."""
    return await db.fetchall(
        "SELECT * FROM weekly_reports ORDER BY week_start DESC"
    )


@router.get("/reports/{report_id}")
async def get_report(report_id: int) -> dict | None:
    """Return a specific weekly report."""
    return await db.fetchone(
        "SELECT * FROM weekly_reports WHERE id=?",
        (report_id,)
    )
