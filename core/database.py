"""Async SQLite connection pool via aiosqlite."""
import aiosqlite
import logging
from pathlib import Path
from core.config import settings

logger = logging.getLogger(__name__)


class Database:
    """Manages async SQLite connections."""

    def __init__(self, path: str) -> None:
        self.path = path
        self._conn: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        """Open database connection and enable WAL mode."""
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA journal_mode=WAL")
        await self._conn.execute("PRAGMA foreign_keys=ON")
        await self._conn.commit()
        logger.info("Database connected: %s", self.path)

    async def close(self) -> None:
        """Close database connection."""
        if self._conn:
            await self._conn.close()
            logger.info("Database connection closed")

    async def execute(self, query: str, params: tuple = ()) -> aiosqlite.Cursor:
        """Execute a query and return cursor."""
        return await self._conn.execute(query, params)

    async def executemany(self, query: str, params: list) -> None:
        """Execute a query with multiple parameter sets."""
        await self._conn.executemany(query, params)

    async def fetchone(self, query: str, params: tuple = ()) -> dict | None:
        """Fetch a single row as dict."""
        async with self._conn.execute(query, params) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def fetchall(self, query: str, params: tuple = ()) -> list[dict]:
        """Fetch all rows as list of dicts."""
        async with self._conn.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def commit(self) -> None:
        """Commit current transaction."""
        await self._conn.commit()


db = Database(path=settings.db_path)
