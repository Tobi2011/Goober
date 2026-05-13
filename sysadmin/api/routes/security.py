"""Security monitoring endpoints."""
from fastapi import APIRouter
from core.database import db

router = APIRouter()


@router.get("/security/cves")
async def list_cves() -> list:
    """Return open CVE findings ordered by severity."""
    return await db.fetchall("SELECT * FROM open_cves")


@router.get("/security/events")
async def list_security_events(limit: int = 50) -> list:
    """Return recent security events."""
    return await db.fetchall(
        "SELECT * FROM security_events ORDER BY created_at DESC LIMIT ?",
        (limit,)
    )


@router.get("/security/integrity")
async def list_file_integrity() -> list:
    """Return file integrity check results."""
    return await db.fetchall(
        "SELECT * FROM file_integrity ORDER BY file_path"
    )
