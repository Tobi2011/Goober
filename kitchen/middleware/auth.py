"""PIN authentication middleware for kitchen app."""
import logging
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from core.auth import verify_jwt

logger = logging.getLogger(__name__)

EXCLUDED_PATHS = {"/health", "/auth/login", "/ws"}


class KitchenAuthMiddleware(BaseHTTPMiddleware):
    """Verify kitchen session cookie or API key."""

    async def dispatch(self, request: Request, call_next) -> Response:
        """Check authentication before processing request."""
        path = request.url.path

        if any(path.startswith(p) for p in EXCLUDED_PATHS) or path.startswith("/static"):
            return await call_next(request)

        # Check API key header
        from core.config import settings
        api_key = request.headers.get("X-API-Key")
        if api_key and api_key == settings.kitchen_api_key:
            return await call_next(request)

        # Check session cookie
        token = request.cookies.get("kitchen_session")
        if token and verify_jwt(token):
            return await call_next(request)

        from fastapi.responses import JSONResponse
        return JSONResponse({"detail": "Not authenticated"}, status_code=401)
