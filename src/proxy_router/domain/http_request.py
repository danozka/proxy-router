from dataclasses import dataclass, field

from proxy_router.domain.http_request_method import HttpRequestMethod


@dataclass
class HttpRequest:
    method: HttpRequestMethod
    target: str
    http_version: str
    headers: dict[str, str] = field(repr=False)
    body: str | None = field(repr=False)
    hostname: str
