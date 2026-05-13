"""Authentication routes for sysadmin dashboard."""
import logging
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from core.auth import verify_password, create_jwt
from core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


class LoginRequest(BaseModel):
    """Login credentials."""
    username: str
    password: str


@router.post("/login")
async def login(request: LoginRequest, response: Response) -> dict:
    """Authenticate and set session cookie."""
    if request.username != settings.dashboard_username:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(request.password, settings.dashboard_password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_jwt({"sub": request.username})
    response.set_cookie(
        key="session",
        value=token,
        httponly=True,
        samesite="strict",
        max_age=settings.session_expire_hours * 3600
    )
    logger.info("Successful login for user: %s", request.username)
    return {"status": "ok"}


@router.post("/logout")
async def logout(response: Response) -> dict:
    """Clear session cookie."""
    response.delete_cookie("session")
    return {"status": "ok"}
