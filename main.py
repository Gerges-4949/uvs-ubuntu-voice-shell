import sys

from executor import execute
from nlp import understand
from tts import beep, speak

EXIT_PHRASES = ("goodbye", "exit", "quit", "stop listening")


def wants_exit(sentence):
    text = sentence.lower()
    return any(phrase in text for phrase in EXIT_PHRASES)


def process_sentence(sentence, confirm=None):
    """One sentence through understand -> execute. Returns (intent, reply).
    The GUI can call this function too."""
    intent = understand(sentence)
    reply = execute(intent, confirm)
    return intent, reply


def _ask(prompt):
    """Show a prompt on the normal output and read one line from the keyboard."""
    print(prompt, end="", flush=True)
    return input().strip()


def _typed_confirm(question):
    """Yes/no question answered on the keyboard (text mode)."""
    return _ask(f"{question} (y/n): ").lower().startswith("y")


def run(text_mode=False):
    if not text_mode:
        from stt import listen      # loads the speech model, takes a moment

    print("UVS - Ubuntu Voice Shell. Say 'goodbye' to stop." if not text_mode
          else "UVS - Ubuntu Voice Shell (text mode). Type 'goodbye' to stop.")
    speak("Ready.")

    while True:
        try:
            if text_mode:
                sentence = _ask("\nYou: ")
            else:
                beep()
                print("\nListening...")
                sentence = listen()
        except (EOFError, KeyboardInterrupt):
            break

        if not sentence:            # nothing heard: listen again
            continue
        print("Heard :", sentence)
        if wants_exit(sentence):
            break

        try:
            intent, reply = process_sentence(
                sentence, _typed_confirm if text_mode else None)
        except Exception as error:  # nothing may ever crash the loop
            print("[main] error:", error)
            intent, reply = None, "Something went wrong."

        print("Intent:", intent)
        print("Reply :", reply)
        speak(reply)

    print("Goodbye.")
    speak("Goodbye.")


if __name__ == "__main__":
    run(text_mode="--text" in sys.argv)
