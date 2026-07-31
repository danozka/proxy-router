import asyncio
import logging.config

from infrastructure.proxy_router.basic_request_authenticator import BasicRequestAuthenticator
from infrastructure.proxy_router.hostname_pattern_proxy_resolver import HostnamePatternProxyResolver
from proxy_router.use_cases.http_proxy_router import HttpProxyRouter
from settings import Settings
from transport import TcpServer

if __name__ == '__main__':
    settings: Settings = Settings()
    logging.config.fileConfig(settings.logging_config_path, disable_existing_loggers=False)
    proxy_router: HttpProxyRouter = HttpProxyRouter(
        timeout_seconds=settings.proxy_server_timeout_seconds,
        buffer_size_bytes=settings.proxy_server_buffer_size_bytes,
        proxy_resolver=HostnamePatternProxyResolver(
            proxy_config_file_path=settings.proxy_config_file_path,
            routing_config_file_path=settings.routing_config_file_path,
            proxy_max_retries=settings.proxy_server_max_retries,
            proxy_retry_base_delay_seconds=settings.proxy_server_retry_base_delay_seconds,
        ),
        request_authenticator=BasicRequestAuthenticator(settings.auth_config_file_path),
    )
    server: TcpServer = TcpServer(
        host=settings.proxy_server_host,
        port=settings.proxy_server_port,
        client_connected_cb=proxy_router.route_http_request_to_proxy,
    )
    try:
        asyncio.run(server.start())
    finally:
        logging.shutdown()
