"""Generic REST provider: point EvalForge at any HTTP endpoint that accepts a
prompt and returns text, without writing a custom integration."""

from __future__ import annotations

from typing import Any

import httpx

from evalforge.providers.base import ProviderResponse


class HttpProvider:
    """Calls a JSON HTTP endpoint. Useful for hitting your own service directly.

    The request body is ``{"prompt": ..., "context": ...}`` by default; the
    response is expected to be JSON with an ``output`` field (configurable via
    ``response_path``, a dotted path into the JSON body).
    """

    def __init__(
        self,
        url: str,
        *,
        name: str = "http",
        headers: dict[str, str] | None = None,
        response_path: str = "output",
        timeout_s: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.name = name
        self.url = url
        self.headers = headers or {}
        self.response_path = response_path
        self.timeout_s = timeout_s
        # Injectable so tests can swap in an httpx.MockTransport instead of
        # hitting the network; production callers never set this.
        self._transport = transport

    def _extract(self, body: dict[str, Any]) -> str:
        node: Any = body
        for part in self.response_path.split("."):
            node = node[part]
        return str(node)

    async def generate(self, prompt: str, *, context: dict[str, Any] | None = None) -> ProviderResponse:
        async with httpx.AsyncClient(timeout=self.timeout_s, transport=self._transport) as client:
            resp = await client.post(
                self.url,
                json={"prompt": prompt, "context": context or {}},
                headers=self.headers,
            )
            resp.raise_for_status()
            body = resp.json()
        return ProviderResponse(output=self._extract(body), raw=body)
