"""Shared Pydantic models used across apps."""
from datetime import datetime
from typing import Any
from pydantic import BaseModel


class AlertModel(BaseModel):
    """Represents a system alert."""
    id: int | None = None
    severity: str
    category: str
    title: str
    detail: str | None = None
    source: str | None = None
    acknowledged: bool = False
    created_at: datetime | None = None


class MetricsSnapshot(BaseModel):
    """Point-in-time system metrics."""
    cpu_percent: float
    ram_used_gb: float
    ram_total_gb: float
    ram_percent: float
    disk_used_gb: float
    disk_total_gb: float
    disk_percent: float
    gpu_vram_used_gb: float | None = None
    gpu_vram_total_gb: float | None = None
    gpu_utilization: float | None = None
    gpu_temp: float | None = None
    recorded_at: datetime | None = None


class ServiceStatus(BaseModel):
    """Status of a monitored service."""
    name: str
    status: str
    pid: int | None = None
    uptime_seconds: int | None = None


class ApprovalRequest(BaseModel):
    """Pending action waiting for human approval."""
    id: int | None = None
    agent_id: str
    action_pattern: str
    tool_name: str
    tool_params: dict[str, Any]
    reason: str
    risk_assessment: str | None = None
    status: str = "pending"
    created_at: datetime | None = None


class NetworkDevice(BaseModel):
    """A device observed on the local network."""
    mac_address: str
    ip_address: str | None = None
    hostname: str | None = None
    vendor: str | None = None
    device_label: str | None = None
    device_type: str | None = None
    is_trusted: bool = False
    last_seen_at: datetime | None = None
