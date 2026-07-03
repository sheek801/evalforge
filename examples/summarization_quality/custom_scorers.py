"""Format/style scorers -- the kind of check that "is the answer correct"
metrics like semantic_similarity structurally can't catch, since a chatty,
un-condensed output can still contain (and therefore be "similar to") every
fact in the reference summary."""

from __future__ import annotations

from evalforge.models import EvalCase

_FILLER_PREAMBLES = (
    "sure,",
    "sure!",
    "here's",
    "here is",
    "as an ai",
    "certainly,",
    "of course,",
)


def no_filler_preamble(case: EvalCase, output: str) -> bool:
    """Fails if the output opens with chatbot-style throat-clearing instead of
    getting straight to the summary."""
    normalized = output.strip().lower()
    return not normalized.startswith(_FILLER_PREAMBLES)


def is_concise(case: EvalCase, output: str) -> bool:
    """A summary should be shorter than the source, and not wildly longer than
    the reference. Passes if the output is at most 2x the reference's word
    count (and always passes short outputs -- this scorer is about catching
    bloat, not policing brevity)."""
    reference_words = len(str(case.expected or "").split())
    output_words = len(output.split())
    return output_words <= max(15, reference_words * 2)
