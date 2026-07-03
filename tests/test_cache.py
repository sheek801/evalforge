from __future__ import annotations

from evalforge.cache import Cache
from evalforge.providers.base import ProviderResponse


def test_cache_miss_then_hit(tmp_path):
    cache = Cache(tmp_path / "cache")
    key = cache.make_key("provider", "input text", {"k": "v"})
    assert cache.get(key) is None

    response = ProviderResponse(output="hello", cost_usd=0.01)
    cache.set(key, response)

    hit = cache.get(key)
    assert hit is not None
    assert hit.output == "hello"
    assert hit.cost_usd == 0.01


def test_cache_key_is_stable_and_order_independent(tmp_path):
    cache = Cache(tmp_path / "cache")
    k1 = cache.make_key("p", "in", {"a": 1, "b": 2})
    k2 = cache.make_key("p", "in", {"b": 2, "a": 1})
    assert k1 == k2


def test_cache_key_differs_for_different_inputs(tmp_path):
    cache = Cache(tmp_path / "cache")
    k1 = cache.make_key("provider", "input a", {})
    k2 = cache.make_key("provider", "input b", {})
    assert k1 != k2
