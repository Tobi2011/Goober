"""Base agent class with LangGraph tool-calling loop."""
import logging
from typing import Any

logger = logging.getLogger(__name__)


class BaseAgent:
    """Shared agent loop logic for all goober-platform agents."""

    def __init__(self, agent_id: str, model: str) -> None:
        self.agent_id = agent_id
        self.model = model
        self.messages: list[dict] = []

    async def chat(self, user_message: str) -> str:
        """Send a message and get a response."""
        self.messages.append({"role": "user", "content": user_message})
        # TODO: implement LangGraph tool-calling loop
        response = f"Agent {self.agent_id} received: {user_message}"
        self.messages.append({"role": "assistant", "content": response})
        return response

    def reset(self) -> None:
        """Clear conversation history."""
        self.messages = []
        logger.info("Agent %s session reset", self.agent_id)
