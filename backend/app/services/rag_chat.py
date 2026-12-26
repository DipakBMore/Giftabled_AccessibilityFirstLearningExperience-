"""Query interpretation and evidence selection for course chat."""
from collections import Counter
import math
import re

_STOP = set("""
a an the and or of to in on for from with is are was were be been it its this that
these those they them their what why how does do did can could would should you your
me my tell explain describe define definition meaning mean means give show please
about more much some any also again further detail details detailed elaboration
elaborate elaborated briefly brief short concise simple simply words answer
example examples help understand topic concept question information happen happens happening
""".split())
_FOLLOW = re.compile(
    r"\b(it|this|that|they|them|these|those|its|their|previous|above|same)\b", re.I
)


def terms(text: str) -> list[str]:
    words = re.findall(r"[\w]+", (text or "").lower())
    result = []
    for word in words:
        if word in _STOP or len(word) < 2:
            continue
        # Conservative normalization for common inflections.
        if len(word) > 5 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif len(word) > 5 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
            word = word[:-1]
        result.append(word)
    return list(dict.fromkeys(result))


def answer_style(question: str) -> str:
    if re.search(r"\b(short|brief|briefly|concise|one sentence|one line|tl;dr)\b", question, re.I):
        return "short"
    if re.search(r"\b(detail|detailed|further|elaborat\w*|in depth|in-depth|step.by.step|more|expand|thorough\w*|examples?)\b", question, re.I):
        return "detailed"
    return "normal"


def retrieval_question(question: str, history: list[dict]) -> str:
    """Resolve topicless follow-ups while leaving new, explicit topics intact."""
    q = question.strip()
    if not q:
        return q
    q_terms = terms(q)
    follow = (bool(_FOLLOW.search(q)) and len(q_terms) <= 3) or not q_terms
    if not follow:
        return q
    prior = [m.get("message_content", "").strip() for m in history
             if m.get("role") == "user" and m.get("message_content")]
    if not prior:
        return q
    previous = prior[-1]
    if _FOLLOW.search(previous) or not terms(previous):
        previous = retrieval_question(previous, [{"role": "user", "message_content": p} for p in prior[:-1]])
    topic = " ".join(terms(previous))
    if not topic:
        return q
    return f"{q} {topic}" if q_terms else topic


def request_intent(question: str, intent: str) -> str:
    if intent not in ("auto", "chat"):
        return intent
    q = question.strip().lower()
    if re.match(r"^(please )?(list|show|give me) (the )?(topics|chapters|syllabus|outline|contents)\b", q) or q == "table of contents":
        return "topics"
    if re.match(r"^(please )?(summarize|summarise|give me a summary|provide a summary)\b", q):
        return "summary"
    if re.match(r"^(please )?(give me (practice )?questions|quiz me|test me|create a quiz)\b", q):
        return "question"
    if re.match(r"^(please )?(teach me (the )?(next )?chapter|next chapter|continue lesson|start lesson)\b", q):
        return "next" if "next" in q or "continue" in q else "chapter"
    return "chat"


_CHAPTER = re.compile(r"(?im)^\s*chapter\s+(\d+)\s*[:.\-]?\s+([^\n]{3,100})")
_SECTION = re.compile(r"(?im)^\s*(\d+\.\d+)\s+([A-Z][^\n]{3,90})")


def _chapter_evidence(query: str, chunks: list[dict], limit: int, detailed: bool) -> list[dict]:
    """Find an exact chapter-title request and sample its sections in reading order."""
    q = set(terms(query))
    if not q:
        return []
    sources = {}
    for c in chunks:
        sources.setdefault(str(c.get("source_id")), []).append(c)
    candidates = []
    for rows in sources.values():
        rows.sort(key=lambda c: int(c.get("chunk_index") or 0))
        headings = []
        for i, c in enumerate(rows):
            for match in _CHAPTER.finditer(c.get("text") or ""):
                title = match.group(2).strip()
                # Contents pages often put several numbered headings on one line.
                if re.search(r"\b\d+\.\d+\b", title) or len(title.split()) > 10:
                    continue
                headings.append((i, title))
        for n, (start, title) in enumerate(headings):
            if set(terms(title)) != q:
                continue
            end = headings[n + 1][0] if n + 1 < len(headings) else min(len(rows), start + 120)
            if end <= start:
                continue
            scope = rows[start:end]
            if len(scope) < 2:
                continue
            candidates.append((len(scope), title, scope))
    if not candidates:
        return []
    _, title, scope = max(candidates, key=lambda item: item[0])
    picks = [scope[0]]
    if detailed:
        # Prefer substantive section openings, and keep the introduction.
        if len(scope) > 1:
            picks.append(scope[1])
        seen_sections = set()
        for c in scope[1:]:
            match = _SECTION.search(c.get("text") or "")
            if not match or match.group(1) in seen_sections:
                continue
            seen_sections.add(match.group(1))
            if c not in picks:
                picks.append(c)
            if len(picks) >= limit:
                break
    result = []
    for c in picks[:limit]:
        item = dict(c)
        item["topic_section"] = title
        item["lexical_score"] = 1.0
        item["combined_score"] = 1.0
        result.append(item)
    return result


def select_evidence(query: str, hits: list[dict], all_chunks: list[dict], limit: int,
                    *, semantic: bool = False, detailed: bool = False) -> list[dict]:
    """Rank by distinctive query terms and vector evidence, with bounded neighbors."""
    q = set(terms(query))
    if not q:
        return []
    chapter = _chapter_evidence(query, all_chunks, limit, detailed)
    if chapter:
        return chapter
    vector = {(str(c.get("source_id")), c.get("chunk_identifier")): c for c in hits}
    pool = {}
    for c in all_chunks + hits:
        key = (str(c.get("source_id")), c.get("chunk_identifier"))
        if key not in pool:
            pool[key] = dict(c)
        if key in vector:
            pool[key]["relevance_score"] = vector[key].get("relevance_score", 0)
    docs = [(key, c, set(terms(c.get("text", "")))) for key, c in pool.items()
            if len((c.get("text") or "").strip()) >= 25]
    if not docs:
        return []
    df = Counter(t for _, _, words in docs for t in q & words)
    weights = {t: 1 + math.log((len(docs) + 1) / (df[t] + 1)) for t in q}
    total = sum(weights.values())
    ranked = []
    for key, c, words in docs:
        overlap = q & words
        vec = float(c.get("relevance_score") or 0)
        coverage = sum(weights[t] for t in overlap) / total
        # A single incidental term in a multi-term query is usually insufficient.
        lexical_ok = bool(overlap) and (len(q) == 1 or coverage >= 0.48)
        semantic_ok = semantic and key in vector and vec >= 0.72
        if not lexical_ok and not semantic_ok:
            continue
        phrase = " ".join(terms(query))
        # Preserve word order for exact phrases using raw text as well.
        phrase_hit = bool(phrase and re.search(r"\b" + r"\W+".join(map(re.escape, phrase.split())) + r"\b", c.get("text") or "", re.I))
        heading_hit = any(phrase == " ".join(terms(m.group(1)))
                          for m in re.finditer(r"(?m)^([^\n]{3,100})$", c.get("text") or ""))
        score = 0.68 * coverage + 0.22 * vec + 0.07 * phrase_hit + 0.03 * heading_hit
        c["lexical_score"] = round(coverage, 4)
        c["combined_score"] = round(score, 4)
        ranked.append((score, key, c))
    ranked.sort(key=lambda row: (-row[0], str(row[1])))
    selected = []
    seen_text = set()
    for _, key, c in ranked:
        norm = re.sub(r"\s+", " ", c["text"]).strip().lower()
        if norm in seen_text:
            continue
        seen_text.add(norm)
        selected.append(c)
        if len(selected) >= limit:
            break
    # Detailed answers may need the continuation of a relevant passage. Only add
    # adjacent chunks from the same source with some shared topic vocabulary.
    if detailed and selected and len(selected) < limit:
        keys = {(str(c.get("source_id")), c.get("chunk_identifier")) for c in selected}
        for anchor in list(selected):
            for _, c, words in docs:
                key = (str(c.get("source_id")), c.get("chunk_identifier"))
                if key in keys or key[0] != str(anchor.get("source_id")):
                    continue
                if abs(int(c.get("chunk_index") or 0) - int(anchor.get("chunk_index") or 0)) != 1:
                    continue
                if not (q & words):
                    continue
                selected.append(c)
                keys.add(key)
                if len(selected) >= limit:
                    return selected
    return selected
