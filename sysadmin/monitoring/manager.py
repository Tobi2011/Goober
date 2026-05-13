"""MonitoringManager — owns and runs all monitoring loops."""
import asyncio
import logging

logger = logging.getLogger(__name__)


class MonitoringManager:
    """Starts and manages all async monitoring loops."""

    def __init__(self) -> None:
        self._tasks: list[asyncio.Task] = []
        self._running = False

    async def start(self) -> None:
        """Start all monitoring loops."""
        self._running = True
        logger.info("MonitoringManager started")
        # TODO: add loop tasks as they are implemented

    async def stop(self) -> None:
        """Stop all monitoring loops gracefully."""
        self._running = False
        for task in self._tasks:
            task.cancel()
        logger.info("MonitoringManager stopped")


monitoring_manager = MonitoringManager()
