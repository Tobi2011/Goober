"""Security monitoring loop — runs every 6 hours."""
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
                   VALUES (?, ?, ?, 'ok')""",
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
                   SET last_hash=?, status='changed', changed_at=CURRENT_TIMESTAMP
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
