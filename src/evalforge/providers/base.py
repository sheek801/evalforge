"""Provider protocol: anything that can turn a prompt into a completion."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel, Field


class ProviderResponse(BaseModel):
    """Normalized output from a provider call, regardless of backend."""

    output: str
    cost_usd: float = 0.0
    raw: dict[str, Any] = Field(default_factory=dict)


@runtime_checkable
class Provider(Protocol):
    """The system under test. Anything with this shape can be plugged into a run.

    Providers are intentionally minimal: given a prompt (and optional per-case
    context, e.g. retrieved documents for a RAG pipeline), return a normalized
    response. Retries, timeouts, and caching are handled by the runner, not by
    individual providers, so implementations stay simple and swappable.
    """

    name: str

    async def generate(self, prompt: str, *, context: dict[str, Any] | None = None) -> ProviderResponse: ...
