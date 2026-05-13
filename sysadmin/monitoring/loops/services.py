"""Service health monitoring loop — runs every 60 seconds."""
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
                                 f"{status['name']} is down")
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
