# Changelog

Each release is a Git tag (for example `v0.1.7`). Add new entries at the top under `## Unreleased` until a tag is made.

## v0.1.7
- Accessibility settings grouped into labelled boxes (Reading and listening, Voice, Screen reader, Keyboard navigation, Learning, Multilingual support, Visual comfort, Display).
- Live transcript and word highlighting while text is read aloud.
- Screen reader helpers: hover and focus reading, image descriptions, skip link.
- Keyboard shortcuts (Alt+H/L/Q/B/S/T).
- Voice commands with optional confirmation before running.
- Settings validated on the server (422 for bad values).

## v0.1.6
- Braille (UEB Grade 1) rewritten: digits, letter sign, capitals, punctuation and quotes.

## v0.1.5
- Quiz answer no longer always in the first position.
- Non-JSON API responses shown as an error instead of crashing.

## v0.1.4
- Black, yellow and white theme is the default.
- Session tokens stored hashed in a separate `auth_sessions` table; sessions expire after 7 days.

## v0.1.3
- Logout ends only the current session.

## v0.1.2
- First LearnAble code base: Streamlit frontend, FastAPI backend, SQLite default with PostgreSQL option.
