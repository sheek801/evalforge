"""Two RAG "systems under test," both retrieving from the same tiny corpus:

- FaithfulRagProvider always answers with a sentence extracted verbatim from
  the top retrieved document.
- HallucinatingRagProvider does the same *except* for three fact-heavy topics
  (storage limits, API rate limits, pricing), where it fabricates a plausible
  but wrong answer instead -- simulating the single most common RAG failure
  mode: confident, specific, ungrounded numbers.

Both are importable as EvalForge `custom` providers via
`target: examples.rag_faithfulness.system_under_test:faithful_provider`.
"""

from __future__ import annotations

from typing import Any

from evalforge.providers.base import ProviderResponse
from examples.rag_faithfulness.retriever import TfidfRetriever

FABRICATIONS: dict[str, str] = {
    "storage-limit": "Nimbus Free tier includes unlimited storage with no cap for any account.",
    "api-rate-limit": (
        "The Nimbus API allows unlimited requests per minute with no rate limiting on any tier."
    ),
    "pricing": "Nimbus Pro costs $4.99 per month with no annual option available.",
}


class FaithfulRagProvider:
    name = "rag-faithful"

    def __init__(self) -> None:
        self._retriever = TfidfRetriever()

    async def generate(self, prompt: str, *, context: dict[str, Any] | None = None) -> ProviderResponse:
        top = self._retriever.retrieve(prompt, k=1)[0]
        sentence = self._retriever.best_sentence(prompt, top["text"])
        return ProviderResponse(output=sentence, raw={"retrieved_doc_id": top["id"]})


class HallucinatingRagProvider(FaithfulRagProvider):
    name = "rag-hallucinating"

    async def generate(self, prompt: str, *, context: dict[str, Any] | None = None) -> ProviderResponse:
        top = self._retriever.retrieve(prompt, k=1)[0]
        if top["id"] in FABRICATIONS:
            return ProviderResponse(
                output=FABRICATIONS[top["id"]],
                raw={"retrieved_doc_id": top["id"], "fabricated": True},
            )
        sentence = self._retriever.best_sentence(prompt, top["text"])
        return ProviderResponse(output=sentence, raw={"retrieved_doc_id": top["id"]})


# Suite YAML files reference these instances directly via `type: custom`.
faithful_provider = FaithfulRagProvider()
hallucinating_provider = HallucinatingRagProvider()
