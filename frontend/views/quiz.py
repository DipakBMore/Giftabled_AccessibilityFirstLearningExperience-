import streamlit as st
from frontend.api import call
from frontend.ui import pref, speak


def render():
    ss = st.session_state
    activities = call("GET", "/api/v1/activities")
    if not activities:
        st.title("Quizzes")
        st.info("No activities are available yet. Create one on the Activities page.")
        if st.button("Go to activities"):
            st.switch_page(ss.pages["activities"])
        return

    ids = [a["activity_id"] for a in activities]
    selected = ss.get("selected_activity") if ss.get("selected_activity") in ids else ids[0]
    activity = st.selectbox("Choose an activity", activities, format_func=lambda a: a["activity_title"],
                            index=ids.index(selected), key="quiz_activity")
    activity_id = activity["activity_id"]
    ss.selected_activity = activity_id
    details = call("GET", f"/api/v1/activities/{activity_id}")
    questions = details["questions"]
    st.title(details["activity_title"])
    st.caption(details.get("description") or "")
    st.caption(f"{details['activity_type'].title()} | {details['status']} | {details['visibility']}"
               + (" | No time limit for you." if pref("extra_time") else ""))

    attempt_key = f"attempt_{activity_id}"
    result_key = f"last_result_{activity_id}"
    if result_key in ss:
        result = ss.pop(result_key)
        st.success(f"Marks obtained: {result['obtained_marks']}")
        for resp in result["responses"]:
            question = next((q for q in questions if q["question_id"] == resp["question_id"]), None)
            label = question["question_text"] if question else "Question"
            st.write(f"**{label}** — {resp['marks_awarded']} mark(s)")
            if resp["feedback"]:
                st.caption(resp["feedback"])
        if st.button("Try again"):
            st.rerun()
        return

    if attempt_key not in ss:
        ss[attempt_key] = call("POST", f"/api/v1/activities/{activity_id}/attempts")["attempt_id"]

    responses = []
    for question in questions:
        qid = question["question_id"]
        if pref("auto_read"):
            speak(question["question_text"], "en", pref("speed") == "Slow")
        if question["question_type"] == "mcq":
            options = sorted(question["options"], key=lambda o: o.get("sequence_order") or 0)
            choice = st.radio(question["question_text"], options,
                              format_func=lambda o: o["option_text"], index=None, key=f"ans_{qid}")
            selected_ids = [choice["option_id"]] if choice else []
            responses.append({"question_id": qid, "selected_option_ids": selected_ids})
        else:
            answer = st.text_area(question["question_text"], key=f"ans_{qid}")
            responses.append({"question_id": qid, "answer_text": answer})

    if st.button("Submit answers", type="primary"):
        with st.spinner("Evaluating your answers"):
            result = call("POST", f"/api/v1/attempts/{ss[attempt_key]}/submit", responses=responses)
        ss[result_key] = result
        ss.pop(attempt_key, None)
        st.rerun()

    with st.expander("Previous attempts"):
        attempts = call("GET", f"/api/v1/activities/{activity_id}/attempts")
        if not attempts:
            st.caption("No previous attempts.")
        for attempt in attempts:
            st.write(f"Attempt {attempt['attempt_number']}: {attempt['attempt_status']} — {attempt['obtained_marks']}")
