"""English Grade 1 (Unified English Braille) translator and PDF exporter.

Letters, digits and the common punctuation marks use the UEB signs. Characters without
a sign here are passed through unchanged.
"""

from io import BytesIO
from pathlib import Path

LETTERS = "⠁⠃⠉⠙⠑⠋⠛⠓⠊⠚⠅⠇⠍⠝⠕⠏⠟⠗⠎⠞⠥⠧⠺⠭⠽⠵"  # a to z
DIGIT_LETTERS = "jabcdefghi"  # digits 0 to 9 use the signs for j, a, b ... i
NUMBER_SIGN = "⠼"
LETTER_SIGN = "⠰"       # a to j directly after a number need this sign
CAPITAL_SIGN = "⠠"
MARKS = {
    ".": "⠲", ",": "⠂", "?": "⠦", "!": "⠖", ";": "⠆", ":": "⠒", "'": "⠄", "-": "⠤",
    "(": "⠐⠣", ")": "⠐⠜", "&": "⠈⠯", "/": "⠸⠌", "+": "⠬", "$": "⠈⠎", "@": "⠈⠁",
}
OPEN_QUOTE = "⠦"
CLOSE_QUOTE = "⠴"
DIGITS = "0123456789"


def braille(text):
    out = []
    number = False   # True while inside a run of digits
    prev = ""
    i = 0
    while i < len(text):
        c = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if c in DIGITS:
            if not number:
                out.append(NUMBER_SIGN)
            out.append(LETTERS[ord(DIGIT_LETTERS[int(c)]) - 97])
            number = True
        elif c in ".," and number and nxt in DIGITS:
            # decimal point or thousands comma inside a number keeps the number run going
            out.append(MARKS[c])
        else:
            low = c.lower()
            if "a" <= low <= "z":
                index = ord(low) - 97
                if number and index < 10:
                    out.append(LETTER_SIGN)
                if c != low:
                    out.append(CAPITAL_SIGN)
                out.append(LETTERS[index])
            elif c == '"':
                opening = prev == "" or prev.isspace() or prev in "([{"
                out.append(OPEN_QUOTE if opening else CLOSE_QUOTE)
            else:
                out.append(MARKS.get(c, c))
            number = False
        prev = c
        i += 1
    return "".join(out)


SIMPLE_MAP = {
    "a": "⠁", "b": "⠃", "c": "⠉", "d": "⠙", "e": "⠑", "f": "⠋", "g": "⠛", "h": "⠓",
    "i": "⠊", "j": "⠚", "k": "⠅", "l": "⠇", "m": "⠍", "n": "⠝", "o": "⠕", "p": "⠏",
    "q": "⠟", "r": "⠗", "s": "⠎", "t": "⠞", "u": "⠥", "v": "⠧", "w": "⠺", "x": "⠭",
    "y": "⠽", "z": "⠵",
    " ": " ", ".": "⠲", ",": "⠂", "?": "⠦", "!": "⠖", ";": "⠆", ":": "⠒", "-": "⠤",
    "'": "⠄", '"': "⠶", "/": "⠌", "\\": "\\",
}


def text_to_braille(text):
    """Simple Grade 1 letter/punctuation mapping (plain digits, no UEB number or capital signs)."""
    return "".join(SIMPLE_MAP.get(ch.lower(), ch) for ch in text)


_PDF_FONT_NAME = "LearnAbleBraille"
_PDF_FONT: str | None = None


def _braille_font() -> str:
    global _PDF_FONT
    if _PDF_FONT:
        return _PDF_FONT
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    root = Path(__file__).resolve().parents[1]
    candidates = [
        root / "fonts" / "DejaVuSans.ttf",
        root / "fonts" / "DejaVuSansMono.ttf",
        Path(r"C:\Windows\Fonts\seguisym.ttf"),
        Path(r"C:\Windows\Fonts\CascadiaCode.ttf"),
        Path(r"C:\Windows\Fonts\CascadiaMono.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
        Path("/Library/Fonts/DejaVuSans.ttf"),
    ]
    for path in candidates:
        if not path.is_file():
            continue
        try:
            font = TTFont(_PDF_FONT_NAME, str(path))
            if font.face.charToGlyph.get(0x2801, 0) > 0:
                pdfmetrics.registerFont(font)
                _PDF_FONT = _PDF_FONT_NAME
                return _PDF_FONT
        except Exception:
            continue
    _PDF_FONT = "Helvetica"
    return _PDF_FONT


def braille_pdf(text, title="braille") -> bytes:
    """Render braille text into an A4 PDF with word-wrapped lines and page breaks."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    _, height = A4
    font = _braille_font()
    pdf.setFont(font, 14)
    x, y = 40, height - 60
    lines = []
    line = ""
    for ch in text:
        if len(line) >= 90:
            lines.append(line)
            line = ""
        line += ch
    if line:
        lines.append(line)
    for ln in lines:
        pdf.drawString(x, y, ln)
        y -= 18
        if y < 60:
            pdf.showPage()
            pdf.setFont(font, 14)
            y = height - 60
    pdf.save()
    return buffer.getvalue()
