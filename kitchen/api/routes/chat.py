"""Kitchen agent chat endpoint."""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class ChatMessage(BaseModel):
    """Incoming chat message."""
    message: str


@router.post("/chat")
async def chat(msg: ChatMessage) -> dict:
    """Send a message to the kitchen agent."""
    # TODO: wire up kitchen agent
    return {
        "response": f"Kitchen agent received: {msg.message}",
        "status": "ok"
    }
