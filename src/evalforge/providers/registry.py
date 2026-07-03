"""Maps the `type` string in a suite's YAML config to a provider constructor."""

from __future__ import annotations

from typing import Any

from evalforge.providers.base import Provider


def get_provider(provider_type: str, params: dict[str, Any]) -> Provider:
    if provider_type == "mock":
        from evalforge.providers.mock import MockProvider

        return MockProvider(**params)
    if provider_type == "http":
        from evalforge.providers.http_provider import HttpProvider

        return HttpProvider(**params)
    if provider_type == "openai":
        from evalforge.providers.openai_provider import OpenAIProvider

        return OpenAIProvider(**params)
    if provider_type == "anthropic":
        from evalforge.providers.anthropic_provider import AnthropicProvider

        return AnthropicProvider(**params)
    if provider_type == "custom":
        from evalforge.util import load_callable_or_instance

        return load_callable_or_instance(params["target"])

    raise ValueError(
        f"Unknown provider type '{provider_type}'. Expected one of: "
        "mock, http, openai, anthropic, custom."
    )
