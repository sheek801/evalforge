# Example: content scorers alone don't catch everything

Five short newswire-style articles, two summarizers, and a suite that scores
each output on both *content* (does it say the right thing) and *format*
(is it actually a summary). The point of this example is the gap between
those two categories.

- **`summarizer.py: lead_sentence_summarizer`** — a cheap extractive
  baseline: return the article's first sentence. Not a great summary, but
  grounded and short.
- **`summarizer.py: verbose_summarizer`** — simulates the most common
  real-world LLM summarization failure: a chatty preamble ("Sure, here's a
  summary of the article:") followed by dumping the *entire source text*
  back out instead of condensing it.

## Run it

```bash
# PYTHONPATH=. because this suite's provider is `type: custom` -- see the
# RAG example's README for why that's needed for local, repo-relative targets.
PYTHONPATH=. evalforge run examples/summarization_quality/suite_lead_sentence.yaml --out /tmp/lead.json
PYTHONPATH=. evalforge run examples/summarization_quality/suite_verbose.yaml --out /tmp/verbose.json
```

## The result that motivates this example

| Scorer | Lead-sentence | Verbose |
|---|---|---|
| `semantic_similarity` (vs. reference) | 100% pass | **60% pass** |
| `no_filler_preamble` (custom) | 100% pass | **0% pass** |
| `is_concise` (custom) | 80% pass | **0% pass** |

The verbose summarizer literally contains every fact in the reference
summary — it contains the *entire article* — so `semantic_similarity`
alone still passes it on 3 of 5 cases. A eval suite that only checked
content similarity would wave through more than half of a summarizer that
is, unambiguously, not summarizing anything. The two format scorers in
`custom_scorers.py` catch 100% of it, because they're checking a different
question entirely ("is this concise and free of chatbot preamble," not
"does this contain the right facts").

This is the practical argument for composing several narrow, single-purpose
scorers instead of reaching for one "quality" score: each scorer should be
answerable in one sentence, and a regression in *any one* of them is a real,
specific, actionable signal — see `by_scorer()` in a `RunReport` and
`evalforge report`'s per-scorer breakdown, which exist for exactly this.
