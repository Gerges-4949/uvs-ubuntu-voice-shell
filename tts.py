"""
UVS - Ubuntu Voice Shell
File     : tts.py  (Text-to-Speech)
Owner    : Student 5 - <name>
Functions: speak(text) -> None,  beep() -> None
Uses     : Piper (program), aplay (system tool), subprocess, wave (built-in)

How it works:
    1. Piper turns the text into a .wav audio file.
    2. aplay plays the file through the speakers (ALSA).
The function waits until the sound finishes, so the microphone
does not record the system's own voice.
beep() plays a short tone that tells the user "I am listening now".
"""
import math
import os
import struct
import subprocess
import wave

BASE = os.path.expanduser("~/osproject")
PIPER_BIN = f"{BASE}/models/piper/piper"
PIPER_VOICE = f"{BASE}/models/voices/en_US-lessac-medium.onnx"
WAV_FILE = "/tmp/uvs_reply.wav"
BEEP_FILE = "/tmp/uvs_beep.wav"


def speak(text, on_start=None):
    """Say the text out loud. Does nothing if the text is empty.

    on_start: optional function called with the path of the audio file just
    before it is played, so a window can draw the voice as a moving wave.
    """
    if not text or not text.strip():
        return
    try:
        # Step 1: text -> audio file (text is sent to Piper's input, never to a shell)
        subprocess.run(
            [PIPER_BIN, "--model", PIPER_VOICE, "--output_file", WAV_FILE],
            input=text, text=True, check=True, capture_output=True,
        )
        if on_start:
            try:
                on_start(WAV_FILE)
            except Exception:
                pass
        # Step 2: play the audio file
        subprocess.run(["aplay", "-q", WAV_FILE], check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"[tts] could not speak: {error}")


def beep():
    """Play a short beep: the signal that the system is now listening."""
    try:
        if not os.path.exists(BEEP_FILE):
            rate = 22050
            with wave.open(BEEP_FILE, "w") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(b"".join(
                    struct.pack("<h", int(12000 * math.sin(2 * math.pi * 880 * i / rate)))
                    for i in range(int(rate * 0.2))
                ))
        subprocess.run(["aplay", "-q", BEEP_FILE], check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"[tts] could not beep: {error}")


if __name__ == "__main__":
    speak("Hello, I am the Ubuntu Voice Shell.")
    beep()
