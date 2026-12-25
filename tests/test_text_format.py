from services.text_format import paragraphs


def test_bullets_start_their_own_line():
    out = paragraphs("Features: • Speech-to-text. • Text-to-speech.")
    assert out.splitlines() == ["Features:", "• Speech-to-text.", "• Text-to-speech."]


def test_numbered_sections_start_new_paragraphs():
    out = paragraphs("1. First part is here. 2. Second part is here.")
    assert out.split("\n\n") == ["1. First part is here.", "2. Second part is here."]


def test_impact_starts_a_paragraph():
    out = paragraphs("The plan is good. Impact Students will benefit.")
    assert out.split("\n\n") == ["The plan is good.", "Impact Students will benefit."]


def test_plain_text_is_unchanged_apart_from_spacing():
    assert paragraphs("A simple sentence.") == "A simple sentence."


def test_empty_input():
    assert paragraphs(None) == ""


from services.text_format import fit_font_px, lesson_pages, split_pages


def test_short_text_is_one_page():
    assert split_pages("A short lesson.") == ["A short lesson."]


def test_every_page_fits_the_limit():
    text = "\n\n".join(f"Paragraph {i}. " + "Words go here and there. " * 12 for i in range(20))
    pages = split_pages(text, limit=300)
    assert len(pages) > 1
    assert all(len(page) <= 300 for page in pages)


def test_no_words_are_lost():
    text = "One two three. " * 200 + "\n\n" + "Four five six. " * 100
    pages = split_pages(text, limit=250)
    assert " ".join(" ".join(pages).split()) == " ".join(text.split())


def test_one_very_long_sentence_is_cut_at_spaces():
    pages = split_pages("word " * 400, limit=100)
    assert all(len(page) <= 100 for page in pages)


def test_empty_text_gives_one_empty_page():
    assert split_pages("") == [""]


def test_one_document_page_is_one_box_even_when_long():
    assert len(lesson_pages("word " * 1000)) == 1


def test_each_document_page_is_its_own_box():
    assert lesson_pages("First page.\fSecond page.") == ["First page.", "Second page."]


def test_very_long_page_is_split_into_boxes():
    assert len(lesson_pages("Some words here. " * 1000)) > 1


def test_font_gets_smaller_for_longer_pages():
    assert fit_font_px("short") == 22
    assert fit_font_px("x" * 2500) < fit_font_px("x" * 500)
    assert fit_font_px("x" * 50000) == 13
