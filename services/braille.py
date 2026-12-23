"""English Grade 1 (Unified English Braille) translator.

Letters, digits and the common punctuation marks use the UEB signs. Characters without
a sign here are passed through unchanged.
"""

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
