"""Approval queue endpoints."""
import logging
from fastapi import APIRouter
from pydantic import BaseModel
from core.database import db

logger = logging.getLogger(__name__)
router = APIRouter()


class ApprovalDecision(BaseModel):
    """Decision on a pending approval."""
    status: str
    reviewer_notes: str | None = None


@router.get("/approvals")
async def list_approvals() -> list:
    """Return all pending approvals."""
    return await db.fetchall(
        "SELECT * FROM pending_approvals ORDER BY created_at ASC"
    )


@router.post("/approvals/{approval_id}")
async def decide_approval(approval_id: int, decision: ApprovalDecision) -> dict:
    """Approve or deny a pending action."""
    await db.execute(
        """UPDATE approval_queue
           SET status=?, reviewer_notes=?, reviewed_at=CURRENT_TIMESTAMP
           WHERE id=?""",
        (decision.status, decision.reviewer_notes, approval_id)
    )
    await db.commit()
    logger.info("Approval %d: %s", approval_id, decision.status)
    return {"status": "ok", "decision": decision.status}
