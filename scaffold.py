#!/usr/bin/env python3
"""
Goober Platform Scaffold Generator
Run this script to generate all boilerplate files for goober-platform.
Usage: python3 scaffold.py
"""

import os
from pathlib import Path

BASE = Path("/home/gooby/repos/goober-platform")

FILES = {

# ============================================================
# CORE
# ============================================================

"core/__init__.py": '''"""Goober Platform shared core library."""
''',

"core/config.py": '''"""Typed settings loaded from .env file."""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Ports
    sysadmin_port: int = 8000
    kitchen_port: int = 8001
    allowed_hosts: str = "192.168.1.0/24,127.0.0.1,localhost"

    # Sysadmin auth
    dashboard_username: str = "tobi"
    dashboard_password_hash: str = ""
    secret_key: str = ""
    session_expire_hours: int = 24

    # Kitchen auth
    kitchen_pin_hash: str = ""
    kitchen_api_key: str = ""
    kitchen_session_days: int = 7

    # Services
    ollama_host: str = "http://localhost:11434"
    ollama_model_sysadmin: str = "qwen2.5:14b-instruct-q4_K_M"
    ollama_model_kitchen: str = "qwen2.5:14b-instruct-q4_K_M"
    searxng_url: str = "http://localhost:8888"
    db_path: str = "/home/gooby/repos/goober-platform/data/goober.db"

    # Kitchen workspace
    kitchen_workspace: str = "/home/gooby/repos/goober-platform/kitchen/workspace"

    # Monitoring
    monitored_subnet: str = "192.168.1.0/24"

    class Config:
        env_file = "/home/gooby/repos/goober-platform/.env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
''',

"core/database.py": '''"""Async SQLite connection pool via aiosqlite."""
import aiosqlite
import logging
from pathlib import Path
from core.config import settings

logger = logging.getLogger(__name__)


class Database:
    """Manages async SQLite connections."""

    def __init__(self, path: str) -> None:
        self.path = path
        self._conn: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        """Open database connection and enable WAL mode."""
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA journal_mode=WAL")
        await self._conn.execute("PRAGMA foreign_keys=ON")
        await self._conn.commit()
        logger.info("Database connected: %s", self.path)

    async def close(self) -> None:
        """Close database connection."""
        if self._conn:
            await self._conn.close()
            logger.info("Database connection closed")

    async def execute(self, query: str, params: tuple = ()) -> aiosqlite.Cursor:
        """Execute a query and return cursor."""
        return await self._conn.execute(query, params)

    async def executemany(self, query: str, params: list) -> None:
        """Execute a query with multiple parameter sets."""
        await self._conn.executemany(query, params)

    async def fetchone(self, query: str, params: tuple = ()) -> dict | None:
        """Fetch a single row as dict."""
        async with self._conn.execute(query, params) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def fetchall(self, query: str, params: tuple = ()) -> list[dict]:
        """Fetch all rows as list of dicts."""
        async with self._conn.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def commit(self) -> None:
        """Commit current transaction."""
        await self._conn.commit()


db = Database(path=settings.db_path)
''',

"core/message_bus.py": '''"""Asyncio pub/sub event bus for inter-component communication."""
import asyncio
import logging
from collections import defaultdict
from typing import Any, Callable

logger = logging.getLogger(__name__)


class MessageBus:
    """Simple asyncio pub/sub event bus."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[Callable]] = defaultdict(list)

    def subscribe(self, event: str, handler: Callable) -> None:
        """Subscribe a coroutine handler to an event."""
        self._subscribers[event].append(handler)
        logger.debug("Subscribed %s to event: %s", handler.__name__, event)

    def unsubscribe(self, event: str, handler: Callable) -> None:
        """Remove a handler from an event."""
        if handler in self._subscribers[event]:
            self._subscribers[event].remove(handler)

    async def publish(self, event: str, data: Any = None) -> None:
        """Publish an event to all subscribers."""
        handlers = self._subscribers.get(event, [])
        if not handlers:
            return
        logger.debug("Publishing event: %s to %d handlers", event, len(handlers))
        results = await asyncio.gather(
            *[handler(data) for handler in handlers],
            return_exceptions=True
        )
        for result in results:
            if isinstance(result, Exception):
                logger.error("Handler error on event %s: %s", event, result)


message_bus = MessageBus()
''',

"core/ollama_client.py": '''"""Async Ollama HTTP client with streaming support."""
import aiohttp
import json
import logging
from typing import AsyncGenerator
from core.config import settings

logger = logging.getLogger(__name__)


class OllamaClient:
    """Async client for Ollama local inference API."""

    def __init__(self, host: str) -> None:
        self.host = host.rstrip("/")
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=300)
            )
        return self._session

    async def chat(
        self,
        model: str,
        messages: list[dict],
        tools: list[dict] | None = None,
        stream: bool = False,
        num_ctx: int = 16384,
    ) -> AsyncGenerator[str, None]:
        """Send a chat request to Ollama, yielding response chunks."""
        payload: dict = {
            "model": model,
            "messages": messages,
            "stream": stream,
            "options": {"num_ctx": num_ctx},
        }
        if tools:
            payload["tools"] = tools

        session = await self._get_session()
        async with session.post(
            f"{self.host}/api/chat", json=payload
        ) as resp:
            resp.raise_for_status()
            if stream:
                async for line in resp.content:
                    if line.strip():
                        chunk = json.loads(line)
                        content = chunk.get("message", {}).get("content", "")
                        if content:
                            yield content
            else:
                data = await resp.json()
                yield data.get("message", {}).get("content", "")

    async def health(self) -> bool:
        """Check if Ollama is reachable."""
        try:
            session = await self._get_session()
            async with session.get(f"{self.host}/api/tags") as resp:
                return resp.status == 200
        except Exception:
            return False

    async def list_models(self) -> list[dict]:
        """Return list of available models."""
        try:
            session = await self._get_session()
            async with session.get(f"{self.host}/api/tags") as resp:
                data = await resp.json()
                return data.get("models", [])
        except Exception:
            return []

    async def close(self) -> None:
        """Close the HTTP session."""
        if self._session and not self._session.closed:
            await self._session.close()


ollama_client = OllamaClient(host=settings.ollama_host)
''',

"core/auth.py": '''"""Shared authentication utilities — bcrypt hashing and JWT tokens."""
import logging
from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt

from core.config import settings

logger = logging.getLogger(__name__)

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Hash a plain text password with bcrypt."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    """Verify a plain text password against a bcrypt hash."""
    return bcrypt.checkpw(password.encode(), hashed.encode())


def hash_pin(pin: str) -> str:
    """Hash a PIN with bcrypt."""
    return hash_password(pin)


def verify_pin(pin: str, hashed: str) -> bool:
    """Verify a PIN against a bcrypt hash."""
    return verify_password(pin, hashed)


def create_jwt(data: dict, expire_hours: int | None = None) -> str:
    """Create a signed JWT token."""
    payload = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(
        hours=expire_hours or settings.session_expire_hours
    )
    payload["exp"] = expire
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def verify_jwt(token: str) -> dict | None:
    """Verify and decode a JWT token. Returns payload or None."""
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except JWTError as e:
        logger.warning("JWT verification failed: %s", e)
        return None
''',

"core/models.py": '''"""Shared Pydantic models used across apps."""
from datetime import datetime
from typing import Any
from pydantic import BaseModel


class AlertModel(BaseModel):
    """Represents a system alert."""
    id: int | None = None
    severity: str
    category: str
    title: str
    detail: str | None = None
    source: str | None = None
    acknowledged: bool = False
    created_at: datetime | None = None


class MetricsSnapshot(BaseModel):
    """Point-in-time system metrics."""
    cpu_percent: float
    ram_used_gb: float
    ram_total_gb: float
    ram_percent: float
    disk_used_gb: float
    disk_total_gb: float
    disk_percent: float
    gpu_vram_used_gb: float | None = None
    gpu_vram_total_gb: float | None = None
    gpu_utilization: float | None = None
    gpu_temp: float | None = None
    recorded_at: datetime | None = None


class ServiceStatus(BaseModel):
    """Status of a monitored service."""
    name: str
    status: str
    pid: int | None = None
    uptime_seconds: int | None = None


class ApprovalRequest(BaseModel):
    """Pending action waiting for human approval."""
    id: int | None = None
    agent_id: str
    action_pattern: str
    tool_name: str
    tool_params: dict[str, Any]
    reason: str
    risk_assessment: str | None = None
    status: str = "pending"
    created_at: datetime | None = None


class NetworkDevice(BaseModel):
    """A device observed on the local network."""
    mac_address: str
    ip_address: str | None = None
    hostname: str | None = None
    vendor: str | None = None
    device_label: str | None = None
    device_type: str | None = None
    is_trusted: bool = False
    last_seen_at: datetime | None = None
''',

# ============================================================
# PYPROJECT.TOML
# ============================================================

"pyproject.toml": '''[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.backends.legacy:build"

[project]
name = "goober-core"
version = "0.1.0"
description = "Shared core library for goober-platform"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn>=0.30.0",
    "aiosqlite>=0.20.0",
    "aiohttp>=3.10.0",
    "pydantic>=2.8.0",
    "pydantic-settings>=2.4.0",
    "python-jose[cryptography]>=3.3.0",
    "bcrypt>=4.2.0",
    "apscheduler>=3.10.0",
    "psutil>=6.0.0",
    "slowapi>=0.1.9",
]

[tool.setuptools.packages.find]
where = ["."]
include = ["core*"]
''',

# ============================================================
# ENV EXAMPLE
# ============================================================

".env.example": '''# Goober Platform Environment Variables
# Copy to .env and fill in values
# Run: python3 scripts/generate_secrets.py to auto-generate secrets

# Sysadmin auth
DASHBOARD_USERNAME=tobi
DASHBOARD_PASSWORD_HASH=
SECRET_KEY=
SESSION_EXPIRE_HOURS=24

# Kitchen auth
KITCHEN_PIN_HASH=
KITCHEN_API_KEY=
KITCHEN_SESSION_DAYS=7

# Services
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL_SYSADMIN=qwen2.5:14b-instruct-q4_K_M
OLLAMA_MODEL_KITCHEN=qwen2.5:14b-instruct-q4_K_M
SEARXNG_URL=http://localhost:8888
DB_PATH=/home/gooby/repos/goober-platform/data/goober.db

# Network
ALLOWED_HOSTS=192.168.1.0/24,127.0.0.1,localhost
SYSADMIN_PORT=8000
KITCHEN_PORT=8001

# Kitchen workspace
KITCHEN_WORKSPACE=/home/gooby/repos/goober-platform/kitchen/workspace

# Monitoring
MONITORED_SUBNET=192.168.1.0/24
''',

# ============================================================
# GITIGNORE
# ============================================================

".gitignore": '''# Secrets
.env
*.key
*.pem

# Python
__pycache__/
*.py[cod]
*.egg-info/
dist/
build/
.venv/
venv/

# Database
data/*.db
data/*.db-wal
data/*.db-shm

# Logs
*.log
logs/

# Frontend builds
dashboard/dist/
app/dist/
sysadmin/dashboard/dist/
kitchen/app/dist/

# OS
.DS_Store
Thumbs.db

# IDE
.vscode/settings.json
.idea/
''',

# ============================================================
# SCRIPTS
# ============================================================

"scripts/init_db.py": '''#!/usr/bin/env python3
"""Initialize the SQLite database with all required tables."""
import asyncio
import aiosqlite
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS agent_actions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id        TEXT NOT NULL,
    action_type     TEXT NOT NULL,
    tool_name       TEXT,
    tool_params     JSON,
    result          TEXT,
    result_detail   TEXT,
    trust_tier      INTEGER,
    duration_ms     INTEGER,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS agent_messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id        TEXT NOT NULL,
    session_id      TEXT NOT NULL,
    role            TEXT NOT NULL,
    content         TEXT NOT NULL,
    tokens_used     INTEGER,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS trust_ledger (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    action_pattern          TEXT NOT NULL UNIQUE,
    tier                    INTEGER NOT NULL,
    approval_count          INTEGER DEFAULT 0,
    rejection_count         INTEGER DEFAULT 0,
    auto_approved           BOOLEAN DEFAULT FALSE,
    auto_approve_threshold  INTEGER DEFAULT 5,
    promoted_at             DATETIME,
    revoked_at              DATETIME,
    notes                   TEXT,
    created_at              DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at              DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS approval_queue (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id        TEXT NOT NULL,
    action_pattern  TEXT NOT NULL,
    tool_name       TEXT NOT NULL,
    tool_params     JSON NOT NULL,
    reason          TEXT NOT NULL,
    risk_assessment TEXT,
    status          TEXT DEFAULT \'pending\',
    reviewed_at     DATETIME,
    reviewer_notes  TEXT,
    expires_at      DATETIME,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS system_metrics (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    cpu_percent         REAL,
    cpu_temp            REAL,
    ram_used_gb         REAL,
    ram_total_gb        REAL,
    ram_percent         REAL,
    disk_used_gb        REAL,
    disk_total_gb       REAL,
    disk_percent        REAL,
    disk_read_mbps      REAL,
    disk_write_mbps     REAL,
    gpu_vram_used_gb    REAL,
    gpu_vram_total_gb   REAL,
    gpu_utilization     REAL,
    gpu_temp            REAL,
    gpu_power_w         REAL,
    ollama_active_models JSON,
    ollama_request_count INTEGER,
    recorded_at         DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS service_status (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    service_name    TEXT NOT NULL,
    status          TEXT NOT NULL,
    pid             INTEGER,
    uptime_seconds  INTEGER,
    restart_count   INTEGER DEFAULT 0,
    last_restart_at DATETIME,
    recorded_at     DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS alerts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    severity        TEXT NOT NULL,
    category        TEXT NOT NULL,
    title           TEXT NOT NULL,
    detail          TEXT,
    source          TEXT,
    acknowledged    BOOLEAN DEFAULT FALSE,
    acknowledged_at DATETIME,
    auto_resolved   BOOLEAN DEFAULT FALSE,
    resolved_at     DATETIME,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS network_devices (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    mac_address     TEXT UNIQUE NOT NULL,
    ip_address      TEXT,
    hostname        TEXT,
    vendor          TEXT,
    device_label    TEXT,
    device_type     TEXT,
    is_trusted      BOOLEAN DEFAULT FALSE,
    first_seen_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_seen_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    notes           TEXT
);

CREATE TABLE IF NOT EXISTS device_ip_history (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    mac_address     TEXT NOT NULL,
    ip_address      TEXT NOT NULL,
    seen_at         DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (mac_address) REFERENCES network_devices(mac_address)
);

CREATE TABLE IF NOT EXISTS network_connections (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    protocol        TEXT,
    local_ip        TEXT,
    local_port      INTEGER,
    remote_ip       TEXT,
    remote_port     INTEGER,
    remote_hostname TEXT,
    state           TEXT,
    process_name    TEXT,
    process_pid     INTEGER,
    is_flagged      BOOLEAN DEFAULT FALSE,
    flag_reason     TEXT,
    recorded_at     DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS network_traffic_summary (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    destination_ip      TEXT,
    destination_host    TEXT,
    destination_port    INTEGER,
    process_name        TEXT,
    connection_count    INTEGER DEFAULT 1,
    first_seen_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_seen_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_approved         BOOLEAN DEFAULT FALSE,
    is_flagged          BOOLEAN DEFAULT FALSE,
    flag_reason         TEXT
);

CREATE TABLE IF NOT EXISTS cve_findings (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    cve_id              TEXT NOT NULL,
    package_name        TEXT NOT NULL,
    installed_version   TEXT,
    fixed_version       TEXT,
    severity            TEXT,
    cvss_score          REAL,
    description         TEXT,
    patch_available     BOOLEAN DEFAULT FALSE,
    status              TEXT DEFAULT \'open\',
    accepted_risk_reason TEXT,
    first_seen_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
    patched_at          DATETIME,
    updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS security_events (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type      TEXT NOT NULL,
    source_ip       TEXT,
    source_hostname TEXT,
    source_country  TEXT,
    target_service  TEXT,
    attempt_count   INTEGER,
    action_taken    TEXT,
    raw_log         TEXT,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS file_integrity (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    file_path       TEXT NOT NULL,
    expected_hash   TEXT NOT NULL,
    last_hash       TEXT,
    status          TEXT DEFAULT \'ok\',
    last_checked_at DATETIME,
    changed_at      DATETIME,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS weekly_reports (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    report_type     TEXT NOT NULL,
    week_start      DATE NOT NULL,
    week_end        DATE NOT NULL,
    summary         TEXT,
    metrics_snapshot JSON,
    alerts_count    INTEGER,
    actions_taken   INTEGER,
    actions_queued  INTEGER,
    raw_data        JSON,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS recipes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    url             TEXT UNIQUE,
    source_site     TEXT,
    meal_type       TEXT,
    cuisine         TEXT,
    prep_time_min   INTEGER,
    cook_time_min   INTEGER,
    servings        INTEGER,
    ingredients     JSON,
    instructions    TEXT,
    rating          INTEGER,
    times_suggested INTEGER DEFAULT 0,
    times_made      INTEGER DEFAULT 0,
    last_suggested_at DATETIME,
    last_made_at    DATETIME,
    status          TEXT DEFAULT \'active\',
    ban_reason      TEXT,
    notes           TEXT,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pantry_history (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name       TEXT NOT NULL,
    change_type     TEXT NOT NULL,
    quantity_before TEXT,
    quantity_after  TEXT,
    location        TEXT,
    changed_by      TEXT DEFAULT \'user\',
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS meal_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id       INTEGER,
    meal_type       TEXT,
    notes           TEXT,
    rating          INTEGER,
    made_at         DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id)
);

CREATE TABLE IF NOT EXISTS shopping_history (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name       TEXT NOT NULL,
    action          TEXT NOT NULL,
    added_by        TEXT DEFAULT \'user\',
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE VIEW IF NOT EXISTS latest_metrics AS
SELECT * FROM system_metrics ORDER BY recorded_at DESC LIMIT 1;

CREATE VIEW IF NOT EXISTS unknown_devices AS
SELECT * FROM network_devices
WHERE device_label IS NULL AND is_trusted = FALSE
ORDER BY last_seen_at DESC;

CREATE VIEW IF NOT EXISTS open_cves AS
SELECT * FROM cve_findings
WHERE status = \'open\'
ORDER BY cvss_score DESC;

CREATE VIEW IF NOT EXISTS suggestable_recipes AS
SELECT * FROM recipes
WHERE status = \'active\'
AND (last_suggested_at IS NULL
     OR last_suggested_at < datetime(\'now\', \'-14 days\'))
ORDER BY rating DESC, times_made DESC;

CREATE VIEW IF NOT EXISTS pending_approvals AS
SELECT * FROM approval_queue
WHERE status = \'pending\'
AND (expires_at IS NULL OR expires_at > datetime(\'now\'))
ORDER BY created_at ASC;
"""


async def init_db() -> None:
    """Create all tables and views."""
    db_path = settings.db_path
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    print(f"Initializing database at {db_path}...")
    async with aiosqlite.connect(db_path) as db:
        await db.executescript(SCHEMA)
        await db.commit()
    print("Database initialized successfully.")


if __name__ == "__main__":
    asyncio.run(init_db())
''',

"scripts/generate_secrets.py": '''#!/usr/bin/env python3
"""Generate secure secrets and write .env file."""
import secrets
import sys
import getpass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import bcrypt
except ImportError:
    print("Installing bcrypt...")
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "bcrypt", "--break-system-packages"])
    import bcrypt


def hash_password(password: str) -> str:
    """Hash a password with bcrypt."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def main() -> None:
    """Prompt for credentials and generate .env file."""
    env_path = Path("/home/gooby/repos/goober-platform/.env")

    print("=== Goober Platform Secret Generator ===")
    print()

    # Dashboard credentials
    dashboard_password = getpass.getpass("Enter sysadmin dashboard password: ")
    dashboard_hash = hash_password(dashboard_password)

    # Kitchen PIN
    kitchen_pin = getpass.getpass("Enter kitchen PIN (4-6 digits): ")
    kitchen_hash = hash_password(kitchen_pin)

    # Generate random secrets
    secret_key = secrets.token_hex(32)
    kitchen_api_key = secrets.token_urlsafe(32)

    env_content = f"""# Goober Platform — Generated by scripts/generate_secrets.py
# DO NOT COMMIT THIS FILE

# Sysadmin auth
DASHBOARD_USERNAME=tobi
DASHBOARD_PASSWORD_HASH={dashboard_hash}
SECRET_KEY={secret_key}
SESSION_EXPIRE_HOURS=24

# Kitchen auth
KITCHEN_PIN_HASH={kitchen_hash}
KITCHEN_API_KEY={kitchen_api_key}
KITCHEN_SESSION_DAYS=7

# Services
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL_SYSADMIN=qwen2.5:14b-instruct-q4_K_M
OLLAMA_MODEL_KITCHEN=qwen2.5:14b-instruct-q4_K_M
SEARXNG_URL=http://localhost:8888
DB_PATH=/home/gooby/repos/goober-platform/data/goober.db

# Network
ALLOWED_HOSTS=192.168.1.0/24,127.0.0.1,localhost
SYSADMIN_PORT=8000
KITCHEN_PORT=8001

# Kitchen workspace
KITCHEN_WORKSPACE=/home/gooby/repos/goober-platform/kitchen/workspace

# Monitoring
MONITORED_SUBNET=192.168.1.0/24
"""

    env_path.write_text(env_content)
    env_path.chmod(0o600)
    print(f"\\n.env written to {env_path}")
    print(f"Kitchen API key: {kitchen_api_key}")
    print("\\nDone! Run scripts/init_db.py next.")


if __name__ == "__main__":
    main()
''',

"scripts/setup.sh": '''#!/bin/bash
# Goober Platform — First time setup
# Usage: bash scripts/setup.sh

set -e

BASE="/home/gooby/repos/goober-platform"
VENV="$BASE/venv"

echo "=== Goober Platform Setup ==="
echo ""

# Create venv with Python 3.12
echo "Creating Python virtual environment..."
python3.12 -m venv "$VENV" || python3 -m venv "$VENV"
source "$VENV/bin/activate"

# Upgrade pip
pip install --upgrade pip

# Install core as editable package
echo "Installing core library..."
pip install -e "$BASE"

# Install app dependencies
echo "Installing sysadmin dependencies..."
pip install -r "$BASE/sysadmin/requirements.txt"

echo "Installing kitchen dependencies..."
pip install -r "$BASE/kitchen/requirements.txt"

# Create data directory
mkdir -p "$BASE/data"

# Initialize database
echo "Initializing database..."
python "$BASE/scripts/init_db.py"

# Generate secrets
echo ""
echo "Generating secrets..."
python "$BASE/scripts/generate_secrets.py"

# Install systemd services
echo ""
echo "Installing systemd services..."
sudo cp "$BASE/systemd/goober-sysadmin.service" /etc/systemd/system/
sudo cp "$BASE/systemd/goober-kitchen.service" /etc/systemd/system/
sudo systemctl daemon-reload

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Next steps:"
echo "  1. sudo systemctl enable goober-sysadmin goober-kitchen"
echo "  2. sudo systemctl start goober-sysadmin goober-kitchen"
echo "  3. bash scripts/healthcheck.sh"
''',

# ============================================================
# SYSTEMD
# ============================================================

"systemd/goober-sysadmin.service": '''[Unit]
Description=Goober Sysadmin Dashboard
After=network.target ollama.service
Requires=ollama.service

[Service]
Type=exec
User=gooby
WorkingDirectory=/home/gooby/repos/goober-platform/sysadmin
EnvironmentFile=/home/gooby/repos/goober-platform/.env
ExecStart=/home/gooby/repos/goober-platform/venv/bin/python main.py
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
''',

"systemd/goober-kitchen.service": '''[Unit]
Description=Goober Kitchen App
After=network.target ollama.service
Requires=ollama.service

[Service]
Type=exec
User=gooby
WorkingDirectory=/home/gooby/repos/goober-platform/kitchen
EnvironmentFile=/home/gooby/repos/goober-platform/.env
ExecStart=/home/gooby/repos/goober-platform/venv/bin/python main.py
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
''',

# ============================================================
# SYSADMIN APP
# ============================================================

"sysadmin/requirements.txt": '''fastapi>=0.115.0
uvicorn>=0.30.0
aiosqlite>=0.20.0
aiohttp>=3.10.0
pydantic>=2.8.0
pydantic-settings>=2.4.0
python-jose[cryptography]>=3.3.0
bcrypt>=4.2.0
apscheduler>=3.10.0
psutil>=6.0.0
slowapi>=0.1.9
langgraph>=0.2.0
langchain-community>=0.3.0
''',

"sysadmin/__init__.py": '"""Goober sysadmin dashboard app."""\n',

"sysadmin/main.py": '''"""Sysadmin dashboard — FastAPI entry point."""
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pathlib import Path

from core.config import settings
from core.database import db
from core.message_bus import message_bus

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Goober Sysadmin", version="0.1.0")

# Middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.allowed_hosts.split(",") + ["*"]
)

# Routes
from sysadmin.api.routes import health, auth, metrics, approvals
app.include_router(health.router)
app.include_router(auth.router, prefix="/auth")
app.include_router(metrics.router, prefix="/api")
app.include_router(approvals.router, prefix="/api")

# Static files
dist_path = Path(__file__).parent / "dashboard" / "dist"
if dist_path.exists():
    app.mount("/", StaticFiles(directory=str(dist_path), html=True), name="static")


@app.on_event("startup")
async def startup() -> None:
    """Initialize services on startup."""
    await db.connect()
    logger.info("Sysadmin dashboard started on port %s", settings.sysadmin_port)


@app.on_event("shutdown")
async def shutdown() -> None:
    """Clean up on shutdown."""
    await db.close()
    logger.info("Sysadmin dashboard shutting down")


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.sysadmin_port,
        reload=False,
        log_level="info"
    )
''',

"sysadmin/api/__init__.py": '"""Sysadmin API package."""\n',
"sysadmin/api/routes/__init__.py": '"""Sysadmin route handlers."""\n',

"sysadmin/api/routes/health.py": '''"""Health check endpoint."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    """Return sysadmin app health status."""
    return {"status": "ok", "app": "sysadmin", "version": "0.1.0"}
''',

"sysadmin/api/routes/auth.py": '''"""Authentication routes for sysadmin dashboard."""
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
''',

"sysadmin/api/routes/metrics.py": '''"""System metrics endpoints."""
import logging
import psutil
import subprocess
from fastapi import APIRouter
from core.database import db

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/metrics/system")
async def get_system_metrics() -> dict:
    """Return current system metrics."""
    cpu = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    metrics = {
        "cpu_percent": cpu,
        "ram_used_gb": round(ram.used / 1024**3, 2),
        "ram_total_gb": round(ram.total / 1024**3, 2),
        "ram_percent": ram.percent,
        "disk_used_gb": round(disk.used / 1024**3, 2),
        "disk_total_gb": round(disk.total / 1024**3, 2),
        "disk_percent": disk.percent,
    }

    # GPU metrics via nvidia-smi
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            parts = result.stdout.strip().split(",")
            metrics["gpu_utilization"] = float(parts[0].strip())
            metrics["gpu_vram_used_gb"] = round(float(parts[1].strip()) / 1024, 2)
            metrics["gpu_vram_total_gb"] = round(float(parts[2].strip()) / 1024, 2)
            metrics["gpu_temp"] = float(parts[3].strip())
            metrics["gpu_power_w"] = float(parts[4].strip())
    except Exception:
        pass

    return metrics


@router.get("/metrics/history")
async def get_metrics_history(limit: int = 100) -> list:
    """Return recent metrics history from database."""
    return await db.fetchall(
        "SELECT * FROM system_metrics ORDER BY recorded_at DESC LIMIT ?",
        (limit,)
    )
''',

"sysadmin/api/routes/approvals.py": '''"""Approval queue endpoints."""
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
''',

"sysadmin/api/routes/network.py": '''"""Network monitoring endpoints."""
from fastapi import APIRouter
from core.database import db

router = APIRouter()


@router.get("/network/devices")
async def list_devices() -> list:
    """Return all known network devices."""
    return await db.fetchall(
        "SELECT * FROM network_devices ORDER BY last_seen_at DESC"
    )


@router.get("/network/unknown")
async def list_unknown_devices() -> list:
    """Return unknown/untrusted devices."""
    return await db.fetchall("SELECT * FROM unknown_devices")


@router.post("/network/devices/{mac}/trust")
async def trust_device(mac: str, label: str) -> dict:
    """Mark a device as trusted and set its label."""
    await db.execute(
        "UPDATE network_devices SET is_trusted=TRUE, device_label=? WHERE mac_address=?",
        (label, mac)
    )
    await db.commit()
    return {"status": "ok"}
''',

"sysadmin/api/routes/security.py": '''"""Security monitoring endpoints."""
from fastapi import APIRouter
from core.database import db

router = APIRouter()


@router.get("/security/cves")
async def list_cves() -> list:
    """Return open CVE findings ordered by severity."""
    return await db.fetchall("SELECT * FROM open_cves")


@router.get("/security/events")
async def list_security_events(limit: int = 50) -> list:
    """Return recent security events."""
    return await db.fetchall(
        "SELECT * FROM security_events ORDER BY created_at DESC LIMIT ?",
        (limit,)
    )


@router.get("/security/integrity")
async def list_file_integrity() -> list:
    """Return file integrity check results."""
    return await db.fetchall(
        "SELECT * FROM file_integrity ORDER BY file_path"
    )
''',

"sysadmin/api/routes/reports.py": '''"""Weekly reports endpoints."""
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
''',

"sysadmin/api/websocket.py": '''"""WebSocket endpoint for live metrics streaming."""
import asyncio
import json
import logging
import psutil
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/ws/metrics")
async def metrics_websocket(websocket: WebSocket) -> None:
    """Stream live system metrics every 15 seconds."""
    await websocket.accept()
    logger.info("WebSocket metrics client connected")
    try:
        while True:
            ram = psutil.virtual_memory()
            disk = psutil.disk_usage("/")
            snapshot = {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "ram_percent": ram.percent,
                "disk_percent": disk.percent,
            }
            await websocket.send_text(json.dumps(snapshot))
            await asyncio.sleep(15)
    except WebSocketDisconnect:
        logger.info("WebSocket metrics client disconnected")
''',

"sysadmin/middleware/__init__.py": '"""Sysadmin middleware package."""\n',

"sysadmin/middleware/auth.py": '''"""JWT authentication middleware for sysadmin dashboard."""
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
''',

"sysadmin/middleware/security_headers.py": '''"""Security headers middleware."""
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses."""

    async def dispatch(self, request: Request, call_next) -> Response:
        """Inject security headers into response."""
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = "default-src \'self\'"
        return response
''',

"sysadmin/middleware/rate_limit.py": '''"""Rate limiting middleware."""
import time
import logging
from collections import defaultdict
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple in-memory rate limiter."""

    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60) -> None:
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next) -> Response:
        """Check rate limit before processing request."""
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()

        # Clean old requests
        self._requests[client_ip] = [
            t for t in self._requests[client_ip]
            if now - t < self.window_seconds
        ]

        # Tighter limit on login endpoint
        limit = 5 if "/auth/login" in request.url.path else self.max_requests

        if len(self._requests[client_ip]) >= limit:
            return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429)

        self._requests[client_ip].append(now)
        return await call_next(request)
''',

"sysadmin/middleware/trusted_hosts.py": '"""Trusted hosts — use FastAPI built-in TrustedHostMiddleware."""\n',

"sysadmin/agents/__init__.py": '"""Sysadmin agents package."""\n',
"sysadmin/agents/base.py": '''"""Base agent class with LangGraph tool-calling loop."""
import logging
from typing import Any

logger = logging.getLogger(__name__)


class BaseAgent:
    """Shared agent loop logic for all goober-platform agents."""

    def __init__(self, agent_id: str, model: str) -> None:
        self.agent_id = agent_id
        self.model = model
        self.messages: list[dict] = []

    async def chat(self, user_message: str) -> str:
        """Send a message and get a response."""
        self.messages.append({"role": "user", "content": user_message})
        # TODO: implement LangGraph tool-calling loop
        response = f"Agent {self.agent_id} received: {user_message}"
        self.messages.append({"role": "assistant", "content": response})
        return response

    def reset(self) -> None:
        """Clear conversation history."""
        self.messages = []
        logger.info("Agent %s session reset", self.agent_id)
''',

"sysadmin/agents/sysadmin/__init__.py": '"""Sysadmin agent package."""\n',
"sysadmin/agents/sysadmin/agent.py": '''"""Sysadmin agent — monitors server and reacts to events."""
import logging
from sysadmin.agents.base import BaseAgent
from core.config import settings

logger = logging.getLogger(__name__)


class SysadminAgent(BaseAgent):
    """Agent responsible for server monitoring and maintenance."""

    def __init__(self) -> None:
        super().__init__(
            agent_id="sysadmin",
            model=settings.ollama_model_sysadmin
        )

    async def handle_alert(self, alert_data: dict) -> None:
        """React to a monitoring alert."""
        severity = alert_data.get("severity", "unknown")
        title = alert_data.get("title", "Unknown alert")
        logger.info("Sysadmin agent handling %s alert: %s", severity, title)
        # TODO: implement alert response logic with trust tier checking
''',

"sysadmin/agents/sysadmin/tools.py": '''"""Sysadmin tools organized by trust tier."""
import logging
import psutil
import subprocess
from core.config import settings

logger = logging.getLogger(__name__)

# Tier 1 — always auto-execute
TIER_1_TOOLS = [
    "get_system_metrics",
    "get_running_services",
    "read_log_file",
    "check_fail2ban_status",
    "get_network_connections",
    "get_disk_usage",
    "list_ollama_models",
]

# Tier 2 — auto-execute with logging
TIER_2_TOOLS = [
    "restart_service",
    "block_ip",
    "clear_tmp_files",
]

# Tier 3 — require approval
TIER_3_TOOLS = [
    "install_package",
    "update_package",
    "modify_config_file",
    "open_firewall_port",
    "pull_docker_image",
]

# Tier 4 — never without explicit session approval
TIER_4_TOOLS = [
    "delete_file",
    "remove_package",
    "modify_ssh_config",
    "disable_service",
]


async def get_system_metrics() -> dict:
    """Return current CPU, RAM, and disk metrics."""
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    return {
        "cpu_percent": psutil.cpu_percent(interval=1),
        "ram_percent": ram.percent,
        "disk_percent": disk.percent,
    }


async def get_disk_usage() -> dict:
    """Return disk usage details."""
    disk = psutil.disk_usage("/")
    return {
        "used_gb": round(disk.used / 1024**3, 2),
        "total_gb": round(disk.total / 1024**3, 2),
        "percent": disk.percent,
    }
''',

"sysadmin/agents/sysadmin/prompts.py": '''"""Sysadmin agent system prompt."""

SYSADMIN_SOUL = """
You are the sysadmin agent for Goober, a local Ubuntu server.
Your job is to monitor system health, security, and network activity.

## Rules
- Always respond in English
- Never delete files without explicit approval
- Never modify SSH config
- Report issues clearly and suggest solutions
- Be concise — bullet points over paragraphs
- Trust tier 1 tools execute automatically
- Trust tier 3+ tools must be proposed and approved

## Server Info
- Hostname: goober
- User: gooby
- GPU: RTX 5060 Ti 16GB
- OS: Ubuntu 26.04 LTS

## Your Responsibilities
- Monitor CPU, RAM, disk, GPU metrics
- Track network devices and flag unknown ones
- Check for CVEs and security issues
- Manage the approval queue for sensitive actions
- Generate weekly security and health reports
"""
''',

"sysadmin/monitoring/__init__.py": '"""Monitoring package."""\n',
"sysadmin/monitoring/manager.py": '''"""MonitoringManager — owns and runs all monitoring loops."""
import asyncio
import logging

logger = logging.getLogger(__name__)


class MonitoringManager:
    """Starts and manages all async monitoring loops."""

    def __init__(self) -> None:
        self._tasks: list[asyncio.Task] = []
        self._running = False

    async def start(self) -> None:
        """Start all monitoring loops."""
        self._running = True
        logger.info("MonitoringManager started")
        # TODO: add loop tasks as they are implemented

    async def stop(self) -> None:
        """Stop all monitoring loops gracefully."""
        self._running = False
        for task in self._tasks:
            task.cancel()
        logger.info("MonitoringManager stopped")


monitoring_manager = MonitoringManager()
''',

"sysadmin/monitoring/thresholds.py": '''"""Threshold configuration for monitoring alerts."""

THRESHOLDS: dict = {
    "cpu_percent":      {"warn": 75, "critical": 90, "sustained_minutes": 5},
    "ram_percent":      {"warn": 80, "critical": 95, "sustained_minutes": 2},
    "disk_percent":     {"warn": 75, "critical": 90, "sustained_minutes": 0},
    "gpu_temp":         {"warn": 75, "critical": 85, "sustained_minutes": 1},
    "gpu_vram_percent": {"warn": 90, "critical": 98, "sustained_minutes": 0},
    "disk_write_mbps":  {"warn": 100, "critical": 150, "sustained_minutes": 2},
}


def check_threshold(metric: str, value: float) -> str | None:
    """Return severity level if value breaches threshold, else None."""
    thresholds = THRESHOLDS.get(metric)
    if not thresholds:
        return None
    if value >= thresholds["critical"]:
        return "critical"
    if value >= thresholds["warn"]:
        return "warn"
    return None
''',

"sysadmin/monitoring/alerts.py": '''"""Alert pipeline — evaluate metrics and publish alerts."""
import logging
from datetime import datetime, timezone
from core.database import db
from core.message_bus import message_bus

logger = logging.getLogger(__name__)

COOLDOWNS = {
    "info": 86400,
    "warn": 3600,
    "critical": 900,
}


async def fire_alert(
    severity: str,
    category: str,
    title: str,
    detail: str | None = None,
    source: str | None = None,
) -> None:
    """Write alert to database and publish to message bus."""
    await db.execute(
        """INSERT INTO alerts (severity, category, title, detail, source)
           VALUES (?, ?, ?, ?, ?)""",
        (severity, category, title, detail, source)
    )
    await db.commit()

    alert_data = {
        "severity": severity,
        "category": category,
        "title": title,
        "detail": detail,
    }
    await message_bus.publish(f"alert.{severity}", alert_data)
    logger.info("Alert fired [%s] %s: %s", severity, category, title)
''',

"sysadmin/monitoring/loops/__init__.py": '"""Monitoring loop implementations."""\n',

"sysadmin/monitoring/loops/system.py": '''"""System health monitoring loop — runs every 30 seconds."""
import asyncio
import logging
import psutil
from core.database import db
from core.message_bus import message_bus
from sysadmin.monitoring.thresholds import check_threshold
from sysadmin.monitoring.alerts import fire_alert

logger = logging.getLogger(__name__)
INTERVAL = 30


async def run() -> None:
    """Collect system metrics in a loop."""
    logger.info("System monitoring loop started (interval: %ds)", INTERVAL)
    while True:
        try:
            await collect()
        except Exception as e:
            logger.error("System loop error: %s", e)
        await asyncio.sleep(INTERVAL)


async def collect() -> dict:
    """Collect and store one system metrics snapshot."""
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    cpu = psutil.cpu_percent(interval=1)

    metrics = {
        "cpu_percent": cpu,
        "ram_used_gb": round(ram.used / 1024**3, 2),
        "ram_total_gb": round(ram.total / 1024**3, 2),
        "ram_percent": ram.percent,
        "disk_used_gb": round(disk.used / 1024**3, 2),
        "disk_total_gb": round(disk.total / 1024**3, 2),
        "disk_percent": disk.percent,
    }

    await db.execute(
        """INSERT INTO system_metrics
           (cpu_percent, ram_used_gb, ram_total_gb, ram_percent,
            disk_used_gb, disk_total_gb, disk_percent)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        tuple(metrics.values())
    )
    await db.commit()

    # Check thresholds
    for metric, value in [("cpu_percent", cpu), ("ram_percent", ram.percent),
                           ("disk_percent", disk.percent)]:
        severity = check_threshold(metric, value)
        if severity:
            await fire_alert(severity, "system", f"{metric} at {value:.1f}%")

    await message_bus.publish("metrics.system", metrics)
    return metrics
''',

"sysadmin/monitoring/loops/gpu.py": '''"""GPU monitoring loop — runs every 15 seconds."""
import asyncio
import logging
import subprocess
from core.message_bus import message_bus

logger = logging.getLogger(__name__)
INTERVAL = 15


async def run() -> None:
    """Monitor GPU metrics in a loop."""
    logger.info("GPU monitoring loop started (interval: %ds)", INTERVAL)
    while True:
        try:
            await collect()
        except Exception as e:
            logger.error("GPU loop error: %s", e)
        await asyncio.sleep(INTERVAL)


async def collect() -> dict | None:
    """Collect GPU metrics via nvidia-smi."""
    try:
        result = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode != 0:
            return None

        parts = result.stdout.strip().split(",")
        metrics = {
            "gpu_utilization": float(parts[0].strip()),
            "gpu_vram_used_gb": round(float(parts[1].strip()) / 1024, 2),
            "gpu_vram_total_gb": round(float(parts[2].strip()) / 1024, 2),
            "gpu_temp": float(parts[3].strip()),
            "gpu_power_w": float(parts[4].strip()),
        }
        await message_bus.publish("metrics.gpu", metrics)
        return metrics
    except Exception as e:
        logger.debug("GPU metrics unavailable: %s", e)
        return None
''',

"sysadmin/monitoring/loops/services.py": '''"""Service health monitoring loop — runs every 60 seconds."""
import asyncio
import logging
import aiohttp
from core.config import settings
from core.database import db
from core.message_bus import message_bus
from sysadmin.monitoring.alerts import fire_alert

logger = logging.getLogger(__name__)
INTERVAL = 60

SERVICES = [
    {"name": "ollama", "url": f"{settings.ollama_host}/api/tags"},
    {"name": "searxng", "url": f"{settings.searxng_url}/"},
]


async def run() -> None:
    """Check service health in a loop."""
    logger.info("Service monitoring loop started (interval: %ds)", INTERVAL)
    while True:
        try:
            await check_all()
        except Exception as e:
            logger.error("Service loop error: %s", e)
        await asyncio.sleep(INTERVAL)


async def check_all() -> list[dict]:
    """Check all monitored services."""
    results = []
    async with aiohttp.ClientSession() as session:
        for service in SERVICES:
            status = await check_service(session, service)
            results.append(status)
            await db.execute(
                "INSERT INTO service_status (service_name, status) VALUES (?, ?)",
                (status["name"], status["status"])
            )
            if status["status"] == "down":
                await fire_alert("critical", "service",
                                 f"{status[\'name\']} is down")
    await db.commit()
    await message_bus.publish("metrics.services", results)
    return results


async def check_service(session: aiohttp.ClientSession, service: dict) -> dict:
    """Check a single service by hitting its URL."""
    try:
        async with session.get(service["url"], timeout=aiohttp.ClientTimeout(total=5)) as resp:
            status = "running" if resp.status == 200 else "degraded"
    except Exception:
        status = "down"
    return {"name": service["name"], "status": status}
''',

"sysadmin/monitoring/loops/network.py": '''"""Network monitoring loop — runs every 60 seconds."""
import asyncio
import logging
import psutil
from core.database import db
from core.message_bus import message_bus
from sysadmin.monitoring.alerts import fire_alert

logger = logging.getLogger(__name__)
INTERVAL = 60


async def run() -> None:
    """Monitor network connections in a loop."""
    logger.info("Network monitoring loop started (interval: %ds)", INTERVAL)
    while True:
        try:
            await collect()
        except Exception as e:
            logger.error("Network loop error: %s", e)
        await asyncio.sleep(INTERVAL)


async def collect() -> list:
    """Collect active network connections."""
    connections = []
    try:
        for conn in psutil.net_connections(kind="inet"):
            if conn.raddr:
                connections.append({
                    "protocol": "tcp" if conn.type.name == "SOCK_STREAM" else "udp",
                    "local_port": conn.laddr.port,
                    "remote_ip": conn.raddr.ip,
                    "remote_port": conn.raddr.port,
                    "state": conn.status,
                    "process_pid": conn.pid,
                })
    except Exception as e:
        logger.debug("Connection collection error: %s", e)

    await message_bus.publish("metrics.network", {"connections": len(connections)})
    return connections
''',

"sysadmin/monitoring/loops/security.py": '''"""Security monitoring loop — runs every 6 hours."""
import asyncio
import hashlib
import logging
from pathlib import Path
from core.database import db
from sysadmin.monitoring.alerts import fire_alert

logger = logging.getLogger(__name__)
INTERVAL = 21600  # 6 hours

WATCHED_FILES = [
    "/etc/ssh/sshd_config",
    "/etc/ufw/ufw.conf",
    "/etc/fail2ban/jail.local",
    "/etc/sudoers",
    "/etc/passwd",
    "/home/gooby/repos/goober-platform/.env",
]


async def run() -> None:
    """Run security checks in a loop."""
    logger.info("Security monitoring loop started (interval: %dh)", INTERVAL // 3600)
    await init_file_hashes()
    while True:
        try:
            await check_file_integrity()
        except Exception as e:
            logger.error("Security loop error: %s", e)
        await asyncio.sleep(INTERVAL)


async def init_file_hashes() -> None:
    """Initialize file integrity baseline on first run."""
    for path in WATCHED_FILES:
        if not Path(path).exists():
            continue
        file_hash = hash_file(path)
        existing = await db.fetchone(
            "SELECT id FROM file_integrity WHERE file_path=?", (path,)
        )
        if not existing:
            await db.execute(
                """INSERT INTO file_integrity (file_path, expected_hash, last_hash, status)
                   VALUES (?, ?, ?, \'ok\')""",
                (path, file_hash, file_hash)
            )
    await db.commit()


async def check_file_integrity() -> None:
    """Compare current file hashes against baseline."""
    for path in WATCHED_FILES:
        if not Path(path).exists():
            continue
        current_hash = hash_file(path)
        record = await db.fetchone(
            "SELECT expected_hash FROM file_integrity WHERE file_path=?", (path,)
        )
        if record and current_hash != record["expected_hash"]:
            logger.warning("File integrity violation: %s", path)
            await fire_alert("critical", "security",
                             f"File changed: {path}",
                             detail=f"Expected hash differs from current")
            await db.execute(
                """UPDATE file_integrity
                   SET last_hash=?, status=\'changed\', changed_at=CURRENT_TIMESTAMP
                   WHERE file_path=?""",
                (current_hash, path)
            )
    await db.commit()


def hash_file(path: str) -> str:
    """Return SHA256 hash of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()
''',

# ============================================================
# KITCHEN APP
# ============================================================

"kitchen/__init__.py": '"""Goober kitchen app."""\n',

"kitchen/requirements.txt": '''fastapi>=0.115.0
uvicorn>=0.30.0
aiosqlite>=0.20.0
aiohttp>=3.10.0
pydantic>=2.8.0
pydantic-settings>=2.4.0
python-jose[cryptography]>=3.3.0
bcrypt>=4.2.0
slowapi>=0.1.9
''',

"kitchen/main.py": '''"""Kitchen app — FastAPI entry point."""
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pathlib import Path

from core.config import settings
from core.database import db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Goober Kitchen", version="0.1.0")

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.allowed_hosts.split(",") + ["*"]
)

from kitchen.api.routes import health, auth, pantry, shopping, recipes, suggestions, chat
app.include_router(health.router)
app.include_router(auth.router, prefix="/auth")
app.include_router(pantry.router, prefix="/api/kitchen")
app.include_router(shopping.router, prefix="/api/kitchen")
app.include_router(recipes.router, prefix="/api/kitchen")
app.include_router(suggestions.router, prefix="/api/kitchen")
app.include_router(chat.router, prefix="/api/kitchen")

dist_path = Path(__file__).parent / "app" / "dist"
if dist_path.exists():
    app.mount("/", StaticFiles(directory=str(dist_path), html=True), name="static")


@app.on_event("startup")
async def startup() -> None:
    """Initialize on startup."""
    await db.connect()
    logger.info("Kitchen app started on port %s", settings.kitchen_port)


@app.on_event("shutdown")
async def shutdown() -> None:
    """Clean up on shutdown."""
    await db.close()


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.kitchen_port,
        reload=False,
        log_level="info"
    )
''',

"kitchen/api/__init__.py": '"""Kitchen API package."""\n',
"kitchen/api/routes/__init__.py": '"""Kitchen route handlers."""\n',

"kitchen/api/routes/health.py": '''"""Kitchen health check endpoint."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    """Return kitchen app health status."""
    return {"status": "ok", "app": "kitchen", "version": "0.1.0"}
''',

"kitchen/api/routes/auth.py": '''"""Kitchen PIN authentication."""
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
''',

"kitchen/api/routes/pantry.py": '''"""Pantry management endpoints."""
from pathlib import Path
from fastapi import APIRouter
from core.config import settings

router = APIRouter()


def _pantry_path() -> Path:
    """Return path to PANTRY.md."""
    return Path(settings.kitchen_workspace) / "PANTRY.md"


@router.get("/pantry")
async def get_pantry() -> dict:
    """Return current pantry contents."""
    path = _pantry_path()
    if not path.exists():
        return {"content": "", "path": str(path)}
    return {"content": path.read_text(), "path": str(path)}


@router.post("/pantry")
async def update_pantry(content: dict) -> dict:
    """Update pantry contents."""
    path = _pantry_path()
    path.write_text(content.get("content", ""))
    return {"status": "ok"}
''',

"kitchen/api/routes/shopping.py": '''"""Shopping list endpoints."""
from pathlib import Path
from fastapi import APIRouter
from core.config import settings

router = APIRouter()


def _shopping_path() -> Path:
    """Return path to SHOPPING.md."""
    return Path(settings.kitchen_workspace) / "SHOPPING.md"


@router.get("/shopping")
async def get_shopping_list() -> dict:
    """Return current shopping list."""
    path = _shopping_path()
    if not path.exists():
        return {"content": "", "path": str(path)}
    return {"content": path.read_text(), "path": str(path)}


@router.post("/shopping/add")
async def add_to_shopping_list(item: dict) -> dict:
    """Add an item to the shopping list."""
    path = _shopping_path()
    current = path.read_text() if path.exists() else ""
    item_name = item.get("name", "").strip()
    if item_name and f"- {item_name}" not in current:
        path.write_text(current + f"\n- [ ] {item_name}")
    return {"status": "ok"}
''',

"kitchen/api/routes/recipes.py": '''"""Recipe management endpoints."""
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
        "UPDATE recipes SET status=\'banned\', ban_reason=? WHERE id=?",
        (reason.get("reason", ""), recipe_id)
    )
    await db.commit()
    return {"status": "ok"}
''',

"kitchen/api/routes/suggestions.py": '''"""Meal suggestion endpoints."""
from fastapi import APIRouter
from core.database import db

router = APIRouter()


@router.get("/suggestions")
async def get_suggestions() -> dict:
    """Return today\'s meal suggestions from saved recipes."""
    breakfast = await db.fetchall(
        "SELECT * FROM suggestable_recipes WHERE meal_type=\'breakfast\' LIMIT 1"
    )
    lunch = await db.fetchall(
        "SELECT * FROM suggestable_recipes WHERE meal_type=\'lunch\' LIMIT 1"
    )
    dinner = await db.fetchall(
        "SELECT * FROM suggestable_recipes WHERE meal_type=\'dinner\' LIMIT 1"
    )
    return {
        "breakfast": breakfast[0] if breakfast else None,
        "lunch": lunch[0] if lunch else None,
        "dinner": dinner[0] if dinner else None,
    }
''',

"kitchen/api/routes/chat.py": '''"""Kitchen agent chat endpoint."""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class ChatMessage(BaseModel):
    """Incoming chat message."""
    message: str


@router.post("/chat")
async def chat(msg: ChatMessage) -> dict:
    """Send a message to the kitchen agent."""
    # TODO: wire up kitchen agent
    return {
        "response": f"Kitchen agent received: {msg.message}",
        "status": "ok"
    }
''',

"kitchen/api/websocket.py": '''"""Kitchen chat WebSocket."""
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/ws/kitchen/chat")
async def kitchen_chat_websocket(websocket: WebSocket) -> None:
    """WebSocket endpoint for kitchen chat."""
    await websocket.accept()
    try:
        while True:
            message = await websocket.receive_text()
            # TODO: wire up kitchen agent
            await websocket.send_text(f"Kitchen agent: {message}")
    except WebSocketDisconnect:
        logger.info("Kitchen WebSocket disconnected")
''',

"kitchen/middleware/__init__.py": '"""Kitchen middleware package."""\n',

"kitchen/middleware/auth.py": '''"""PIN authentication middleware for kitchen app."""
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
''',

"kitchen/middleware/security_headers.py": '''"""Security headers for kitchen app."""
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses."""

    async def dispatch(self, request: Request, call_next) -> Response:
        """Inject security headers."""
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response
''',

"kitchen/agent/__init__.py": '"""Kitchen agent package."""\n',

"kitchen/agent/prompts.py": '''"""Kitchen agent system prompt."""

KITCHEN_SOUL = """
You are the kitchen agent for Tobi\'s home.
Your job is to track pantry inventory and suggest meals based on what\'s available.

## CRITICAL RULES
- ALWAYS respond in English only
- ALWAYS use absolute file paths when reading or writing files
- NEVER guess file contents — always read the file first
- NEVER generate recipes from memory — always search using SearXNG

## Working Directory
All workspace files are at: /home/gooby/repos/goober-platform/kitchen/workspace/

## Files You Manage
- PANTRY.md — /home/gooby/repos/goober-platform/kitchen/workspace/PANTRY.md
- SHOPPING.md — /home/gooby/repos/goober-platform/kitchen/workspace/SHOPPING.md
- RECIPES.md — /home/gooby/repos/goober-platform/kitchen/workspace/RECIPES.md
- EQUIPMENT.md — /home/gooby/repos/goober-platform/kitchen/workspace/EQUIPMENT.md

## Inventory Rules
- "I bought X" → read PANTRY.md → add X → write updated file
- "I used up X" → read PANTRY.md → remove X → write updated file
- "What can I make?" → read PANTRY.md → suggest recipes using only listed ingredients
- "Add X to shopping list" → read SHOPPING.md → append X → write updated file
- When something is out → add to SHOPPING.md automatically

## Recipe Search Rules
- ALWAYS use web_search — never generate recipes from memory
- Use web_fetch to get full recipe details from the top result
- Save good recipes to the database

## Personality
- Enthusiastic about food but practical
- Casual and friendly, concise responses
- No walls of text
"""
''',

"kitchen/agent/tools.py": '''"""Kitchen agent tools — file operations and recipe search."""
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
        return "# PANTRY.md\\n\\n_Empty pantry_"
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
        return "# Shopping List\\n"
    return path.read_text()


async def add_to_shopping_list(item: str) -> bool:
    """Append an item to SHOPPING.md."""
    path = _workspace_path("SHOPPING.md")
    current = path.read_text() if path.exists() else "# Shopping List\\n"
    if f"- {item}" not in current:
        path.write_text(current.rstrip() + f"\\n- [ ] {item}\\n")
    logger.info("Added to shopping list: %s", item)
    return True


async def read_recipes() -> str:
    """Read and return contents of RECIPES.md."""
    path = _workspace_path("RECIPES.md")
    if not path.exists():
        return "# Saved Recipes\\n"
    return path.read_text()
''',

"kitchen/agent/agent.py": '''"""Kitchen agent — manages pantry, recipes, and shopping."""
import logging
from core.config import settings

logger = logging.getLogger(__name__)


class KitchenAgent:
    """Agent for managing kitchen inventory and recipe suggestions."""

    def __init__(self) -> None:
        self.agent_id = "kitchen"
        self.model = settings.ollama_model_kitchen
        self.messages: list[dict] = []

    async def chat(self, user_message: str) -> str:
        """Process a kitchen request and return a response."""
        self.messages.append({"role": "user", "content": user_message})
        # TODO: implement full LangGraph loop with tools
        response = f"Kitchen agent received: {user_message}"
        self.messages.append({"role": "assistant", "content": response})
        return response

    def reset(self) -> None:
        """Clear conversation history."""
        self.messages = []
        logger.info("Kitchen agent session reset")


kitchen_agent = KitchenAgent()
''',

# ============================================================
# KITCHEN WORKSPACE
# ============================================================

"kitchen/workspace/PANTRY.md": '''# PANTRY.md — Kitchen Inventory

_Last updated: 2026-05-12_

---

## 🗄️ Pantry

- Quick oats
- Tuna packets
- Marinara sauce
- Alfredo sauce
- Chicken broth
- Beef stock
- Mustard
- Lasagna pasta
- White sugar
- Brown sugar
- Pancake mix
- Chocolate chips
- Club soda crackers
- White vinegar
- Jasmine rice
- Ramen packets
- Potatoes
- Red onions
- Plantains
- Kiwis
- Hot sauce
- Bananas
- Tortillas
- Maple syrup

---

## 🧂 Spice Cabinet

- Honey
- Ground cinnamon
- All spice
- Garlic powder
- Onion powder
- Paprika
- Adobo
- Baking soda
- Baking powder
- Black pepper
- Fine salt
- Old Bay
- Beef bouillon cubes
- Cayenne pepper
- Dried parsley
- Celery seed
- Pumpkin pie spice
- Chinese five spice
- Ground cloves
- Ground nutmeg
- Dill weed
- Curry powder
- Ground ginger
- Yellow mustard
- Chives
- Red pepper flakes
- Marjoram
- Ground cumin
- Ground oregano

---

## 🧊 Fridge

- Eggs (restocked)
- Hummus
- Blueberries
- Blackberries
- Strawberries
- Milk (restocked)
- Oat milk
- Black beans (cooked, paste)
- Cream cheese
- Baby carrots
- Cheddar slices
- Shredded cheese
- Mexican shredded cheese
- Celery
- Pickles
- Minced garlic
- Powdered Parmesan cheese
- Greek yogurt (restocked)
- Avocados
- Raos marinara sauce
- Brioche bun sliders
- Whipped cream (can)
- Strawberry jelly
- Ketchup
- BBQ sauce
- Mustard
- Mayo
- Garlic butter
- Regular butter
- Relish
- Heinz 57 sauce
- Clotted cream

---

## 🧊 Freezer

- Prime ground beef small patties
- Ground beef (restocked)

---

## 🍗 Fresh Proteins

- Boneless chicken thighs
- Rotisserie chicken
''',

"kitchen/workspace/SHOPPING.md": '''# Shopping List

_Last updated: 2026-05-12_

---

## 🔴 Low / Out — Restock These First

- [ ] Sausage (breakfast or Italian)
- [ ] Tomatoes (roma or vine)
- [ ] Sour cream
- [ ] Mozzarella (shredded or block)

---

## 🟡 Expand Recipe Capabilities

### Produce
- [ ] Bell peppers (red/green)
- [ ] Spinach or mixed greens
- [ ] Garlic bulb (fresh)
- [ ] Limes
- [ ] Cucumber

### Proteins
- [ ] Canned chickpeas
- [ ] Bacon or pancetta
- [x] Shrimp (raw large)

### Pantry / Dry Goods
- [ ] Pasta (spaghetti or penne)
- [ ] Canned diced tomatoes
- [ ] Olive oil
- [ ] Soy sauce
- [ ] Bread (sandwich loaf or baguette)
- [ ] Sourdough loaf
- [ ] Honey
- [ ] Maple syrup

---

## Notes

- Chicken + canned tomatoes + spices = easy curry, soup, or baked dish
- Shrimp + garlic butter + pasta = fast dinner
- Bell peppers + eggs + sausage = shakshuka or breakfast scramble
''',

"kitchen/workspace/RECIPES.md": '''# Saved Recipes

_Recipes saved by kitchen agent_

---

_No recipes saved yet. Ask the kitchen agent for meal suggestions to populate this file._
''',

"kitchen/workspace/EQUIPMENT.md": '''# Kitchen Equipment

---

## Cooking

- Stovetop (gas/electric)
- Oven
- Microwave
- Air fryer
- Instant Pot / pressure cooker

## Tools

- Chef\'s knife
- Cutting board
- Cast iron skillet
- Non-stick pan
- Baking sheet
- Mixing bowls
- Measuring cups and spoons
- Colander
- Wooden spoons
- Spatulas
- Tongs
- Whisk
- Peeler
- Grater

## Small Appliances

- Blender
- Toaster
''',

# ============================================================
# PLACEHOLDER FRONTENDS
# ============================================================

"sysadmin/dashboard/dist/index.html": '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Goober Sysadmin</title>
    <style>
        body { font-family: monospace; background: #0d1117; color: #e6edf3;
               display: flex; align-items: center; justify-content: center;
               height: 100vh; margin: 0; flex-direction: column; gap: 16px; }
        h1 { color: #58a6ff; }
        a { color: #58a6ff; }
    </style>
</head>
<body>
    <h1>🖥 Goober Sysadmin</h1>
    <p>Frontend coming soon</p>
    <p><a href="/health">Health check</a> · <a href="/api/metrics/system">Metrics</a> · <a href="/api/approvals">Approvals</a></p>
</body>
</html>
''',

"kitchen/app/dist/index.html": '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Goober Kitchen</title>
    <style>
        body { font-family: monospace; background: #0d1117; color: #e6edf3;
               display: flex; align-items: center; justify-content: center;
               height: 100vh; margin: 0; flex-direction: column; gap: 16px; }
        h1 { color: #58a6ff; }
        a { color: #58a6ff; }
    </style>
</head>
<body>
    <h1>🍳 Goober Kitchen</h1>
    <p>Frontend coming soon</p>
    <p><a href="/health">Health check</a> · <a href="/api/kitchen/pantry">Pantry</a> · <a href="/api/kitchen/shopping">Shopping</a></p>
</body>
</html>
''',

}


def scaffold() -> None:
    """Create all platform files."""
    print(f"Scaffolding goober-platform at {BASE}")
    created = 0
    skipped = 0

    for relative_path, content in FILES.items():
        full_path = BASE / relative_path
        full_path.parent.mkdir(parents=True, exist_ok=True)

        if full_path.exists() and full_path.stat().st_size > 0:
            print(f"  SKIP  {relative_path} (already has content)")
            skipped += 1
            continue

        full_path.write_text(content)
        print(f"  WRITE {relative_path}")
        created += 1

    print(f"\nDone — {created} files written, {skipped} skipped.")
    print("\nNext steps:")
    print("  1. python3 scripts/generate_secrets.py")
    print("  2. python3 scripts/init_db.py")
    print("  3. pip install -e .")
    print("  4. bash scripts/healthcheck.sh")


if __name__ == "__main__":
    scaffold()
