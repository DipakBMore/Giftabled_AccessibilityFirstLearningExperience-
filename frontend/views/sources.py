import streamlit as st
from frontend.api import call, upload


def render():
    ss = st.session_state
    st.title("Add a learning source")
    notebooks = call("GET", "/api/v1/notebooks")
    mine = [n for n in notebooks if n["user_id"] == ss.get("user_id")] or notebooks
    if not mine:
        st.info("Create a notebook first on the Notebooks page.")
        if st.button("Go to notebooks"):
            st.switch_page(ss.pages["notebooks"])
        return

    ids = [n["notebook_id"] for n in mine]
    selected = ss.get("selected_notebook") if ss.get("selected_notebook") in ids else ids[0]
    index = ids.index(selected)
    notebook = st.selectbox("Notebook", mine, format_func=lambda n: n["notebook_title"], index=index, key="source_nb")
    notebook_id = notebook["notebook_id"]
    ss.selected_notebook = notebook_id

    tab_text, tab_url, tab_file = st.tabs(["Direct text", "Website link", "Upload document"])
    with tab_text:
        with st.form("text_source"):
            title = st.text_input("Source title (optional)")
            text = st.text_area("Paste your text", height=200)
            if st.form_submit_button("Add text source", type="primary"):
                if text.strip():
                    with st.spinner("Processing text"):
                        call("POST", "/api/v1/sources/text", notebook_id=notebook_id,
                             source_title=title or None, source_text=text)
                    st.rerun()
                st.warning("Enter some text first.")
    with tab_url:
        with st.form("url_source"):
            url = st.text_input("Website URL")
            url_title = st.text_input("Source title (optional)")
            if st.form_submit_button("Add link source", type="primary"):
                if url.strip():
                    with st.spinner("Reading and processing link"):
                        call("POST", "/api/v1/sources/url", notebook_id=notebook_id,
                             source_title=url_title or None, source_url=url.strip())
                    st.rerun()
                st.warning("Enter a link first.")
    with tab_file:
        with st.form("file_source"):
            file = st.file_uploader("Upload PDF, DOCX, TXT or other supported file",
                                    type=["txt", "pdf", "docx", "pptx", "xlsx", "mp3", "wav", "m4a", "mp4"])
            file_title = st.text_input("Source title (optional)")
            if st.form_submit_button("Upload and process", type="primary"):
                if file is not None:
                    with st.spinner("Extracting and processing document"):
                        upload("/api/v1/sources/upload",
                               files={"file": (file.name, file.getvalue(), file.type or "application/octet-stream")},
                               data={"notebook_id": notebook_id, "source_title": file_title or ""})
                    st.rerun()
                st.warning("Choose a file first.")

    st.subheader("Sources in this notebook")
    sources = call("GET", f"/api/v1/sources/notebook/{notebook_id}")
    if not sources:
        st.caption("No sources yet.")
        return
    for source in sources:
        job = source["jobs"][0] if source["jobs"] else {}
        label = source["source_title"] or source["file_name"] or source["source_url"] or "Source"
        with st.expander(f"{label} - {source['source_type']} ({source['processing_status']})"):
            st.write(f"Status: {source['processing_status']} | Version: {source['source_version']}")
            if job.get("chunk_count") is not None:
                st.caption(f"{job['chunk_count']} chunks stored in {job.get('vector_database')} ({job.get('vector_collection')})")
            if job.get("error_message"):
                st.error(job["error_message"])
            if source["source_url"]:
                st.write(source["source_url"])
            if source["source_text"]:
                with st.expander("View extracted text"):
                    st.text_area("Text", source["source_text"], height=180, key=f"txt_{source['source_id']}")
            c1, c2 = st.columns(2)
            if c1.button("Reprocess", key=f"reproc_{source['source_id']}"):
                with st.spinner("Reprocessing (this can take a few minutes for large PDFs)"):
                    call("POST", f"/api/v1/sources/{source['source_id']}/reprocess", timeout=900)
                st.rerun()
            asking = f"ask_del_src_{source['source_id']}"
            if st.session_state.get(asking):
                st.warning(f'Remove "{label}"? This cannot be undone.')
                y, n = st.columns(2)
                if y.button("Yes, remove", key=f"yes_{source['source_id']}", type="primary"):
                    st.session_state.pop(asking, None)
                    call("DELETE", f"/api/v1/sources/{source['source_id']}")
                    st.rerun()
                if n.button("Cancel", key=f"no_{source['source_id']}"):
                    st.session_state.pop(asking, None)
                    st.rerun()
            elif c2.button("Delete", key=f"del_src_{source['source_id']}"):
                st.session_state[asking] = True
                st.rerun()
