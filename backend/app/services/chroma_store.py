from uuid import UUID

import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.errors import NotFoundError

from backend.app.core.config import settings
from backend.app.services.embedding_service import EmbeddingService


class ChromaStore:
    def __init__(self, embedder: EmbeddingService | None = None):
        self.embedder = embedder or EmbeddingService()
        self.client = chromadb.PersistentClient(
            path=str(settings.chroma_path),
            settings=ChromaSettings(anonymized_telemetry=False),
        )

    @staticmethod
    def collection_name(notebook_id: UUID | str) -> str:
        return "nb_" + str(notebook_id).replace("-", "").lower()

    def collection(self, notebook_id: UUID | str):
        return self.client.get_or_create_collection(
            name=self.collection_name(notebook_id),
            embedding_function=self.embedder,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, notebook_id: UUID | str, source_id: UUID | str, source_version: int, chunks: list[dict]) -> None:
        col = self.collection(notebook_id)
        # Idempotent for updates/reprocess: remove previous vectors for this source.
        self.delete_source(notebook_id, source_id)
        if not chunks:
            return
        col.add(
            ids=[item["chunk_identifier"] for item in chunks],
            documents=[item["text"] for item in chunks],
            metadatas=[{
                "source_id": str(source_id),
                "notebook_id": str(notebook_id),
                "source_version": source_version,
                "page_number": item.get("page_number") or 0,
                "chunk_identifier": item["chunk_identifier"],
                "chunk_index": item.get("chunk_index") or 0,
                "source_name": (item.get("source_name") or "")[:500],
                "source_type": (item.get("source_type") or "")[:50],
            } for item in chunks],
        )

    def delete_source(self, notebook_id: UUID | str, source_id: UUID | str) -> None:
        col = self.collection(notebook_id)
        existing = col.get(where={"source_id": str(source_id)}, include=[])
        if existing["ids"]:
            col.delete(ids=existing["ids"])

    def delete_notebook(self, notebook_id: UUID | str) -> None:
        name = self.collection_name(notebook_id)
        try:
            self.client.delete_collection(name)
        except (ValueError, NotFoundError):
            pass

    def query(
        self,
        notebook_id: UUID | str,
        question: str,
        allowed_source_ids: list[UUID | str],
        n_results: int = 6,
        where: dict | None = None,
        score_threshold: float | None = None,
    ) -> list[dict]:
        if not allowed_source_ids:
            return []
        ids = [str(s) for s in allowed_source_ids]
        clause: dict = {"source_id": {"$in": ids}}
        if where:
            clause = {"$and": [clause, where]}
        col = self.collection(notebook_id)
        matching = len(col.get(where=clause, include=[])["ids"])
        if matching == 0:
            return []
        result = col.query(
            query_texts=[question],
            n_results=min(n_results, matching),
            where=clause,
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        for idx, doc in enumerate(result["documents"][0]):
            meta = result["metadatas"][0][idx] or {}
            distance = result["distances"][0][idx] if result["distances"] else 0.0
            score = round(1.0 / (1.0 + max(0.0, float(distance))), 6)
            if score_threshold is not None and score < score_threshold:
                continue
            hits.append({
                "text": doc,
                "source_id": meta.get("source_id"),
                "chunk_identifier": meta.get("chunk_identifier"),
                "page_number": meta.get("page_number") or None,
                "chunk_index": meta.get("chunk_index") or 0,
                "source_name": meta.get("source_name") or "",
                "source_type": meta.get("source_type") or "",
                "relevance_score": score,
            })
        return hits

    def all_chunks(self, notebook_id: UUID | str, allowed_source_ids: list[UUID | str]) -> list[dict]:
        if not allowed_source_ids:
            return []
        col = self.collection(notebook_id)
        result = col.get(
            where={"source_id": {"$in": [str(s) for s in allowed_source_ids]}},
            include=["documents", "metadatas"],
        )
        items = [
            {
                "text": doc,
                "source_id": meta.get("source_id"),
                "chunk_identifier": meta.get("chunk_identifier"),
                "page_number": meta.get("page_number") or None,
                "chunk_index": meta.get("chunk_index") or 0,
                "source_name": meta.get("source_name") or "",
                "source_type": meta.get("source_type") or "",
            }
            for doc, meta in zip(result["documents"], result["metadatas"])
        ]
        items.sort(key=lambda x: (str(x.get("source_id")), int(x.get("page_number") or 0), int(x.get("chunk_index") or 0)))
        return items
