from pathlib import Path

import pytest

from infrastructure.proxy_router.hostname_pattern_proxy_resolver import HostnamePatternProxyResolver
from proxy_router.domain.errors import ProxyResolutionError
from proxy_router.domain.http_request import HttpRequest
from proxy_router.domain.http_request_method import HttpRequestMethod
from proxy_router.domain.proxy import Proxy


@pytest.fixture
def proxy_config_file_path_mock(tmp_path: Path) -> Path:
    config_file_path: Path = tmp_path / 'proxy.json'
    config_file_path.write_text(
        '[{"id": "test-proxy", "hostname": "test.test-domain.com", "port": 80, "authenticationId": "test-user"}]'
    )
    return config_file_path


@pytest.fixture
def routing_config_file_path_mock(tmp_path: Path) -> Path:
    config_file_path: Path = tmp_path / 'routing.json'
    config_file_path.write_text(
        '[{"hostnamePattern": "*.test-domain.com", "proxyId": "test-proxy"}]'
    )
    return config_file_path


@pytest.fixture
def hostname_pattern_proxy_resolver(
    proxy_config_file_path_mock: Path,
    routing_config_file_path_mock: Path,
) -> HostnamePatternProxyResolver:
    return HostnamePatternProxyResolver(
        proxy_config_file_path=proxy_config_file_path_mock,
        routing_config_file_path=routing_config_file_path_mock,
        proxy_max_retries=3,
        proxy_retry_base_delay_seconds=0.1,
    )


async def test_resolve_proxy_success(hostname_pattern_proxy_resolver: HostnamePatternProxyResolver) -> None:
    request: HttpRequest = HttpRequest(
        method=HttpRequestMethod.GET,
        target='/api/v1/users?id=123',
        http_version='HTTP/1.1',
        headers={'User-Agent': 'test-client/1.0', 'Accept': 'application/json'},
        body=None,
        hostname='example.test-domain.com',
    )
    proxy: Proxy = await hostname_pattern_proxy_resolver.resolve_proxy(request)
    assert proxy.id == 'test-proxy'


async def test_resolve_proxy_error(hostname_pattern_proxy_resolver: HostnamePatternProxyResolver) -> None:
    request: HttpRequest = HttpRequest(
        method=HttpRequestMethod.POST,
        target='api/v1/users',
        http_version='HTTP/1.1',
        headers={'Content-Type': 'application/json', 'Content-Length': '57'},
        body='{"username":"test-user","email":"test@example.com"}',
        hostname='api.example.com',
    )
    with pytest.raises(ProxyResolutionError):
        await hostname_pattern_proxy_resolver.resolve_proxy(request)
