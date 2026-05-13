"""Sysadmin tools organized by trust tier."""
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
