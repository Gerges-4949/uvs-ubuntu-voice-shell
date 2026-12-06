"""
test_executor.py - tries execute() with hand-written intents. No microphone, no AI.
Run:        python3 test_executor.py
Voice test: python3 test_executor.py voice   (asks you yes/no for a delete)
"""
import os
import sys
import time

import files_apps as fa
from executor import execute


def show(intent, confirm=None):
    print(f"{str(intent):75} -> {execute(intent, confirm)}")


yes = lambda question: True
no = lambda question: False

print("--- bad input (all must be refused) ---")
show(None)
show("open firefox")
show({"intent": "SHOW_FILES"})
show({"intent": "CREATE_FILE"})
show({"intent": "UNKNOWN"})

print("\n--- files ---")
show({"intent": "LIST_FILES"})
show({"intent": "CREATE_FILE", "name": "uvs_a.txt"})
show({"intent": "CREATE_FOLDER", "name": "uvs_dir"})
show({"intent": "RENAME_FILE", "name": "uvs_a.txt", "new_name": "uvs_b.txt"})
show({"intent": "LIST_FILES"})

print("\n--- delete with confirmation ---")
show({"intent": "DELETE_FILE", "name": "uvs_b.txt"}, no)
print("   file still exists after 'no':", os.path.exists(os.path.join(fa.WORKSPACE, "uvs_b.txt")))
show({"intent": "DELETE_FILE", "name": "uvs_b.txt"}, yes)
show({"intent": "DELETE_FILE", "name": "uvs_dir"}, lambda question: 1 / 0)   # refused WITHOUT asking
show({"intent": "DELETE_FILE", "name": "../etc/passwd"}, yes)

print("\n--- applications ---")
show({"intent": "OPEN_APPLICATION", "name": "rm -rf /"})
show({"intent": "OPEN_APPLICATION", "name": "calculator"})
time.sleep(3)
show({"intent": "CLOSE_APPLICATION", "name": "calculator"}, no)
show({"intent": "CLOSE_APPLICATION", "name": "calculator"}, yes)
fa.create_file("uvs_open.txt")
show({"intent": "OPEN_FILE", "name": "uvs_open"})
time.sleep(3)
show({"intent": "CLOSE_APPLICATION", "name": "text editor"}, yes)
show({"intent": "OPEN_FILE", "name": "nothing_here"})

print("\n--- system information ---")
show({"intent": "SHOW_CPU"})
show({"intent": "SHOW_RAM"})
show({"intent": "SHOW_DISK"})
show({"intent": "SHOW_STATS"})
show({"intent": "SHOW_PROCESSES"})

if len(sys.argv) > 1 and sys.argv[1] == "voice":
    print("\n--- real voice confirmation ---")
    fa.create_file("uvs_voice.txt")
    print("Answer the question out loud (try 'no' first, then run again with 'yes').")
    show({"intent": "DELETE_FILE", "name": "uvs_voice.txt"})
    print("file still exists:", os.path.exists(os.path.join(fa.WORKSPACE, "uvs_voice.txt")))

print("\n--- cleanup ---")
fa.delete_file("uvs_b.txt")
fa.delete_file("uvs_open.txt")
fa.delete_file("uvs_voice.txt")
if os.path.isdir(os.path.join(fa.WORKSPACE, "uvs_dir")):
    os.rmdir(os.path.join(fa.WORKSPACE, "uvs_dir"))
print(fa.list_files())
