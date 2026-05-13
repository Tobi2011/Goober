"""Network monitoring loop — runs every 60 seconds."""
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
