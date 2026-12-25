import io, tempfile, wave
from functools import lru_cache

import numpy as np
from gtts import gTTS


def text_to_audio(text, lang="en", slow=False):
    buf = io.BytesIO()
    gTTS(text=text, lang=lang, slow=slow).write_to_fp(buf)
    return buf.getvalue()


@lru_cache(maxsize=1)
def whisper():
    from faster_whisper import WhisperModel
    return WhisperModel("base", device="cpu", compute_type="int8")


def wav_to_16k(data):
    """Decode a WAV file with the standard library and return 16 kHz mono float32 samples."""
    with wave.open(io.BytesIO(data), "rb") as w:
        rate, channels, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width == 2:
        x = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif width == 1:
        x = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif width == 4:
        x = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    else:
        raise ValueError(f"unsupported WAV sample width: {width}")
    if channels > 1:
        x = x.reshape(-1, channels).mean(axis=1)
    if rate != 16000 and len(x):
        n = int(len(x) * 16000 / rate)
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
    return x.astype(np.float32)


def transcribe(data, suffix=".wav"):
    # WAV from the browser is decoded here, so the audio library that failed is not used.
    if data[:4] == b"RIFF":
        audio = wav_to_16k(data)
    else:
        with tempfile.TemporaryDirectory() as d:
            path = f"{d}/audio{suffix}"
            with open(path, "wb") as f:
                f.write(data)
            audio = path
    segments, _ = whisper().transcribe(audio)
    return " ".join(s.text.strip() for s in segments)
