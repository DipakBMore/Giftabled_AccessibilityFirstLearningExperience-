from backend.app.services.rag_chat import answer_style, request_intent, retrieval_question, select_evidence
from backend.app.services.llm_service import _local_chat


def chunk(text, index, score=0.0):
    return {"text": text, "source_id": "source", "chunk_identifier": f"c{index}",
            "chunk_index": index, "relevance_score": score, "source_name": "Notes"}


def test_followups_keep_topic_and_new_questions_do_not_inherit_it():
    history = [{"role": "user", "message_content": "What is evaporation?"},
               {"role": "assistant", "message_content": "Evaporation changes liquid to vapour."},
               {"role": "user", "message_content": "Explain it in detail"}]
    assert "evaporation" in retrieval_question("Give an example", history)
    assert retrieval_question("What is condensation?", history) == "What is condensation?"
    assert answer_style("Explain it in detail") == "detailed"
    assert answer_style("Give a short answer") == "short"


def test_retrieval_excludes_incidental_and_unrelated_chunks():
    evaporation = chunk("Evaporation is the process of liquid water becoming vapour.", 1, 0.65)
    unrelated = chunk("Condensation occurs when water vapour cools and forms droplets.", 2, 0.8)
    result = select_evidence("What is evaporation?", [unrelated, evaporation],
                             [evaporation, unrelated], 5)
    assert [c["chunk_identifier"] for c in result] == ["c1"]


def test_detail_and_short_answers_use_same_topic_with_different_depth():
    material = chunk("Evaporation changes liquid water into vapour. It occurs at the surface. "
                     "For example, wet clothes dry as water evaporates.", 1)
    short, _, _, short_refs = _local_chat([material], "evaporation", "short")
    detailed, _, _, detailed_refs = _local_chat([material], "evaporation", "detailed")
    assert len(detailed) > len(short)
    assert "wet clothes" in detailed
    assert short_refs[0]["chunk_identifier"] == detailed_refs[0]["chunk_identifier"]


def test_question_word_does_not_trigger_quiz():
    assert request_intent("What is a research question?", "auto") == "chat"
    assert request_intent("Give me practice questions", "auto") == "question"
    assert request_intent("List topics", "auto") == "topics"


def test_no_evidence_does_not_answer_from_unrelated_material():
    unrelated = chunk("Clouds form when water vapour cools into droplets.", 1, 0.8)
    assert select_evidence("Explain photosynthesis", [unrelated], [unrelated], 5) == []

def test_model_prompt_and_citations_follow_requested_style(monkeypatch):
    from backend.app.services.llm_service import LLMService

    service = LLMService("huggingface")
    monkeypatch.setattr(service, "_use_hf", lambda: True)
    monkeypatch.setattr(service, "_use_openai", lambda: False)
    prompts = []

    def generate(prompt):
        prompts.append(prompt)
        return "Evaporation changes liquid into vapour. [S2]"

    monkeypatch.setattr(service, "_hf_generate", generate)
    chunks = [chunk("Clouds form when water vapour cools into droplets.", 1),
              chunk("Evaporation changes liquid water into vapour.", 2)]
    answer, _, metadata, refs = service.teach("Water", chunks, "Explain it in detail",
                                              "chat", [], retrieval_query="evaporation")
    assert "Requested answer style: detailed" in prompts[0]
    assert "Resolved retrieval topic: evaporation" in prompts[0]
    assert metadata["citation_labels_valid"]
    assert refs[0]["chunk_identifier"] == "c2"
    assert "[S2]" in answer


def test_provider_failure_uses_grounded_local_answer(monkeypatch):
    from backend.app.services.llm_service import LLMService

    service = LLMService("huggingface")
    monkeypatch.setattr(service, "_use_hf", lambda: True)
    monkeypatch.setattr(service, "_use_openai", lambda: False)

    def fail(_):
        raise RuntimeError("provider unavailable")

    monkeypatch.setattr(service, "_hf_generate", fail)
    material = chunk("Evaporation changes liquid water into vapour.", 1)
    answer, _, metadata, refs = service.teach("Water", [material], "What is evaporation?",
                                              "chat", [])
    assert "Evaporation" in answer
    assert metadata["provider_fallback"]
    assert refs[0]["chunk_identifier"] == "c1"

def test_broad_chapter_request_prefers_chapter_sections_over_later_mentions():
    from backend.app.services.llm_service import LLMService

    rows = [
        chunk("Chapter 2 Application Layer 83 2.1 Principles of Network Applications 84", 1),
        chunk("Chapter 2 Application Layer\nNetwork applications run on end systems. "
              "They exchange messages to provide services.", 10),
        chunk("2.1 Principles of Network Applications\nApplications communicate through processes. "
              "A process can act as a client or a server.", 11),
        chunk("2.2 Web Applications\nA browser requests resources from a web server. "
              "The server returns the requested resource.", 12),
        chunk("Chapter 3 Transport Layer\nThe transport layer serves processes.", 13),
        chunk("The application layer is mentioned here in a different chapter.", 14, 0.99),
    ]
    query = "explain in detail about application layer"
    selected = select_evidence(query, [rows[-1]], rows, 8, semantic=True, detailed=True)
    assert [c["chunk_index"] for c in selected] == [10, 11, 12]
    answer, kind, meta, refs = LLMService("local").teach("Networks", selected, query, "chat", [])
    assert kind == "text"
    assert "Principles of Network Applications" in answer
    assert "Web Applications" in answer
    assert "different chapter" not in answer
    assert len(refs) == 3
    assert meta["citation_map"]["S1"]["chunk_identifier"] == "c10"


def test_specific_question_does_not_expand_to_whole_chapter():
    rows = [chunk("Chapter 2 Application Layer\nNetwork applications run on end systems.", 1),
            chunk("A socket is an interface used by a process to send and receive messages.", 2)]
    selected = select_evidence("What is a socket in the application layer?", [], rows, 5, detailed=True)
    assert not any(c.get("topic_section") for c in selected)
    assert any(c["chunk_index"] == 2 for c in selected)

def test_quiz_response_to_explanation_falls_back_to_scoped_sources(monkeypatch):
    from backend.app.services.llm_service import LLMService

    service = LLMService("huggingface")
    monkeypatch.setattr(service, "_use_hf", lambda: True)
    monkeypatch.setattr(service, "_use_openai", lambda: False)
    monkeypatch.setattr(service, "_hf_generate", lambda _: "1. What is a router?\n2. Explain routing.")
    rows = [dict(chunk("Chapter 2 Application Layer\nNetwork applications run on end systems.", 1),
                 topic_section="Application Layer")]
    answer, kind, metadata, _ = service.teach("Networks", rows, "Explain application layer in detail", "chat", [])
    assert kind == "text"
    assert metadata["response_rejected"]
    assert "Overview" in answer
    assert "What is a router" not in answer
