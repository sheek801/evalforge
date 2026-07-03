from __future__ import annotations

import httpx
import pytest

from evalforge.providers.http_provider import HttpProvider
from evalforge.providers.mock import MockProvider
from evalforge.providers.registry import get_provider


@pytest.mark.asyncio
async def test_mock_provider_default_responder_is_deterministic():
    provider = MockProvider()
    r1 = await provider.generate("same prompt")
    r2 = await provider.generate("same prompt")
    r3 = await provider.generate("different prompt")
    assert r1.output == r2.output
    assert r1.output != r3.output


@pytest.mark.asyncio
async def test_mock_provider_custom_responder():
    provider = MockProvider(responder=lambda prompt, context: prompt.upper())
    r = await provider.generate("hello")
    assert r.output == "HELLO"


@pytest.mark.asyncio
async def test_http_provider_posts_prompt_and_extracts_output():
    def handler(request: httpx.Request) -> httpx.Response:
        body = request.read()
        assert b'"prompt"' in body
        return httpx.Response(200, json={"output": "a response", "meta": {"tokens": 3}})

    provider = HttpProvider(url="https://example.test/generate", transport=httpx.MockTransport(handler))
    result = await provider.generate("hi")
    assert result.output == "a response"
    assert result.raw["meta"]["tokens"] == 3


@pytest.mark.asyncio
async def test_http_provider_nested_response_path():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": {"text": "nested value"}})

    provider = HttpProvider(
        url="https://example.test/generate",
        response_path="data.text",
        transport=httpx.MockTransport(handler),
    )
    result = await provider.generate("hi")
    assert result.output == "nested value"


@pytest.mark.asyncio
async def test_http_provider_raises_on_http_error_status():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})

    provider = HttpProvider(url="https://example.test/generate", transport=httpx.MockTransport(handler))
    with pytest.raises(httpx.HTTPStatusError):
        await provider.generate("hi")


def test_registry_returns_mock_provider():
    provider = get_provider("mock", {})
    assert provider.name == "mock"


def test_registry_unknown_type_raises():
    with pytest.raises(ValueError, match="Unknown provider type"):
        get_provider("does-not-exist", {})


def test_registry_openai_without_extra_raises_helpful_error():
    with pytest.raises(ImportError, match="pip install"):
        get_provider("openai", {})
