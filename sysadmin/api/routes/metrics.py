"""System metrics endpoints."""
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
