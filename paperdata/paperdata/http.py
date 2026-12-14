"""One GET with the retries arXiv and conference sites need.

The failures seen here are the connection's, not the answer's: a TLS
handshake times out, a stream drops. They pass, so a request is tried again a
few times with a growing pause; a 429 or 503 is the server asking for exactly
that. A 404 or a 400 is an answer, and is returned at once.
"""

from __future__ import annotations

import time

import httpx

ATTEMPTS = 4
PAUSES = (5, 15, 30)
TRANSIENT = (
    httpx.ConnectError,
    httpx.ConnectTimeout,
    httpx.ReadTimeout,
    httpx.RemoteProtocolError,
)


def client(**kwargs) -> httpx.Client:
    """A client that talks IPv4.

    ``export.arxiv.org`` publishes an IPv6 address that times out in a TLS
    handshake from this network while IPv4 answers at once; binding the local
    address to ``0.0.0.0`` makes the connection use IPv4 only.
    """
    kwargs.setdefault("timeout", 60)
    kwargs.setdefault("follow_redirects", True)
    transport = httpx.HTTPTransport(local_address="0.0.0.0", retries=2)
    return httpx.Client(transport=transport, **kwargs)


def get(
    client: httpx.Client, url: str, rate_limit: bool = True, **kwargs
) -> httpx.Response:
    """``client.get(url)``, retried while the failure is the connection's.

    ``rate_limit=False`` returns a 429 or 503 at once, for a caller that has a
    second source to ask instead of a reason to wait.
    """
    last: Exception | None = None
    for attempt in range(ATTEMPTS):
        try:
            response = client.get(url, **kwargs)
        except TRANSIENT as error:
            last = error
        else:
            if response.status_code not in (429, 503):
                return response
            if not rate_limit:
                return response
            last = httpx.HTTPStatusError(
                f"status {response.status_code}",
                request=response.request,
                response=response,
            )
        if attempt + 1 < ATTEMPTS:
            time.sleep(PAUSES[attempt])
    assert last is not None
    raise last
