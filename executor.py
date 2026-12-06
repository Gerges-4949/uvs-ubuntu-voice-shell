import psutil

import files_apps as fa
from contract import INTENTS

# operations need "yes" before run.
DANGEROUS = {"DELETE_FILE", "CLOSE_APPLICATION"}

YES_WORDS = {"yes", "yeah", "yep", "sure", "confirm", "okay", "ok"}
NO_WORDS = {"no", "nope", "cancel", "stop"}

NOT_UNDERSTOOD = "Sorry, I did not understand that."


#  validation
def _is_valid(intent):
    """True if intent is a dict with a known name and all the fields it needs."""
    if not isinstance(intent, dict):
        return False
    name = intent.get("intent")
    if name not in INTENTS:
        return False
    return all(intent.get(field) for field in INTENTS[name])


#  confirmation
def _question(intent):
    what = "delete" if intent["intent"] == "DELETE_FILE" else "close"
    return f"Are you sure you want to {what} {intent['name']}? Say yes or no."


def _ask_by_voice(question):
    """Ask the question out loud and listen for yes or no. Returns True or False."""
    # Imported here so the rest of this file can be tested without a microphone.
    from stt import listen
    from tts import beep, speak

    for _ in range(2):                    # two tries
        speak(question)
        beep()
        words = listen(max_seconds=5).lower().split()
        if any(word in NO_WORDS for word in words):     # "no" is checked first
            return False
        if any(word in YES_WORDS for word in words):
            return True
    return False                          


#  system information
def _cpu():
    return f"CPU usage is {psutil.cpu_percent(interval=1):.0f} percent."


def _ram():
    mem = psutil.virtual_memory()
    used = mem.used / 1024 ** 3
    total = mem.total / 1024 ** 3
    return f"Memory usage is {mem.percent:.0f} percent, {used:.1f} of {total:.1f} gigabytes."


def _disk():
    disk = psutil.disk_usage("/")
    free = disk.free / 1024 ** 3
    return f"Disk usage is {disk.percent:.0f} percent, with {free:.1f} gigabytes free."


def _stats():
    """CPU, memory and disk in one short sentence."""
    cpu = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory().percent
    disk = psutil.disk_usage("/").percent
    return (f"CPU is at {cpu:.0f} percent, memory is at {ram:.0f} percent, "
            f"and the disk is {disk:.0f} percent full.")


def _processes():
    procs = []
    for proc in psutil.process_iter(["name", "memory_percent"]):
        try:
            procs.append((proc.info["memory_percent"] or 0, proc.info["name"] or "unknown"))
        except psutil.NoSuchProcess:
            pass
    procs.sort(reverse=True)                              # biggest memory users first
    top = []
    for _, name in procs:
        if name not in top:
            top.append(name)
        if len(top) == 3:
            break
    return f"There are {len(procs)} processes running. The biggest are {', '.join(top)}."


#  the main
def _run(action, intent):
    if action == "LIST_FILES":
        return fa.list_files()
    if action == "CREATE_FILE":
        return fa.create_file(intent["name"])
    if action == "CREATE_FOLDER":
        return fa.create_folder(intent["name"])
    if action == "RENAME_FILE":
        return fa.rename_file(intent["name"], intent["new_name"])
    if action == "DELETE_FILE":
        return fa.delete_file(intent["name"])
    if action == "OPEN_FILE":
        return fa.open_file(intent["name"])
    if action == "OPEN_APPLICATION":
        return fa.open_app(intent["name"])
    if action == "CLOSE_APPLICATION":
        return fa.close_app(intent["name"])
    if action == "SHOW_PROCESSES":
        return _processes()
    if action == "SHOW_CPU":
        return _cpu()
    if action == "SHOW_RAM":
        return _ram()
    if action == "SHOW_DISK":
        return _disk()
    if action == "SHOW_STATS":
        return _stats()
    return NOT_UNDERSTOOD


def execute(intent, confirm=None):
    if not _is_valid(intent) or intent["intent"] == "UNKNOWN":
        return NOT_UNDERSTOOD

    action = intent["intent"]
    if action == "DELETE_FILE" and fa.is_folder(intent["name"]):
        return "I only delete files, not folders."     # no need to ask first
    if action in DANGEROUS:
        ask = confirm or _ask_by_voice
        if not ask(_question(intent)):
            return "Okay, cancelled."

    try:
        return _run(action, intent)
    except Exception as error:
        print(f"[executor] error: {error}")
        return "Something went wrong."
