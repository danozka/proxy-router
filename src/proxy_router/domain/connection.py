import asyncio
import logging
from dataclasses import dataclass

_logger: logging.Logger = logging.getLogger(__name__)


@dataclass
class Connection:
    id: str
    reader: asyncio.StreamReader
    writer: asyncio.StreamWriter
    timeout_seconds: float
    buffer_size_bytes: int

    async def read(self) -> bytes | None:
        try:
            return await asyncio.wait_for(
                fut=self.reader.read(self.buffer_size_bytes),
                timeout=self.timeout_seconds,
            )
        except TimeoutError:
            _logger.debug(f"Timeout error while reading connection '{self.id}' bytes stream")
            return None

    async def write(self, data: bytes) -> None:
        try:
            self.writer.write(data)
            await self.writer.drain()
        except ConnectionError:
            _logger.debug(f"Connection error while writing connection '{self.id}' bytes stream")

    async def close(self) -> None:
        try:
            self.writer.close()
            await self.writer.wait_closed()
        except ConnectionError:
            _logger.debug(f"Connection error while closing connection '{self.id}' bytes stream")
