"""Turn a transcribed voice command into a page of the app."""

# (page key used in the frontend, label, words that trigger it)
COMMANDS = [
    ("home", "Home", ["home"]),
    ("notebooks", "Notebooks", ["notebook"]),
    ("lesson", "Lessons", ["lesson"]),
    ("sources", "My Sources", ["source"]),
    ("activities", "Activities", ["activit"]),
    ("quiz", "Quizzes", ["quiz"]),
    ("braille", "Braille", ["braille"]),
    ("settings", "Settings", ["setting"]),
]


def match_command(heard):
    """Return (page key, label) for the first matching command, or None."""
    text = (heard or "").lower()
    for key, label, words in COMMANDS:
        if any(word in text for word in words):
            return key, label
    return None
