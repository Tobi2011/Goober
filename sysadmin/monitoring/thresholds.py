"""Threshold configuration for monitoring alerts."""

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
