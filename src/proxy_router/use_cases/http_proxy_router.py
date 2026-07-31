import asyncio
import logging

from proxy_router.domain.connection import Connection
from proxy_router.domain.errors import (
    DnsResolutionError,
    EmptyRequestError,
    ProxyResolutionError,
    RequestAuthenticationError,
)
from proxy_router.domain.http_request import HttpRequest
from proxy_router.domain.http_request_method import HttpRequestMethod
from proxy_router.domain.proxy import Proxy
from proxy_router.interfaces.proxy_resolver import ProxyResolver
from proxy_router.interfaces.request_authenticator import RequestAuthenticator

_logger: logging.Logger = logging.getLogger(__name__)


class HttpProxyRouter:
    _timeout_seconds: float
    _buffer_size_bytes: int
    _proxy_resolver: ProxyResolver
    _request_authenticator: RequestAuthenticator

    def __init__(
        self,
        timeout_seconds: float,
        buffer_size_bytes: int,
        proxy_resolver: ProxyResolver,
        request_authenticator: RequestAuthenticator,
    ) -> None:
        self._timeout_seconds = timeout_seconds
        self._buffer_size_bytes = buffer_size_bytes
        self._proxy_resolver = proxy_resolver
        self._request_authenticator = request_authenticator

    async def route_http_request_to_proxy(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        _logger.debug('Routing HTTP request to proxy...')
        client_connection: Connection = Connection(
            id='client',
            reader=reader,
            writer=writer,
            timeout_seconds=self._timeout_seconds,
            buffer_size_bytes=self._buffer_size_bytes,
        )
        proxy_connection: Connection | None = None
        try:
            request_bytes: bytes = await client_connection.read()
            if not request_bytes:
                raise EmptyRequestError
            request: HttpRequest = self._parse_http_request_from_bytes(request_bytes)
            proxy: Proxy = await self._proxy_resolver.resolve_proxy(request)
            if proxy.authentication_id:
                request = await self._request_authenticator.authenticate_request(
                    authentication_id=proxy.authentication_id,
                    request=request,
                )
            proxy_connection = await proxy.connect(
                timeout_seconds=self._timeout_seconds,
                buffer_size_bytes=self._buffer_size_bytes,
            )
            await proxy_connection.write(self._parse_http_request_to_bytes(request))
            if request.method == HttpRequestMethod.CONNECT:
                tasks: list[asyncio.Task[None]] = [
                    asyncio.create_task(self._tunnel_data(source=client_connection, destination=proxy_connection)),
                    asyncio.create_task(self._tunnel_data(source=proxy_connection, destination=client_connection)),
                ]
                done: set[asyncio.Task[None]]
                pending: set[asyncio.Task[None]]
                done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                task: asyncio.Task[None]
                for task in pending:
                    task.cancel()
                await asyncio.gather(*pending, return_exceptions=True)
            else:
                await self._tunnel_data(source=proxy_connection, destination=client_connection)
            _logger.info(f"{request} routed to proxy '{proxy.id}'")
        except DnsResolutionError:
            _logger.error('DNS resolution failed')
        except EmptyRequestError:
            _logger.error('HTTP request without content')
        except ProxyResolutionError:
            _logger.error('Error while resolving proxy')
        except RequestAuthenticationError:
            _logger.error('Error while authenticating request')
        except Exception:
            _logger.exception('Error found while routing HTTP request to proxy')
        finally:
            await client_connection.close()
            if proxy_connection is not None:
                await proxy_connection.close()

    @staticmethod
    def _parse_http_request_from_bytes(request_bytes: bytes) -> HttpRequest:
        lines: list[str] = request_bytes.decode().splitlines()
        start_line: list[str] = lines[0].split()
        method: str = start_line[0]
        target: str = start_line[1]
        http_version: str = start_line[2]
        headers: dict[str, str] = {}
        body: str | None = None
        in_headers: bool = True
        line: str
        for line in lines[1:]:
            if in_headers:
                if line == '':
                    in_headers = False
                else:
                    key: str
                    value: str
                    key, value = line.split(sep=':', maxsplit=1)
                    headers[key.strip()] = value.strip()
            else:
                body = line if body is None else body + '\n' + line
        address: str
        if 'Host' in headers:
            address = headers['Host']
        else:
            target_without_scheme: str = target.split(sep='//')[-1]
            address = target_without_scheme.split(sep='/')[0]
        hostname: str = address.split(sep=':')[0] if ':' in address else address
        return HttpRequest(
            method=HttpRequestMethod(method),
            target=target,
            http_version=http_version,
            headers=headers,
            body=body,
            hostname=hostname,
        )

    @staticmethod
    def _parse_http_request_to_bytes(request: HttpRequest) -> bytes:
        start_line_string: str = f'{request.method.value} {request.target} {request.http_version}\r\n'
        headers_string: str = '\r\n'.join([f'{key}: {value}' for key, value in request.headers.items()])
        headers_string += '\r\n' if headers_string else ''
        request_string: str = start_line_string + headers_string + '\r\n'
        if request.body is not None:
            request_string += request.body
        return request_string.encode()

    @staticmethod
    async def _tunnel_data(source: Connection, destination: Connection) -> None:
        _logger.debug(f"Tunneling data from '{source.id}' to '{destination.id}'...")
        try:
            while True:
                data = await source.read()
                if data is None or data == b'':
                    break
                await destination.write(data)
        except ConnectionError:
            _logger.debug(f"Connection reset while tunneling from '{source.id}' to '{destination.id}'")
        finally:
            _logger.debug(f"Data tunneling from '{source.id}' to '{destination.id}' completed")
