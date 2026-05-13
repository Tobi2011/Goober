"""WebSocket endpoint for live metrics streaming."""
import asyncio
import json
import logging
import psutil
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/ws/metrics")
async def metrics_websocket(websocket: WebSocket) -> None:
    """Stream live system metrics every 15 seconds."""
    await websocket.accept()
    logger.info("WebSocket metrics client connected")
    try:
        while True:
            ram = psutil.virtual_memory()
            disk = psutil.disk_usage("/")
            snapshot = {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "ram_percent": ram.percent,
                "disk_percent": disk.percent,
            }
            await websocket.send_text(json.dumps(snapshot))
            await asyncio.sleep(15)
    except WebSocketDisconnect:
        logger.info("WebSocket metrics client disconnected")
