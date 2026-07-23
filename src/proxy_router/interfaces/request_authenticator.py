from abc import ABC, abstractmethod

from proxy_router.domain.http_request import HttpRequest


class RequestAuthenticator(ABC):
    @abstractmethod
    async def authenticate_request(self, authentication_id: str, request: HttpRequest) -> HttpRequest:
        pass
