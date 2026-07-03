"""Executes an eval suite: runs every case through the provider (concurrently,
with retries and optional caching) and scores each output."""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from evalforge.cache import Cache
from evalforge.config import EvalSuiteConfig
from evalforge.models import EvalCase, EvalResult, RunReport, ScoreOutcome
from evalforge.providers import get_provider
from evalforge.providers.base import Provider, ProviderResponse
from evalforge.scorers import ScorerContext, get_scorer


def _prompt_from_input(value: Any) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(value)


async def _call_with_retries(
    provider: Provider,
    case: EvalCase,
    retries: int,
    cache: Cache | None,
) -> ProviderResponse:
    cache_key = None
    if cache is not None:
        cache_key = cache.make_key(provider.name, case.input, case.context)
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = await provider.generate(_prompt_from_input(case.input), context=case.context)
            if cache is not None and cache_key is not None:
                cache.set(cache_key, response)
            return response
        except Exception as exc:  # noqa: BLE001 - deliberately broad: any provider failure is retryable
            last_exc = exc
            if attempt < retries:
                await asyncio.sleep(min(2**attempt * 0.5, 5.0))
    assert last_exc is not None
    raise last_exc


async def run_suite(suite: EvalSuiteConfig, *, cache: Cache | None = None) -> RunReport:
    """Run every case in `suite` against its configured provider and scorers."""
    provider = get_provider(suite.provider.type, suite.provider.params())
    scorers = [get_scorer(sc.type, sc.params()) for sc in suite.scorers]

    judge_provider = None
    if suite.judge is not None:
        judge_provider = get_provider(suite.judge.type, suite.judge.params())
    ctx = ScorerContext(judge_provider=judge_provider)

    cases = suite.resolve_cases()
    semaphore = asyncio.Semaphore(max(1, suite.concurrency))
    started_at = datetime.now(timezone.utc)

    async def run_one(case: EvalCase) -> EvalResult:
        async with semaphore:
            t0 = time.perf_counter()
            try:
                response = await _call_with_retries(provider, case, suite.retries, cache)
            except Exception as exc:  # noqa: BLE001
                return EvalResult(
                    case_id=case.id,
                    input=case.input,
                    output=None,
                    expected=case.expected,
                    tags=case.tags,
                    latency_ms=(time.perf_counter() - t0) * 1000,
                    error=f"{type(exc).__name__}: {exc}",
                )

            latency_ms = (time.perf_counter() - t0) * 1000
            scores: list[ScoreOutcome] = []
            for scorer in scorers:
                try:
                    scores.append(await scorer.score(case, response.output, ctx))
                except Exception as exc:  # noqa: BLE001 - one bad scorer shouldn't kill the run
                    scores.append(
                        ScoreOutcome(
                            scorer=getattr(scorer, "name", scorer.__class__.__name__),
                            score=0.0,
                            passed=False,
                            reason=f"scorer raised {type(exc).__name__}: {exc}",
                        )
                    )
            return EvalResult(
                case_id=case.id,
                input=case.input,
                output=response.output,
                expected=case.expected,
                tags=case.tags,
                latency_ms=latency_ms,
                cost_usd=response.cost_usd,
                scores=scores,
            )

    results = await asyncio.gather(*(run_one(case) for case in cases))
    finished_at = datetime.now(timezone.utc)

    return RunReport(
        run_id=uuid.uuid4().hex[:8],
        suite_name=suite.name,
        provider=provider.name,
        started_at=started_at,
        finished_at=finished_at,
        results=list(results),
    )
