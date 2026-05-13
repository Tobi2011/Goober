"""GPU monitoring loop — runs every 15 seconds."""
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
