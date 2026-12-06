"""
test_nlp.py - scores understand() on two groups of sentences.
  Group 1: 30 sentences (some are also examples in the prompt)
  Group 2: 22 sentences that are NOT in the prompt, including speech mistakes
  Group 3: 15 completely fresh sentences (written after the prompt was tuned)
  Group 4: 11 sentences about the stats command and mistakes from our own log
  Group 5: 7 sentences about opening a file (and not confusing it with opening an app)
Run:          python3 test_nlp.py
Other model:  python3 test_nlp.py qwen2.5:1.5b
Other file :  UVS_NLP=nlp_new python3 test_nlp.py   (tests nlp_new.py instead of nlp.py)
"""
import importlib
import os
import sys
import time

nlp = importlib.import_module(os.environ.get("UVS_NLP", "nlp"))
ENGINE = getattr(nlp, "_default_engine", None)      # the newer nlp.py keeps its settings in an engine


def model_name():
    return ENGINE.model_name if ENGINE else nlp.MODEL


def plain(result):
    """The newer nlp.py adds 'confirm' (and 'error'); the comparison ignores them."""
    return {k: v for k, v in result.items() if k not in ("confirm", "error")}


if len(sys.argv) > 1:
    if ENGINE:
        ENGINE.model_name = sys.argv[1]
    else:
        nlp.MODEL = sys.argv[1]


def app(name):
    return {"intent": "OPEN_APPLICATION", "name": name}


def close(name):
    return {"intent": "CLOSE_APPLICATION", "name": name}


def create(name):
    return {"intent": "CREATE_FILE", "name": name}


def delete(name):
    return {"intent": "DELETE_FILE", "name": name}


UNKNOWN = {"intent": "UNKNOWN"}

GROUP_1 = [
    ("show me my files", {"intent": "LIST_FILES"}),
    ("please list the files", {"intent": "LIST_FILES"}),
    ("what files do I have", {"intent": "LIST_FILES"}),
    ("please create a new file called notes", create("notes.txt")),
    ("please could eat a new fire called report", create("report.txt")),
    ("create a file named homework", create("homework.txt")),
    ("make a new folder called photos", {"intent": "CREATE_FOLDER", "name": "photos"}),
    ("please create a folder called school", {"intent": "CREATE_FOLDER", "name": "school"}),
    ("rename notes to old", {"intent": "RENAME_FILE", "name": "notes", "new_name": "old"}),
    ("please rename the file report to final", {"intent": "RENAME_FILE", "name": "report", "new_name": "final"}),
    ("delete the file notes", delete("notes.txt")),
    ("please remove the file report", delete("report.txt")),
    ("please delete the fire called test", delete("test.txt")),
    ("open the browser", app("firefox")),
    ("please open firefox", app("firefox")),
    ("open the calculator", app("calculator")),
    ("open the text editor", app("text editor")),
    ("please close the browser", close("firefox")),
    ("close the calculator", close("calculator")),
    ("what is running right now", {"intent": "SHOW_PROCESSES"}),
    ("show me the running processes", {"intent": "SHOW_PROCESSES"}),
    ("how much cpu is being used", {"intent": "SHOW_CPU"}),
    ("what is the processor usage", {"intent": "SHOW_CPU"}),
    ("how much memory is being used", {"intent": "SHOW_RAM"}),
    ("how much ram do I have left", {"intent": "SHOW_RAM"}),
    ("how much disk space is free", {"intent": "SHOW_DISK"}),
    ("how much storage is left", {"intent": "SHOW_DISK"}),
    ("what is the weather like today", UNKNOWN),
    ("tell me a joke", UNKNOWN),
    ("the", UNKNOWN),
]

GROUP_2 = [
    ("please can eat a new fire called budget", create("budget.txt")),
    ("police create a new file called todo", create("todo.txt")),
    ("create annual file called ideas", create("ideas.txt")),
    ("please create a new fight called diary", create("diary.txt")),
    ("could you list everything in my folder", {"intent": "LIST_FILES"}),
    ("please delete the file budget", delete("budget.txt")),
    ("get rid of the file todo", delete("todo.txt")),
    ("please rename ideas to plans", {"intent": "RENAME_FILE", "name": "ideas", "new_name": "plans"}),
    ("make a folder called music", {"intent": "CREATE_FOLDER", "name": "music"}),
    ("launch the browser", app("firefox")),
    ("please open the calculator", app("calculator")),
    ("start the text editor", app("text editor")),
    ("please close the text editor", close("text editor")),
    ("is the processor busy", {"intent": "SHOW_CPU"}),
    ("how much memory is free", {"intent": "SHOW_RAM"}),
    ("how much space is left on the disk", {"intent": "SHOW_DISK"}),
    ("which programs are running", {"intent": "SHOW_PROCESSES"}),
    ("what time is it", UNKNOWN),
    ("play some music", UNKNOWN),
    ("please shut down the computer", UNKNOWN),
    ("delete everything", UNKNOWN),
    ("please", UNKNOWN),
]

GROUP_3 = [
    ("please create a file called recipes", create("recipes.txt")),
    ("can eat a new file named invoice", create("invoice.txt")),
    ("remove the file recipes", delete("recipes.txt")),
    ("please rename invoice to bill", {"intent": "RENAME_FILE", "name": "invoice", "new_name": "bill"}),
    ("create a folder called videos", {"intent": "CREATE_FOLDER", "name": "videos"}),
    ("open the web browser", app("firefox")),
    ("please start firefox", app("firefox")),
    ("close firefox", close("firefox")),
    ("show the files", {"intent": "LIST_FILES"}),
    ("how busy is the cpu", {"intent": "SHOW_CPU"}),
    ("how much free memory is there", {"intent": "SHOW_RAM"}),
    ("is my hard drive full", {"intent": "SHOW_DISK"}),
    ("who is the president", UNKNOWN),
    ("please reboot the machine", UNKNOWN),
    ("delete all my files", UNKNOWN),
]

GROUP_4 = [
    ("show system stats", {"intent": "SHOW_STATS"}),
    ("please show me the stats", {"intent": "SHOW_STATS"}),
    ("what is the system status", {"intent": "SHOW_STATS"}),
    ("give me an overview of the system", {"intent": "SHOW_STATS"}),
    ("show cp you and ran stats", {"intent": "SHOW_STATS"}),
    ("please show pc stats", {"intent": "SHOW_STATS"}),
    ("how is the computer doing", {"intent": "SHOW_STATS"}),
    ("how much ran do I have left", {"intent": "SHOW_RAM"}),
    ("how much cpu is being used", {"intent": "SHOW_CPU"}),
    ("please clause the browser", close("firefox")),
    ("please delete folder or", UNKNOWN),
]

def open_file(name):
    return {"intent": "OPEN_FILE", "name": name}


GROUP_5 = [
    ("open file notes", open_file("notes")),
    ("please open the file report", open_file("report")),
    ("launch the file budget", open_file("budget")),
    ("please open file todo.txt", open_file("todo")),
    ("please open fire diary", open_file("diary")),
    ("edit the file recipes", open_file("recipes")),
    ("please open file", UNKNOWN),
]


def run(label, tests):
    print(f"\n=== {label}: {len(tests)} sentences ===")
    correct = 0
    total = 0.0
    fallback_before = nlp.stats["fallback"]
    rescued_before = nlp.stats["rescued"]
    for sentence, expected in tests:
        start = time.time()
        got = plain(nlp.understand(sentence))
        total += time.time() - start
        ok = got == expected
        correct += ok
        print(f"{'OK  ' if ok else 'FAIL'} {sentence!r}")
        if not ok:
            print(f"       expected: {expected}\n       got     : {got}")
    print(f"--> {correct}/{len(tests)} ({correct / len(tests):.0%}), "
          f"average {total / len(tests):.1f} s per sentence")
    used = nlp.stats["fallback"] - fallback_before
    if used:
        print(f"    WARNING: {used} sentence(s) were answered by the keyword fallback, "
              f"not by the model (Ollama did not answer)")
    rescued = nlp.stats["rescued"] - rescued_before
    if rescued:
        print(f"    NOTE: {rescued} sentence(s) were rescued by the keyword rules "
              f"(the model said UNKNOWN or gave a refused answer)")
    return correct


print("Module:", nlp.__name__, "| Model:", model_name())
a = run("Group 1", GROUP_1)
b = run("Group 2", GROUP_2)
c = run("Group 3 (fresh sentences)", GROUP_3)
d = run("Group 4 (stats and our own log)", GROUP_4)
e = run("Group 5 (open a file)", GROUP_5)
print(f"\nTOTAL: {a + b + c + d + e}/{len(GROUP_1) + len(GROUP_2) + len(GROUP_3) + len(GROUP_4) + len(GROUP_5)}")
