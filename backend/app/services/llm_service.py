import re

import httpx

from backend.app.core.config import settings

TEACHER_SYSTEM = (
    "You are an accessible AI teacher in a NotebookLM-style learning app. "
    "Teach progressively chapter by chapter using ONLY the supplied source excerpts. "
    "Explain concepts in clear, simple language with examples, summarize when asked, "
    "and generate practice questions when asked. If the sources do not contain the answer, "
    "say so plainly. Never use information outside the supplied sources."
)


def _clean_lines(text: str) -> list[str]:
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def _is_heading(line: str) -> bool:
    if len(line) > 90 or len(line.split()) > 12:
        return False
    return bool(
        re.match(r"^(chapter|unit|section|part|lesson|topic|模块|अध्याय)\s*[\w\d]+", line, re.I)
        or (line.isupper() and len(line) > 3)
        or line.endswith(":")
    )


def _sentences(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"(?<=[.!?।])\s+|\n+", text) if len(p.strip()) > 15]


def build_chapters(chunks: list[dict], chunk_size: int = 2600) -> list[dict]:
    """Group source chunks into logical chapters using headings and content length."""
    chapters: list[dict] = []
    current_title = "Chapter 1"
    current_text: list[str] = []
    current_refs: list[dict] = []
    current_len = 0

    for chunk in chunks:
        ref = {
            "source_id": chunk.get("source_id"),
            "chunk_identifier": chunk.get("chunk_identifier"),
            "page_number": chunk.get("page_number"),
            "relevance_score": chunk.get("relevance_score", 0.5),
        }
        if ref not in current_refs:
            current_refs.append(ref)
        lines = _clean_lines(chunk["text"])
        for line in lines:
            if _is_heading(line) and current_text:
                chapters.append({
                    "title": current_title,
                    "content": "\n".join(current_text),
                    "references": list(current_refs),
                })
                current_title = line.rstrip(":")
                current_text, current_refs, current_len = [], [ref], 0
            elif _is_heading(line) and not current_text:
                current_title = line.rstrip(":")
            else:
                current_text.append(line)
                current_len += len(line)
            if current_len >= chunk_size and current_text:
                chapters.append({
                    "title": current_title,
                    "content": "\n".join(current_text),
                    "references": list(current_refs),
                })
                current_title = f"Chapter {len(chapters) + 1}"
                current_text, current_refs, current_len = [], [ref], 0
    if current_text:
        chapters.append({
            "title": current_title,
            "content": "\n".join(current_text),
            "references": current_refs,
        })
    return chapters or [{
        "title": "Chapter 1",
        "content": "",
        "references": [],
    }]


def _examples_from(text: str) -> list[str]:
    found = [s for s in _sentences(text) if re.search(r"\b(for example|such as|for instance|e\.g\.|like)\b", s, re.I)]
    return found[:2]


def _key_points(text: str, limit: int = 4) -> list[str]:
    sentences = _sentences(text)
    if len(sentences) <= limit:
        return sentences
    step = max(1, len(sentences) // limit)
    return [sentences[i] for i in range(0, len(sentences), step)][:limit]


def _local_teach(
    notebook_title: str,
    chapters: list[dict],
    question: str,
    intent: str,
    history: list[dict],
) -> tuple[str, str, dict, list[dict]]:
    taught = [
        msg.get("message_metadata", {}).get("chapter_title")
        for msg in history
        if msg.get("role") == "assistant" and msg.get("message_type") == "chapter"
        and msg.get("message_metadata", {}).get("chapter_title")
    ]
    chapter_match = re.search(r"\bchapter\s+(\d+)\b", question, re.I)
    if intent in ("chapter", "next", "auto") and not re.search(r"\b(summar|practice|question|quiz)\b", question, re.I):
        if chapter_match:
            chapter_no = int(chapter_match.group(1))
            idx = max(0, min(len(chapters) - 1, chapter_no - 1))
        else:
            idx = len(taught) % len(chapters)
        chapter = chapters[idx]
        content = chapter["content"]
        points = _key_points(content)
        examples = _examples_from(content)
        lines = [f"### {chapter['title']} ({idx + 1} of {len(chapters)})", ""]
        lines.append(f"Let us learn {chapter['title']} from **{notebook_title}** step by step.")
        lines.append("")
        lines.append("**Main ideas**")
        lines.extend(f"- {point}" for point in points)
        if examples:
            lines.append("")
            lines.append("**Examples from your sources**")
            lines.extend(f"- {ex}" for ex in examples)
        elif points:
            lines.append("")
            lines.append("**In simple terms**")
            lines.append(points[0])
        lines.append("")
        if idx + 1 < len(chapters):
            lines.append(f"Next, I can teach **{chapters[idx + 1]['title']}**, summarize this chapter, or give you practice questions.")
        else:
            lines.append("That is the last chapter. Ask me to summarize everything or give you practice questions.")
        metadata = {
            "chapter_index": idx,
            "chapter_title": chapter["title"],
            "total_chapters": len(chapters),
            "taught_chapters": taught + [chapter["title"]],
        }
        return "\n".join(lines), "chapter", metadata, chapter["references"]

    if intent == "summary" or re.search(r"\bsummar", question, re.I):
        all_text = "\n".join(c["content"] for c in chapters)
        points = _key_points(all_text, limit=8)
        body = "\n".join(f"- {point}" for point in points) if points else "There is no text to summarize yet."
        return f"### Summary of {notebook_title}\n\n{body}", "summary", {"chapter_count": len(chapters)}, [
            ref for c in chapters for ref in c["references"]
        ]

    if intent == "question" or re.search(r"\b(practice|question|quiz|test me|exercise)\b", question, re.I):
        all_text = "\n".join(c["content"] for c in chapters)
        sentences = _sentences(all_text)
        if not sentences:
            return "Add a source first so I can create practice questions.", "question", {}, []
        lines = [f"### Practice questions for {notebook_title}", ""]
        for idx, sentence in enumerate(sentences[:5], 1):
            words = re.findall(r"\b[A-Za-z]{5,}\b", sentence)
            focus = words[0] if words else "this topic"
            lines.append(f"{idx}. Explain the role of **{focus}** based on the sources.")
        lines.append("")
        lines.append("Type your answer and I will help you check it against the sources.")
        return "\n".join(lines), "question", {"question_count": min(5, len(sentences))}, [
            ref for c in chapters for ref in c["references"][:2]
        ]

    query_words = set(re.findall(r"\w+", question.lower())) - {"what", "the", "is", "are", "a", "an", "to", "of", "in", "and", "for", "explain", "tell", "me", "about"}
    scored = []
    for chapter in chapters:
        for para in _sentences(chapter["content"]):
            overlap = len(query_words & set(re.findall(r"\w+", para.lower())))
            if overlap:
                scored.append((overlap, para))
    scored.sort(key=lambda item: item[0], reverse=True)
    chosen = [para for _, para in scored[:5]]
    if not chosen:
        chosen = _key_points("\n".join(c["content"] for c in chapters), limit=3)
    answer = "\n\n".join(chosen) if chosen else "Your sources do not contain an answer to that yet."
    return answer, "text", {"intent": "chat"}, [
        ref for c in chapters for ref in c["references"][:3]
    ]


class LLMService:
    def __init__(self, provider: str | None = None):
        self.provider = (provider or settings.llm_provider).lower()

    @property
    def is_external(self) -> bool:
        return self.provider == "openai" or (self.provider == "auto" and bool(settings.llm_api_key))

    def teach(
        self,
        notebook_title: str,
        chunks: list[dict],
        question: str,
        intent: str,
        history: list[dict],
    ) -> tuple[str, str, dict, list[dict]]:
        chapters = build_chapters(chunks)
        if not self.is_external:
            return _local_teach(notebook_title, chapters, question, intent, history)
        context = "\n\n".join(f"[{item['chunk_identifier']}] {item['text']}" for item in chunks[:20])
        recent = "\n".join(f"{m.get('role')}: {m.get('message_content', '')[:600]}" for m in history[-6:])
        prompt = (
            f"Notebook: {notebook_title}\n\n"
            f"Source excerpts:\n{context}\n\n"
            f"Conversation so far:\n{recent}\n\n"
            f"Student request ({intent}): {question}\n\n"
            "Teach chapter by chapter when starting or continuing; summarize or create practice questions when asked. "
            "Include examples and cite chunk identifiers in brackets."
        )
        with httpx.Client(timeout=120.0) as client:
            response = client.post(
                settings.llm_base_url.rstrip("/") + "/chat/completions",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={
                    "model": settings.llm_model,
                    "messages": [
                        {"role": "system", "content": TEACHER_SYSTEM},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.3,
                },
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        chapter_no = len([m for m in history if m.get("message_type") == "chapter"]) + 1
        message_type = "chapter" if intent in ("chapter", "next", "auto") else "summary" if intent == "summary" else "question" if intent == "question" else "text"
        metadata: dict = {"chapter_index": chapter_no - 1, "total_chapters": len(chapters), "provider": "openai"}
        if message_type == "chapter" and chapter_no - 1 < len(chapters):
            metadata["chapter_title"] = chapters[chapter_no - 1]["title"]
        refs = [{
            "source_id": item.get("source_id"),
            "chunk_identifier": item.get("chunk_identifier"),
            "page_number": item.get("page_number"),
            "relevance_score": item.get("relevance_score", 0.5),
        } for item in chunks[:6]]
        return content, message_type, metadata, refs

    def evaluate_descriptive(self, question: str, expected: str | None, answer: str, max_marks: float) -> tuple[float, str]:
        if not self.is_external:
            tokens = set(re.findall(r"\w+", (expected or answer).lower()))
            if not expected:
                return float(max_marks), "Answer recorded. No expected answer is configured for manual review."
            overlap = len(tokens & set(re.findall(r"\w+", answer.lower()))) / max(1, len(tokens))
            marks = round(min(max_marks, max_marks * overlap), 2)
            feedback = "Matched key concepts from the expected answer." if overlap >= 0.5 else "Review the expected answer and add more detail."
            return marks, feedback
        with httpx.Client(timeout=60.0) as client:
            response = client.post(
                settings.llm_base_url.rstrip("/") + "/chat/completions",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={
                    "model": settings.llm_model,
                    "messages": [
                        {"role": "system", "content": "Grade the student's answer against the expected answer. Respond with JSON: {\"marks\": number, \"feedback\": string}."},
                        {"role": "user", "content": f"Question: {question}\nExpected: {expected}\nStudent answer: {answer}\nMaximum marks: {max_marks}"},
                    ],
                    "temperature": 0.0,
                },
            )
            response.raise_for_status()
            import json

            raw = response.json()["choices"][0]["message"]["content"]
            data = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
            return min(float(max_marks), max(0.0, float(data["marks"]))), str(data["feedback"])
