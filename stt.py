"""
UVS - Ubuntu Voice Shell
File     : stt.py  (Speech-to-Text)
Owner    : Student 2 - <name>
Function : listen() -> str
Uses     : pyaudio (microphone), vosk (recognition), json (built-in)

How it works:
    1. pyaudio reads small pieces of sound from the microphone.
    2. Vosk (offline) converts the sound to text.
    3. When the words stop changing for a moment (the user finished), the
       text is returned. A noisy microphone never gives true silence, so we
       cannot wait for Vosk to detect it by itself.
If nothing is heard, or the microphone fails, it returns an empty string.
"""
import array
import json
import math
import os
import time

import pyaudio
from vosk import KaldiRecognizer, Model, SetLogLevel

SetLogLevel(-1)  # hide Vosk's long log messages

BASE = os.path.expanduser("~/osproject")
MODEL_PATH = f"{BASE}/models/vosk-model-small-en-us-0.15"
RATE = 16000   # Vosk expects 16 kHz audio
CHUNK = 4000   # how much audio is read at a time (0.25 seconds)
SILENCE_SECONDS = 1.2   # stop when the recognized words did not change for this long

_model = None  # loaded once, because loading takes a moment


def _get_model():
    global _model
    if _model is None:
        _model = Model(MODEL_PATH)
    return _model


_get_model()  # load the model when the file is imported, not at the first listen()


def _rms_blocks(data, parts=4):
    """Loudness (0 to 1) of each part of a piece of audio. Used by the window's wave."""
    samples = array.array("h")
    samples.frombytes(data[: len(data) // 2 * 2])
    if not samples:
        return [0.0]
    size = max(1, len(samples) // parts)
    levels = []
    for i in range(0, len(samples), size):
        block = samples[i:i + size]
        levels.append(math.sqrt(sum(s * s for s in block) / len(block)) / 32768.0)
    return levels


def listen(max_seconds=8, on_level=None):
    """Listen to the microphone and return the recognized text ('' if nothing).

    on_level: optional function that receives the loudness of every piece of
    audio, so a window can draw a moving wave.
    """
    pa = None
    stream = None
    text = ""
    try:
        recognizer = KaldiRecognizer(_get_model(), RATE)
        pa = pyaudio.PyAudio()
        stream = pa.open(format=pyaudio.paInt16, channels=1, rate=RATE,
                         input=True, frames_per_buffer=CHUNK)
        end_time = time.time() + max_seconds
        last_partial = ""             # Vosk's running guess while the user speaks
        last_change = time.time()
        while time.time() < end_time:
            data = stream.read(CHUNK, exception_on_overflow=False)
            if on_level:
                try:
                    on_level(_rms_blocks(data))
                except Exception:
                    pass
            if recognizer.AcceptWaveform(data):  # True when a sentence is finished
                text = json.loads(recognizer.Result()).get("text", "")
                if text:
                    break
            else:
                partial = json.loads(recognizer.PartialResult()).get("partial", "")
                if partial != last_partial:
                    last_partial = partial
                    last_change = time.time()
                elif partial and time.time() - last_change > SILENCE_SECONDS:
                    break             # the words stopped changing: the user finished
        if not text:
            text = json.loads(recognizer.FinalResult()).get("text", "")
    except Exception as error:
        print(f"[stt] could not listen: {error}")
    finally:
        if stream:
            stream.stop_stream()
            stream.close()
        if pa:
            pa.terminate()
    return text.strip()


if __name__ == "__main__":
    print("Speak now...")
    start = time.time()
    heard = listen()
    print("I heard:", heard, f"({time.time() - start:.1f} s)")
