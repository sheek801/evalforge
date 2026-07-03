from __future__ import annotations

import pytest

from evalforge.providers.base import ProviderResponse


class ScriptedProvider:
    """A test double that returns pre-scripted responses, optionally raising
    for the first N calls before succeeding — used to exercise retry logic."""

    def __init__(self, outputs: list[str], *, name: str = "scripted", fail_first: int = 0) -> None:
        self.name = name
        self._outputs = list(outputs)
        self._fail_first = fail_first
        self.calls: list[str] = []

    async def generate(self, prompt: str, *, context=None) -> ProviderResponse:
        self.calls.append(prompt)
        if len(self.calls) <= self._fail_first:
            raise RuntimeError("simulated transient failure")
        output = self._outputs[(len(self.calls) - self._fail_first - 1) % len(self._outputs)]
        return ProviderResponse(output=output, cost_usd=0.001)


@pytest.fixture
def scripted_provider():
    return ScriptedProvider
