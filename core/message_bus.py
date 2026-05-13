"""Asyncio pub/sub event bus for inter-component communication."""
import asyncio
import logging
from collections import defaultdict
from typing import Any, Callable

logger = logging.getLogger(__name__)


class MessageBus:
    """Simple asyncio pub/sub event bus."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[Callable]] = defaultdict(list)

    def subscribe(self, event: str, handler: Callable) -> None:
        """Subscribe a coroutine handler to an event."""
        self._subscribers[event].append(handler)
        logger.debug("Subscribed %s to event: %s", handler.__name__, event)

    def unsubscribe(self, event: str, handler: Callable) -> None:
        """Remove a handler from an event."""
        if handler in self._subscribers[event]:
            self._subscribers[event].remove(handler)

    async def publish(self, event: str, data: Any = None) -> None:
        """Publish an event to all subscribers."""
        handlers = self._subscribers.get(event, [])
        if not handlers:
            return
        logger.debug("Publishing event: %s to %d handlers", event, len(handlers))
        results = await asyncio.gather(
            *[handler(data) for handler in handlers],
            return_exceptions=True
        )
        for result in results:
            if isinstance(result, Exception):
                logger.error("Handler error on event %s: %s", event, result)


message_bus = MessageBus()
