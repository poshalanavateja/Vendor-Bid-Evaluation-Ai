"""Small local RAG index for RFP and vendor evidence.

Uses Ollama embeddings when available and falls back to lexical retrieval so
the application remains usable if the embedding model has not been pulled yet.
"""

import math
import os
import re
from typing import Any


class LocalRAGIndex:
    def __init__(self, embedding_model: str | None = None):
        self.embedding_model = embedding_model or os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
        self.chunks: list[dict[str, Any]] = []
        self.embeddings: list[list[float] | None] = []
        self.embedding_error: str | None = None

    def add_document(self, text: str, source: str, kind: str, chunk_size: int = 430, overlap: int = 100, *, vendor_id: str | None = None):
        if not text:
            return
        sections = re.split(r"--- Page (\d+) ---", text)
        pages = [(None, sections[0]), *zip(sections[1::2], sections[2::2])]
        for page, content in pages:
            clean = " ".join(content.split())
            for start in range(0, len(clean), chunk_size - overlap):
                end = min(start + chunk_size, len(clean))
                chunk = clean[start:end].strip()
                location = f"{source} · page {page}" if page else source
                self.chunks.append({
                    "text": chunk,
                    "source": source,
                    "kind": kind,
                    "vendor_id": vendor_id,
                    "chunk": len(self.chunks) + 1,
                    "location": f"{location} · passage {len(self.chunks) + 1}",
                    "terms": set(re.findall(r"[a-z0-9]+", chunk.lower())),
                })
                self.embeddings.append(None)
                if end == len(clean):
                    break

    def build_embeddings(self):
        if not self.chunks or all(vector is not None for vector in self.embeddings):
            return
        if os.getenv("AI_PROVIDER", "ollama").lower() != "ollama":
            # Hosted chat models do not provide the local Ollama embedding API.
            # Lexical retrieval still keeps each bid's evidence isolated.
            self.embedding_error = "Using lexical retrieval with hosted inference"
            return
        try:
            from langchain_ollama import OllamaEmbeddings
            embedder = OllamaEmbeddings(model=self.embedding_model, client_kwargs={"timeout": 15})
            vectors = embedder.embed_documents([chunk["text"] for chunk in self.chunks])
            self.embeddings = vectors
            self.embedding_error = None
        except Exception as exc:
            self.embedding_error = str(exc)

    def retrieve(self, query: str, k: int = 4, kind: str | None = None, *, vendor_id: str | None = None) -> list[dict[str, Any]]:
        candidates = [
            (index, chunk) for index, chunk in enumerate(self.chunks)
            if kind is None or chunk["kind"] == kind
            if vendor_id is None or (chunk["kind"] == "vendor" and chunk["vendor_id"] == vendor_id)
        ]
        if not candidates:
            return []

        stop_words = {"bid", "the", "and", "vendor", "proposal", "must", "shall", "include", "provide", "with", "for", "from", "submit", "that", "their", "document"}
        query_terms = set(re.findall(r"[a-z0-9]{2,}", query.lower())) - stop_words
        weights = {
            term: math.log1p(len(candidates) / (1 + sum(term in chunk["terms"] for _, chunk in candidates)))
            for term in query_terms
        }
        scored: list[tuple[float, dict[str, Any]]] = []
        query_vector = None
        if self.embedding_error is None and any(vector is not None for vector in self.embeddings):
            try:
                from langchain_ollama import OllamaEmbeddings
                query_vector = OllamaEmbeddings(model=self.embedding_model, client_kwargs={"timeout": 5}).embed_query(query)
            except Exception:
                query_vector = None

        for index, chunk in candidates:
            lexical = sum(weights[term] for term in query_terms & chunk["terms"])
            score = float(lexical)
            vector = self.embeddings[index]
            if query_vector is not None and vector:
                denominator = math.sqrt(sum(value * value for value in query_vector)) * math.sqrt(sum(value * value for value in vector))
                if denominator:
                    score += sum(a * b for a, b in zip(query_vector, vector)) / denominator * 10
            scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [chunk for score, chunk in scored[:k] if score > 0]

    def evidence(self, query: str, k: int = 4) -> str:
        matches = self.retrieve(query, k=k)
        if not matches:
            return "No matching document passages were retrieved."
        return "\n\n".join(
            f"[{match['location']}]\n{match['text']}" for match in matches
        )

    def summary(self) -> dict[str, Any]:
        return {
            "enabled": bool(self.chunks),
            "chunks": len(self.chunks),
            "embedding_model": self.embedding_model,
            "embedding_ready": any(vector is not None for vector in self.embeddings),
            "embedding_error": self.embedding_error,
        }
