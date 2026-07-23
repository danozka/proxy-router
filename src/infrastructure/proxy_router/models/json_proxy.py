from infrastructure.proxy_router.models.json_base import JsonBase


class JsonProxy(JsonBase):
    id: str
    hostname: str
    port: int
    authentication_id: str | None = None
