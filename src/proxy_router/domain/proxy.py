import asyncio
import logging
from dataclasses import dataclass, field

from proxy_router.domain.connection import Connection

_logger: logging.Logger = logging.getLogger(__name__)


@dataclass
class Proxy:
    id: str
    hostname: str
    port: int
    authentication_id: str | None

    async def connect(self, timeout_seconds: float, buffer_size_bytes: int) -> Connection:
        _logger.debug(f"Connecting to proxy '{self.id}'...")
        reader: asyncio.StreamReader
        writer: asyncio.StreamWriter
        reader, writer = await asyncio.open_connection(host=self.hostname, port=self.port)
        connection: Connection = Connection(
            id='proxy',
            reader=reader,
            writer=writer,
            timeout_seconds=timeout_seconds,
            buffer_size_bytes=buffer_size_bytes,
        )
        _logger.debug(f"Connection to proxy '{self.id}' established")
        return connection
