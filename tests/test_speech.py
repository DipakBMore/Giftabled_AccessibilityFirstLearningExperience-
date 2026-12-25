import io
import math
import struct
import wave

from services.speech import wav_to_16k


def make_wav(rate, seconds=1.0, channels=1):
    frames = int(rate * seconds)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        sample = struct.pack("<h", 8000)
        w.writeframes(sample * frames * channels)
    return buf.getvalue()


def test_wav_is_resampled_to_16k_mono():
    samples = wav_to_16k(make_wav(44100, seconds=2.0, channels=2))
    assert samples.dtype.name == "float32"
    assert abs(len(samples) - 32000) <= 1
    assert math.isclose(float(samples[0]), 8000 / 32768, rel_tol=1e-3)


def test_16k_wav_keeps_its_length():
    assert len(wav_to_16k(make_wav(16000, seconds=0.5))) == 8000
