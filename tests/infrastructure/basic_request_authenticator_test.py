import base64
from pathlib import Path

import pytest

from infrastructure.proxy_router.basic_request_authenticator import BasicRequestAuthenticator
from proxy_router.domain.errors import RequestAuthenticationError
from proxy_router.domain.http_request import HttpRequest
from proxy_router.domain.http_request_method import HttpRequestMethod

USERNAME: str = 'test-user'
PASSWORD: str = 'test-password'


@pytest.fixture
def auth_config_file_path_mock(tmp_path: Path) -> Path:
    config_file_path: Path = tmp_path / 'auth.json'
    config_file_path.write_text(
        f'[{{"id": "test-auth-id", "username": "{USERNAME}", "password": "{PASSWORD}"}}]'
    )
    return config_file_path


@pytest.fixture
def basic_request_authenticator(auth_config_file_path_mock: Path) -> BasicRequestAuthenticator:
    return BasicRequestAuthenticator(auth_config_file_path_mock)


async def test_authenticate_request_success(basic_request_authenticator: BasicRequestAuthenticator) -> None:
    request: HttpRequest = HttpRequest(
        method=HttpRequestMethod.GET,
        target='/api/v1/users?id=123',
        http_version='HTTP/1.1',
        headers={'User-Agent': 'test-client/1.0', 'Accept': 'application/json'},
        body=None,
        hostname='api.example.com',
    )
    await basic_request_authenticator.authenticate_request(authentication_id='test-auth-id', request=request)
    expected_token: str = base64.b64encode(f'{USERNAME}:{PASSWORD}'.encode()).decode()
    assert request.headers.get('Proxy-Authorization') is not None
    assert request.headers.get('Proxy-Authorization') == f'Basic {expected_token}'


async def test_authenticate_request_error(basic_request_authenticator: BasicRequestAuthenticator) -> None:
    request: HttpRequest = HttpRequest(
        method=HttpRequestMethod.POST,
        target='api/v1/users',
        http_version='HTTP/1.1',
        headers={'Content-Type': 'application/json', 'Content-Length': '57'},
        body='{"username":"test-user","email":"test@example.com"}',
        hostname='api.example.com',
    )
    with pytest.raises(RequestAuthenticationError):
        await basic_request_authenticator.authenticate_request(authentication_id='non-existing', request=request)
