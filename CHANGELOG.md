# Changelog

Each release is a Git tag (for example `v0.1.7`). Add new entries at the top under `## Unreleased` until a tag is made.

## Unreleased
- Lessons are split into pages: each page is one box with Back and Next. Text is split on paragraph and page breaks and the font size fits each box.
- Left and Right arrow keys switch focus between the menu and the display only. Up and Down still move between items.
- My resources list on the Lessons and My Sources pages, with Remove (asks to confirm before deleting).

## v0.1.8
- Screen reader settings "Read hovered or focused controls aloud" and "Describe images and icons" are on by default.
- Hover reading moved to its own page script (`frontend/voice_hover.py`). It speaks menus, buttons, links, fields and headings, and reads the current settings on each hover.
- Hands-free voice commands (new setting, Chrome or Edge): the browser listens continuously and runs page commands, with optional confirmation.
- Typed command box in the sidebar, which works when the microphone or speech step fails.
- Voice commands show the real error when speech-to-text fails.
- WAV recordings are decoded with the standard library, which avoids the audio library error seen on some installs.
- Speech is unlocked on the first click or key press, so spoken hints work in browsers that block speech until then.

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
