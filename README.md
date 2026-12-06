# UVS - Ubuntu Voice Shell

Control Ubuntu Linux by voice. You speak a command, UVS understands it, runs it safely, and answers by voice.

UVS is a **voice interaction layer on top of Ubuntu**. It does not change the kernel. It uses Python, the shell and system libraries, and it never runs voice text as a shell command.

> Operating Systems project. Team: **[Team name]** | University: **[University]** | Date: **[Date]**

```
You say:  "please create file notes"
UVS says: "File notes.txt created."
```

## What it can do (13 commands)

| Group | Command | Example you can say |
|---|---|---|
| Files and folders | List files | "please list the files" |
| | Create a file | "please create file notes" |
| | Create a folder | "please create folder work" |
| | Rename a file | "please rename notes to study" |
| | Open a file in the text editor | "please open file notes" |
| | Delete a file (asks first) | "please delete file notes" |
| Applications | Open an app | "please open the calculator" |
| | Close an app (asks first) | "please close the editor" |
| System information | Running processes | "what is running right now" |
| | CPU, memory, disk | "show cpu", "show ram", "show disk" |
| | Everything at once | "show system stats" |
| Anything else | Not understood, nothing runs | "tell me a joke" |

Allowed applications: Firefox, the text editor, the calculator. Files are only touched inside `~/osproject/workspace`.

## How it works

```
Microphone -> stt.py -> nlp.py -> executor.py -> files_apps.py / psutil -> tts.py -> Speaker
              Vosk       Llama     validate,       file and app             Piper
              (offline)  3.2 1B    confirm         functions
                         (Ollama)
```

| File | Job |
|---|---|
| `stt.py` | Speech-to-text with Vosk (offline) |
| `nlp.py` | Turns the sentence into one command with a local language model (Ollama, Llama 3.2 1B). Every answer is checked in code |
| `executor.py` | Validates the command, asks for a spoken yes before delete or close, runs it |
| `files_apps.py` | File, folder and application functions (workspace folder only, allowed apps only) |
| `tts.py` | Text-to-speech with Piper, plus a beep |
| `gui.py`, `avatar.py` | The window: moving sound wave, the UVS helper character, conversation panel |
| `main.py` | The whole loop in the terminal (voice mode or `--text` mode) |
| `contract.py` | The 13 commands and the fields each one needs (shared by all modules) |

### Safety

1. Every command is validated against a fixed list.
2. File and app names must really appear in what was said (the model cannot invent a target).
3. Delete and close need a spoken yes (a typed command uses a Yes/No card).
4. Files stay in one workspace folder, names with `/` or `..` are refused, and only three apps are allowed.

## Requirements

- Ubuntu 22.04 or 24.04 (we used Ubuntu inside VirtualBox), a microphone and speakers
- Python 3
- [Ollama](https://ollama.com) with the model `llama3.2:1b`
- About 2 GB of free disk space for the models

## Installation

The code expects the project in `~/osproject`.

```bash
# 1. Get the code
git clone <this-repository-url> ~/osproject
cd ~/osproject

# 2. System packages
sudo apt update
sudo apt install -y python3-tk python3-pip portaudio19-dev ffmpeg alsa-utils curl

# 3. Python libraries
pip install -r requirements.txt --break-system-packages
```

**4. Models** (not stored in this repository because of their size). Create this layout:

```
~/osproject/models/
├── vosk-model-small-en-us-0.15/          # https://alphacephei.com/vosk/models
├── piper/                                # Linux build from https://github.com/rhasspy/piper/releases
│   └── piper                             # run: chmod +x ~/osproject/models/piper/piper
└── voices/
    ├── en_US-lessac-medium.onnx          # https://huggingface.co/rhasspy/piper-voices (en/en_US/lessac/medium)
    └── en_US-lessac-medium.onnx.json
```

**5. Language model**

```bash
ollama pull llama3.2:1b
```

- Ollama on the same Ubuntu: `export UVS_OLLAMA_URL=http://localhost:11434/api/generate`
- Ollama on the Windows host of a VirtualBox VM: nothing to set (the default is `http://10.0.2.2:11434/api/generate`)

**6. Check everything**

```bash
python3 test_setup.py
```

It tests the packages, Piper, the microphone with Vosk, and Ollama.

## Run

```bash
python3 gui.py 2>/dev/null          # the window (recommended)
python3 main.py 2>/dev/null         # voice in the terminal
python3 main.py --text              # type the sentences instead of speaking
```

In the window: click the microphone or press **Space** to speak, or type a command and press **Enter**. Say "please" first: it makes recognition more reliable.

## Tests

| Script | What it checks |
|---|---|
| `python3 test_setup.py` | Packages, microphone, Vosk, Piper, Ollama |
| `python3 test_voice.py` | Speech in and out together |
| `python3 test_accuracy.py "please create a new file" 30` | Speech recognition accuracy |
| `python3 test_speed.py` | Is the speech model fast enough for real time |
| `python3 test_files_apps.py` | File and app functions, unsafe names |
| `python3 test_executor.py` | Validation, confirmation, system information |
| `python3 test_nlp.py` | 85 sentences in 5 groups, with accuracy and time |

The test cases and results are in `docs/UVS_test_cases.xlsx`.

## Results (our own tests, in a virtual machine)

- Speech model: the small Vosk model reached about 90 to 97% similarity on a phrase test, the big model only 55 to 84% (it was slower than real time).
- Speed: 0.05 s to process 0.25 s of audio (small model).
- Command understanding: 28 of 30 on the first run, 83 of 85 in the final version.
- Time per voice command: about 5 s, down from 8 s after the silence-detection fix.

## Known limits

- About 90% recognition: sound-alike words are sometimes confused (a table of known mistakes corrects the common ones).
- English only. One command per sentence.
- Two unusual phrasings ("launch the file ...", "edit the file ...") are not understood. Both are safe: nothing wrong runs.
- Ollama must be running. If it stops answering, only safe read-only commands work through keyword rules.

## Troubleshooting

| Problem | What to do |
|---|---|
| Many `ALSA lib` or `jack` messages | Harmless. Hide them with `2>/dev/null` |
| No sound from the microphone in VirtualBox | Enable Audio Input in the VM settings and microphone access in Windows |
| Everything is "not understood" and slow | Ollama is not answering. Restart it, then run `python3 test_nlp.py` |
| `ModuleNotFoundError` | Run the pip and apt commands again |
| The window does not open | Install `python3-tk`, or use `python3 main.py --text` |

## Team

| Student | Name | Role | Files |
|---|---|---|---|
| 1 | [Name] | Environment and documentation | setup, README |
| 2 | [Name] | Speech-to-Text | `stt.py` |
| 3 | [Name] | Command understanding | `nlp.py` |
| 4 | [Name] | Execution and safety | `executor.py` |
| 5 | [Name] | Text-to-Speech | `tts.py` |
| 6 | [Name] | Files and applications | `files_apps.py` |
| 7 | [Name] | Window | `gui.py`, `avatar.py` |
| 8 | [Name] | Integration and testing | `main.py`, `contract.py`, tests |


## License

Academic project.
