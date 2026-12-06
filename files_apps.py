import os
import subprocess

import psutil

WORKSPACE = os.path.expanduser("~/osproject/workspace")
os.makedirs(WORKSPACE, exist_ok=True)

# what the user says -> command that starts the app
ALLOWED_APPS = {
    "firefox": "firefox",
    "browser": "firefox",
    "text editor": "gnome-text-editor",
    "editor": "gnome-text-editor",
    "calculator": "gnome-calculator",
}

MAX_SPOKEN = 10  # speak at most this many file names
NOT_ALLOWED = "That name is not allowed."


def _safe_path(name):
    """Return the full path inside WORKSPACE, or None if the name is not safe."""
    if not name or not isinstance(name, str):
        return None
    name = name.strip()
    if name in ("", ".", "..") or os.path.basename(name) != name:
        return None   # a name with "/" in it could escape the workspace
    return os.path.join(WORKSPACE, name)


#  files
def list_files():
    names = sorted(os.listdir(WORKSPACE))
    if not names:
        return "The workspace is empty."
    shown = ", ".join(names[:MAX_SPOKEN])
    if len(names) > MAX_SPOKEN:
        shown += f", and {len(names) - MAX_SPOKEN} more"
    word = "item" if len(names) == 1 else "items"
    return f"You have {len(names)} {word}: {shown}."


def is_folder(name):
   
    path = _safe_path(name)
    return path is not None and os.path.isdir(path)


def create_file(name):
    path = _safe_path(name)
    if path is None:
        return NOT_ALLOWED
    if os.path.exists(path):
        return f"{os.path.basename(path)} already exists."
    try:
        open(path, "x").close()
    except OSError:
        return "I could not create the file."
    return f"File {os.path.basename(path)} created."


def create_folder(name):
    path = _safe_path(name)
    if path is None:
        return NOT_ALLOWED
    if os.path.exists(path):
        return f"{os.path.basename(path)} already exists."
    try:
        os.mkdir(path)
    except OSError:
        return "I could not create the folder."
    return f"Folder {os.path.basename(path)} created."


def _resolve(name):
    """'invoice' -> 'invoice.txt' when only that file exists (the user said no extension)."""
    if not isinstance(name, str):
        return name
    name = name.strip()
    path = _safe_path(name)
    if path is None or "." in name or os.path.exists(path):
        return name
    if os.path.exists(path + ".txt"):
        return name + ".txt"
    return name


def rename_file(name, new_name):
    name = _resolve(name)
    if isinstance(name, str) and isinstance(new_name, str) and "." in name and "." not in new_name:
        new_name = new_name.strip() + "." + name.rsplit(".", 1)[1]   # keep the extension
    old_path = _safe_path(name)
    new_path = _safe_path(new_name)
    if old_path is None or new_path is None:
        return NOT_ALLOWED
    if not os.path.exists(old_path):
        return f"I could not find {os.path.basename(old_path)}."
    if os.path.exists(new_path):
        return f"{os.path.basename(new_path)} already exists."
    try:
        os.rename(old_path, new_path)
    except OSError:
        return "I could not rename it."
    return f"Renamed {os.path.basename(old_path)} to {os.path.basename(new_path)}."


def delete_file(name):
    path = _safe_path(name)
    if path is None:
        return NOT_ALLOWED
    if not os.path.exists(path):
        return f"I could not find {os.path.basename(path)}."
    if os.path.isdir(path):
        return "I only delete files, not folders."
    try:
        os.remove(path)
    except OSError:
        return "I could not delete the file."
    return f"File {os.path.basename(path)} deleted."


def open_file(name):
    """Open a file of the workspace in the text editor."""
    name = _resolve(name)                  # "notes" -> "notes.txt" if only that file exists
    path = _safe_path(name)
    if path is None:
        return NOT_ALLOWED
    if not os.path.exists(path):
        return f"I could not find {os.path.basename(path)}."
    if os.path.isdir(path):
        return "I can only open files, not folders."
    try:
        # A list, not a string: no shell is used. The editor starts as a new process.
        subprocess.Popen([ALLOWED_APPS["text editor"], path], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return "I could not open the text editor."
    return f"Opening {os.path.basename(path)} in the text editor."


#  applications
def _find_command(name):
    """Return the command for an allowed app, or None."""
    if not name or not isinstance(name, str):
        return None
    return ALLOWED_APPS.get(name.strip().lower())


def open_app(name):
    command = _find_command(name)
    if command is None:
        return f"I am not allowed to open {name}."
    try:
        # A list, not a string: no shell is used. The app runs as a new process.
        subprocess.Popen([command], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return f"I could not open {name}."
    return f"Opening {name}."


def close_app(name):
    command = _find_command(name)
    if command is None:
        return f"I am not allowed to close {name}."
    # Linux keeps only the first 15 characters of a process name
    wanted = (command, command[:15])
    stopped = []
    for proc in psutil.process_iter(["name"]):
        try:
            # skip zombies: they are already finished, only waiting to be cleaned up
            if proc.info["name"] in wanted and proc.status() != psutil.STATUS_ZOMBIE:
                proc.terminate()
                stopped.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    # wait until they really ended (this also cleans up zombies of our own children)
    psutil.wait_procs(stopped, timeout=3)
    if not stopped:
        return f"{name} is not running."
    return f"Closed {name}."
