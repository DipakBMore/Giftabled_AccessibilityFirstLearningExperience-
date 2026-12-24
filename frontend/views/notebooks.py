import streamlit as st
from frontend.api import call


def render():
    ss = st.session_state
    PAGES = ss.pages
    st.title("My notebooks")
    notebooks = call("GET", "/api/v1/notebooks")

    with st.container(border=True):
        st.subheader("Create a notebook")
        with st.form("new_notebook"):
            title = st.text_input("Notebook title")
            description = st.text_area("Description (optional)", height=80)
            visibility = st.selectbox("Visibility", ["private", "public"])
            if st.form_submit_button("Create notebook", type="primary"):
                if title.strip():
                    created = call("POST", "/api/v1/notebooks", notebook_title=title.strip(),
                                   description=description or None, visibility=visibility)
                    ss.selected_notebook = created["notebook_id"]
                    st.rerun()
                st.warning("Enter a title.")

    for nb in notebooks:
        with st.expander(f"{nb['notebook_title']} ({nb['visibility']}, {nb['status']})", expanded=False):
            st.write(nb["description"] or "")
            st.caption(f"Sources: {nb['source_count']}")
            c1, c2, c3 = st.columns(3)
            if c1.button("Teach", key=f"teach_{nb['notebook_id']}"):
                ss.selected_notebook = nb["notebook_id"]
                st.switch_page(PAGES["lesson"])
            if c2.button("Sources", key=f"src_{nb['notebook_id']}"):
                ss.selected_notebook = nb["notebook_id"]
                st.switch_page(PAGES["sources"])
            if nb["user_id"] == ss.get("user_id"):
                if c3.button("Delete", key=f"del_nb_{nb['notebook_id']}"):
                    call("DELETE", f"/api/v1/notebooks/{nb['notebook_id']}")
                    st.rerun()
