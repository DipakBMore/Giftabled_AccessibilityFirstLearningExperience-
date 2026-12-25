"""Turn text extracted from a document into readable paragraphs.

Extraction often joins a PDF's lines into one block. These rules restore the structure:
bullets (•) start their own line, numbered sections (1. 2. ...) start a new paragraph,
and the words in PARAGRAPH_STARTS begin a new paragraph after a sentence.
"""
import re

# Words that start a new paragraph when they follow the end of a sentence (for example "Impact").
PARAGRAPH_STARTS = ["Impact"]


def paragraphs(text):
    t = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    t = re.sub(r"[ \t]*•[ \t]*", "\n• ", t)                             # bullets on their own lines
    t = re.sub(r"(?<![\w.])(\d{1,2})\.\s+(?=[A-Z])", r"\n\n\1. ", t)   # numbered sections
    for word in PARAGRAPH_STARTS:
        t = re.sub(rf"(?<=[.!?])\s+(?={word}\b)", "\n\n", t)
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


BOX_CHARS = 6000  # the most text one box holds, at the smallest font size


def split_pages(text, limit=BOX_CHARS):
    """Split text into pages of at most `limit` characters. Paragraphs stay together where they fit."""
    units = []
    for para in (text or "").split("\n\n"):
        para = para.strip()
        if not para:
            continue
        if len(para) <= limit:
            units.append(para)
            continue
        buf = ""
        for sentence in re.split(r"(?<=[.!?])\s+", para):
            if len(sentence) > limit:
                # a sentence longer than a page is cut at spaces
                if buf:
                    units.append(buf)
                    buf = ""
                while len(sentence) > limit:
                    cut = sentence.rfind(" ", 0, limit)
                    cut = cut if cut > 0 else limit
                    units.append(sentence[:cut].strip())
                    sentence = sentence[cut:].strip()
                buf = sentence
            elif buf and len(buf) + 1 + len(sentence) > limit:
                units.append(buf)
                buf = sentence
            else:
                buf = (buf + " " + sentence).strip()
        if buf:
            units.append(buf)
    pages, current = [], ""
    for unit in units:
        if current and len(current) + 2 + len(unit) > limit:
            pages.append(current)
            current = unit
        else:
            current = (current + "\n\n" + unit) if current else unit
    if current:
        pages.append(current)
    return pages or [""]


def lesson_pages(text):
    """One entry per box. Each document page (marked by a form feed) starts a new box, so a
    one-page PDF gives one box. A page is split only when it is too long for one box."""
    pages = []
    for document_page in (text or "").split("\f"):
        pages.extend(split_pages(document_page, BOX_CHARS))
    return pages or [""]


def fit_font_px(text):
    """Font size in pixels that lets the text fit one box: longer pages get smaller text."""
    size = (800000 / max(len(text or ""), 1)) ** 0.5
    return int(max(13, min(22, size)))
