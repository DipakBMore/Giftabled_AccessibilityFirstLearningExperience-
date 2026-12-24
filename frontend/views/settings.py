import streamlit as st
from frontend.api import call, load_features


def render():
    st.title("Accessibility settings")
    st.write("Every option can be switched on or off independently. Choose what you need, then save.")
    features = st.session_state.get("features") or load_features()
    current = call("GET", "/api/v1/accessibility/preferences")

    categories = {}
    for feature in features:
        categories.setdefault(feature["category"] or "Other", []).append(feature)

    columns = st.columns(3)
    values = {}
    for index, (category, items) in enumerate(categories.items()):
        with columns[index % 3]:
            with st.container(border=True):
                st.subheader(category)
                for feature in items:
                    name = feature["feature_name"]
                    label = feature["description"] or name
                    value = current.get(name, feature.get("default"))
                    if feature.get("type") == "choice":
                        choices = feature.get("choices") or []
                        selected = value if value in choices else feature.get("default")
                        values[name] = st.selectbox(
                            label, choices, index=choices.index(selected) if selected in choices else 0,
                            key=f"feature_{name}",
                        )
                    else:
                        values[name] = st.checkbox(
                            label, value=bool(value), key=f"feature_{name}",
                            help=f"Setting: {name}",
                        )
    if st.button("Save settings", type="primary"):
        st.session_state.prefs = call("PUT", "/api/v1/accessibility/preferences", **values)
        st.rerun()
