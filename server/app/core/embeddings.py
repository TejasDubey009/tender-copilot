"""
Q5: Dynamic vector index — stores all embeddings as vector(1024).
    768-dim Gemini output is zero-padded to 1024 for schema consistency.
Q6: Document-level processing — no chunking. Full document text is passed
    to Gemini's large context window in a single embedding call.
"""
import hashlib
from typing import List

import google.generativeai as genai
from app.core.config import Settings, get_settings
from fastapi import Depends

# Target storage dimension (Q5: unified column)
STORAGE_DIM = 1024


class EmbeddingEngine:
    def __init__(self, settings: Settings):
        self.settings = settings
        genai.configure(api_key=settings.gemini_api_key)
        self.backend = settings.embedding_backend
        self.source_dim = settings.embedding_dim   # 768 for Gemini, 1024 for local

    def _pad_to_1024(self, vector: List[float]) -> List[float]:
        """Zero-pad shorter vectors to STORAGE_DIM for schema consistency (Q5)."""
        if len(vector) == STORAGE_DIM:
            return vector
        if len(vector) < STORAGE_DIM:
            return vector + [0.0] * (STORAGE_DIM - len(vector))
        raise ValueError(f"Vector dim {len(vector)} exceeds storage dim {STORAGE_DIM}")

    def embed_document(self, text: str) -> List[float]:
        """
        Q6: No chunking — full document text is passed as-is.
        Gemini text-embedding-004 handles very long contexts natively.
        For the local backend, the same interface is maintained.
        """
        if self.backend == "gemini":
            result = genai.embed_content(
                model="models/text-embedding-004",
                content=text,
                task_type="RETRIEVAL_DOCUMENT",
            )
            raw = result["embedding"]  # 768-dim list
        else:
            # Placeholder for local ONNX model integration (Phase 3)
            raise NotImplementedError("Local embedding backend not yet integrated.")

        return self._pad_to_1024(raw)

    def embed_query(self, text: str) -> List[float]:
        """Same model as embed_document — uses RETRIEVAL_QUERY task type."""
        if self.backend == "gemini":
            result = genai.embed_content(
                model="models/text-embedding-004",
                content=text,
                task_type="RETRIEVAL_QUERY",
            )
            raw = result["embedding"]
        else:
            raise NotImplementedError("Local embedding backend not yet integrated.")

        return self._pad_to_1024(raw)

    @staticmethod
    def content_hash(text: str) -> str:
        """SHA-256 of document text — used to detect unchanged documents at re-ingestion."""
        return hashlib.sha256(text.encode()).hexdigest()


def get_embedding_engine(
    settings: Settings = Depends(get_settings),
) -> EmbeddingEngine:
    return EmbeddingEngine(settings)
