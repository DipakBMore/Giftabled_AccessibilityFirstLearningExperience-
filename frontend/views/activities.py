import streamlit as st
from frontend.api import call


def render():
    ss = st.session_state
    st.title("Activities")
    notebooks = call("GET", "/api/v1/notebooks")
    mine_notebooks = [n for n in notebooks if n["user_id"] == ss.get("user_id")]
    activities = [a for a in call("GET", "/api/v1/activities") if a["user_id"] == ss.get("user_id")]

    with st.container(border=True):
        st.subheader("Create an assignment or assessment")
        with st.form("new_activity"):
            title = st.text_input("Title")
            description = st.text_area("Description (optional)", height=80)
            activity_type = st.selectbox("Type", ["assignment", "assessment"])
            visibility = st.selectbox("Visibility", ["private", "public"])
            notebook_options = [None] + [n["notebook_id"] for n in mine_notebooks]
            notebook_id = st.selectbox("Link to a notebook (optional)", notebook_options,
                                       format_func=lambda x: "Standalone" if x is None else
                                       next(n["notebook_title"] for n in mine_notebooks if n["notebook_id"] == x))
            if st.form_submit_button("Create", type="primary"):
                if title.strip():
                    call("POST", "/api/v1/activities", activity_title=title.strip(),
                         description=description or None, activity_type=activity_type,
                         visibility=visibility, notebook_id=notebook_id)
                    st.rerun()
                st.warning("Enter a title.")

    if not activities:
        st.caption("You have not created any activities yet.")
        return

    activity = st.selectbox("Your activities", activities, format_func=lambda a: f"{a['activity_title']} ({a['status']})",
                            key="manage_activity")
    activity_id = activity["activity_id"]
    details = call("GET", f"/api/v1/activities/{activity_id}")
    c1, c2 = st.columns(2)
    if c1.button("Publish" if details["status"] != "published" else "Published",
                 disabled=details["status"] == "published"):
        call("POST", f"/api/v1/activities/{activity_id}/publish")
        st.rerun()
    if c2.button("Archive", disabled=details["status"] == "archived"):
        call("POST", f"/api/v1/activities/{activity_id}/archive")
        st.rerun()

    with st.container(border=True):
        st.subheader("Add a question")
        with st.form("new_question"):
            qtext = st.text_area("Question")
            qtype = st.selectbox("Question type", ["mcq", "descriptive"])
            marks = st.number_input("Marks", min_value=0.0, value=1.0, step=0.5)
            expected = st.text_area("Expected answer (optional, descriptive)", height=60)
            explanation = st.text_area("Explanation (optional)", height=60)
            if st.form_submit_button("Add question", type="primary"):
                if qtext.strip():
                    question = call("POST", f"/api/v1/activities/{activity_id}/questions",
                                    question_text=qtext.strip(), question_type=qtype, marks=marks,
                                    expected_answer=expected or None, explanation=explanation or None)
                    if qtype == "mcq":
                        st.session_state.mcq_question_id = question["question_id"]
                    st.rerun()
                st.warning("Enter question text.")

    qid = st.session_state.get("mcq_question_id") or next(
        (q["question_id"] for q in details["questions"] if q["question_type"] == "mcq"), None
    )
    if qid:
        with st.container(border=True):
            st.subheader("MCQ options")
            with st.form("new_option"):
                opt_text = st.text_input("Option text")
                correct = st.checkbox("Correct answer")
                if st.form_submit_button("Add option", type="primary"):
                    if opt_text.strip():
                        call("POST", f"/api/v1/questions/{qid}/options", option_text=opt_text.strip(),
                             is_correct=correct)
                        st.rerun()
                    st.warning("Enter option text.")

    st.subheader(f"Questions ({len(details['questions'])})")
    for q in details["questions"]:
        with st.expander(q["question_text"]):
            st.caption(f"{q['question_type']} | {q['marks']} mark(s)")
            for opt in q["options"]:
                st.write(("✓ " if opt["is_correct"] else "• ") + opt["option_text"])
            if st.button("Delete question", key=f"del_q_{q['question_id']}"):
                call("DELETE", f"/api/v1/questions/{q['question_id']}")
                st.rerun()
