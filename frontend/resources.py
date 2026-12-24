"""My resources: the lessons the user has added, with a Remove option that needs a second click."""
import streamlit as st
from frontend.api import call


def resources_panel(page):
    """Lists the user's resources. `page` keeps widget keys unique on each page."""
    items = call("GET", "/lessons")
    st.subheader("My resources")
    if not items:
        st.caption("No resources yet. Add one from My Sources.")
        return
    for item in items:
        rid, title = item["id"], item["title"]
        with st.container(border=True):
            st.write(title)
            asking = f"{page}_asking_{rid}"
            if st.session_state.get(asking):
                st.warning(f'Remove "{title}"? This cannot be undone.')
                yes, no = st.columns(2)
                if yes.button("Yes, remove", key=f"{page}_yes_{rid}", type="primary"):
                    st.session_state.pop(asking, None)
                    call("DELETE", f"/lessons/{rid}")
                    st.rerun()
                if no.button("Cancel", key=f"{page}_no_{rid}"):
                    st.session_state.pop(asking, None)
                    st.rerun()
            elif st.button("Remove", key=f"{page}_remove_{rid}"):
                st.session_state[asking] = True
                st.rerun()
