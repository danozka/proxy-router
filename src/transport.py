import asyncio
import contextvars
import logging
import uuid
from typing import Any, Callable, Coroutine

from context import request_id_var

_logger: logging.Logger = logging.getLogger(__name__)

type _ClientConnectedCallback = Callable[[asyncio.StreamReader, asyncio.StreamWriter], Coroutine[Any, Any, None]]


class TcpServer:
    _host: str
    _port: int
    _client_connected_cb: _ClientConnectedCallback

    def __init__(self, host: str, port: int, client_connected_cb: _ClientConnectedCallback) -> None:
        self._host = host
        self._port = port
        self._client_connected_cb = client_connected_cb

    async def start(self) -> None:
        _logger.info('Starting TCP server...')
        try:
            server: asyncio.Server
            async with await asyncio.start_server(
                client_connected_cb=self._client_connected_cb_wrapper,
                host=self._host,
                port=self._port,
            ) as server:
                _logger.info(f'TPC server established on tcp://{self._host}:{self._port}')
                await server.serve_forever()
        except asyncio.CancelledError:
            pass
        finally:
            _logger.info('TCP server stopped')

    async def _client_connected_cb_wrapper(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        ctx: contextvars.Context = contextvars.copy_context()
        ctx.run(request_id_var.set, uuid.uuid4().hex)
        await asyncio.create_task(self._client_connected_cb(reader, writer), context=ctx)
