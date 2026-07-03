# Architecture

EvalForge has five moving pieces, each small enough to hold in your head at
once. This doc explains what each one owns and, more importantly, what it
deliberately does *not* own.

```
suite.yaml ──▶ config.py ──▶ runner.py ──▶ report.py ──▶ results.json / .md
                  │              │  │
                  │              │  └──▶ scorers/*  (score each output)
                  │              └─────▶ providers/* (generate each output)
                  └────────────────────▶ EvalCase, ComponentConfig (models.py)
```

## Provider: the system under test

```python
class Provider(Protocol):
    name: str
    async def generate(self, prompt: str, *, context: dict | None = None) -> ProviderResponse: ...
```

That's the entire contract. A provider takes a prompt and optional
per-case context (e.g. retrieved documents for a RAG pipeline) and returns a
`ProviderResponse(output, cost_usd, raw)`. It does not know about scoring,
retries, or concurrency — those are the runner's job, which is what makes it
trivial to write a `Provider` for literally anything: a hosted API
(`openai`/`anthropic`), your own service (`http`), a Python object living in
your own codebase (`custom`), or a scripted stand-in for tests (`mock`).

Providers are intentionally *not* async-context-managed or long-lived by
contract — `get_provider()` constructs one per run. If your provider wraps an
expensive client (e.g. an HTTP connection pool), construct that once inside
`__init__` and reuse it across `generate()` calls, same as the built-in
`OpenAIProvider`/`AnthropicProvider` do.

## Scorer: judges one (case, output) pair

```python
class Scorer(Protocol):
    name: str
    async def score(self, case: EvalCase, output: str, ctx: ScorerContext | None) -> ScoreOutcome: ...
```

Scorers are pure functions of `(case, output)` — they never see the
provider, the run configuration, or other cases. This is the single most
important design constraint in the codebase: it's what lets a suite compose
five scorers that check five unrelated things (does it contain the right
fact, is it topically similar, is it grounded in a source passage, is it
free of chatbot preamble, is it concise) without any of them needing to know
the others exist. See `examples/summarization_quality/README.md` for what
that composition buys you in practice — no single scorer there catches the
full failure, but the pass/fail table for each one is individually legible.

The one exception to "pure function of (case, output)" is `LLMJudgeScorer`,
which needs a model to grade with. That dependency is threaded through
`ScorerContext.judge_provider` instead of being configured on the scorer
itself, specifically so the same suite can swap judges (cheap model for
quick iteration, stronger model as a merge gate) without touching scorer
definitions.

## Runner: the only stateful piece

`run_suite()` is where concurrency, retries, and caching live — on purpose,
kept out of both providers and scorers:

- **Concurrency** is a plain `asyncio.Semaphore` sized by `suite.concurrency`.
- **Retries** are exponential backoff (`0.5 * 2^attempt`, capped at 5s),
  applied only to the provider call — a case that errors out after retries
  is recorded as `EvalResult(error=...)` rather than raising and killing the
  whole run. Same for a scorer that raises: it degrades to a failed
  `ScoreOutcome` with the exception message as `reason`, so one buggy custom
  scorer can't take down 500 other cases' results.
- **Caching** (`Cache`, opt-in via `--cache` or `cache: true` in the suite)
  is a disk cache keyed by a hash of `(provider.name, case.input,
  case.context)`. It exists for the un-glamorous but real reason that you
  will re-run the same suite dozens of times while iterating on scorers, and
  paying for (or waiting on) the same completions each time is wasteful.

## Report: two audiences

`RunReport` (in `models.py`) is what the runner returns — nothing but data,
with aggregation as computed properties (`pass_rate`, `by_scorer()`,
`failures()`) rather than pre-computed fields, so it stays cheap to
construct and never goes stale relative to `results`.

`report.py` turns that into output for two different audiences:
`render_markdown()` for a human skimming a PR, and `diff_reports()` for CI —
which matches two runs by `case_id` (not position, and not requiring
identical case sets) and reports `newly_failing`/`newly_passing` plus
pass-rate/cost/latency deltas. `RunDiff.is_regression` is `True` if anything
newly failed or the aggregate pass rate dropped, which is the condition
`evalforge diff` uses for its exit code — the shape of check meant to gate a
PR.

## Config: the only place YAML exists

Everything above operates on plain Python objects (`EvalCase`,
`ComponentConfig`, `EvalSuiteConfig`). `config.py` is the sole translation
layer between that and the on-disk YAML format, via `ComponentConfig` (a
`type: ...` tag plus arbitrary passthrough kwargs) and two small registries
(`providers/registry.py`, `scorers/registry.py`) that map the tag to a
constructor. Adding a new built-in provider or scorer is: write the class,
add one line to the matching registry. Adding a project-specific one needs
no changes to EvalForge at all — `type: custom` plus a `module:attribute`
target, as both examples in `examples/` do.
