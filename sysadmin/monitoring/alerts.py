"""Alert pipeline — evaluate metrics and publish alerts."""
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
