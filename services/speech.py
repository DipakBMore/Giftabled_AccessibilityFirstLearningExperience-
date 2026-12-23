import io, tempfile
from functools import lru_cache
from gtts import gTTS


def text_to_audio(text, lang="en", slow=False):
    buf = io.BytesIO()
    gTTS(text=text, lang=lang, slow=slow).write_to_fp(buf)
    return buf.getvalue()


@lru_cache(maxsize=1)
def whisper():
    from faster_whisper import WhisperModel
    return WhisperModel("base", device="cpu", compute_type="int8")


def transcribe(data, suffix=".wav"):
    with tempfile.TemporaryDirectory() as d:
        path = f"{d}/audio{suffix}"
        with open(path, "wb") as f:
            f.write(data)
        segments, _ = whisper().transcribe(path)
        return " ".join(s.text.strip() for s in segments)
