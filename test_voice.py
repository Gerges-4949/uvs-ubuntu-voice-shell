"""
test_voice.py - checks that listen(), speak() and beep() work together.
You speak 3 times after the beep, and the system repeats what it heard.
"""
from stt import listen
from tts import beep, speak

speak("Voice test. Say something after the beep. Three times.")
for i in range(3):
    print(f"\nRound {i + 1}: speak after the beep...")
    beep()
    heard = listen()
    print("Heard:", repr(heard))
    if heard:
        speak("You said: " + heard)
    else:
        speak("I did not hear anything.")
print("\nDone.")
