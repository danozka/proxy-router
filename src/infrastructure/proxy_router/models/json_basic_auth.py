from infrastructure.proxy_router.models.json_base import JsonBase


class JsonBasicAuth(JsonBase):
    id: str
    username: str
    password: str
