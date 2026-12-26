import streamlit as st
from frontend.api import call
from frontend.dictate import dictate_box
from frontend.ui import LANGS, SPEECH_LANG, page, pref, show, speak, speech_highlight
from services.text_format import fit_font_px, lesson_pages, paragraphs


def _selected(collection, key, id_key, default=None):
    ss = st.session_state
    stored = ss.get(key)
    ids = [item[id_key] for item in collection]
    if stored in ids:
        return stored
    if default in ids:
        return default
    return ids[0] if ids else None


def render():
    ss = st.session_state
    notebooks = call("GET", "/api/v1/notebooks")
    mine = [n for n in notebooks if n["user_id"] == ss.get("user_id")] or notebooks
    if not mine:
        st.title("Lessons")
        st.info("Create a notebook first, then add text, a website link or a document to start learning.")
        if st.button("Go to notebooks"):
            st.switch_page(ss.pages["notebooks"])
        return

    notebook_id = _selected(mine, "selected_notebook", "notebook_id")
    ss.selected_notebook = notebook_id
    notebook = next(n for n in mine if n["notebook_id"] == notebook_id)
    conversations = call("GET", "/api/v1/conversations", params={"notebook_id": notebook_id})
    if not conversations:
        created = call("POST", "/api/v1/conversations", notebook_id=notebook_id,
                       conversation_title=f"Learning: {notebook['notebook_title']}")
        conversations = [created]
    conversation_id = _selected(conversations, "selected_conversation", "conversation_id")
    ss.selected_conversation = conversation_id
    conversation = next(c for c in conversations if c["conversation_id"] == conversation_id)

    st.title(notebook["notebook_title"])
    c1, c2 = st.columns([2, 1])
    with c1:
        chosen_nb = st.selectbox("Notebook", mine, format_func=lambda n: n["notebook_title"],
                                 index=[n["notebook_id"] for n in mine].index(notebook_id), key="lesson_nb_select")
        if chosen_nb["notebook_id"] != notebook_id:
            ss.selected_notebook = chosen_nb["notebook_id"]
            ss.pop("selected_conversation", None)
            st.rerun()
    with c2:
        chosen_conv = st.selectbox("Conversation", conversations,
                                   format_func=lambda c: c["conversation_title"] or "Conversation",
                                   index=[c["conversation_id"] for c in conversations].index(conversation_id),
                                   key="lesson_conv_select")
        if chosen_conv["conversation_id"] != conversation_id:
            ss.selected_conversation = chosen_conv["conversation_id"]
            st.rerun()

    if st.button("New conversation"):
        new = call("POST", "/api/v1/conversations", notebook_id=notebook_id,
                   conversation_title=f"Conversation {len(conversations) + 1}")
        ss.selected_conversation = new["conversation_id"]
        st.rerun()

    st.caption("Add a source first if the AI has nothing to teach yet." if notebook["source_count"] == 0
               else f"{notebook['source_count']} source(s) ready")

    for msg in conversation["messages"]:
        if msg["role"] == "user":
            with st.chat_message("user"):
                show(msg["message_content"] or "")
            continue
        meta = msg.get("message_metadata") or {}
        chapter = meta.get("chapter_title")
        with st.chat_message("assistant"):
            if chapter:
                st.subheader(chapter)
            text = paragraphs(msg["message_content"] or "")
            if pref("simple"):
                text = text.replace(". ", ".\n\n")
            # The message is split into pages; each page is one box with its own Back and Next.
            pages = lesson_pages(text)
            pkey = f"page_{msg['message_id']}"
            index = min(ss.get(pkey, 0), len(pages) - 1)
            text = pages[index]
            tag = "en-IN" if text.isascii() else SPEECH_LANG[pref("lang")]
            lang = "en" if text.isascii() else LANGS[pref("lang")]
            slow = pref("speed") == "Slow"
            if pref("highlight") or pref("live_transcript"):
                speech_highlight(text, tag, 0.8 if slow else 1.0, pref("highlight"),
                                 pref("live_transcript"), False)
            else:
                page(text, fit_font_px(text))
                if pref("auto_read"):
                    speak(text, lang, slow)
                if st.button("Read aloud", key=f"speak_{msg['message_id']}"):
                    speak(text, lang, slow)
            if len(pages) > 1:
                b1, b2, b3 = st.columns([1, 2, 1])
                if b1.button("Back", key=f"back_{msg['message_id']}", disabled=index == 0):
                    ss[pkey] = index - 1
                    st.rerun()
                b2.caption(f"Page {index + 1} of {len(pages)}")
                if b3.button("Next", key=f"next_{msg['message_id']}", disabled=index == len(pages) - 1):
                    ss[pkey] = index + 1
                    st.rerun()
            if pref("captions"):
                with st.expander("Transcript"):
                    show(text)
            if meta.get("response_rejected"):
                st.caption("The model response did not match the request. This answer uses excerpts from your sources.")
            if meta.get("provider_fallback"):
                st.caption("The model was unavailable. This answer uses excerpts from your sources.")
            if msg["sources"]:
                titles = sorted({s.get("source_title") or s.get("source_id") for s in msg["sources"]})
                with st.expander("Sources used"):
                    st.caption("Answer grounded in: " + ", ".join(titles))
                    for s in msg["sources"]:
                        label = s.get("source_title") or "Source"
                        for citation, target in (meta.get("citation_map") or {}).items():
                            if (str(target.get("source_id")) == str(s.get("source_id"))
                                    and target.get("chunk_identifier") == s.get("chunk_identifier")):
                                label = f"[{citation}] {label}"
                                break
                        page_no = s.get("page_number")
                        chunk = s.get("chunk_identifier")
                        score = s.get("relevance_score")
                        meta_bits = []
                        if page_no:
                            meta_bits.append(f"page {page_no}")
                        if chunk:
                            meta_bits.append(f"chunk {chunk}")
                        if score is not None:
                            meta_bits.append(f"score {float(score):.2f}")
                        st.markdown(f"**{label}**" + (f" ({', '.join(meta_bits)})" if meta_bits else ""))
                        excerpt = (s.get("excerpt") or "").strip()
                        if excerpt:
                            st.write(excerpt)
            if pref("lang") != "English":
                st.caption("Translation is not built yet, so the lesson is shown in its original language.")

    c1, c2, c3 = st.columns(3)
    if c1.button("Teach next chapter", type="primary"):
        with st.spinner("Preparing the next chapter"):
            call("POST", f"/api/v1/conversations/{conversation_id}/messages",
                 content="Teach me the next chapter", intent="next")
        st.rerun()
    if c2.button("Summarize"):
        with st.spinner("Writing a summary"):
            call("POST", f"/api/v1/conversations/{conversation_id}/messages",
                 content="Summarize this notebook", intent="summary")
        st.rerun()
    if c3.button("Practice questions"):
        with st.spinner("Creating practice questions"):
            call("POST", f"/api/v1/conversations/{conversation_id}/messages",
                 content="Give me practice questions", intent="question")
        st.rerun()

    # Question box: type your question here, then press Send or Enter.
    with st.container(border=True):
        dictate_box("Ask about your sources or request a chapter")
        with st.form("lesson_question_form", clear_on_submit=True):
            typed = st.text_input("Ask about your sources or request a chapter")
            send = st.form_submit_button("Send", type="primary")
        if send and typed.strip():
            with st.spinner("Thinking"):
                call("POST", f"/api/v1/conversations/{conversation_id}/messages",
                     content=typed.strip(), intent="auto")
            st.rerun()
