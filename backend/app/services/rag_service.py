from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.ai_conversation import AIConversation, AIMessage, AIMessageSource
from backend.app.models.notebook import Notebook
from backend.app.models.notebook_source import NotebookSource, SourceProcessingJob
from backend.app.services.chroma_store import ChromaStore
from backend.app.services.document_processor import chunk_pages, extract_from_file, extract_from_url
from backend.app.services.embedding_service import EmbeddingService
from backend.app.services.llm_service import LLMService
from backend.app.services.rag_chat import answer_style, request_intent, retrieval_question, select_evidence


INSUFFICIENT_CONTEXT_MSG = (
    "I couldn't find sufficient information about this topic in the learning materials available for this course. "
    "Try asking about another topic or adding a relevant source."
)


def can_access_notebook(notebook: Notebook, user_id: UUID) -> bool:
    return notebook.user_id == user_id or notebook.visibility == "public"


def authorized_source_ids(db: Session, notebook: Notebook, user_id: UUID) -> list[UUID]:
    if not can_access_notebook(notebook, user_id):
        return []
    rows = db.scalars(
        select(NotebookSource.source_id).where(
            NotebookSource.notebook_id == notebook.notebook_id,
            NotebookSource.processing_status == "completed",
        )
    ).all()
    return list(rows)


def _rewrite_followup(question: str, history: list[dict]) -> str:
    """Lightweight follow-up rewrite using recent conversation context (no LLM required)."""
    q = (question or "").strip()
    if not q:
        return q
    pronouny = bool(re.search(r"\b(it|this|that|they|them|those|these|he|she|his|her|their|previous|above|same)\b", q.lower()))
    short = len(q.split()) <= 10
    if not (pronouny or short):
        return q
    last_user = next((m.get("message_content", "") for m in reversed(history) if m.get("role") == "user" and m.get("message_content")), "")
    last_asst = next((m.get("message_content", "") for m in reversed(history) if m.get("role") == "assistant" and m.get("message_content")), "")
    topic = ""
    # Prefer the last explicit user topic.
    if last_user:
        topic = re.sub(r"\s+", " ", last_user).strip()[:180]
    elif last_asst:
        # fall back to first heading/line of assistant message
        for line in (last_asst or "").splitlines():
            line = line.strip("# *-")
            if len(line) > 8:
                topic = line[:180]
                break
    if topic and topic.lower() not in q.lower():
        return f"{q}\n\n(Topic/context: {topic})"
    return q


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9]{2,}", (text or "").lower())


def _lexical_score(question: str, text: str) -> float:
    stop = {"what","is","are","the","a","an","of","to","in","for","and","or","on","about","tell","me","explain","define","describe","how","why","does","do","can","you","please","say","give","brief","detail","details","concept","meaning","mean"}
    q_tokens = [t for t in _tokenize(question) if t not in stop]
    if not q_tokens:
        return 0.0
    t = (text or "").lower()
    t_tokens = _tokenize(t)
    t_set = set(t_tokens)
    unique_q = list(dict.fromkeys(q_tokens))
    hits = sum(1 for tok in unique_q if tok in t_set)
    if hits == 0:
        return 0.0
    score = hits / max(1, len(unique_q))

    # Term-frequency/definition bonus: prefer chunks that explain the term.
    tf_bonus = 0.0
    for tok in unique_q:
        freq = t_tokens.count(tok)
        if freq >= 2:
            tf_bonus += min(0.35, 0.08 * freq)
        if re.search(rf"\b{re.escape(tok)}\s+(is|are|means|refers to|provides|uses|defines)\b", t):
            tf_bonus += 0.25
        if re.search(rf"\b{re.escape(tok)}\s*\(", t):
            tf_bonus += 0.2
        if re.search(rf"(^|\n)\s*.{0,40}\b{re.escape(tok)}\b.{0,40}(\n|:)", t):
            tf_bonus += 0.1
    score += tf_bonus

    q_clean = " ".join(unique_q)
    if len(q_clean) >= 4 and q_clean in t:
        score += 0.4

    # Penalize "list mention" chunks that contain many unrelated acronyms but no depth.
    if len(unique_q) <= 2:
        acronym_hits = len(set(re.findall(r"\b(?:tcp|udp|ip|icmp|http|dns|arp|ssl|tls|smtp|ftp|wifi|ethernet)\b", t)))
        if acronym_hits >= 5 and max((t_tokens.count(tok) for tok in unique_q), default=0) <= 1:
            score -= 0.25
    return max(0.0, min(2.0, score))


def _rerank_chunks(question: str, chunks: list[dict], limit: int) -> list[dict]:
    scored = []
    for idx, c in enumerate(chunks):
        text = (c.get("text") or "").strip()
        if len(text) < 30:
            continue
        vec = float(c.get("relevance_score") or 0.0)
        lex = _lexical_score(question, text)
        # hybrid: lexical matters most for correctness; vector is secondary
        combined = (0.65 * lex) + (0.35 * vec)
        scored.append((combined, lex, vec, -idx, c))
    scored.sort(key=lambda x: (x[0], x[1], x[2], x[3]), reverse=True)
    # if we have lexical matches, drop clearly irrelevant chunks
    has_lex = any(lex > 0 for _, lex, _, _, _ in scored)
    out = []
    seen = set()
    for combined, lex, vec, _idx, c in scored:
        if has_lex and lex == 0 and vec < 0.85:
            continue
        key = (str(c.get("source_id")), c.get("chunk_identifier") or re.sub(r"\s+", " ", (c.get("text") or "")[:120]).lower())
        text_key = re.sub(r"\s+", " ", (c.get("text") or "").strip().lower())[:200]
        if key in seen or not text_key or text_key in seen:
            continue
        seen.add(key); seen.add(text_key)
        c2 = dict(c)
        c2["lexical_score"] = round(lex, 4)
        c2["combined_score"] = round(combined, 4)
        out.append(c2)
        if len(out) >= limit:
            break
    return out


def _dedupe_chunks(chunks: list[dict], limit: int) -> list[dict]:
    seen = set()
    out = []
    for c in chunks:
        key = (str(c.get("source_id")), c.get("chunk_identifier") or re.sub(r"\s+", " ", (c.get("text") or "")[:120]).lower())
        text_key = re.sub(r"\s+", " ", (c.get("text") or "").strip().lower())[:200]
        if key in seen or not text_key or text_key in seen:
            continue
        seen.add(key)
        seen.add(text_key)
        out.append(c)
        if len(out) >= limit:
            break
    return out


class RAGService:
    def __init__(self, store: ChromaStore | None = None, llm: LLMService | None = None):
        self.store = store or ChromaStore(EmbeddingService())
        self.llm = llm or LLMService()

    def process_source(self, db: Session, source: NotebookSource) -> SourceProcessingJob:
        job = SourceProcessingJob(
            source_id=source.source_id,
            processing_status="processing",
            processing_step="extract",
            embedding_model=settings.embedding_model,
            vector_database="chromadb",
            vector_collection=self.store.collection_name(source.notebook_id),
            started_at=datetime.now(timezone.utc),
        )
        db.add(job)
        source.processing_status = "processing"
        db.commit()
        try:
            if source.source_type == "text":
                pages = [(source.source_text or "", None)]
            elif source.source_type == "url":
                pages = extract_from_url(source.source_url)
            else:
                pages = extract_from_file(source.file_path, source.file_name or "document", source.file_type or "")

            job.processing_step = "clean_and_chunk"
            chunks = chunk_pages(
                pages,
                str(source.source_id),
                settings.chunk_size,
                settings.chunk_overlap,
                source_name=source.source_title or source.file_name or (source.source_url or "source"),
                source_type=source.source_type,
            )
            if not chunks:
                raise ValueError("No readable text was found in this source")

            job.processing_step = "embed_and_store"
            self.store.add_chunks(source.notebook_id, source.source_id, source.source_version, chunks)

            job.processing_status = "completed"
            job.processing_step = "done"
            job.chunk_count = len(chunks)
            job.completed_at = datetime.now(timezone.utc)
            source.processing_status = "completed"
            notebook = db.get(Notebook, source.notebook_id)
            if notebook:
                notebook.status = "ready"
        except Exception as exc:
            job.processing_status = "failed"
            job.processing_step = "failed"
            job.error_message = str(exc)[:1000]
            job.completed_at = datetime.now(timezone.utc)
            source.processing_status = "failed"
            notebook = db.get(Notebook, source.notebook_id)
            if notebook:
                notebook.status = "failed"
        db.commit()
        db.refresh(job)
        return job

    def remove_source(self, notebook_id: UUID, source_id: UUID) -> None:
        self.store.delete_source(notebook_id, source_id)

    def remove_notebook(self, notebook_id: UUID) -> None:
        self.store.delete_notebook(notebook_id)

    def _retrieve(self, notebook_id: UUID, question: str, allowed: list[UUID], intent: str, style: str = "normal") -> tuple[list[dict], dict]:
        # Course isolation is enforced by notebook_id collection + allowed source_id filter.
        top_k = max(1, min(int(settings.rag_top_k or 5), 12))
        threshold = float(settings.rag_score_threshold) if settings.rag_score_threshold is not None else None
        hits = self.store.query(
            notebook_id,
            question,
            allowed,
            n_results=max(top_k, 8),
            score_threshold=threshold,
        )
        # Fallback: if threshold was too strict, retry without threshold but keep top_k.
        if not hits and threshold:
            hits = self.store.query(notebook_id, question, allowed, n_results=max(top_k, 8), score_threshold=None)

        if intent == "chat":
            ordered = self.store.all_chunks(notebook_id, allowed)
            merged = select_evidence(
                question, hits, ordered, min(12, max(top_k, 8)) if style == "detailed" else top_k,
                semantic=settings.embedding_provider.lower() in ("sentence-transformers", "huggingface", "hf", "st", "openai"),
                detailed=style == "detailed",
            )
            return merged, {
                "top_k": top_k, "score_threshold": threshold, "retrieved_count": len(hits),
                "used_count": len(merged), "course_filtered": True, "answer_style": style,
            }

        wants_topics = bool(re.search(r"(\b(list|name|give|show)\b.*\b(topics?|chapters?|concepts?|syllabus|outline|contents?)\b|\btable of contents\b|\bwhat (should|to) i learn\b|\bwhat .* learn\b)", question, re.I))
        is_specific_qa = intent not in ("chapter", "next", "summary", "question")
        if is_specific_qa and not wants_topics:
            # Always do a lexical scan for QA (handles poor local embeddings / semantic misses).
            ordered = self.store.all_chunks(notebook_id, allowed)
            lexical_hits = _rerank_chunks(question, ordered, limit=max(top_k, 8))
            vector_ranked = _rerank_chunks(question, hits, limit=max(top_k, 8))
            lexical_has_match = any(float(c.get("lexical_score") or 0) > 0 for c in lexical_hits)
            if lexical_has_match:
                # Prefer chunks that actually mention the asked term/topic.
                merged = _dedupe_chunks(lexical_hits + vector_ranked, limit=top_k)
            else:
                merged = vector_ranked or _dedupe_chunks(hits, limit=top_k)
        else:
            ordered = self.store.all_chunks(notebook_id, allowed)
            if wants_topics:
                # Prefer structural/TOC/heading chunks for topic-outline questions.
                def _topic_score(c: dict) -> float:
                    t = (c.get("text") or "")
                    tl = t.lower()
                    s = 0.0
                    if "table of contents" in tl or "contents" in tl[:120]:
                        s += 3.0
                    s += min(2.0, len(re.findall(r"(?m)^\s*(chapter|unit|module|part|lesson|topic)\s+\d+", tl)) * 0.4)
                    s += min(2.0, len(re.findall(r"(?m)^\s*\d+(?:\.\d+){1,3}\s+[A-Z][A-Za-z]", t)) * 0.2)
                    s += min(1.5, len(re.findall(r"(?m)^[A-Z][A-Za-z][A-Za-z0-9 \-]{4,60}$", t)) * 0.15)
                    # early pages often contain TOC
                    page = int(c.get("page_number") or 9999)
                    if page <= 15:
                        s += 0.4
                    # avoid dense body-text-only chunks
                    if len(t) > 1200 and s == 0:
                        s -= 0.2
                    return s
                toc = sorted(ordered, key=_topic_score, reverse=True)
                # keep top structural chunks + some early chunks for context
                early = [c for c in ordered if int(c.get("page_number") or 9999) <= 10][:6]
                merged = _dedupe_chunks(toc[:14] + early, limit=max(16, top_k))
            else:
                limit = max(20, top_k) if intent == "summary" else max(top_k, 12)
                merged = _rerank_chunks(question, hits + ordered, limit=limit)

        info = {
            "top_k": top_k,
            "score_threshold": threshold,
            "retrieved_count": len(hits),
            "used_count": len(merged),
            "course_filtered": True,
        }
        return merged, info

    def teach(
        self,
        db: Session,
        conversation: AIConversation,
        user_id: UUID,
        question: str,
        intent: str,
    ) -> AIMessage:
        notebook = db.get(Notebook, conversation.notebook_id)
        if notebook is None or not can_access_notebook(notebook, user_id):
            raise PermissionError("Notebook access denied")
        allowed = authorized_source_ids(db, notebook, user_id)
        user_message = AIMessage(
            conversation_id=conversation.conversation_id,
            role="user",
            message_type="text",
            message_content=question,
        )
        db.add(user_message)
        db.flush()

        history_rows = db.scalars(
            select(AIMessage)
            .where(AIMessage.conversation_id == conversation.conversation_id)
            .order_by(AIMessage.created_at, AIMessage.message_id)
        ).all()
        history = [
            {
                "role": m.role,
                "message_type": m.message_type,
                "message_content": m.message_content,
                "message_metadata": m.message_metadata,
            }
            for m in history_rows if m.message_id != user_message.message_id
        ]

        effective_intent = request_intent(question, intent)
        style = answer_style(question)
        retrieval_query = retrieval_question(question, history) if effective_intent == "chat" else question
        chunks, retrieval_info = self._retrieve(notebook.notebook_id, retrieval_query, allowed, effective_intent, style)
        retrieval_info["retrieval_query"] = retrieval_query

        # Relevance guard: for normal Q&A, refuse when retrieval has no lexical/topic match.
        wants_topics = bool(re.search(r"\b(list\s+topics|list\s+chapters|syllabus|outline|what should i learn|what to learn|table of contents|contents of this course)\b", (question or "").lower()))
        is_general_request = effective_intent in ("chapter", "next", "summary", "question", "topics") or wants_topics
        has_lexical_match = any(float(c.get("lexical_score") or 0) > 0 for c in chunks)
        weak_only = effective_intent != "chat" and bool(chunks) and not has_lexical_match and max((float(c.get("relevance_score") or 0) for c in chunks), default=0) < 0.62
        if (not chunks and not is_general_request) or (weak_only and not is_general_request):
            content = INSUFFICIENT_CONTEXT_MSG
            message_type = "text"
            metadata = {"notebook_id": str(notebook.notebook_id), "retrieval": retrieval_info, "grounded": False}
            references: list[dict] = []
        else:
            content, message_type, metadata, references = self.llm.teach(
                notebook_title=notebook.notebook_title,
                chunks=chunks,
                question=question,
                intent=effective_intent,
                history=history,
                retrieval_query=retrieval_query,
            )
            metadata = metadata or {}
            metadata["notebook_id"] = str(notebook.notebook_id)
            metadata["retrieval"] = retrieval_info
            metadata.setdefault("grounded", bool(chunks))
            # Attach excerpts for UI transparency (small, safe).
            ref_details = []
            by_id = {(str(c.get("source_id")), c.get("chunk_identifier")): c for c in chunks}
            for r in references:
                c = by_id.get((str(r.get("source_id")), r.get("chunk_identifier")))
                if not c:
                    continue
                ref_details.append({
                    "source_id": str(r.get("source_id")),
                    "source_name": r.get("source_name") or c.get("source_name") or "",
                    "chunk_identifier": r.get("chunk_identifier"),
                    "page_number": r.get("page_number") or c.get("page_number"),
                    "relevance_score": r.get("relevance_score"),
                    "excerpt": (c.get("text") or "")[:500],
                })
            if ref_details:
                metadata["source_details"] = ref_details[:6]

        assistant = AIMessage(
            conversation_id=conversation.conversation_id,
            role="assistant",
            message_type=message_type,
            message_content=content,
            message_metadata=metadata,
        )
        db.add(assistant)
        db.flush()
        seen = set()
        for ref in references:
            source_id = ref.get("source_id")
            if not source_id or str(source_id) not in {str(s) for s in allowed}:
                continue
            key = (str(source_id), ref.get("chunk_identifier"))
            if key in seen:
                continue
            seen.add(key)
            db.add(AIMessageSource(
                message_id=assistant.message_id,
                source_id=UUID(str(source_id)),
                chunk_identifier=ref.get("chunk_identifier"),
                page_number=ref.get("page_number") or None,
                relevance_score=Decimal(str(min(1.0, max(0.0, float(ref.get("relevance_score") or 0.5))))),
            ))
        db.commit()
        db.refresh(assistant)
        return assistant
