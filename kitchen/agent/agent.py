"""Kitchen agent — manages pantry, recipes, and shopping."""
import logging
from core.config import settings

logger = logging.getLogger(__name__)


class KitchenAgent:
    """Agent for managing kitchen inventory and recipe suggestions."""

    def __init__(self) -> None:
        self.agent_id = "kitchen"
        self.model = settings.ollama_model_kitchen
        self.messages: list[dict] = []

    async def chat(self, user_message: str) -> str:
        """Process a kitchen request and return a response."""
        self.messages.append({"role": "user", "content": user_message})
        # TODO: implement full LangGraph loop with tools
        response = f"Kitchen agent received: {user_message}"
        self.messages.append({"role": "assistant", "content": response})
        return response

    def reset(self) -> None:
        """Clear conversation history."""
        self.messages = []
        logger.info("Kitchen agent session reset")


kitchen_agent = KitchenAgent()
