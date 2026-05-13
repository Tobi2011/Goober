"""Kitchen chat WebSocket."""
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/ws/kitchen/chat")
async def kitchen_chat_websocket(websocket: WebSocket) -> None:
    """WebSocket endpoint for kitchen chat."""
    await websocket.accept()
    try:
        while True:
            message = await websocket.receive_text()
            # TODO: wire up kitchen agent
            await websocket.send_text(f"Kitchen agent: {message}")
    except WebSocketDisconnect:
        logger.info("Kitchen WebSocket disconnected")
