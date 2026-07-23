from abc import ABC, abstractmethod

from proxy_router.domain.http_request import HttpRequest
from proxy_router.domain.proxy import Proxy


class ProxyResolver(ABC):
    @abstractmethod
    async def resolve_proxy(self, request: HttpRequest) -> Proxy:
        pass
