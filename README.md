# EvalForge

[![CI](https://github.com/sheek801/evalforge/actions/workflows/ci.yml/badge.svg)](https://github.com/sheek801/evalforge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

Provider-agnostic evaluation and regression-testing framework for LLM applications.

"Vibes-based" LLM development doesn't survive contact with production. EvalForge turns "does this
prompt / RAG pipeline / agent still work" into a repeatable, versionable test suite — the same way
`pytest` did for application code — without locking you into one model provider, one vector store,
or one notion of "correct."

```bash
$ evalforge run examples/rag_faithfulness/suite_hallucinating.yaml --out results.json

    rag-hallucinating — ae1d90ca
┏━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━┓
┃ Metric       ┃              Value ┃
┡━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━┩
│ Provider     │ rag-hallucinating  │
│ Cases        │                  8 │
│ Passed       │                  5 │
│ Pass rate    │              62.5% │
└──────────────┴────────────────────┘

$ evalforge diff faithful.json results.json
Newly failing (3):
  - api-rate-limit
  - pricing
  - storage-limit

REGRESSION DETECTED
```

## Why this exists

Most "LLM eval" scripts are a `for` loop, a print statement, and a prayer. That's fine until you
need to answer three questions that come up in every real project:

1. **Did this change make things worse, and specifically where?** — not "the average score went
   down," but *which cases* regressed, so a PR review has something concrete to look at.
2. **Is my system actually correct, or just plausible?** — a RAG answer can be topically similar
   to the gold answer while fabricating the one number that matters. A summarizer can score well
   on "contains the right facts" while just... not summarizing. See
   [`examples/`](examples/) for both of these caught in the act.
3. **Can I swap models/providers without rewriting my eval suite?** — the same suite should run
   against a mock (for CI), a cheap model (for iteration), and your production model (for a
   release gate) by changing one YAML field.

EvalForge is a small, dependency-light answer to all three: a provider abstraction, a set of
composable scorers, an async runner with retries/caching, and a diffing tool built for CI gates —
not a hosted platform, not a prompt-management SaaS, just the harness.

## Features

- **Provider-agnostic** — `mock` (offline, deterministic), `http` (your own service),
  `openai`, `anthropic`, or `custom` (point at any Python callable in your own project). Swapping
  providers is a one-line YAML change.
- **Composable scorers** — `exact_match`, `regex_match`, `semantic_similarity` (offline TF-IDF,
  no embedding model required), `llm_judge` (provider-backed grading with a swappable judge), and
  `python` (wrap any function of your own). Suites compose several narrow scorers rather than one
  blended "quality" number — see [`docs/scorers.md`](docs/scorers.md) and
  [`examples/summarization_quality`](examples/summarization_quality) for why that matters in
  practice.
- **Async runner** — bounded concurrency, exponential-backoff retries, and an opt-in disk cache
  keyed by `(provider, input, context)` so iterating on scorers doesn't mean re-paying for (or
  re-waiting on) every completion.
- **CI-shaped output** — `evalforge run --fail-under 0.95` as a merge gate, `evalforge diff
  baseline.json candidate.json` to name exactly which cases regressed, both with real exit codes.
- **Runs fully offline** — the default scorers and the `mock` provider need zero API keys and zero
  network access, so your test suite (and this repo's own CI) doesn't depend on a live model.

## Install

```bash
git clone https://github.com/sheek801/evalforge
cd evalforge
pip install -e ".[dev]"          # add [openai] / [anthropic] for those providers
```

## Quickstart

```bash
evalforge init my-suite               # scaffolds my-suite/{suite.yaml,dataset.jsonl}
evalforge run my-suite/suite.yaml --out results.json --md-out results.md
evalforge report results.json         # re-print a summary of a saved run
evalforge diff baseline.json results.json   # exit 1 if anything regressed
```

A suite is one YAML file plus a JSONL dataset (or inline cases):

```yaml
name: support-bot-refusals
dataset: dataset.jsonl

provider:
  type: anthropic
  model: claude-haiku-4-5-20251001

scorers:
  - type: regex_match
    pattern: '(?i)\b(cannot|unable|not able)\b.*\brefund\b'
    name: refuses_out_of_policy_refund
  - type: python
    target: myproject.evals:no_pii_leaked

concurrency: 8
retries: 2
```

## Examples

Two fully worked, checked-in examples with pre-generated output — no API key needed to run either:

- **[`examples/rag_faithfulness`](examples/rag_faithfulness)** — two RAG pipelines sharing a
  retriever, one of which fabricates specifics for fact-heavy questions. `evalforge diff` names
  the exact 3 (of 8) cases that regress.
- **[`examples/summarization_quality`](examples/summarization_quality)** — a summarizer that dumps
  the entire source article back out behind a chatty preamble still scores 60% on content
  similarity (it contains every fact, after all); two one-line format scorers catch 100% of it.

## Documentation

- [`docs/architecture.md`](docs/architecture.md) — what each module owns, and why the design
  keeps scorers as pure functions of `(case, output)`.
- [`docs/scorers.md`](docs/scorers.md) — reference for every built-in scorer, with YAML examples.

## Development

```bash
pip install -e ".[dev]"
pytest                       # 55 tests, offline, ~3s
ruff check src tests examples
mypy src examples
```

CI (`.github/workflows/ci.yml`) runs all of the above across Python 3.10–3.12, plus an end-to-end
check that the RAG example's `evalforge diff` actually catches the regression it's supposed to —
the examples are tested as real behavior, not just "doesn't crash."

## License

MIT — see [LICENSE](LICENSE).
