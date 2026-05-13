"""Network monitoring endpoints."""
from fastapi import APIRouter
from core.database import db

router = APIRouter()


@router.get("/network/devices")
async def list_devices() -> list:
    """Return all known network devices."""
    return await db.fetchall(
        "SELECT * FROM network_devices ORDER BY last_seen_at DESC"
    )


@router.get("/network/unknown")
async def list_unknown_devices() -> list:
    """Return unknown/untrusted devices."""
    return await db.fetchall("SELECT * FROM unknown_devices")


@router.post("/network/devices/{mac}/trust")
async def trust_device(mac: str, label: str) -> dict:
    """Mark a device as trusted and set its label."""
    await db.execute(
        "UPDATE network_devices SET is_trusted=TRUE, device_label=? WHERE mac_address=?",
        (label, mac)
    )
    await db.commit()
    return {"status": "ok"}
