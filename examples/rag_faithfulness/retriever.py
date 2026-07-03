"""A minimal TF-IDF retriever over the Nimbus knowledge base — deliberately
simple (no vector DB, no embedding model) since the point of this example is
the eval harness, not the retrieval algorithm."""

from __future__ import annotations

import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from examples.rag_faithfulness.docs import DOCUMENTS

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


class TfidfRetriever:
    def __init__(self, documents: list[dict[str, str]] = DOCUMENTS) -> None:
        self.documents = documents
        # stop_words='english' matters more than usual here: every doc in this
        # corpus repeats "Nimbus", so without removing stop words the noise
        # from common function words drowns out the one or two content words
        # (e.g. "refund", "window") that actually distinguish a query's target doc.
        self._vectorizer = TfidfVectorizer(stop_words="english")
        self._matrix = self._vectorizer.fit_transform([d["text"] for d in documents])

    def retrieve(self, query: str, k: int = 1) -> list[dict[str, str]]:
        query_vec = self._vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self._matrix)[0]
        ranked = sorted(range(len(self.documents)), key=lambda i: scores[i], reverse=True)
        return [self.documents[i] for i in ranked[:k]]

    def best_sentence(self, query: str, document_text: str) -> str:
        """The single sentence within `document_text` most relevant to `query`."""
        sentences = [s.strip() for s in _SENTENCE_SPLIT.split(document_text) if s.strip()]
        if len(sentences) <= 1:
            return document_text
        vectorizer = TfidfVectorizer(stop_words="english")
        matrix = vectorizer.fit_transform([query, *sentences])
        scores = cosine_similarity(matrix[0], matrix[1:])[0]
        best_idx = max(range(len(sentences)), key=lambda i: scores[i])
        return sentences[best_idx]
