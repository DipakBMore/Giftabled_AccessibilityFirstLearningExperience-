"""Accessibility preferences: the one place that lists every setting, its default and its allowed values.

Used by the backend (saving and checking) and the frontend (reading and applying).
"""

LANG_CHOICES = ["English", "हिन्दी", "ಕನ್ನಡ"]

DEFAULTS = {
    # Reading and listening
    "auto_read": False, "captions": True, "live_transcript": False, "highlight": False, "speed": "Normal",
    # Voice
    "voice": True, "voice_commands": False, "voice_confirm": True, "hands_free": False,
    # Screen reader
    "sr_hover": True, "sr_describe": True,
    # Keyboard navigation
    "kb_focus": True, "kb_skip": True, "kb_shortcuts": False,
    # Multilingual support
    "ui_lang": "English", "lang": "English", "translate": False, "script_font": True,
    # Visual comfort
    "dys_font": False, "spacing": False, "motion": False, "colourblind": False,
    # Display and learning
    "contrast": True, "large": True, "simple": False, "extra_time": True,
}

CHOICES = {"speed": ["Normal", "Slow"], "ui_lang": LANG_CHOICES, "lang": LANG_CHOICES}


def validate(data):
    """Return a complete, checked preferences dict. Missing keys take their defaults."""
    out = {}
    for key, default in DEFAULTS.items():
        value = data.get(key, default)
        if isinstance(default, bool):
            if not isinstance(value, bool):
                raise ValueError(f"{key} must be on or off")
        elif value not in CHOICES[key]:
            raise ValueError(f"{key} must be one of: {', '.join(CHOICES[key])}")
        out[key] = value
    return out
