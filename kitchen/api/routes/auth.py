"""Kitchen PIN authentication."""
import logging
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel
from core.auth import verify_pin, create_jwt
from core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


class PinRequest(BaseModel):
    """PIN login request."""
    pin: str


@router.post("/login")
async def login(request: PinRequest, response: Response) -> dict:
    """Authenticate with PIN and set session cookie."""
    if not verify_pin(request.pin, settings.kitchen_pin_hash):
        raise HTTPException(status_code=401, detail="Invalid PIN")

    token = create_jwt(
        {"sub": "kitchen_user"},
        expire_hours=settings.kitchen_session_days * 24
    )
    response.set_cookie(
        key="kitchen_session",
        value=token,
        httponly=True,
        samesite="strict",
        max_age=settings.kitchen_session_days * 86400
    )
    return {"status": "ok"}
