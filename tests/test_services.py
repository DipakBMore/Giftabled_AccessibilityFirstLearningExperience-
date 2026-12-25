from services.preferences import DEFAULTS, validate
from services.voice_commands import match_command
import pytest


def test_validate_fills_missing_settings_with_defaults():
    assert validate({}) == DEFAULTS


def test_validate_rejects_wrong_type():
    with pytest.raises(ValueError):
        validate({"highlight": "yes"})


def test_validate_rejects_unknown_choice():
    with pytest.raises(ValueError):
        validate({"speed": "Fast"})


def test_voice_command_matches_page():
    assert match_command("go to the lessons page") == ("lesson", "Lessons")
    assert match_command("open quizzes") == ("quiz", "Quizzes")


def test_voice_command_no_match():
    assert match_command("hello there") is None
    assert match_command("") is None


def test_screen_reader_settings_on_by_default():
    assert DEFAULTS["sr_hover"] is True
    assert DEFAULTS["sr_describe"] is True
