"""A deterministic, offline provider — used for testing EvalForge itself and for
docs/examples that should run with zero API keys and zero network calls."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from typing import Any

from evalforge.providers.base import ProviderResponse


class MockProvider:
    """Wraps a plain Python function as a provider.

    ``responder`` receives ``(prompt, context)`` and returns either a plain string
    or a ``ProviderResponse``. If no responder is given, the provider echoes a
    short deterministic hash of the prompt, which is enough to exercise the
    runner/scorer pipeline without pretending to be a real model.
    """

    def __init__(
        self,
        responder: Callable[[str, dict[str, Any]], str | ProviderResponse] | None = None,
        name: str = "mock",
    ) -> None:
        self.name = name
        self._responder = responder or self._default_responder

    @staticmethod
    def _default_responder(prompt: str, context: dict[str, Any]) -> str:
        digest = hashlib.sha256(prompt.encode()).hexdigest()[:8]
        return f"mock-response-{digest}"

    async def generate(self, prompt: str, *, context: dict[str, Any] | None = None) -> ProviderResponse:
        result = self._responder(prompt, context or {})
        if isinstance(result, ProviderResponse):
            return result
        return ProviderResponse(output=result)
