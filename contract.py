# intent name -> extra fields it needs
INTENTS = {
    "LIST_FILES": [],
    "CREATE_FILE": ["name"],
    "CREATE_FOLDER": ["name"],
    "RENAME_FILE": ["name", "new_name"],
    "DELETE_FILE": ["name"],
    "OPEN_FILE": ["name"],
    "OPEN_APPLICATION": ["name"],
    "CLOSE_APPLICATION": ["name"],
    "SHOW_PROCESSES": [],
    "SHOW_CPU": [],
    "SHOW_RAM": [],
    "SHOW_DISK": [],
    "SHOW_STATS": [],
    "UNKNOWN": [],
}

# What understand() returns and what execute() receives
EXAMPLES = [
    {"intent": "LIST_FILES"},
    {"intent": "CREATE_FILE", "name": "notes.txt"},
    {"intent": "CREATE_FOLDER", "name": "homework"},
    {"intent": "RENAME_FILE", "name": "notes.txt", "new_name": "old.txt"},
    {"intent": "DELETE_FILE", "name": "notes.txt"},
    {"intent": "OPEN_FILE", "name": "notes"},
    {"intent": "OPEN_APPLICATION", "name": "firefox"},
    {"intent": "CLOSE_APPLICATION", "name": "firefox"},
    {"intent": "SHOW_PROCESSES"},
    {"intent": "SHOW_CPU"},
    {"intent": "SHOW_RAM"},
    {"intent": "SHOW_DISK"},
    {"intent": "SHOW_STATS"},
    {"intent": "UNKNOWN"},
]


if __name__ == "__main__":
    print("UVS intents:")
    for name, fields in INTENTS.items():
        print(f"  {name:18} needs: {fields if fields else 'nothing'}")
