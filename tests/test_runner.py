from __future__ import annotations

import asyncio

import pytest

from evalforge.cache import Cache
from evalforge.config import ComponentConfig, EvalSuiteConfig
from evalforge.models import EvalCase
from evalforge.runner import run_suite


def _suite(**overrides) -> EvalSuiteConfig:
    defaults = dict(
        name="test-suite",
        cases=[EvalCase(id="1", input="hi", expected="ok")],
        provider=ComponentConfig(type="mock"),
        scorers=[ComponentConfig(type="regex_match", pattern=".*")],
    )
    defaults.update(overrides)
    return EvalSuiteConfig(**defaults)


@pytest.mark.asyncio
async def test_run_suite_happy_path(scripted_provider):
    provider = scripted_provider(["4"])

    import evalforge.runner as runner_module

    original = runner_module.get_provider
    runner_module.get_provider = lambda t, p: provider
    try:
        suite = _suite(
            cases=[EvalCase(id="1", input="2+2", expected="4")],
            scorers=[ComponentConfig(type="exact_match")],
        )
        report = await run_suite(suite)
    finally:
        runner_module.get_provider = original

    assert report.n_cases == 1
    assert report.pass_rate == 1.0
    assert report.results[0].output == "4"
    assert report.provider == "scripted"


@pytest.mark.asyncio
async def test_run_suite_retries_then_succeeds(scripted_provider):
    provider = scripted_provider(["success"], fail_first=2)

    import evalforge.runner as runner_module

    original = runner_module.get_provider
    runner_module.get_provider = lambda t, p: provider
    try:
        suite = _suite(retries=3, cases=[EvalCase(id="1", input="x", expected="success")])
        report = await run_suite(suite)
    finally:
        runner_module.get_provider = original

    assert report.n_cases == 1
    assert report.results[0].error is None
    assert report.results[0].output == "success"
    assert len(provider.calls) == 3  # 2 failures + 1 success


@pytest.mark.asyncio
async def test_run_suite_exhausts_retries_and_records_error(scripted_provider):
    provider = scripted_provider(["never reached"], fail_first=99)

    import evalforge.runner as runner_module

    original = runner_module.get_provider
    runner_module.get_provider = lambda t, p: provider
    try:
        suite = _suite(retries=1)
        report = await run_suite(suite)
    finally:
        runner_module.get_provider = original

    assert report.n_cases == 1
    assert report.results[0].error is not None
    assert "simulated transient failure" in report.results[0].error
    assert len(provider.calls) == 2  # initial attempt + 1 retry


@pytest.mark.asyncio
async def test_run_suite_respects_concurrency_limit():
    in_flight = 0
    max_in_flight = 0
    lock = asyncio.Lock()

    class ConcurrencyTrackingProvider:
        name = "tracker"

        async def generate(self, prompt, *, context=None):
            nonlocal in_flight, max_in_flight
            async with lock:
                in_flight += 1
                max_in_flight = max(max_in_flight, in_flight)
            await asyncio.sleep(0.02)
            async with lock:
                in_flight -= 1
            from evalforge.providers.base import ProviderResponse

            return ProviderResponse(output="ok")

    import evalforge.runner as runner_module

    provider = ConcurrencyTrackingProvider()
    original = runner_module.get_provider
    runner_module.get_provider = lambda t, p: provider
    try:
        suite = _suite(
            concurrency=2,
            cases=[EvalCase(id=str(i), input="x") for i in range(6)],
            scorers=[],
        )
        await run_suite(suite)
    finally:
        runner_module.get_provider = original

    assert max_in_flight <= 2


@pytest.mark.asyncio
async def test_run_suite_uses_cache_to_avoid_duplicate_calls(tmp_path, scripted_provider):
    provider = scripted_provider(["cached-output"])
    cache = Cache(tmp_path / "cache")

    import evalforge.runner as runner_module

    original = runner_module.get_provider
    runner_module.get_provider = lambda t, p: provider
    try:
        suite = _suite(cases=[EvalCase(id="1", input="same input", expected="cached-output")])
        await run_suite(suite, cache=cache)
        await run_suite(suite, cache=cache)
    finally:
        runner_module.get_provider = original

    assert len(provider.calls) == 1  # second run hit the cache


@pytest.mark.asyncio
async def test_run_suite_a_failing_scorer_does_not_crash_the_run(scripted_provider):
    provider = scripted_provider(["output"])

    def broken_scorer(case, output):
        raise RuntimeError("scorer bug")

    import evalforge.runner as runner_module
    from evalforge.scorers.python_scorer import PythonScorer

    original_provider = runner_module.get_provider
    original_scorer = runner_module.get_scorer
    runner_module.get_provider = lambda t, p: provider
    runner_module.get_scorer = lambda t, p: PythonScorer(fn=broken_scorer, name="broken")
    try:
        suite = _suite()
        report = await run_suite(suite)
    finally:
        runner_module.get_provider = original_provider
        runner_module.get_scorer = original_scorer

    assert report.results[0].error is None  # provider call still succeeded
    assert report.results[0].scores[0].passed is False
    assert "scorer bug" in report.results[0].scores[0].reason
