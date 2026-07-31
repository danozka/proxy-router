import asyncio
import logging
import random
import socket

from proxy_router.domain.errors import DnsResolutionError
from dataclasses import dataclass

from proxy_router.domain.connection import Connection

_logger: logging.Logger = logging.getLogger(__name__)


@dataclass
class Proxy:
    id: str
    hostname: str
    port: int
    authentication_id: str | None
    max_retries: int
    retry_base_delay_seconds: float

    async def connect(self, timeout_seconds: float, buffer_size_bytes: int) -> Connection:
        _logger.debug(f"Connecting to proxy '{self.id}'...")
        attempt: int = 0
        while attempt < self.max_retries:
            try:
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
            except socket.gaierror:
                delay: float = self.retry_base_delay_seconds * (2 ** attempt)
                jittered_delay: float = delay * (0.5 + random.random())
                _logger.warning(
                    f'DNS resolution failed, retrying in {jittered_delay:.2f}s... '
                    f'(Attempt {attempt + 1}/{self.max_retries})'
                )
                await asyncio.sleep(jittered_delay)
                attempt += 1
        raise DnsResolutionError
