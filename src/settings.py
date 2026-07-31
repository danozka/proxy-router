from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    logging_config_path: Path = Field(alias='LOGGING_CONFIG_PATH', default='./logging.ini')
    auth_config_file_path: Path = Field(alias='AUTH_CONFIG_FILE_PATH', default='./secrets/auth.json')
    proxy_config_file_path: Path = Field(alias='PROXY_CONFIG_FILE_PATH', default='./secrets/proxy.json')
    routing_config_file_path: Path = Field(alias='ROUTING_CONFIG_FILE_PATH', default='./secrets/routing.json')
    proxy_server_buffer_size_bytes: int = Field(alias='PROXY_SERVER_BUFFER_SIZE_BYTES', default=4096, ge=0)
    proxy_server_host: str = Field(alias='PROXY_SERVER_HOST', default='0.0.0.0')
    proxy_server_port: int = Field(alias='PROXY_SERVER_PORT', default=3128, ge=0)
    proxy_server_timeout_seconds: float = Field(alias='PROXY_SERVER_TIMEOUT_SECONDS', default=60.0, ge=0.0)
    proxy_server_max_retries: int = Field(alias='PROXY_SERVER_MAX_RETRIES', default=3, ge=0)
    proxy_server_retry_base_delay_seconds: float = Field(
        alias='PROXY_SERVER_RETRY_BASE_DELAY_SECONDS',
        default=0.1,
        ge=0.0,
    )
