import asyncio
import logging
from fnmatch import fnmatch
from pathlib import Path

from pydantic import TypeAdapter

from infrastructure.proxy_router.models.json_hostname_pattern_proxy_routing import JsonHostnamePatternProxyRouting
from infrastructure.proxy_router.models.json_proxy import JsonProxy
from proxy_router.domain.errors import ProxyResolutionError
from proxy_router.domain.http_request import HttpRequest
from proxy_router.domain.proxy import Proxy
from proxy_router.interfaces.proxy_resolver import ProxyResolver

_logger: logging.Logger = logging.getLogger(__name__)


class HostnamePatternProxyResolver(ProxyResolver):
    _proxy_config_file_path: Path
    _routing_config_file_path: Path
    _proxy_max_retries: int
    _proxy_retry_base_delay_seconds: float

    def __init__(
        self,
        proxy_config_file_path: Path,
        routing_config_file_path: Path,
        proxy_max_retries: int,
        proxy_retry_base_delay_seconds: float,
    ) -> None:
        self._proxy_config_file_path = proxy_config_file_path
        self._routing_config_file_path = routing_config_file_path
        self._proxy_max_retries = proxy_max_retries
        self._proxy_retry_base_delay_seconds = proxy_retry_base_delay_seconds

    async def resolve_proxy(self, request: HttpRequest) -> Proxy:
        _logger.debug(f'Resolving proxy for {request}...')
        json_routing_list: list[JsonHostnamePatternProxyRouting] = (
            TypeAdapter(list[JsonHostnamePatternProxyRouting]).validate_json(
                await asyncio.to_thread(self._routing_config_file_path.read_text, encoding='utf-8'),
            )
        )
        json_proxy_list: list[JsonProxy] = TypeAdapter(list[JsonProxy]).validate_json(
            await asyncio.to_thread(self._proxy_config_file_path.read_text, encoding='utf-8'),
        )
        json_routing: JsonHostnamePatternProxyRouting
        for json_routing in json_routing_list:
            if fnmatch(name=request.hostname, pat=json_routing.hostname_pattern):
                json_proxy: JsonProxy | None = next((p for p in json_proxy_list if p.id == json_routing.proxy_id), None)
                if json_proxy:
                    proxy: Proxy = Proxy(
                        id=json_proxy.id,
                        hostname=json_proxy.hostname,
                        port=json_proxy.port,
                        authentication_id=json_proxy.authentication_id,
                        max_retries=self._proxy_max_retries,
                        retry_base_delay_seconds=self._proxy_retry_base_delay_seconds,
                    )
                    _logger.debug(f"Proxy '{proxy.id}' resolved for {request}")
                    return proxy
        raise ProxyResolutionError
