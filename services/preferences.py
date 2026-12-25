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
    "kb_focus": True, "kb_skip": True, "kb_shortcuts": False, "kb_nav": True,
    # Multilingual support
    "ui_lang": "English", "lang": "English", "translate": False, "script_font": True,
    # Visual comfort
    "dys_font": False, "spacing": False, "motion": False, "colourblind": False,
    # Display and learning
    "contrast": True, "large": True, "simple": False, "extra_time": True,
}

CHOICES = {"speed": ["Normal", "Slow"], "ui_lang": LANG_CHOICES, "lang": LANG_CHOICES}

CATEGORIES = [
    "Reading and listening",
    "Voice",
    "Screen reader",
    "Keyboard navigation",
    "Learning",
    "Multilingual support",
    "Visual comfort",
    "Display",
]

LABELS = {
    "auto_read": "Read lessons and questions aloud automatically",
    "captions": "Show transcripts",
    "live_transcript": "Show live transcript while speaking",
    "highlight": "Highlight the text being read aloud",
    "speed": "Speech speed",
    "voice": "Voice input (speak instead of typing)",
    "voice_commands": "Voice commands on or off",
    "voice_confirm": "Confirm each voice command before it runs",
    "hands_free": "Hands-free listening (no recording; Chrome or Edge)",
    "sr_hover": "Read hovered or focused controls aloud",
    "sr_describe": "Describe images and icons",
    "kb_focus": "Stronger focus outline",
    "kb_skip": "Skip-to-content link",
    "kb_shortcuts": "Keyboard shortcuts on or off",
    "kb_nav": "Keyboard arrow and Space navigation",
    "simple": "Simplified screens",
    "ui_lang": "Interface language",
    "lang": "Content language",
    "translate": "Lesson translation beside the original",
    "script_font": "Font for Devanagari and Kannada",
    "dys_font": "Dyslexia-friendly font",
    "spacing": "Extra line and letter spacing",
    "motion": "Reduce motion",
    "colourblind": "Colour-blind-friendly colours",
    "contrast": "High contrast colours",
    "large": "Large text",
    "extra_time": "No time limit on quizzes",
}

FEATURE_CATEGORIES = {
    "auto_read": "Reading and listening", "captions": "Reading and listening",
    "live_transcript": "Reading and listening", "highlight": "Reading and listening",
    "speed": "Reading and listening",
    "voice": "Voice", "voice_commands": "Voice", "voice_confirm": "Voice", "hands_free": "Voice",
    "sr_hover": "Screen reader", "sr_describe": "Screen reader",
    "kb_focus": "Keyboard navigation", "kb_skip": "Keyboard navigation",
    "kb_shortcuts": "Keyboard navigation", "kb_nav": "Keyboard navigation",
    "simple": "Learning", "extra_time": "Learning",
    "ui_lang": "Multilingual support", "lang": "Multilingual support",
    "translate": "Multilingual support", "script_font": "Multilingual support",
    "dys_font": "Visual comfort", "spacing": "Visual comfort",
    "motion": "Visual comfort", "colourblind": "Visual comfort",
    "contrast": "Display", "large": "Display",
}


def feature_catalog():
    """All accessibility options defined by this frontend, in display order."""
    items = []
    for name, default in DEFAULTS.items():
        items.append({
            "feature_name": name,
            "category": FEATURE_CATEGORIES[name],
            "description": LABELS[name],
            "type": "choice" if name in CHOICES else "boolean",
            "default": default,
            "choices": CHOICES.get(name),
        })
    return items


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
