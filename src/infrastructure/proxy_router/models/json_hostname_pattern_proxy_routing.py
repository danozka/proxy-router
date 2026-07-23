from infrastructure.proxy_router.models.json_base import JsonBase


class JsonHostnamePatternProxyRouting(JsonBase):
    hostname_pattern: str
    proxy_id: str
