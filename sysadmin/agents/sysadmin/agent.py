"""Sysadmin agent — monitors server and reacts to events."""
import logging
from sysadmin.agents.base import BaseAgent
from core.config import settings

logger = logging.getLogger(__name__)


class SysadminAgent(BaseAgent):
    """Agent responsible for server monitoring and maintenance."""

    def __init__(self) -> None:
        super().__init__(
            agent_id="sysadmin",
            model=settings.ollama_model_sysadmin
        )

    async def handle_alert(self, alert_data: dict) -> None:
        """React to a monitoring alert."""
        severity = alert_data.get("severity", "unknown")
        title = alert_data.get("title", "Unknown alert")
        logger.info("Sysadmin agent handling %s alert: %s", severity, title)
        # TODO: implement alert response logic with trust tier checking
