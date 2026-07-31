class DnsResolutionError(Exception):
    """Raised when the DNS resolution fails."""

class EmptyRequestError(Exception):
    """Raised when an incoming request is empty."""


class ProxyResolutionError(Exception):
    """Raised when a proxy cannot be resolved."""


class RequestAuthenticationError(Exception):
    """Raised when a request cannot be authenticated."""
