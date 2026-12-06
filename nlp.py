import json
import os
import re
import time

import requests

from contract import INTENTS


OLLAMA_URL = os.environ.get("UVS_OLLAMA_URL", "http://10.0.2.2:11434/api/generate")
MODEL = "llama3.2:1b"                               # change this line to switch model
TIMEOUT = 15                                        # seconds to wait for one answer

stats = {"fallback": 0, "rescued": 0}   # counters, used by test_nlp.py
DOWN_SECONDS = 60                       # after a failure, skip the model for this long
_state = {"down_until": 0.0}

# <<TEXT>> is replaced by the sentence. The examples teach the model the format.
PROMPT = """You convert one sentence into JSON for a voice assistant on Linux.
The sentence comes from speech recognition, so it may contain wrong words.

Reply with JSON only, using exactly these intents:
LIST_FILES, CREATE_FILE (name), CREATE_FOLDER (name), RENAME_FILE (name, new_name),
DELETE_FILE (name), OPEN_FILE (name), OPEN_APPLICATION (name), CLOSE_APPLICATION (name),
SHOW_PROCESSES, SHOW_CPU, SHOW_RAM, SHOW_DISK, SHOW_STATS, UNKNOWN.

Rules:
- Apps are: firefox, text editor, calculator. "browser" means firefox.
- Opening a file (the sentence says "file") is OPEN_FILE. Opening firefox, the text editor or the calculator is OPEN_APPLICATION.
- Files and folders are things stored in a folder. Programs and processes are software that is running (SHOW_PROCESSES).
- Memory and RAM mean SHOW_RAM. Disk, storage and space mean SHOW_DISK.
- Use SHOW_STATS only when the sentence says stats, status, overview or asks how the computer is doing (CPU, memory and disk together).
- Questions about disk, storage, space or the drive are always SHOW_DISK.
- Delete, remove and get rid of all mean DELETE_FILE.
- Only use a file or app name that the user really said. Never invent a name.
- If the sentence is not one of these commands, or a needed name is missing, reply {"intent": "UNKNOWN"}.

Examples:
"show me my files" -> {"intent": "LIST_FILES"}
"please create a new file called notes" -> {"intent": "CREATE_FILE", "name": "notes.txt"}
"make a folder called homework" -> {"intent": "CREATE_FOLDER", "name": "homework"}
"rename notes to old" -> {"intent": "RENAME_FILE", "name": "notes.txt", "new_name": "old.txt"}
"delete the file notes" -> {"intent": "DELETE_FILE", "name": "notes.txt"}
"open the browser" -> {"intent": "OPEN_APPLICATION", "name": "firefox"}
"start the calculator" -> {"intent": "OPEN_APPLICATION", "name": "calculator"}
"open the file memo" -> {"intent": "OPEN_FILE", "name": "memo.txt"}
"close the calculator" -> {"intent": "CLOSE_APPLICATION", "name": "calculator"}
"what is running right now" -> {"intent": "SHOW_PROCESSES"}
"list the running programs" -> {"intent": "SHOW_PROCESSES"}
"how much cpu is being used" -> {"intent": "SHOW_CPU"}
"how much memory is left" -> {"intent": "SHOW_RAM"}
"how much disk space is free" -> {"intent": "SHOW_DISK"}
"give me the system stats" -> {"intent": "SHOW_STATS"}
"how much free space is on the drive" -> {"intent": "SHOW_DISK"}
"what is the weather like" -> {"intent": "UNKNOWN"}
"what is the date today" -> {"intent": "UNKNOWN"}
"turn off the computer" -> {"intent": "UNKNOWN"}
"restart the system" -> {"intent": "UNKNOWN"}

Sentence: "<<TEXT>>"
JSON:"""

# Mistakes that the speech recognizer makes, measured in our own tests.
# They are corrected in code BEFORE the sentence goes to the model.
SPEECH_FIXES = {
    "could eat": "create", "can eat": "create",
    "police": "please", "annual": "a new",
    "fire": "file", "fight": "file", "five": "file", "fired": "file",
    "cp you": "cpu", "ran": "ram", "clause": "close", "cause": "close",
}
_FIX_PATTERN = re.compile(r"\b(" + "|".join(SPEECH_FIXES) + r")\b", re.IGNORECASE)

# Words that are never a real file name ("delete all my files" must not delete "all").
NOT_A_NAME = {"all", "everything", "file", "files", "folder", "folders", "it", "this", "that", "them",
              "or", "and", "the", "a", "an", "to", "of", "my"}

# Other words a user may say for an app (used to check the model's answer).
APP_WORDS = {"firefox": ("browser",), "text editor": ("editor",)}
KNOWN_APPS = {"firefox", "browser", "text editor", "editor", "calculator"}


# "please" at the start of a sentence is often heard as one of these.
_LEADING_PATTERN = re.compile(r"^(these|the least|the police)\b", re.IGNORECASE)


def _fix_speech(text):
    """Replace known recognition mistakes (whole words only) with the right word."""
    text = _LEADING_PATTERN.sub("please", text)
    return _FIX_PATTERN.sub(lambda match: SPEECH_FIXES[match.group(1).lower()], text)


def _unknown():
    return {"intent": "UNKNOWN"}


def _ask_model(text):
    """Send the sentence to Ollama and return the model's raw answer (a string)."""
    reply = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": PROMPT.replace("<<TEXT>>", text),
            "stream": False,
            "format": "json",              # the model must answer with valid JSON
            "options": {"temperature": 0, "num_predict": 60},  # same answer every time; stop after 60 tokens
            "keep_alive": "30m",           # keep the model loaded in memory
        },
        timeout=TIMEOUT,
    )
    reply.raise_for_status()
    return reply.json()["response"]


def _grounded(intent, text):
    """True if every name in the intent really appears in the sentence."""
    text = text.lower()
    for field in ("name", "new_name"):
        if field not in intent:
            continue
        value = intent[field]
        if value.rsplit(".", 1)[0] in NOT_A_NAME:
            return False
        if intent["intent"] in ("OPEN_APPLICATION", "CLOSE_APPLICATION"):
            words = (value,) + APP_WORDS.get(value, ())
        else:
            words = (value.rsplit(".", 1)[0],)      # file name without extension
        if not any(re.search(r"\b" + re.escape(word) + r"\b", text) for word in words):
            return False                    # whole words only: "a" must not match "rename"
    return True


# The sentence must contain a word that supports the intent. A model that
# invents a command from random text (for example "python3 main.py") is refused.
SUPPORT_WORDS = {
    "CREATE_FILE": ("create", "make", "new", "add"),
    "CREATE_FOLDER": ("create", "make", "new", "add"),
    "DELETE_FILE": ("delete", "remove", "erase", "rid", "trash"),
    "RENAME_FILE": ("rename", "change", "call"),
    "OPEN_FILE": ("open", "launch", "start", "edit", "read", "view"),
    "OPEN_APPLICATION": ("open", "launch", "start", "run"),
    "CLOSE_APPLICATION": ("close", "quit", "exit", "stop", "kill", "shut"),
    "SHOW_STATS": ("stats", "status", "overview", "summary", "doing"),
}


def _supported(name, text):
    """True if the sentence contains a word that supports this intent."""
    words = SUPPORT_WORDS.get(name)
    return words is None or any(word in text.lower() for word in words)


def _clean(raw, text=""):
    """Turn the model's raw answer into a valid intent dict, or UNKNOWN."""
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return _unknown()
    if not isinstance(data, dict):
        return _unknown()

    name = str(data.get("intent") or "").strip().upper()
    if name not in INTENTS:                 # invented intent -> refuse
        return _unknown()

    intent = {"intent": name}
    for field in INTENTS[name]:             # every needed field must be present
        value = str(data.get(field) or "").strip().lower()
        if not value:
            return _unknown()
        intent[field] = value

    if name in ("OPEN_APPLICATION", "OPEN_FILE"):     # file or app? decided by the words
        if _has(text.lower(), "file", "files"):
            name = "OPEN_FILE"
        elif intent["name"] in KNOWN_APPS:
            name = "OPEN_APPLICATION"
        intent["intent"] = name

    if not _grounded(intent, text):         # the model invented a name -> refuse
        return _unknown()
    if not _supported(name, text):          # nothing in the sentence asks for this -> refuse
        return _unknown()

    # File names: add .txt when the user did not say an extension.
    said_folder = re.search(r"\b(folder|folders|directory)\b", text.lower())
    if name == "CREATE_FILE" and "." not in intent["name"]:
        intent["name"] += ".txt"
    if name == "DELETE_FILE":
        if said_folder and intent["name"].endswith(".txt"):
            intent["name"] = intent["name"][:-4]   # "delete the folder x": x is not a .txt file
        elif not said_folder and "." not in intent["name"]:
            intent["name"] += ".txt"
    if name in ("RENAME_FILE", "OPEN_FILE"):    # files_apps.py finds the real file and extension
        for field in ("name", "new_name"):
            if field in intent and intent[field].endswith(".txt"):
                intent[field] = intent[field][:-4]
    return intent


def _has(text, *words):
    """True if one of the words appears as a whole word."""
    return re.search(r"\b(" + "|".join(words) + r")\b", text) is not None


def _resource_count(text):
    """How many of CPU, memory and disk the sentence asks about."""
    t = text.lower()
    groups = [("cpu", "processor"), ("ram", "memory"), ("disk", "storage", "drive", "space")]
    return sum(1 for group in groups if _has(t, *group))


def _keyword_fallback(text):
    """Keyword rules. SAFE commands only: information, listing files, opening apps.
    They never create, delete, rename or close anything."""
    t = text.lower()
    if _has(t, "create", "delete", "remove", "rename", "make", "close"):
        return _unknown()
    if _has(t, "stats", "status", "overview") or _resource_count(t) >= 2:
        return {"intent": "SHOW_STATS"}
    if _has(t, "cpu", "processor"):
        return {"intent": "SHOW_CPU"}
    if _has(t, "memory", "ram"):
        return {"intent": "SHOW_RAM"}
    if _has(t, "disk", "storage", "drive", "space"):
        return {"intent": "SHOW_DISK"}
    if _has(t, "running", "process", "processes"):
        return {"intent": "SHOW_PROCESSES"}
    if _has(t, "files"):
        return {"intent": "LIST_FILES"}
    if _has(t, "open", "launch", "start"):
        for app in ("firefox", "browser", "calculator", "text editor", "editor"):
            if _has(t, app):
                return {"intent": "OPEN_APPLICATION", "name": app}
    return _unknown()


def understand(text):
    """Return an intent dict for the sentence. Always returns a valid dict."""
    if not text or not text.strip():
        return _unknown()
    text = _fix_speech(text.strip())

    raw = None
    if time.time() >= _state["down_until"]:  # while the model is known to be down, skip it
        for attempt in (1, 2):              # one retry if the server is slow
            try:
                raw = _ask_model(text)
                break
            except (requests.exceptions.RequestException, KeyError, ValueError) as error:
                print(f"[nlp] model did not answer (try {attempt}): {error}")
        if raw is None:
            _state["down_until"] = time.time() + DOWN_SECONDS
            print(f"[nlp] model is down: keyword rules only for the next {DOWN_SECONDS} s")
    if raw is None:                         # Ollama did not answer at all
        stats["fallback"] += 1
        return _keyword_fallback(text)

    intent = _clean(raw, text)
    if intent["intent"] in ("SHOW_CPU", "SHOW_RAM", "SHOW_DISK") and _resource_count(text) >= 2:
        return {"intent": "SHOW_STATS"}      # several resources asked at once
    if intent["intent"] == "UNKNOWN":       # one safe second chance for the keyword rules
        rescued = _keyword_fallback(text)
        if rescued["intent"] != "UNKNOWN":
            stats["rescued"] += 1
            return rescued
    return intent


if __name__ == "__main__":
    for sentence in ["please create a new file called notes", "open the browser"]:
        print(sentence, "->", understand(sentence))
