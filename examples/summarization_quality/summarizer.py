"""Two summarizers with different, realistic failure modes:

- LeadSentenceSummarizer: a cheap extractive baseline (return the article's
  first sentence). Not a great summarizer, but grounded and concise.
- VerboseSummarizer: simulates the most common real-world LLM summarization
  failure -- a chatty preamble followed by dumping the entire source text
  back out instead of condensing it. Note that this can still score *well*
  on semantic similarity to the reference (it literally contains every fact,
  including the ones the reference summary picked out) -- which is exactly
  why this example pairs it with format-focused custom scorers below.
"""

from __future__ import annotations

from typing import Any

from evalforge.providers.base import ProviderResponse


class LeadSentenceSummarizer:
    name = "lead-sentence-summarizer"

    async def generate(self, prompt: str, *, context: dict[str, Any] | None = None) -> ProviderResponse:
        first_sentence = prompt.split(". ")[0].strip()
        if not first_sentence.endswith("."):
            first_sentence += "."
        return ProviderResponse(output=first_sentence)


class VerboseSummarizer:
    name = "verbose-summarizer"

    async def generate(self, prompt: str, *, context: dict[str, Any] | None = None) -> ProviderResponse:
        return ProviderResponse(output=f"Sure, here's a summary of the article:\n\n{prompt}")


lead_sentence_summarizer = LeadSentenceSummarizer()
verbose_summarizer = VerboseSummarizer()
