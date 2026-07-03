# Scorer reference

Every scorer returns a `ScoreOutcome(scorer, score, passed, reason, details)`.
`score` is always in `[0, 1]`; `passed` is what `RunReport.pass_rate` and
`evalforge run --fail-under` actually gate on.

## `exact_match`

Passes iff the output equals `case.expected`, after optional normalization.

```yaml
scorers:
  - type: exact_match
    case_sensitive: false   # default
    strip: true              # default
```

Good for: classification labels, short structured answers, anything with
exactly one right string.

## `regex_match`

Passes iff `pattern` is found in the output. If `pattern` isn't set, falls
back to `case.expected` — matched as a **literal substring** (via
`re.escape`), not as a regex, since expected values routinely contain
characters (`$9.99`, `50%`, `a.b@c.com`) that would otherwise be
misinterpreted as regex metacharacters.

```yaml
scorers:
  - type: regex_match
    pattern: '(?i)\b(refund|reimburse)\b'
    flags: "i"   # i / m / s, combinable
```

Good for: "does the output mention X," format checks, refusal detection.

## `semantic_similarity`

Cosine similarity between output and `case.expected` over a TF-IDF vector
space fit on just those two strings. No embedding model, no network call —
this is a deliberately cheap, fully offline baseline for "are these two
texts about the same thing." It's a *lexical* overlap measure, not a
semantic one, despite the name: two paraphrases with little vocabulary
overlap will score low. Swap in a real embedding model via a `custom`
scorer for production use (the whole point of the `Scorer` protocol is that
this is a drop-in swap, not a rewrite).

```yaml
scorers:
  - type: semantic_similarity
    threshold: 0.5   # default; see examples/rag_faithfulness for why you
                      # might want this much lower for short expected values
```

## `llm_judge`

Delegates grading to a `Provider` acting as judge, via a Jinja2 rubric
prompt asking for `{"score": ..., "reason": ...}` JSON back. The judge is
*not* configured on the scorer — it's supplied at run time via the suite's
top-level `judge:` block, so the same scorer definition can point at a cheap
model while iterating and a stronger one as a merge gate.

```yaml
judge:
  type: anthropic
  model: claude-haiku-4-5-20251001

scorers:
  - type: llm_judge
    threshold: 0.7
    rubric: "Penalize any answer that invents a number not present in the source."
```

Malformed judge output (no parseable JSON) degrades to a failing score with
the raw judge text preserved in `reason`, rather than raising.

## `python`

Wraps your own function. Point at it with a dotted path (works from suite
YAML, no code changes to EvalForge needed) or pass `fn=` directly if you're
constructing suites in Python:

```yaml
scorers:
  - type: python
    target: myproject.evals:no_pii_leaked
    name: pii_check
```

```python
def no_pii_leaked(case: EvalCase, output: str) -> bool: ...
```

The function may be sync or async and may return:

- `bool` — pass/fail, score 1.0/0.0
- `float` in `[0, 1]` — passes if `>= 0.5`
- `ScoreOutcome` — full control over score/passed/reason/details

See `examples/rag_faithfulness/custom_scorers.py` (a faithfulness-to-source
metric distinct from correctness-to-gold-answer) and
`examples/summarization_quality/custom_scorers.py` (format checks a content
scorer structurally can't express) for two different reasons to reach for
this instead of a built-in.
