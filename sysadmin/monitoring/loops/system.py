"""System health monitoring loop — runs every 30 seconds."""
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
