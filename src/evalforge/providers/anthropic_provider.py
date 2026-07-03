"""Anthropic Messages API provider. Requires the `anthropic` extra and an API key."""

from __future__ import annotations

from typing import Any

from evalforge.providers.base import ProviderResponse

# Rough per-1K-token prices; good enough for relative cost comparisons between
# eval runs, not for billing reconciliation.
_PRICES_PER_1K = {
    "claude-sonnet-5": (0.003, 0.015),
    "claude-haiku-4-5-20251001": (0.0008, 0.004),
}


class AnthropicProvider:
    def __init__(
        self,
        model: str = "claude-haiku-4-5-20251001",
        *,
        name: str | None = None,
        system_prompt: str | None = None,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        api_key: str | None = None,
    ) -> None:
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover - exercised only without extra installed
            raise ImportError(
                "AnthropicProvider requires the 'anthropic' package. "
                "Install with: pip install 'evalforge[anthropic]'"
            ) from exc

        self.name = name or f"anthropic:{model}"
        self.model = model
        self.system_prompt = system_prompt
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    def _estimate_cost(self, usage: Any) -> float:
        prices = _PRICES_PER_1K.get(self.model)
        if prices is None or usage is None:
            return 0.0
        in_price, out_price = prices
        return (usage.input_tokens / 1000) * in_price + (usage.output_tokens / 1000) * out_price

    async def generate(self, prompt: str, *, context: dict[str, Any] | None = None) -> ProviderResponse:
        kwargs: dict[str, Any] = dict(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            messages=[{"role": "user", "content": prompt}],
        )
        if self.system_prompt:
            kwargs["system"] = self.system_prompt

        resp = await self._client.messages.create(**kwargs)
        output = "".join(block.text for block in resp.content if block.type == "text")
        return ProviderResponse(
            output=output,
            cost_usd=self._estimate_cost(resp.usage),
            raw=resp.model_dump(),
        )
