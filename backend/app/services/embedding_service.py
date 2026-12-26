from collections import Counter
import hashlib
import math
import re

import httpx
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

from backend.app.core.config import settings

DIMENSION = 384


class EmbeddingService(EmbeddingFunction):
    """Configurable embedding provider. Default is local hashed (offline) for safety.
    For semantic RAG use EMBEDDING_PROVIDER=sentence-transformers or huggingface and a model like
    sentence-transformers/all-MiniLM-L6-v2.
    """

    def __init__(self, provider: str | None = None, model: str | None = None):
        self.provider = (provider or settings.embedding_provider).lower()
        self.model = model or settings.embedding_model
        self._st_model = None

    def _local_vector(self, text: str) -> list[float]:
        tokens = re.findall(r"\w+", (text or "").lower())
        features: list[str] = list(tokens)
        features += [f"{a}_{b}" for a, b in zip(tokens, tokens[1:])]
        compact = "".join(tokens)
        features += [compact[i:i + 3] for i in range(max(0, len(compact) - 2))]
        counts = Counter(features)
        vector = [0.0] * DIMENSION
        for feature, count in counts.items():
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            bucket = int.from_bytes(digest[:4], "big") % DIMENSION
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[bucket] += sign * (1.0 + math.log1p(count))
        norm = math.sqrt(sum(v * v for v in vector))
        if norm > 0:
            vector = [v / norm for v in vector]
        return vector

    def _openai_vectors(self, texts: list[str]) -> list[list[float]]:
        if not settings.llm_api_key:
            raise ValueError("EMBEDDING_PROVIDER=openai requires LLM_API_KEY")
        with httpx.Client(timeout=60.0) as client:
            response = client.post(
                settings.llm_base_url.rstrip("/") + "/embeddings",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={"model": self.model if "text-embedding" in self.model else "text-embedding-3-small", "input": texts},
            )
            response.raise_for_status()
            return [item["embedding"] for item in response.json()["data"]]

    def _st_vectors(self, texts: list[str]) -> list[list[float]]:
        if self._st_model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except Exception as exc:  # pragma: no cover - optional dep
                raise ValueError(
                    "sentence-transformers is required for semantic embeddings. "
                    "Install it or set EMBEDDING_PROVIDER=local."
                ) from exc
            self._st_model = SentenceTransformer(self.model)
        vectors = self._st_model.encode(list(texts), normalize_embeddings=True)
        return [v.tolist() for v in vectors]

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if self.provider == "openai":
            return self._openai_vectors(texts)
        if self.provider in ("sentence-transformers", "huggingface", "hf", "st"):
            return self._st_vectors(texts)
        if self.provider not in ("local", "hashed", "hashed-ngram"):
            # Safe fallback for unknown local-like names.
            return [self._local_vector(text) for text in texts]
        return [self._local_vector(text) for text in texts]

    def __call__(self, input: Documents) -> Embeddings:
        return self.embed(list(input))

    @staticmethod
    def name() -> str:
        return "learnable_embedding"

    def get_config(self) -> dict:
        return {"provider": self.provider, "model": self.model}

    @staticmethod
    def build_from_config(config: dict):
        return EmbeddingService(**config)

    @property
    def dimension(self) -> int:
        if self.provider == "openai":
            return 1536
        if self.provider in ("sentence-transformers", "huggingface", "hf", "st"):
            # common MiniLM size; actual model may differ but Chroma stores vectors as given.
            return 384
        return DIMENSION
