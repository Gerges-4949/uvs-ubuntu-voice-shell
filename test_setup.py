"""
test_setup.py - run inside Ubuntu to check that every piece works.
Usage:  python3 test_setup.py
Edit the paths below if your folders are different.
"""
import os
import json
import subprocess
import sys

BASE = os.path.expanduser("~/osproject")
VOSK_MODEL = f"{BASE}/models/vosk-model-small-en-us-0.15"
PIPER_BIN = f"{BASE}/models/piper/piper"
PIPER_VOICE = f"{BASE}/models/voices/en_US-lessac-medium.onnx"
OLLAMA_URL = "http://10.0.2.2:11434/api/generate"  # Windows host from VirtualBox NAT
OLLAMA_MODEL = "llama3.2:1b"


def title(t):
    print(f"\n=== {t} ===")


def test_imports():
    title("1. Python packages")
    for name in ["pyaudio", "vosk", "requests", "psutil", "tkinter"]:
        try:
            __import__(name)
            print(f"[OK]   {name}")
        except ImportError:
            print(f"[FAIL] {name}  -> install it (pip or apt)")


def test_piper():
    title("2. Piper (text to speech)")
    if not os.path.exists(PIPER_BIN):
        print(f"[FAIL] Piper not found at {PIPER_BIN}")
        return
    out = "/tmp/piper_test.wav"
    try:
        subprocess.run(
            [PIPER_BIN, "--model", PIPER_VOICE, "--output_file", out],
            input="Hello, the voice system is working.",
            text=True, check=True, capture_output=True,
        )
        subprocess.run(["aplay", out], check=True)
        print("[OK]   Piper created audio and aplay played it. Did you hear it?")
    except Exception as e:
        print(f"[FAIL] {e}")


def test_mic_and_vosk():
    title("3. Microphone + Vosk (speech to text)")
    try:
        import pyaudio
        from vosk import Model, KaldiRecognizer
    except ImportError:
        print("[FAIL] pyaudio or vosk is not installed")
        return
    if not os.path.isdir(VOSK_MODEL):
        print(f"[FAIL] Vosk model not found at {VOSK_MODEL}")
        return

    rec = KaldiRecognizer(Model(VOSK_MODEL), 16000)
    pa = pyaudio.PyAudio()
    stream = pa.open(format=pyaudio.paInt16, channels=1, rate=16000,
                     input=True, frames_per_buffer=4000)
    print("Speak now for 5 seconds (say: open the browser)...")
    for _ in range(int(16000 / 4000 * 5)):
        rec.AcceptWaveform(stream.read(4000, exception_on_overflow=False))
    stream.stop_stream()
    stream.close()
    pa.terminate()
    text = json.loads(rec.FinalResult()).get("text", "")
    print(f"I heard: '{text}'")
    print("[OK]" if text else "[FAIL] nothing heard - check VM audio input settings")


def test_ollama():
    title("4. Ollama (Llama 3.2 1B)")
    try:
        import requests
        r = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "prompt": "Say hello in one word.", "stream": False},
            timeout=120,
        )
        print("[OK]  ", r.json().get("response", "").strip())
    except Exception as e:
        print(f"[FAIL] {e}")
        print("Is Ollama running on Windows? If it still fails, see the notes.")


if __name__ == "__main__":
    tests = [test_imports, test_piper, test_mic_and_vosk, test_ollama]
    if len(sys.argv) > 1:  # e.g. python3 test_setup.py piper
        tests = [t for t in tests if sys.argv[1] in t.__name__]
    for t in tests:
        t()
