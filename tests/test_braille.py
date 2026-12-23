from services.braille import braille


def test_letters_and_capitals():
    assert braille("Hello") == "⠠⠓⠑⠇⠇⠕"


def test_digits_use_number_sign():
    assert braille("Room 12") == "⠠⠗⠕⠕⠍ ⠼⠁⠃"


def test_zero_is_j():
    assert braille("0") == "⠼⠚"


def test_letter_sign_after_number():
    # a to j directly after a number need the letter sign
    assert braille("a1b2") == "⠁⠼⠁⠰⠃⠼⠃"


def test_decimal_keeps_number_run():
    assert braille("3.5") == "⠼⠉⠲⠑"


def test_punctuation_signs():
    assert braille("(note)") == "⠐⠣⠝⠕⠞⠑⠐⠜"
    assert braille("go/stop") == "⠛⠕⠸⠌⠎⠞⠕⠏"
    assert braille("a & b") == "⠁ ⠈⠯ ⠃"
    assert braille("$3") == "⠈⠎⠼⠉"


def test_quotes_open_and_close():
    assert braille('"hi"') == "⠦⠓⠊⠴"
