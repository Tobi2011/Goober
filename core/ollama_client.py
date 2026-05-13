"""Async Ollama HTTP client with streaming support."""
import aiohttp
import json
import logging
from typing import AsyncGenerator
from core.config import settings

logger = logging.getLogger(__name__)


class OllamaClient:
    """Async client for Ollama local inference API."""

    def __init__(self, host: str) -> None:
        self.host = host.rstrip("/")
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=300)
            )
        return self._session

    async def chat(
        self,
        model: str,
        messages: list[dict],
        tools: list[dict] | None = None,
        stream: bool = False,
        num_ctx: int = 16384,
    ) -> AsyncGenerator[str, None]:
        """Send a chat request to Ollama, yielding response chunks."""
        payload: dict = {
            "model": model,
            "messages": messages,
            "stream": stream,
            "options": {"num_ctx": num_ctx},
        }
        if tools:
            payload["tools"] = tools

        session = await self._get_session()
        async with session.post(
            f"{self.host}/api/chat", json=payload
        ) as resp:
            resp.raise_for_status()
            if stream:
                async for line in resp.content:
                    if line.strip():
                        chunk = json.loads(line)
                        content = chunk.get("message", {}).get("content", "")
                        if content:
                            yield content
            else:
                data = await resp.json()
                yield data.get("message", {}).get("content", "")

    async def health(self) -> bool:
        """Check if Ollama is reachable."""
        try:
            session = await self._get_session()
            async with session.get(f"{self.host}/api/tags") as resp:
                return resp.status == 200
        except Exception:
            return False

    async def list_models(self) -> list[dict]:
        """Return list of available models."""
        try:
            session = await self._get_session()
            async with session.get(f"{self.host}/api/tags") as resp:
                data = await resp.json()
                return data.get("models", [])
        except Exception:
            return []

    async def close(self) -> None:
        """Close the HTTP session."""
        if self._session and not self._session.closed:
            await self._session.close()


ollama_client = OllamaClient(host=settings.ollama_host)
