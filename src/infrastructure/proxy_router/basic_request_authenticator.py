import asyncio
import base64
import logging
from pathlib import Path

from pydantic import TypeAdapter

from infrastructure.proxy_router.models.json_basic_auth import JsonBasicAuth
from proxy_router.domain.errors import RequestAuthenticationError
from proxy_router.domain.http_request import HttpRequest
from proxy_router.interfaces.request_authenticator import RequestAuthenticator

_logger: logging.Logger = logging.getLogger(__name__)


class BasicRequestAuthenticator(RequestAuthenticator):
    _auth_config_file_path: Path

    def __init__(self, auth_config_file_path: Path) -> None:
        self._auth_config_file_path = auth_config_file_path

    async def authenticate_request(self, authentication_id: str, request: HttpRequest) -> HttpRequest:
        _logger.debug(f'Authenticating {request}...')
        json_auth_list: list[JsonBasicAuth] = TypeAdapter(list[JsonBasicAuth]).validate_json(
            await asyncio.to_thread(self._auth_config_file_path.read_text, encoding='utf-8'),
        )
        json_auth: JsonBasicAuth | None = next((a for a in json_auth_list if a.id == authentication_id), None)
        if json_auth:
            encoded_credentials: str = base64.b64encode(f'{json_auth.username}:{json_auth.password}'.encode()).decode()
            request.headers['Proxy-Authorization'] = f'Basic {encoded_credentials}'
            _logger.debug(f'{request} authenticated')
            return request
        raise RequestAuthenticationError
