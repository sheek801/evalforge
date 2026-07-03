"""OpenAI chat-completions provider. Requires the `openai` extra and an API key."""

from __future__ import annotations

from typing import Any

from evalforge.providers.base import ProviderResponse

# Rough per-1K-token prices as of early 2026; good enough for relative cost
# comparisons between eval runs, not for billing reconciliation.
_PRICES_PER_1K = {
    "gpt-4o": (0.0025, 0.010),
    "gpt-4o-mini": (0.00015, 0.0006),
}


class OpenAIProvider:
    def __init__(
        self,
        model: str = "gpt-4o-mini",
        *,
        name: str | None = None,
        system_prompt: str | None = None,
        temperature: float = 0.0,
        api_key: str | None = None,
    ) -> None:
        try:
            import openai
        except ImportError as exc:  # pragma: no cover - exercised only without extra installed
            raise ImportError(
                "OpenAIProvider requires the 'openai' package. Install with: pip install 'evalforge[openai]'"
            ) from exc

        self.name = name or f"openai:{model}"
        self.model = model
        self.system_prompt = system_prompt
        self.temperature = temperature
        self._client = openai.AsyncOpenAI(api_key=api_key)

    def _estimate_cost(self, usage: Any) -> float:
        prices = _PRICES_PER_1K.get(self.model)
        if prices is None or usage is None:
            return 0.0
        in_price, out_price = prices
        return (usage.prompt_tokens / 1000) * in_price + (usage.completion_tokens / 1000) * out_price

    async def generate(self, prompt: str, *, context: dict[str, Any] | None = None) -> ProviderResponse:
        messages = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        messages.append({"role": "user", "content": prompt})

        resp = await self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
        )
        output = resp.choices[0].message.content or ""
        return ProviderResponse(
            output=output,
            cost_usd=self._estimate_cost(resp.usage),
            raw=resp.model_dump(),
        )
