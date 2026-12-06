"""
test_accuracy.py - repeats one phrase several times and scores what Vosk heard.
Use it to compare models fairly (same phrase, same number of rounds).

Usage:  python3 test_accuracy.py "create new file" 10 2>/dev/null
"""
import difflib
import os
import sys

from stt import MODEL_PATH, listen
from tts import beep

phrase = sys.argv[1] if len(sys.argv) > 1 else "create new file"
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 10

print("Model :", os.path.basename(MODEL_PATH))
print("Phrase:", repr(phrase), "-", rounds, "rounds\n")

exact = 0
total = 0.0
for i in range(1, rounds + 1):
    print(f"Round {i}: speak after the beep...")
    beep()
    heard = listen()
    score = difflib.SequenceMatcher(None, phrase.lower(), heard.lower()).ratio()
    if heard.lower() == phrase.lower():
        exact += 1
    total += score
    print(f"   heard: {heard!r}   similarity: {score:.0%}")

print(f"\nExact matches     : {exact}/{rounds}")
print(f"Average similarity: {total / rounds:.0%}")
