#!/usr/bin/env python3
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
    status          TEXT DEFAULT 'pending',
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
    status              TEXT DEFAULT 'open',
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
    status          TEXT DEFAULT 'ok',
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
    status          TEXT DEFAULT 'active',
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
    changed_by      TEXT DEFAULT 'user',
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
    added_by        TEXT DEFAULT 'user',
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
WHERE status = 'open'
ORDER BY cvss_score DESC;

CREATE VIEW IF NOT EXISTS suggestable_recipes AS
SELECT * FROM recipes
WHERE status = 'active'
AND (last_suggested_at IS NULL
     OR last_suggested_at < datetime('now', '-14 days'))
ORDER BY rating DESC, times_made DESC;

CREATE VIEW IF NOT EXISTS pending_approvals AS
SELECT * FROM approval_queue
WHERE status = 'pending'
AND (expires_at IS NULL OR expires_at > datetime('now'))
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
