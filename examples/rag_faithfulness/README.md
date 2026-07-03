# Example: catching RAG hallucinations with `evalforge diff`

A tiny (8-document) knowledge base for a fictional product, "Nimbus" cloud
storage, two RAG "systems under test" that share the same retriever, and two
suite configs that run the identical scorers against each — so the only
variable is whether the generation step stays grounded in what was retrieved.

- **`system_under_test.py: faithful_provider`** always answers with a
  sentence extracted verbatim from the top retrieved document.
- **`system_under_test.py: hallucinating_provider`** does the same, except
  for three fact-heavy topics (storage limits, API rate limits, pricing),
  where it fabricates a plausible-but-wrong specific instead — the single
  most common real-world RAG failure mode: confidently wrong numbers.

Everything here runs fully offline: retrieval is TF-IDF over a Python list,
there's no LLM call, no API key, no network access. That's a deliberate
choice for a *framework* example — the point is to exercise EvalForge's
scoring/diffing machinery on a case where "right vs. wrong" is unambiguous,
not to demonstrate retrieval quality.

## Run it

```bash
pip install -e ".[dev]"   # from the repo root

# PYTHONPATH=. is needed here specifically because this suite's provider is
# `type: custom`, pointing at examples/rag_faithfulness/system_under_test.py --
# the installed `evalforge` console script doesn't have the repo root on its
# import path otherwise. Suites that only use built-in provider types
# (mock/http/openai/anthropic) don't need this.
PYTHONPATH=. evalforge run examples/rag_faithfulness/suite_faithful.yaml \
  --out /tmp/faithful.json

PYTHONPATH=. evalforge run examples/rag_faithfulness/suite_hallucinating.yaml \
  --out /tmp/hallucinating.json

evalforge diff /tmp/faithful.json /tmp/hallucinating.json
```

## What you should see

The faithful pipeline passes all 8 cases. The hallucinating pipeline drops to
62.5% and `evalforge diff` names exactly the three fabricated cases:

```
Baseline:  6ae6af6d
Candidate: ae1d90ca
Pass rate delta: -37.5%
Cost delta:      $+0.0000
Latency delta:   -0.5 ms

Newly failing (3):
  - api-rate-limit
  - pricing
  - storage-limit

REGRESSION DETECTED
```

(Exit code 1 — this is the shape of check you'd wire into CI via
`evalforge run ... --fail-under 0.95` or `evalforge diff baseline.json candidate.json`
as a merge gate.)

Pre-generated reports for both runs are checked in under `sample_output/` so
you can inspect the exact scored output per case without running anything:

```bash
evalforge report examples/rag_faithfulness/sample_output/hallucinating.json
```

## Two scorers, two different questions

The suites score every output with three scorers:

| Scorer | Question it answers |
|---|---|
| `regex_match` | Does the literal expected fact appear in the output? |
| `semantic_similarity` | Is the output topically close to the gold answer? |
| `python: faithfulness_score` | Is the output grounded in the retrieved source passage — regardless of whether it matches the gold answer? |

The third one (`custom_scorers.py`) is the interesting one: it compares the
output against `case.context["reference_context"]` (the passage the dataset
author knows is relevant), not against `case.expected`. That's the
distinction RAG evaluation literature calls out separately as
*faithfulness* vs. *correctness* — an answer can be wrong-but-faithful
(grounded in a genuinely irrelevant retrieved passage) or right-but-unfaithful
(a lucky guess unconnected to the retrieved context). Tracking them as
separate scorers, rather than collapsing to one "quality" number, is what
makes a regression diff like the one above actually diagnostic instead of
just "something got worse."
