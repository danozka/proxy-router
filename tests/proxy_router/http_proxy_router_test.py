import asyncio
from unittest.mock import AsyncMock

import pytest

from proxy_router.domain.connection import Connection
from proxy_router.domain.errors import DnsResolutionError, ProxyResolutionError, RequestAuthenticationError
from proxy_router.domain.http_request import HttpRequest
from proxy_router.domain.http_request_method import HttpRequestMethod
from proxy_router.domain.proxy import Proxy
from proxy_router.interfaces.proxy_resolver import ProxyResolver
from proxy_router.interfaces.request_authenticator import RequestAuthenticator
from proxy_router.use_cases.http_proxy_router import HttpProxyRouter

TIMEOUT_SECONDS: float = 60.0
BUFFER_SIZE_BYTES: int = 4096


@pytest.fixture
def proxy_resolver_mock() -> AsyncMock:
    return AsyncMock(spec=ProxyResolver)


@pytest.fixture
def request_authenticator_mock() -> AsyncMock:
    return AsyncMock(spec=RequestAuthenticator)


@pytest.fixture
def http_proxy_router(proxy_resolver_mock: AsyncMock, request_authenticator_mock: AsyncMock) -> HttpProxyRouter:
    return HttpProxyRouter(
        timeout_seconds=TIMEOUT_SECONDS,
        buffer_size_bytes=BUFFER_SIZE_BYTES,
        proxy_resolver=proxy_resolver_mock,
        request_authenticator=request_authenticator_mock,
    )


@pytest.fixture
def proxy_reader_mock() -> AsyncMock:
    return AsyncMock(spec=asyncio.StreamReader)


@pytest.fixture
def proxy_writer_mock() -> AsyncMock:
    return AsyncMock(spec=asyncio.StreamWriter)


@pytest.fixture
def proxy_mock(proxy_reader_mock: AsyncMock, proxy_writer_mock: AsyncMock) -> AsyncMock:
    proxy: AsyncMock = AsyncMock(spec=Proxy)
    proxy.authentication_id = 'test-auth'
    proxy.connect.return_value = Connection(
        id='proxy',
        reader=proxy_reader_mock,
        writer=proxy_writer_mock,
        timeout_seconds=TIMEOUT_SECONDS,
        buffer_size_bytes=BUFFER_SIZE_BYTES,
    )
    return proxy


async def test_route_http_request_to_proxy_success(
    proxy_resolver_mock: AsyncMock,
    request_authenticator_mock: AsyncMock,
    http_proxy_router: HttpProxyRouter,
    proxy_reader_mock: AsyncMock,
    proxy_writer_mock: AsyncMock,
    proxy_mock: AsyncMock,
) -> None:
    request_bytes: bytes = (
        b'POST /submit HTTP/1.1\r\n'
        b'Host: content.test-domain.com\r\n'
        b'Content-Type: application/json\r\n'
        b'Content-Length: 18\r\n'
        b'\r\n'
        b'{"key": "value"}'
    )
    request: HttpRequest = HttpRequest(
        method=HttpRequestMethod.POST,
        target='/submit',
        http_version='HTTP/1.1',
        headers={
            'Host': 'content.test-domain.com',
            'Content-Type': 'application/json',
            'Content-Length': '18',
        },
        body='{"key": "value"}',
        hostname='content.test-domain.com',
    )
    response_bytes: bytes = (
        b'HTTP/1.1 200 OK\r\n'
        b'Content-Type: text/plain\r\n'
        b'Content-Length: 31'
        b'\r\n'
        b'Message submitted successfully.'
    )
    client_reader_mock: AsyncMock = AsyncMock(spec=asyncio.StreamReader)
    client_reader_mock.read.return_value = request_bytes
    client_writer_mock: AsyncMock = AsyncMock(spec=asyncio.StreamWriter)
    proxy_reader_mock.read.side_effect = [response_bytes, b'']
    proxy_resolver_mock.resolve_proxy.return_value = proxy_mock
    request_authenticator_mock.authenticate_request.return_value = request
    await http_proxy_router.route_http_request_to_proxy(reader=client_reader_mock, writer=client_writer_mock)
    proxy_mock.connect.assert_awaited_once_with(timeout_seconds=TIMEOUT_SECONDS, buffer_size_bytes=BUFFER_SIZE_BYTES)
    proxy_writer_mock.write.assert_called_once_with(request_bytes)
    assert proxy_reader_mock.read.await_count == 2
    proxy_writer_mock.close.assert_called_once()
    proxy_resolver_mock.resolve_proxy.assert_awaited_once()
    request_authenticator_mock.authenticate_request.assert_awaited_once()
    client_reader_mock.read.assert_awaited_once_with(BUFFER_SIZE_BYTES)
    client_writer_mock.write.assert_called_once_with(response_bytes)
    client_writer_mock.drain.assert_awaited_once()
    client_writer_mock.close.assert_called_once()
    client_writer_mock.wait_closed.assert_awaited_once()


async def test_route_http_request_to_proxy_connect_success(
    proxy_resolver_mock: AsyncMock,
    request_authenticator_mock: AsyncMock,
    http_proxy_router: HttpProxyRouter,
    proxy_reader_mock: AsyncMock,
    proxy_writer_mock: AsyncMock,
    proxy_mock: AsyncMock,
) -> None:
    request_bytes_connect: bytes = (
        b'CONNECT web.test-domain.com:443 HTTP/1.1\r\n'
        b'Host: web.test-domain.com:443\r\n'
        b'\r\n'
    )
    request_connect: HttpRequest = HttpRequest(
        method=HttpRequestMethod.CONNECT,
        target='web.test-domain.com:443',
        http_version='HTTP/1.1',
        headers={'Host': 'web.test-domain.com:443'},
        body=None,
        hostname='web.test-domain.com',
    )
    client_reader_mock: AsyncMock = AsyncMock(spec=asyncio.StreamReader)
    client_reader_mock.read.side_effect = [
        request_bytes_connect,
        (
            b'GET / HTTP/1.1\r\n'
            b'Host: web.test-domain.com\r\n'
            b'Accept: */*\r\n'
            b'\r\n'
        ),
        b''
    ]
    client_writer_mock: AsyncMock = AsyncMock(spec=asyncio.StreamWriter)
    proxy_reader_mock.read.side_effect = [
        (
            b'HTTP/1.1 200 Connection Established\r\n'
            b'\r\n'
        ),
        (
            b'HTTP/1.1 200 OK\r\n'
            b'Content-Type: text/html\r\n'
            b'\r\n'
            b'<!DOCTYPE html><html>\r\n'
            b'<html><body><p>Hello world!</p></body></html>'
        ),
        b''
    ]
    proxy_resolver_mock.resolve_proxy.return_value = proxy_mock
    request_authenticator_mock.authenticate_request.return_value = request_connect
    await http_proxy_router.route_http_request_to_proxy(reader=client_reader_mock, writer=client_writer_mock)
    proxy_mock.connect.assert_awaited_once_with(timeout_seconds=TIMEOUT_SECONDS, buffer_size_bytes=BUFFER_SIZE_BYTES)
    assert proxy_reader_mock.read.await_count == 3
    assert proxy_writer_mock.write.call_count == 2
    proxy_writer_mock.close.assert_called_once()
    proxy_resolver_mock.resolve_proxy.assert_awaited_once_with(request_connect)
    request_authenticator_mock.authenticate_request.assert_awaited_once()
    assert client_reader_mock.read.await_count == 3
    assert client_writer_mock.write.call_count == 2
    assert client_writer_mock.drain.await_count == 2
    client_writer_mock.close.assert_called_once()
    client_writer_mock.wait_closed.assert_awaited_once()


async def test_route_http_request_to_proxy_dns_error(
    proxy_resolver_mock: AsyncMock,
    request_authenticator_mock: AsyncMock,
    http_proxy_router: HttpProxyRouter,
    proxy_mock: AsyncMock,
) -> None:
    request_bytes: bytes = (
        b'POST /submit HTTP/1.1\r\n'
        b'Host: api.test-domain.com\r\n'
        b'Content-Type: application/json\r\n'
        b'Content-Length: 18\r\n'
        b'\r\n'
        b'{"name": "test"}'
    )
    request: HttpRequest = HttpRequest(
        method=HttpRequestMethod.POST,
        target='/submit',
        http_version='HTTP/1.1',
        headers={
            'Host': 'api.test-domain.com',
            'Content-Type': 'application/json',
            'Content-Length': '18',
        },
        body='{"name": "test"}',
        hostname='api.test-domain.com',
    )
    client_reader_mock: AsyncMock = AsyncMock(spec=asyncio.StreamReader)
    client_reader_mock.read.return_value = request_bytes
    client_writer_mock: AsyncMock = AsyncMock(spec=asyncio.StreamWriter)
    proxy_mock.connect.side_effect = DnsResolutionError
    proxy_resolver_mock.resolve_proxy.return_value = proxy_mock
    request_authenticator_mock.authenticate_request.return_value = request
    await http_proxy_router.route_http_request_to_proxy(reader=client_reader_mock, writer=client_writer_mock)
    proxy_mock.connect.assert_awaited_once_with(timeout_seconds=TIMEOUT_SECONDS, buffer_size_bytes=BUFFER_SIZE_BYTES)
    proxy_resolver_mock.resolve_proxy.assert_awaited_once()
    request_authenticator_mock.authenticate_request.assert_awaited_once()
    client_writer_mock.write.assert_not_called()
    client_writer_mock.drain.assert_not_awaited()
    client_writer_mock.close.assert_called_once()
    client_writer_mock.wait_closed.assert_awaited_once()


async def test_route_http_request_to_proxy_empty_request(
    proxy_resolver_mock: AsyncMock,
    request_authenticator_mock: AsyncMock,
    http_proxy_router: HttpProxyRouter,
) -> None:
    client_reader_mock: AsyncMock = AsyncMock(spec=asyncio.StreamReader)
    client_reader_mock.read.return_value = b''
    client_writer_mock: AsyncMock = AsyncMock(spec=asyncio.StreamWriter)
    await http_proxy_router.route_http_request_to_proxy(reader=client_reader_mock, writer=client_writer_mock)
    proxy_resolver_mock.resolve_proxy.assert_not_awaited()
    request_authenticator_mock.authenticate_request.assert_not_awaited()
    client_reader_mock.read.assert_awaited_once_with(BUFFER_SIZE_BYTES)
    client_writer_mock.write.assert_not_called()
    client_writer_mock.drain.assert_not_awaited()
    client_writer_mock.close.assert_called_once()
    client_writer_mock.wait_closed.assert_awaited_once()


async def test_route_http_request_to_proxy_resolution_error(
    proxy_resolver_mock: AsyncMock,
    request_authenticator_mock: AsyncMock,
    http_proxy_router: HttpProxyRouter,
) -> None:
    request_bytes: bytes = (
        b'GET / HTTP/1.1\r\n'
        b'Host: map.test-domain.com\r\n'
        b'Accept: */*\r\n'
        b'\r\n'
    )
    request: HttpRequest = HttpRequest(
        method=HttpRequestMethod.GET,
        target='/',
        http_version='HTTP/1.1',
        headers={
            'Host': 'map.test-domain.com',
            'Accept': '*/*',
        },
        body=None,
        hostname='map.test-domain.com',
    )
    client_reader_mock: AsyncMock = AsyncMock(spec=asyncio.StreamReader)
    client_reader_mock.read.return_value = request_bytes
    client_writer_mock: AsyncMock = AsyncMock(spec=asyncio.StreamWriter)
    proxy_resolver_mock.resolve_proxy.side_effect = ProxyResolutionError
    request_authenticator_mock.authenticate_request.return_value = request
    await http_proxy_router.route_http_request_to_proxy(reader=client_reader_mock, writer=client_writer_mock)
    proxy_resolver_mock.resolve_proxy.assert_awaited_once_with(request)
    client_reader_mock.read.assert_awaited_once_with(BUFFER_SIZE_BYTES)
    client_writer_mock.write.assert_not_called()
    client_writer_mock.drain.assert_not_awaited()
    client_writer_mock.close.assert_called_once()
    client_writer_mock.wait_closed.assert_awaited_once()


async def test_route_http_request_to_proxy_authentication_error(
    proxy_resolver_mock: AsyncMock,
    request_authenticator_mock: AsyncMock,
    http_proxy_router: HttpProxyRouter,
    proxy_reader_mock: AsyncMock,
    proxy_writer_mock: AsyncMock,
    proxy_mock: AsyncMock,
) -> None:
    request_bytes: bytes = (
        b'POST /api/users HTTP/1.1\r\n'
        b'Host: users.test-domain.com\r\n'
        b'Content-Type: application/json\r\n'
        b'Content-Length: 18\r\n'
        b'\r\n'
        b'{"key": "value"}'
    )
    request: HttpRequest = HttpRequest(
        method=HttpRequestMethod.POST,
        target='/api/users',
        http_version='HTTP/1.1',
        headers={
            'Host': 'users.test-domain.com',
            'Content-Type': 'application/json',
            'Content-Length': '18',
        },
        body='{"key": "value"}',
        hostname='users.test-domain.com',
    )
    response_bytes: bytes = (
        b'HTTP/1.1 200 OK\r\n'
        b'Content-Type: text/plain\r\n'
        b'Content-Length: 26'
        b'\r\n'
        b'User created successfully.'
    )
    client_reader_mock: AsyncMock = AsyncMock(spec=asyncio.StreamReader)
    client_reader_mock.read.return_value = request_bytes
    client_writer_mock: AsyncMock = AsyncMock(spec=asyncio.StreamWriter)
    proxy_reader_mock.read.return_value = response_bytes
    proxy_resolver_mock.resolve_proxy.return_value = proxy_mock
    request_authenticator_mock.authenticate_request.side_effect = RequestAuthenticationError
    await http_proxy_router.route_http_request_to_proxy(reader=client_reader_mock, writer=client_writer_mock)
    proxy_resolver_mock.resolve_proxy.assert_awaited_once_with(request)
    request_authenticator_mock.authenticate_request.assert_awaited_once()
    client_reader_mock.read.assert_awaited_once_with(BUFFER_SIZE_BYTES)
    client_writer_mock.write.assert_not_called()
    client_writer_mock.drain.assert_not_awaited()
    client_writer_mock.close.assert_called_once()
    client_writer_mock.wait_closed.assert_awaited_once()
