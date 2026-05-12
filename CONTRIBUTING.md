# Contributing — Goober Platform

## New App Checklist
Every app added to goober-platform must satisfy this checklist before it is considered complete.

### Required Files
- [ ] `{appname}/main.py` — FastAPI entry point following standard template
- [ ] `{appname}/requirements.txt` — app-specific dependencies
- [ ] `{appname}/api/routes/health.py` — /health endpoint
- [ ] `{appname}/api/routes/auth.py` — login/logout
- [ ] `{appname}/middleware/auth.py` — authentication middleware
- [ ] `systemd/goober-{appname}.service` — systemd service file
- [ ] `docs/apps/{appname}.md` — app documentation
- [ ] Entry added to `scripts/healthcheck.sh`
- [ ] Entry added to `ARCHITECTURE.md` services table
- [ ] Port registered in port registry below

### Required Behavior
- [ ] /health endpoint returns `{"status": "ok", "app": "{appname}", "version": "0.1.0"}`
- [ ] Imports from core/ only — never from other apps
- [ ] All routes protected by auth middleware (except /health and /auth/*)
- [ ] Logs using Python logging module — never print()
- [ ] Reads all config from core/config.py Settings class
- [ ] Runs on assigned port from port registry
- [ ] Static files served from {appname}/app/dist/

## Port Registry
| Port | App | Status |
|------|-----|--------|
| 8000 | sysadmin | active |
| 8001 | kitchen | active |
| 8002 | next app | available |
| 8003 | reserved | available |

## Standard main.py Template
Every app's main.py must follow this pattern:

```python
"""
{AppName} — Goober Platform
{One line description of what this app does.}
"""
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from core.config import settings
from core.database import db

from .middleware.auth import AuthMiddleware
from .middleware.security_headers import SecurityHeadersMiddleware
from .api.routes import health, auth

logger = logging.getLogger(__name__)

app = FastAPI(title="{AppName}", version="0.1.0")

# Middleware — always register in this exact order
app.add_middleware(TrustedHostMiddleware,
    allowed_hosts=settings.allowed_hosts.split(","))
app.add_middleware(RateLimitMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(AuthMiddleware,
    exclude_paths=["/health", "/auth/login", "/static"])

# Routers
app.include_router(health.router)
app.include_router(auth.router, prefix="/auth")

# Lifecycle
@app.on_event("startup")
async def startup() -> None:
    """Initialize database connection on startup."""
    await db.connect()
    logger.info("{AppName} started on port %s", settings.{appname}_port)

@app.on_event("shutdown")
async def shutdown() -> None:
    """Close database connection on shutdown."""
    await db.close()
    logger.info("{AppName} shutting down")

# Serve frontend
app.mount("/", StaticFiles(directory="app/dist", html=True), name="static")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.{appname}_port,
        reload=False,
        log_level="info"
    )
```

## Standard /health Endpoint
Every app must have this exact health endpoint:

```python
"""Health check route."""
from fastapi import APIRouter
from core.config import settings

router = APIRouter()

@router.get("/health")
async def health() -> dict:
    """Return app health status."""
    return {
        "status": "ok",
        "app": "{appname}",
        "version": "0.1.0"
    }
```

## Standard systemd Service Template

```ini
[Unit]
Description=Goober {AppName}
After=network.target ollama.service
Requires=ollama.service

[Service]
Type=exec
User=gooby
WorkingDirectory=/home/gooby/repos/goober-platform/{appname}
EnvironmentFile=/home/gooby/repos/goober-platform/.env
ExecStart=/home/gooby/repos/goober-platform/venv/bin/python main.py
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

## Adding to healthcheck.sh
When registering a new app, add these two lines to scripts/healthcheck.sh
in the Apps section:

```bash
check_port "{AppName}" "{port}"
check "{AppName} Health" "http://localhost:{port}/health"
```

## Code Standards Summary
- Python 3.12+ with type hints everywhere
- Async/await for all IO
- Docstrings on all functions and classes — one paragraph, not verbose
- No inline comments unless genuinely non-obvious
- Max 40 lines per function
- PEP 8, line length 88
- logging not print()
- Parameterized SQL always

## App Documentation Template
Every app gets a doc file at docs/apps/{appname}.md:

```markdown
# {AppName}

## Purpose
One paragraph describing what this app does.

## Access
- URL: http://192.168.x.x:{port}
- Auth: {auth method}
- Access: {who can access}

## API Endpoints
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | /health | none | Health check |
| POST | /auth/login | none | Login |

## Agent
- Model: {model}
- Tools: {list of tools}
- Cron jobs: {list if any}

## Files Managed
{list any markdown or data files the agent reads/writes}
```
