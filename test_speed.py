"""
test_speed.py - checks if the Vosk model is fast enough for real-time listening.
Each 0.25 second piece of audio must be processed in LESS than 0.25 seconds.
Run:  python3 test_speed.py 2>/dev/null
"""
import time

import pyaudio
from vosk import KaldiRecognizer, Model, SetLogLevel

from stt import CHUNK, MODEL_PATH, RATE

SetLogLevel(-1)

start = time.time()
model = Model(MODEL_PATH)
print(f"Model load time: {time.time() - start:.1f} seconds")

recognizer = KaldiRecognizer(model, RATE)
pa = pyaudio.PyAudio()
stream = pa.open(format=pyaudio.paInt16, channels=1, rate=RATE,
                 input=True, frames_per_buffer=CHUNK)

print("Keep talking for 5 seconds...")
times = []
overflows = 0
for _ in range(20):                      # 20 pieces = 5 seconds
    try:
        data = stream.read(CHUNK, exception_on_overflow=True)
    except OSError:                      # audio was lost
        overflows += 1
        continue
    t = time.time()
    recognizer.AcceptWaveform(data)
    times.append(time.time() - t)

stream.stop_stream()
stream.close()
pa.terminate()

limit = CHUNK / RATE
average = sum(times) / len(times)
print(f"Average processing time per piece: {average:.3f} s  (limit: {limit:.2f} s)")
print(f"Slowest piece: {max(times):.3f} s")
print(f"Lost audio pieces: {overflows} of 20")
print("RESULT:", "OK, the model is fast enough" if average < limit * 0.8 and overflows == 0
      else "TOO SLOW for this VM, audio is being lost")
