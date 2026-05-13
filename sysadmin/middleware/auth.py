"""JWT authentication middleware for sysadmin dashboard."""
import logging
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from core.auth import verify_jwt

logger = logging.getLogger(__name__)

EXCLUDED_PATHS = {"/health", "/auth/login", "/auth/logout", "/ws"}


class AuthMiddleware(BaseHTTPMiddleware):
    """Verify JWT session cookie on all protected routes."""

    async def dispatch(self, request: Request, call_next) -> Response:
        """Check authentication before passing request through."""
        path = request.url.path

        # Allow excluded paths and static files
        if any(path.startswith(p) for p in EXCLUDED_PATHS) or path.startswith("/static"):
            return await call_next(request)

        token = request.cookies.get("session")
        if not token or not verify_jwt(token):
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "Not authenticated"}, status_code=401)

        return await call_next(request)
