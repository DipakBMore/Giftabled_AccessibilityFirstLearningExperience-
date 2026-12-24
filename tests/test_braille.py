from services.braille import braille, braille_pdf, text_to_braille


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


def test_simple_letter_mapping():
    assert text_to_braille("Hi, 12!") == "⠓⠊⠂ 12⠖"


def test_braille_pdf_generation():
    data = braille_pdf(braille("Hello students"))
    assert data.startswith(b"%PDF")
    assert len(data) > 1000
