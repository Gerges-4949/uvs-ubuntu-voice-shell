"""
UVS - Ubuntu Voice Shell
File     : gui.py  (Desktop Voice Console UI)
Uses     : tkinter, threading, queue, array, inspect, math, random, time, wave

Preserves full compatibility with:
    * avatar.Avatar(canvas, cx, cy, font=...)
    * main.process_sentence(sentence, confirm) -> (intent, reply)
    * executor.YES_WORDS, executor.NO_WORDS
    * tts.speak(text[, on_start=...]), tts.beep()
    * stt.listen([max_seconds=...][, on_level=...])

Layout & Features:
    * Top Hardware Bezel: UVS // Desktop Voice Console, theme switcher, voice mute, status pill
    * Recessed OLED Viewport:
        - Mochi mascot with proximity + History-button cursor tracking & remembering mode
        - Dynamic pop-up speech bubble that morphs into a comic Cloud Thought Bubble
          when Mochi thinks about your command history
        - Live horizontal sound wave with the Mic button centered right inside the wave
        - 6 semi-transparent quick macro buttons below the wave that spring-pop on hover
        - Circular semi-transparent Hourglass History button on the right
    * Bottom Typing Bar + expandable in-window History Tab (search, filter, 1-click re-run)

Run: python3 gui.py
"""
import array
import inspect
import math
import queue
import random
import threading
import time
import tkinter as tk
import wave
from collections import deque

from avatar import Avatar
from executor import NO_WORDS, YES_WORDS
from main import process_sentence
from tts import beep, speak

# ----------------------------------------------------------------- config
F = "Ubuntu"
MONO = "DejaVu Sans Mono"

FPS = 30
TICK_MS = 1000 // FPS
BARS = 45                           # odd so center aligns cleanly
MIC_NOISE_FLOOR = 0.006
MIC_GAIN = 9.0
PLACEHOLDER = "Type a command and press Enter   (↑ / ↓ for history)"
HIST_SEARCH_PLACEHOLDER = "Search history..."

GREETING = "Hey! I'm Mochi. Press the Mic in the wave (or Space), type below, or hover under the wave!"
INFO_INTENTS = ("SHOW_STATS", "SHOW_CPU", "SHOW_RAM", "SHOW_DISK", "SHOW_PROCESSES")
SORRY_STARTS = (
    "i could not", "i am not allowed", "that name is not allowed",
    "i only", "okay, cancelled", "something went wrong",
)
HAS_TTS_CALLBACK = "on_start" in inspect.signature(speak).parameters

POKE_QUIPS = [
    "Boop! That tickles~ Ready for your next command!",
    "Squish! Try asking: 'show system stats'.",
    "Ubuntu systems looking cozy! What shall we do?",
    "Tip: hover below the sound wave for 6 quick command buttons!",
    "Click the hourglass on the right if you want me to remember past commands!",
]

# 6 semi-transparent hover-pop buttons: 3 left of Mic, 3 right of Mic
MACROS = [
    ("List Files", "please list the files"),
    ("Sys Stats",  "show system stats"),
    ("CPU Usage",  "show cpu usage"),
    ("Processes",  "show running processes"),
    ("Calculator", "please open the calculator"),
    ("Firefox",    "please open firefox"),
]

# ----------------------------------------------------------------- themes
THEMES = {
    "cream": {
        "label": "Studio Cream",
        "chassis": "#E6DFD3",
        "chassis_edge": "#C2B8A6",
        "panel": "#D9D0C1",
        "key": "#FAF6EE",
        "key_hover": "#FFFDF9",
        "key_lip": "#B5AA96",
        "ink": "#211D18",
        "ink_muted": "#6B6356",
        "bezel": "#181B20",
        "screen": "#111419",
        "screen_grid": "#1F2630",
        "screen_card": "#1A1F28",
        "screen_line": "#2D3646",
        "screen_text": "#F5F2EB",
        "screen_muted": "#8F99AD",
        "accent": "#FF6B35",
        "accent2": "#FFB627",
        "green": "#34D399",
        "red": "#FF4D6D",
        "purple": "#A78BFA",
        "bubble_bg": "#1F2633",
        "bubble_edge": "#FF7A45",
        "you_bg": "#EFE9DF",
        "uvs_bg": "#FAF6EE",
        "avatar": {
            "body": "#FF7A45", "body_dark": "#D95626", "belly": "#FFE3CC",
            "shine": "#FFB088", "eye_bg": "#1A121B", "eye_glow": "#FFEAD5",
            "blush": "#FF4D79", "sprout": "#4ADE80", "amber": "#FFC845",
            "sky": "#5CE1E6", "red": "#FF4D6D", "shadow": "#090B0E",
            "muted": "#8F99AD", "headphone": "#2B303A",
        },
    },
    "stealth": {
        "label": "Stealth Matte",
        "chassis": "#21252B",
        "chassis_edge": "#14171B",
        "panel": "#2A2F37",
        "key": "#343A44",
        "key_hover": "#404854",
        "key_lip": "#171A1F",
        "ink": "#F1F5F9",
        "ink_muted": "#94A3B8",
        "bezel": "#0F1216",
        "screen": "#0B1012",
        "screen_grid": "#162426",
        "screen_card": "#131D20",
        "screen_line": "#23383C",
        "screen_text": "#E6FFF8",
        "screen_muted": "#7AA39E",
        "accent": "#2EE59D",
        "accent2": "#38BDF8",
        "green": "#34D399",
        "red": "#FB7185",
        "purple": "#C084FC",
        "bubble_bg": "#142225",
        "bubble_edge": "#2EE59D",
        "you_bg": "#27333A",
        "uvs_bg": "#2B313A",
        "avatar": {
            "body": "#38BDF8", "body_dark": "#0284C7", "belly": "#E0F2FE",
            "shine": "#7DD3FC", "eye_bg": "#0F172A", "eye_glow": "#F0F9FF",
            "blush": "#FB7185", "sprout": "#34D399", "amber": "#FBBF24",
            "sky": "#5EEAD4", "red": "#FB7185", "shadow": "#06090A",
            "muted": "#7AA39E", "headphone": "#1E293B",
        },
    },
    "amber": {
        "label": "Retro Amber",
        "chassis": "#2B251D",
        "chassis_edge": "#1B1610",
        "panel": "#362E23",
        "key": "#453B2D",
        "key_hover": "#544838",
        "key_lip": "#1C1711",
        "ink": "#FFF0D1",
        "ink_muted": "#B8A586",
        "bezel": "#14110C",
        "screen": "#120E07",
        "screen_grid": "#261E0E",
        "screen_card": "#1E170B",
        "screen_line": "#3E3016",
        "screen_text": "#FFE5A3",
        "screen_muted": "#B39659",
        "accent": "#FFB000",
        "accent2": "#FF6B00",
        "green": "#84CC16",
        "red": "#FF5A5F",
        "purple": "#F472B6",
        "bubble_bg": "#21190B",
        "bubble_edge": "#FFB000",
        "you_bg": "#3D311E",
        "uvs_bg": "#332B1F",
        "avatar": {
            "body": "#FFB000", "body_dark": "#CC7A00", "belly": "#FFF1C2",
            "shine": "#FFD466", "eye_bg": "#1A1205", "eye_glow": "#FFF9E6",
            "blush": "#FF6B54", "sprout": "#A3E635", "amber": "#FFD166",
            "sky": "#67E8F9", "red": "#FF5A5F", "shadow": "#0A0804",
            "muted": "#B39659", "headphone": "#2E2414",
        },
    },
}
THEME_ORDER = ["cream", "stealth", "amber"]


# ----------------------------------------------------------------- helpers
def _rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(_rgb(a), _rgb(b)))


def _load_envelope(path, fps=FPS):
    with wave.open(path) as w:
        rate, channels, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width != 2:
        return None
    samples = array.array("h")
    samples.frombytes(raw[: len(raw) // 2 * 2])
    if channels > 1:
        samples = samples[::channels]
    step = max(1, rate // fps)
    env = []
    for i in range(0, len(samples), step):
        block = samples[i:i + step]
        env.append(math.sqrt(sum(s * s for s in block) / len(block)))
    if not env:
        return None
    peak = sorted(env)[int(len(env) * 0.95)] or 1.0
    return [min(1.0, v / peak) for v in env]


def _pick_fonts(root):
    global F, MONO
    from tkinter import font as tkfont
    available = set(tkfont.families(root))
    for name in ("Ubuntu", "Noto Sans", "DejaVu Sans", "Liberation Sans", "Arial", "Helvetica"):
        if name in available:
            F = name
            break
    for name in ("Ubuntu Mono", "DejaVu Sans Mono", "Liberation Mono", "Courier New", "Courier"):
        if name in available:
            MONO = name
            break


def _mood_for(intent, reply):
    name = intent.get("intent") if isinstance(intent, dict) else ""
    if name == "UNKNOWN":
        return "confused"
    if name in INFO_INTENTS:
        return "reading"
    low = reply.lower()
    if low.startswith(SORRY_STARTS) or "is not running" in low or "already exists" in low:
        return "sorry"
    return "happy"


def _rounded(x1, y1, x2, y2, r):
    r = max(2.0, min(r, abs(x2 - x1) * 0.48, abs(y2 - y1) * 0.48))
    return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]


def _intent_label(intent):
    if not isinstance(intent, dict):
        return str(intent)
    parts = [str(intent.get("intent", "?"))]
    for key in ("name", "new_name"):
        if intent.get(key):
            parts.append(str(intent[key]))
    return "  |  ".join(parts)


class App:
    def __init__(self, root):
        self.root = root
        self.theme_idx = 0
        self.T = THEMES[THEME_ORDER[self.theme_idx]]

        self.events = queue.Queue()
        self.busy = False
        self.listen = None
        self.has_level = False
        self.muted = False
        self.state = "loading"
        self.state_t0 = time.time()

        # Audio / visualizer state
        self.mic_levels, self.mic_t0 = [0.0], 0.0
        self.env, self.env_t0 = None, 0.0
        self.hist = deque([0.0] * (BARS // 2 + 1), maxlen=BARS // 2 + 1)
        self.disp = [0.0] * BARS
        self.vu_peak = 0.0
        self.phase = 0.0
        self.mouth = 0.0
        self.mood, self.mood_until = None, 0.0
        self.confirming = False
        self._confirm_box = None
        self._confirm_done = None

        # Pop-up speech / cloud-thought bubble state
        self.bubble_text = GREETING
        self.bubble_tag = "MOCHI"
        self.bubble_style = "speech"       # "speech" | "thought"
        self.bubble_mode = "full"
        self.bubble_t0 = time.time()
        self.bubble_shown = None
        self.bubble_visible = True
        self.bubble_scale = 0.25
        self.bubble_vel = 0.26
        self.bubble_hover_close = False
        self.bubble_bounds = (250, 20, 860, 175)
        self.bubble_close_pos = (842, 36)

        # Canvas interactive zones (Mic in wave, 6 hover-pop macros, History hourglass)
        self.color_now = self._state_meta("loading")[0]
        self.vw, self.vh = 920, 460
        self.mic_center = (460, 355)
        self.mic_hover = False
        self.mic_press = 0.0

        self.macro_zone_hover = False
        self.macro_pop = 0.0
        self.macro_hover_idx = -1
        self.macro_boxes = [(0, 0, 0, 0)] * len(MACROS)

        self.hist_btn_center = (875, 290)
        self.hist_btn_hover = False
        self.history_open = False
        self.unread_history = 0

        self.entry_has_placeholder = True
        self.search_has_placeholder = True
        self.cmd_history = []
        self.cmd_hist_idx = -1
        self.history_records = []
        self.history_filter = "all"

        # Ambient OLED screen dust motes
        rng = random.Random(77)
        self.motes = [
            {
                "x": rng.random(),
                "y": rng.random(),
                "r": rng.uniform(1.2, 2.8),
                "vx": rng.uniform(-0.012, 0.012),
                "vy": rng.uniform(-0.02, -0.004),
                "p": rng.uniform(0, math.tau),
            }
            for _ in range(20)
        ]

        _pick_fonts(root)
        root.title("UVS // Desktop Voice Console")
        root.geometry("980x730")
        root.minsize(880, 640)
        root.configure(bg=self.T["chassis"])
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)      # OLED viewport expands vertically

        self._build()
        self._bind_shortcuts()
        self._apply_theme()
        self._apply_state("loading")

        threading.Thread(target=self._load_speech, daemon=True).start()
        root.after(TICK_MS, self._tick)
        root.after(45, self._poll)

    # ------------------------------------------------------------ state meta
    def _state_meta(self, name):
        t = self.T
        mapping = {
            "loading":   (t["screen_muted"], "BOOTING",   "Loading speech model..."),
            "idle":      (t["accent"],       "READY",     "Press Mic (or Space) or type below"),
            "listening": (t["green"],        "LISTENING", "Listening to your voice..."),
            "thinking":  (t["accent2"],      "THINKING",  "Processing command..."),
            "speaking":  (t["purple"],       "SPEAKING",  "Mochi is replying"),
            "confirm":   (t["red"],          "CONFIRM",   "Confirmation required"),
            "typing":    (t["screen_muted"], "TYPE MODE", "Mic unavailable — type below"),
            "error":     (t["red"],          "ERROR",     "Something went wrong"),
        }
        return mapping[name]

    # --------------------------------------------------------- tactile keycap
    def _keycap(self, parent, text, command, bg=None, fg=None, hover=None, lip=None, font=None, padx=12, pady=6):
        T = self.T
        bg = bg or T["key"]
        fg = fg or T["ink"]
        hover = hover or T["key_hover"]
        lip = lip or T["key_lip"]

        wrap = tk.Frame(parent, bg=lip)
        lbl = tk.Label(
            wrap, text=text, bg=bg, fg=fg,
            font=font or (F, 10, "bold"), padx=padx, pady=pady, cursor="hand2",
        )
        lbl.pack(fill="both", expand=True, padx=(0, 1), pady=(0, 3))
        lbl.wrap = wrap
        lbl.cfg = {"bg": bg, "fg": fg, "hover": hover, "lip": lip, "on": True, "command": command}

        def on_enter(e):
            if lbl.cfg["on"]:
                lbl.config(bg=lbl.cfg["hover"])

        def on_leave(e):
            lbl.config(bg=lbl.cfg["bg"])
            lbl.pack_configure(pady=(0, 3))

        def on_press(e):
            if lbl.cfg["on"]:
                lbl.pack_configure(pady=(2, 1))

        def on_release(e):
            lbl.pack_configure(pady=(0, 3))
            if lbl.cfg["on"] and lbl.cfg["command"]:
                lbl.cfg["command"]()

        lbl.bind("<Enter>", on_enter)
        lbl.bind("<Leave>", on_leave)
        lbl.bind("<ButtonPress-1>", on_press)
        lbl.bind("<ButtonRelease-1>", on_release)
        return wrap, lbl

    def _recolor_key(self, lbl, bg, fg, hover, lip):
        lbl.cfg["bg"], lbl.cfg["fg"], lbl.cfg["hover"], lbl.cfg["lip"] = bg, fg, hover, lip
        lbl.wrap.config(bg=lip)
        lbl.config(bg=bg, fg=fg if lbl.cfg["on"] else self.T["ink_muted"])

    def _enable_key(self, lbl, on):
        lbl.cfg["on"] = on
        lbl.config(
            fg=lbl.cfg["fg"] if on else self.T["ink_muted"],
            cursor="hand2" if on else "arrow",
            bg=lbl.cfg["bg"],
        )

    # ---------------------------------------------------------------- layout
    def _build(self):
        root = self.root
        T = self.T

        # ── ROW 0: Hardware Top Bezel Bar ──
        self.top_bar = tk.Frame(root, bg=T["chassis"])
        self.top_bar.grid(row=0, column=0, sticky="ew", padx=22, pady=(14, 8))

        self.screw_tl = self._make_screw(self.top_bar)
        self.screw_tl.pack(side="left", padx=(0, 10))

        self.led_canvas = tk.Canvas(self.top_bar, width=16, height=16, bg=T["chassis"], highlightthickness=0)
        self.led_canvas.pack(side="left", padx=(0, 8))
        self.led_dot = self.led_canvas.create_oval(2, 2, 14, 14, fill=T["accent"], outline="")

        self.model_lbl = tk.Label(self.top_bar, text="UVS", font=(MONO, 13, "bold"), fg=T["ink"], bg=T["chassis"])
        self.model_lbl.pack(side="left")
        self.sub_lbl = tk.Label(self.top_bar, text="  // DESKTOP VOICE CONSOLE", font=(MONO, 10), fg=T["ink_muted"], bg=T["chassis"])
        self.sub_lbl.pack(side="left", pady=(2, 0))

        self.screw_tr = self._make_screw(self.top_bar)
        self.screw_tr.pack(side="right", padx=(10, 0))

        self.pill = tk.Label(
            self.top_bar, text="", font=(MONO, 10, "bold"),
            bg=T["bezel"], fg=T["accent"], padx=12, pady=5,
        )
        self.pill.pack(side="right", padx=(6, 0))

        mute_w, self.mute_btn = self._keycap(self.top_bar, "VOICE: ON", self._toggle_mute, fg=T["green"], font=(MONO, 9, "bold"), padx=11, pady=4)
        mute_w.pack(side="right", padx=4)

        theme_w, self.theme_btn = self._keycap(self.top_bar, f"DECK: {T['label']}", self._cycle_theme, font=(MONO, 9, "bold"), padx=11, pady=4)
        theme_w.pack(side="right", padx=4)

        # ── ROW 1: Recessed Panoramic OLED Viewport ──
        self.bezel_frame = tk.Frame(root, bg=T["bezel"], padx=8, pady=8, highlightthickness=2, highlightbackground=T["chassis_edge"])
        self.bezel_frame.grid(row=1, column=0, sticky="nsew", padx=22, pady=(0, 10))
        self.bezel_frame.rowconfigure(0, weight=1)
        self.bezel_frame.columnconfigure(0, weight=1)

        self.vis = tk.Canvas(self.bezel_frame, bg=T["screen"], highlightthickness=0)
        self.vis.grid(row=0, column=0, sticky="nsew")

        # Background grid + dust motes
        self.grid_lines = []
        self.mote_items = [self.vis.create_oval(0, 0, 0, 0, fill=T["screen_grid"], outline="") for _ in self.motes]

        # Sound wave across lower viewport (bars + smooth line)
        self.wave_line = self.vis.create_line(0, 0, 0, 0, smooth=True, width=2, fill=T["screen_line"])
        self.bar_items = [
            self.vis.create_line(0, 0, 0, 0, width=5, capstyle=tk.ROUND, fill=T["accent"])
            for _ in range(BARS)
        ]

        # Subtle last-heard & intent line on the left above the wave
        self.heard_txt = self.vis.create_text(26, 200, anchor="w", font=(F, 10, "italic"),
                                              fill=T["screen_muted"], text="")
        self.intent_txt = self.vis.create_text(26, 220, anchor="w", font=(MONO, 9, "bold"),
                                               fill=T["accent"], text="")

        # Mascot (Mochi)
        self.avatar = Avatar(self.vis, 190, 130, font=F, palette=T["avatar"])

        # Pop-up Speech Bubble (rounded card + tail)
        self.bubble_shadow = self.vis.create_polygon(*([0] * 24), smooth=True, fill="#050608", outline="")
        self.bubble_shape = self.vis.create_polygon(*([0] * 24), smooth=True, fill=T["bubble_bg"],
                                                    outline=T["bubble_edge"], width=2)
        self.bubble_tail = self.vis.create_polygon(0, 0, 0, 0, 0, 0, fill=T["bubble_bg"], outline="")
        self.bubble_bar = self.vis.create_line(0, 0, 0, 0, width=4, capstyle=tk.ROUND, fill=T["accent"])

        # Comic Cloud Thought Bubble (10 scalloped lobes + inner fill + 2 trailing puffs)
        self.cloud_out_lobes = [self.vis.create_oval(0, 0, 0, 0, fill=T["bubble_edge"], outline="", state="hidden") for _ in range(10)]
        self.cloud_in_lobes = [self.vis.create_oval(0, 0, 0, 0, fill=T["bubble_bg"], outline="", state="hidden") for _ in range(10)]
        self.cloud_center = self.vis.create_rectangle(0, 0, 0, 0, fill=T["bubble_bg"], outline="", state="hidden")
        self.puff1_out = self.vis.create_oval(0, 0, 0, 0, fill=T["bubble_edge"], outline="", state="hidden")
        self.puff1_in = self.vis.create_oval(0, 0, 0, 0, fill=T["bubble_bg"], outline="", state="hidden")
        self.puff2_out = self.vis.create_oval(0, 0, 0, 0, fill=T["bubble_edge"], outline="", state="hidden")
        self.puff2_in = self.vis.create_oval(0, 0, 0, 0, fill=T["bubble_bg"], outline="", state="hidden")

        # Shared bubble text + tag + close button (on top of both bubble styles)
        self.bubble_tag_item = self.vis.create_text(0, 0, anchor="nw", font=(MONO, 9, "bold"),
                                                    fill=T["accent2"], text="MOCHI")
        self.bubble_close_bg = self.vis.create_oval(0, 0, 0, 0, fill=T["screen_card"], outline="")
        self.bubble_close_txt = self.vis.create_text(0, 0, text="×", font=(F, 11, "bold"), fill=T["screen_muted"])
        self.bubble_item = self.vis.create_text(0, 0, anchor="nw", font=(F, 13), fill=T["screen_text"], text="", width=420)

        # Centered Mic Button inside the Sound Wave
        self.mic_halo = self.vis.create_oval(0, 0, 0, 0, fill=T["screen"], outline="")
        self.mic_ring1 = self.vis.create_oval(0, 0, 0, 0, outline=T["screen"], width=3, state="hidden")
        self.mic_ring2 = self.vis.create_oval(0, 0, 0, 0, outline=T["screen"], width=3, state="hidden")
        self.mic_orbit1 = self.vis.create_arc(0, 0, 0, 0, start=0, extent=130, style=tk.ARC, outline=T["screen_line"], width=2)
        self.mic_orbit2 = self.vis.create_arc(0, 0, 0, 0, start=180, extent=130, style=tk.ARC, outline=T["screen_line"], width=2)
        self.mic_lip = self.vis.create_oval(0, 0, 0, 0, fill="#07080B", outline="")
        self.mic_base = self.vis.create_oval(0, 0, 0, 0, fill=T["accent"], outline="")
        self.mic_parts = [
            self.vis.create_line(0, 0, 0, 0, width=14, capstyle=tk.ROUND, fill="#111"),
            self.vis.create_arc(0, 0, 0, 0, start=200, extent=140, style=tk.ARC, width=3, outline="#111"),
            self.vis.create_line(0, 0, 0, 0, width=3, fill="#111"),
            self.vis.create_line(0, 0, 0, 0, width=3, capstyle=tk.ROUND, fill="#111"),
        ]

        # Circular Semi-Transparent Hourglass History Button (far right)
        self.hist_btn_glow = self.vis.create_oval(0, 0, 0, 0, fill="", outline=T["accent"], width=2, state="hidden")
        self.hist_btn_bg = self.vis.create_oval(0, 0, 0, 0, fill=T["screen_card"], outline=T["screen_line"], width=2)
        self.hg_top = self.vis.create_polygon(0, 0, 0, 0, 0, 0, fill="", outline=T["screen_text"], width=2)
        self.hg_bot = self.vis.create_polygon(0, 0, 0, 0, 0, 0, fill="", outline=T["screen_text"], width=2)
        self.hg_cap_t = self.vis.create_line(0, 0, 0, 0, width=2, capstyle=tk.ROUND, fill=T["screen_text"])
        self.hg_cap_b = self.vis.create_line(0, 0, 0, 0, width=2, capstyle=tk.ROUND, fill=T["screen_text"])
        self.hg_sand = self.vis.create_oval(0, 0, 0, 0, fill=T["accent2"], outline="")
        self.hist_btn_dot = self.vis.create_oval(0, 0, 0, 0, fill=T["accent"], outline="", state="hidden")
        self.hist_btn_lbl = self.vis.create_text(0, 0, text="HISTORY", font=(MONO, 8, "bold"),
                                                 fill=T["screen_muted"], state="hidden")

        # 6 Semi-Transparent Hover-Pop Macro Buttons below the wave & mic
        self.macro_items = []
        for label, _ in MACROS:
            bg = self.vis.create_polygon(*([0] * 24), smooth=True, fill=T["screen_card"], outline=T["screen_line"], width=1)
            txt = self.vis.create_text(0, 0, text=label, font=(F, 9, "bold"), fill=T["screen_muted"])
            self.macro_items.append((bg, txt))

        # Compatibility dummy items
        self.title_item = self.vis.create_text(0, 0, text="", state="hidden")
        self.sub_item = self.vis.create_text(0, 0, text="", state="hidden")

        self.vis.bind("<Configure>", self._on_vis_resize)
        self.vis.bind("<Motion>", self._on_vis_motion)
        self.vis.bind("<Leave>", self._on_vis_leave)
        self.vis.bind("<Button-1>", self._on_vis_click)

        self._build_overlay()

        # ── ROW 2: Always-Available Typing Console Bar ──
        self.type_bar = tk.Frame(root, bg=T["panel"], highlightthickness=2, highlightbackground=T["chassis_edge"], padx=10, pady=8)
        self.type_bar.grid(row=2, column=0, sticky="ew", padx=22, pady=(0, 12))
        self.type_bar.columnconfigure(1, weight=1)

        # Mini horizontal 8-LED VU meter on the left of the typing bar
        self.vu = tk.Canvas(self.type_bar, width=82, height=18, bg=T["bezel"], highlightthickness=0)
        self.vu.grid(row=0, column=0, padx=(0, 10))
        self.vu_leds = []
        for i in range(8):
            x1 = 4 + i * 9.5
            led = self.vu.create_rectangle(x1, 4, x1 + 6.5, 14, fill=T["screen_grid"], outline="")
            self.vu_leds.append(led)

        self.entry_box = tk.Frame(self.type_bar, bg=T["screen"], highlightthickness=2, highlightbackground=T["chassis_edge"])
        self.entry_box.grid(row=0, column=1, sticky="ew")
        self.entry_box.columnconfigure(1, weight=1)

        self.prompt_lbl = tk.Label(self.entry_box, text=" >_ ", font=(MONO, 11, "bold"),
                                   fg=T["accent"], bg=T["screen"], padx=4)
        self.prompt_lbl.grid(row=0, column=0, padx=(6, 0))

        self.entry = tk.Entry(
            self.entry_box, font=(F, 11), bg=T["screen"], fg=T["screen_muted"],
            insertbackground=T["accent"], relief="flat", highlightthickness=0,
        )
        self.entry.grid(row=0, column=1, sticky="ew", ipady=8, padx=(2, 8))
        self.entry.bind("<Return>", lambda e: self._on_send())
        self.entry.bind("<Up>", self._on_entry_up)
        self.entry.bind("<Down>", self._on_entry_down)
        self.entry.bind("<FocusIn>", self._entry_focus_in)
        self.entry.bind("<FocusOut>", self._entry_focus_out)
        self._show_placeholder()

        send_w, self.send_btn = self._keycap(
            self.entry_box, "SEND ↵", self._on_send,
            bg=T["accent"], fg="#120E0A", hover=T["accent2"], lip=T["bezel"],
            font=(MONO, 9, "bold"), padx=14, pady=5,
        )
        send_w.grid(row=0, column=2, padx=5, pady=4)

        # ── ROW 3: In-Window Expandable History Tab (toggled by the Hourglass button!) ──
        self._build_history_drawer()
        self._chat_add_note("Press the Mic button (or Space) and say: please list the files")

    def _make_screw(self, parent):
        c = tk.Canvas(parent, width=14, height=14, bg=self.T["chassis"], highlightthickness=0)
        c.create_oval(1, 1, 13, 13, fill=self.T["key_lip"], outline=self.T["chassis_edge"])
        c.create_line(4, 10, 10, 4, fill=self.T["chassis"], width=1.5)
        return c

    def _build_history_drawer(self):
        T = self.T
        self.hist_drawer = tk.Frame(self.root, bg=T["panel"], highlightthickness=2, highlightbackground=T["chassis_edge"], padx=10, pady=8)
        self.hist_drawer.rowconfigure(1, weight=1)
        self.hist_drawer.columnconfigure(0, weight=1)

        # Top tab header + search + filters + close
        self.hist_tools = tk.Frame(self.hist_drawer, bg=T["panel"])
        self.hist_tools.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self.hist_tools.columnconfigure(1, weight=1)

        self.hist_title_lbl = tk.Label(self.hist_tools, text="HISTORY TAB (0)", font=(MONO, 9, "bold"),
                                       fg=T["accent"], bg=T["panel"])
        self.hist_title_lbl.grid(row=0, column=0, padx=(2, 10))

        self.hist_search_wrap = tk.Frame(self.hist_tools, bg=T["key"], highlightthickness=1, highlightbackground=T["chassis_edge"])
        self.hist_search_wrap.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        self.hist_search_wrap.columnconfigure(0, weight=1)

        self.hist_search = tk.Entry(
            self.hist_search_wrap, font=(F, 9), bg=T["key"], fg=T["ink_muted"],
            insertbackground=T["accent"], relief="flat", highlightthickness=0,
        )
        self.hist_search.grid(row=0, column=0, sticky="ew", padx=8, ipady=4)
        self.hist_search.bind("<FocusIn>", self._search_focus_in)
        self.hist_search.bind("<FocusOut>", self._search_focus_out)
        self.hist_search.bind("<KeyRelease>", lambda e: self._render_history())
        self._show_search_placeholder()

        self.filter_bar = tk.Frame(self.hist_tools, bg=T["panel"])
        self.filter_bar.grid(row=0, column=2)
        self.filter_btns = {}
        for key, lbl in (("all", "All"), ("you", "You"), ("uvs", "UVS")):
            fw, fb = self._keycap(self.filter_bar, lbl, lambda k=key: self._set_history_filter(k),
                                  font=(MONO, 8, "bold"), padx=8, pady=3)
            fw.pack(side="left", padx=2)
            self.filter_btns[key] = fb

        cw, self.clear_btn = self._keycap(
            self.filter_bar, "Clear", self._clear_chat,
            font=(MONO, 8, "bold"), padx=8, pady=3,
        )
        cw.pack(side="left", padx=(6, 4))

        xw, self.close_hist_btn = self._keycap(
            self.filter_bar, "Hide ▾", self._toggle_history,
            font=(MONO, 8, "bold"), padx=8, pady=3,
        )
        xw.pack(side="left")

        scroll_wrap = tk.Frame(self.hist_drawer, bg=T["chassis"], highlightthickness=1, highlightbackground=T["chassis_edge"])
        scroll_wrap.grid(row=1, column=0, sticky="nsew")
        scroll_wrap.rowconfigure(0, weight=1)
        scroll_wrap.columnconfigure(0, weight=1)
        self.hist_scroll_wrap = scroll_wrap

        self.hist_canvas = tk.Canvas(scroll_wrap, bg=T["chassis"], highlightthickness=0, height=175)
        self.hist_canvas.grid(row=0, column=0, sticky="nsew")
        sb = tk.Scrollbar(scroll_wrap, orient="vertical", command=self.hist_canvas.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.hist_canvas.configure(yscrollcommand=sb.set)

        self.hist_inner = tk.Frame(self.hist_canvas, bg=T["chassis"])
        self.hist_win = self.hist_canvas.create_window((0, 0), window=self.hist_inner, anchor="nw")
        self.hist_inner.bind("<Configure>", lambda e: self.hist_canvas.configure(scrollregion=self.hist_canvas.bbox("all")))
        self.hist_canvas.bind("<Configure>", lambda e: self.hist_canvas.itemconfig(self.hist_win, width=e.width))

    def _build_overlay(self):
        T = self.T
        self.overlay = tk.Frame(self.bezel_frame, bg=T["screen_card"], highlightthickness=2, highlightbackground=T["red"])
        self.ov_title = tk.Label(self.overlay, text="CONFIRM ACTION", font=(MONO, 13, "bold"), fg=T["red"], bg=T["screen_card"])
        self.ov_title.pack(padx=28, pady=(14, 4))
        self.ov_text = tk.Label(self.overlay, text="", font=(F, 12), fg=T["screen_text"], bg=T["screen_card"],
                                wraplength=420, justify="center")
        self.ov_text.pack(padx=28, pady=4)
        self.ov_buttons = tk.Frame(self.overlay, bg=T["screen_card"])
        yw, self.ov_yes = self._keycap(self.ov_buttons, "Yes, proceed (Y)", None, bg=T["green"], fg="#101414", hover="#6EE7B7", lip=T["bezel"], padx=18, pady=7)
        nw, self.ov_no = self._keycap(self.ov_buttons, "Cancel (N)", None, bg=T["screen_line"], fg=T["screen_text"], hover=T["screen_muted"], lip=T["bezel"], padx=18, pady=7)
        yw.pack(side="left", padx=6)
        nw.pack(side="left", padx=6)
        self.ov_hint = tk.Label(self.overlay, text="Say  yes  or  no", font=(MONO, 11, "bold"), fg=T["screen_muted"], bg=T["screen_card"])

    # -------------------------------------------------------------- shortcuts
    def _bind_shortcuts(self):
        r = self.root
        r.bind("<space>", self._on_space)
        r.bind("<Control-l>", lambda e: self._clear_chat())
        r.bind("<Control-L>", lambda e: self._clear_chat())
        r.bind("<KeyPress-m>", self._on_key_m)
        r.bind("<KeyPress-M>", self._on_key_m)
        r.bind("<KeyPress-h>", self._on_key_h)
        r.bind("<KeyPress-H>", self._on_key_h)
        r.bind("<KeyPress-y>", lambda e: self._on_confirm_key(True, e))
        r.bind("<KeyPress-Y>", lambda e: self._on_confirm_key(True, e))
        r.bind("<KeyPress-n>", lambda e: self._on_confirm_key(False, e))
        r.bind("<KeyPress-N>", lambda e: self._on_confirm_key(False, e))
        r.bind("<Escape>", self._on_escape)
        r.bind_all("<MouseWheel>", self._on_mousewheel)
        r.bind_all("<Button-4>", lambda e: self._on_mousewheel(e, -2))
        r.bind_all("<Button-5>", lambda e: self._on_mousewheel(e, 2))

    def _is_descendant(self, widget, ancestor):
        while widget is not None:
            if widget is ancestor:
                return True
            widget = getattr(widget, "master", None)
        return False

    def _on_mousewheel(self, event, linux_step=None):
        x, y = self.root.winfo_pointerxy()
        w = self.root.winfo_containing(x, y)
        if w is None:
            return
        step = linux_step if linux_step is not None else (-1 if event.delta > 0 else 1)
        if self.history_open and self._is_descendant(w, self.hist_canvas):
            self.hist_canvas.yview_scroll(step, "units")

    def _on_space(self, event):
        if isinstance(self.root.focus_get(), tk.Entry):
            return
        self._on_listen()

    def _on_key_m(self, event):
        if isinstance(self.root.focus_get(), tk.Entry):
            return
        self._toggle_mute()

    def _on_key_h(self, event):
        if isinstance(self.root.focus_get(), tk.Entry):
            return
        self._toggle_history()

    def _on_confirm_key(self, val, event):
        if isinstance(self.root.focus_get(), tk.Entry):
            return
        if self.confirming and self._confirm_box is not None and self._confirm_done is not None:
            self._answer(self._confirm_box, self._confirm_done, val)

    def _on_escape(self, event):
        if self.confirming and self._confirm_box is not None and self._confirm_done is not None:
            self._answer(self._confirm_box, self._confirm_done, False)
        elif isinstance(self.root.focus_get(), tk.Entry):
            self.root.focus_set()

    # --------------------------------------------------------------- themes
    def _cycle_theme(self):
        self.theme_idx = (self.theme_idx + 1) % len(THEME_ORDER)
        self.T = THEMES[THEME_ORDER[self.theme_idx]]
        self._apply_theme()

    def _apply_theme(self):
        T = self.T
        self.root.configure(bg=T["chassis"])
        self.top_bar.config(bg=T["chassis"])
        self.led_canvas.config(bg=T["chassis"])
        self.model_lbl.config(fg=T["ink"], bg=T["chassis"])
        self.sub_lbl.config(fg=T["ink_muted"], bg=T["chassis"])
        self.pill.config(bg=T["bezel"])

        for sc in (self.screw_tl, self.screw_tr):
            sc.config(bg=T["chassis"])

        self._recolor_key(self.theme_btn, T["key"], T["ink"], T["key_hover"], T["key_lip"])
        self.theme_btn.config(text=f"DECK: {T['label']}")
        self._recolor_key(self.mute_btn, T["key"], T["ink_muted"] if self.muted else T["green"], T["key_hover"], T["key_lip"])

        self.bezel_frame.config(bg=T["bezel"], highlightbackground=T["chassis_edge"])
        self.vis.config(bg=T["screen"])
        for gl in self.grid_lines:
            self.vis.itemconfig(gl, fill=T["screen_grid"])
        for m in self.mote_items:
            self.vis.itemconfig(m, fill=T["screen_grid"])

        self.vis.itemconfig(self.mic_halo, fill=T["screen"])
        self.vis.itemconfig(self.bubble_shape, fill=T["bubble_bg"], outline=T["bubble_edge"])
        self.vis.itemconfig(self.bubble_tail, fill=T["bubble_bg"])
        for l in self.cloud_out_lobes + [self.puff1_out, self.puff2_out]:
            self.vis.itemconfig(l, fill=T["bubble_edge"])
        for l in self.cloud_in_lobes + [self.cloud_center, self.puff1_in, self.puff2_in]:
            self.vis.itemconfig(l, fill=T["bubble_bg"])
        self.vis.itemconfig(self.bubble_tag_item, fill=T["accent2"])
        self.vis.itemconfig(self.bubble_close_bg, fill=T["screen_card"])
        self.vis.itemconfig(self.bubble_close_txt, fill=T["screen_muted"])
        self.vis.itemconfig(self.bubble_item, fill=T["screen_text"])
        self.vis.itemconfig(self.heard_txt, fill=T["screen_muted"])
        self.avatar.set_theme(T["avatar"])

        self.type_bar.config(bg=T["panel"], highlightbackground=T["chassis_edge"])
        self.vu.config(bg=T["bezel"])
        self.entry_box.config(bg=T["screen"], highlightbackground=T["chassis_edge"])
        self.prompt_lbl.config(fg=T["accent"], bg=T["screen"])
        self.entry.config(
            bg=T["screen"],
            fg=T["screen_muted"] if self.entry_has_placeholder else T["screen_text"],
            insertbackground=T["accent"],
        )
        self._recolor_key(self.send_btn, T["accent"], "#120E0A", T["accent2"], T["bezel"])

        # History drawer
        self.hist_drawer.config(bg=T["panel"], highlightbackground=T["chassis_edge"])
        self.hist_tools.config(bg=T["panel"])
        self.hist_title_lbl.config(fg=T["accent"], bg=T["panel"])
        self.filter_bar.config(bg=T["panel"])
        self.hist_scroll_wrap.config(bg=T["chassis"], highlightbackground=T["chassis_edge"])
        self.hist_canvas.config(bg=T["chassis"])
        self.hist_inner.config(bg=T["chassis"])
        self.hist_search_wrap.config(bg=T["key"], highlightbackground=T["chassis_edge"])
        self.hist_search.config(
            bg=T["key"],
            fg=T["ink_muted"] if self.search_has_placeholder else T["ink"],
            insertbackground=T["accent"],
        )
        self._recolor_key(self.clear_btn, T["key"], T["red"], T["key_hover"], T["key_lip"])
        self._recolor_key(self.close_hist_btn, T["key"], T["ink_muted"], T["key_hover"], T["key_lip"])

        # Overlay
        self.overlay.config(bg=T["screen_card"], highlightbackground=T["red"])
        self.ov_title.config(fg=T["red"], bg=T["screen_card"])
        self.ov_text.config(fg=T["screen_text"], bg=T["screen_card"])
        self.ov_buttons.config(bg=T["screen_card"])
        self.ov_hint.config(fg=T["screen_muted"], bg=T["screen_card"])
        self._recolor_key(self.ov_yes, T["green"], "#101414", "#6EE7B7", T["bezel"])
        self._recolor_key(self.ov_no, T["screen_line"], T["screen_text"], T["screen_muted"], T["bezel"])

        self._refresh_filter_buttons()
        self._apply_state(self.state)
        self._render_history()

    # ------------------------------------------------------------ history tab
    def _memory_thought(self):
        cmds = [r["text"] for r in self.history_records if r["kind"] == "you"]
        if not cmds:
            return "Hmm... let me think back. We haven't run any commands yet!"
        last = cmds[-1]
        if len(last) > 48:
            last = last[:45] + "..."
        return f"Hmm... let me remember! We've done {len(cmds)} command{'s' if len(cmds) != 1 else ''} — last one was \"{last}\"."

    def _toggle_history(self):
        self.history_open = not self.history_open
        if self.history_open:
            self.unread_history = 0
            self.hist_drawer.grid(row=3, column=0, sticky="ew", padx=22, pady=(0, 14))
            self._render_history()
            if not self.busy:
                self._pop_bubble(self._memory_thought(), tag="MEMORY", style="thought")
        else:
            self.hist_drawer.grid_forget()
            if not self.busy and self.bubble_style == "thought":
                self._pop_bubble("Back and ready! What's next?", tag="MOCHI", style="speech")

    def _set_history_filter(self, kind):
        self.history_filter = kind
        self._refresh_filter_buttons()
        self._render_history()

    def _refresh_filter_buttons(self):
        T = self.T
        for k, btn in self.filter_btns.items():
            if k == self.history_filter:
                self._recolor_key(btn, T["accent"], "#120E0A", T["accent2"], T["bezel"])
            else:
                self._recolor_key(btn, T["key"], T["ink_muted"], T["key_hover"], T["key_lip"])

    def _update_hist_count(self):
        cmd_count = sum(1 for r in self.history_records if r["kind"] == "you")
        self.hist_title_lbl.config(text=f"HISTORY TAB ({cmd_count})")

    def _chat_add_you(self, text):
        self.history_records.append({"kind": "you", "time": time.strftime("%H:%M:%S"), "text": text})
        if not self.cmd_history or self.cmd_history[-1] != text:
            self.cmd_history.append(text)
        self.cmd_hist_idx = -1
        self._trim_and_render_history()

    def _chat_add_uvs(self, label, reply):
        self.history_records.append({"kind": "uvs", "time": time.strftime("%H:%M:%S"), "label": label, "text": reply})
        if not self.history_open:
            self.unread_history += 1
        self._trim_and_render_history()

    def _chat_add_note(self, text):
        self.history_records.append({"kind": "note", "time": time.strftime("%H:%M:%S"), "text": text})
        self._trim_and_render_history()

    def _trim_and_render_history(self):
        if len(self.history_records) > 120:
            self.history_records = self.history_records[-120:]
        self._update_hist_count()
        self._render_history()

    def _render_history(self):
        for w in self.hist_inner.winfo_children():
            w.destroy()
        T = self.T
        query = "" if self.search_has_placeholder else self.hist_search.get().strip().lower()
        shown = 0
        for rec in self.history_records:
            kind = rec["kind"]
            if self.history_filter != "all" and kind != self.history_filter:
                continue
            hay = (rec.get("text", "") + " " + rec.get("label", "")).lower()
            if query and query not in hay:
                continue
            shown += 1

            if kind == "note":
                tk.Label(self.hist_inner, text=rec["text"], font=(F, 9, "italic"),
                         fg=T["ink_muted"], bg=T["chassis"], pady=3).pack(fill="x", padx=8, pady=2)
                continue

            if kind == "you":
                card = tk.Frame(self.hist_inner, bg=T["you_bg"], highlightthickness=1, highlightbackground=T["chassis_edge"])
                card.pack(fill="x", padx=(60, 8), pady=3)
                top = tk.Frame(card, bg=T["you_bg"])
                top.pack(fill="x", padx=8, pady=(5, 1))
                tk.Label(top, text="YOU", font=(MONO, 8, "bold"), fg=T["accent"], bg=T["you_bg"]).pack(side="left")
                tk.Label(top, text=f" {rec['time']}", font=(MONO, 8), fg=T["ink_muted"], bg=T["you_bg"]).pack(side="left")

                cmd = rec["text"]
                ew, _ = self._keycap(top, "✎", lambda s=cmd: self._fill_entry(s),
                                     bg=T["panel"], fg=T["ink_muted"], hover=T["key_hover"], lip=T["chassis_edge"],
                                     font=(F, 8, "bold"), padx=6, pady=1)
                ew.pack(side="right", padx=(4, 0))
                rw, _ = self._keycap(top, "↻ Run", lambda s=cmd: self._send_text(s),
                                     bg=T["panel"], fg=T["accent"], hover=T["key_hover"], lip=T["chassis_edge"],
                                     font=(MONO, 8, "bold"), padx=7, pady=1)
                rw.pack(side="right")

                tk.Label(card, text=cmd, font=(F, 10), fg=T["ink"], bg=T["you_bg"],
                         anchor="w", justify="left", wraplength=740).pack(fill="x", padx=8, pady=(0, 6))
            else:
                card = tk.Frame(self.hist_inner, bg=T["uvs_bg"], highlightthickness=1, highlightbackground=T["chassis_edge"])
                card.pack(fill="x", padx=(8, 60), pady=3)
                top = tk.Frame(card, bg=T["uvs_bg"])
                top.pack(fill="x", padx=8, pady=(5, 1))
                tk.Label(top, text="MOCHI", font=(MONO, 8, "bold"), fg=T["accent2"], bg=T["uvs_bg"]).pack(side="left")
                tk.Label(top, text=f" {rec['time']}", font=(MONO, 8), fg=T["ink_muted"], bg=T["uvs_bg"]).pack(side="left")

                label = rec.get("label", "")
                if label:
                    badge_fg = T["red"] if ("UNKNOWN" in label or label == "-") else T["green"]
                    tk.Label(top, text=f"[{label}]", font=(MONO, 8, "bold"),
                             fg=badge_fg, bg=T["uvs_bg"]).pack(side="right")

                tk.Label(card, text=rec["text"], font=(F, 10), fg=T["ink"], bg=T["uvs_bg"],
                         anchor="w", justify="left", wraplength=740).pack(fill="x", padx=8, pady=(0, 6))

        if shown == 0:
            tk.Label(self.hist_inner, text="No matching history entries yet.",
                     font=(F, 9, "italic"), fg=T["ink_muted"], bg=T["chassis"], pady=16).pack(fill="x")

        self.hist_canvas.update_idletasks()
        self.hist_canvas.yview_moveto(1.0)

    def _clear_chat(self):
        self.history_records.clear()
        self.unread_history = 0
        self._update_hist_count()
        self._render_history()
        self.vis.itemconfig(self.heard_txt, text="")
        self.vis.itemconfig(self.intent_txt, text="")
        self._pop_bubble("Clean slate! All history cleared.", tag="CONSOLE", style="thought" if self.history_open else "speech")

    # -------------------------------------------------------- small actions
    def _toggle_mute(self):
        self.muted = not self.muted
        self.mute_btn.config(text="VOICE: OFF" if self.muted else "VOICE: ON")
        fg = self.T["ink_muted"] if self.muted else self.T["green"]
        self.mute_btn.cfg["fg"] = fg
        self.mute_btn.config(fg=fg)

    def _show_placeholder(self):
        self.entry.delete(0, "end")
        self.entry.insert(0, PLACEHOLDER)
        self.entry.config(fg=self.T["screen_muted"])
        self.entry_has_placeholder = True

    def _entry_focus_in(self, event):
        if self.entry_has_placeholder:
            self.entry.delete(0, "end")
            self.entry.config(fg=self.T["screen_text"])
            self.entry_has_placeholder = False

    def _entry_focus_out(self, event):
        if not self.entry.get().strip():
            self._show_placeholder()

    def _fill_entry(self, text):
        self._entry_focus_in(None)
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        self.entry.focus_set()
        self.entry.icursor("end")

    def _on_entry_up(self, event):
        if not self.cmd_history:
            return "break"
        if self.cmd_hist_idx == -1:
            self.cmd_hist_idx = len(self.cmd_history) - 1
        elif self.cmd_hist_idx > 0:
            self.cmd_hist_idx -= 1
        self._fill_entry(self.cmd_history[self.cmd_hist_idx])
        return "break"

    def _on_entry_down(self, event):
        if not self.cmd_history or self.cmd_hist_idx == -1:
            return "break"
        if self.cmd_hist_idx < len(self.cmd_history) - 1:
            self.cmd_hist_idx += 1
            self._fill_entry(self.cmd_history[self.cmd_hist_idx])
        else:
            self.cmd_hist_idx = -1
            self.entry.delete(0, "end")
        return "break"

    def _show_search_placeholder(self):
        self.hist_search.delete(0, "end")
        self.hist_search.insert(0, HIST_SEARCH_PLACEHOLDER)
        self.hist_search.config(fg=self.T["ink_muted"])
        self.search_has_placeholder = True

    def _search_focus_in(self, event):
        if self.search_has_placeholder:
            self.hist_search.delete(0, "end")
            self.hist_search.config(fg=self.T["ink"])
            self.search_has_placeholder = False

    def _search_focus_out(self, event):
        if not self.hist_search.get().strip():
            self._show_search_placeholder()
            self._render_history()

    # ---------------------------------------------------- viewport events
    def _layout_geometry(self):
        """Compute responsive centers for Mochi, wave/Mic, History button, and 6 macro pills."""
        w, h = self.vw, self.vh
        ax = max(125, int(w * 0.20))
        ay = max(92, min(145, int(h * 0.28)))
        self.avatar.move(ax, ay)

        wave_cy = h - 102
        self.mic_center = (w / 2.0, float(wave_cy))

        by2 = max(132, min(176, wave_cy - 76))
        hx = w - 42
        hy = min(wave_cy - 50, by2 + 40)
        self.hist_btn_center = (hx, hy)

        # Position subtle last-heard readout on the left above the wave
        hy_txt = min(wave_cy - 64, ay + 66)
        self.vis.coords(self.heard_txt, 26, hy_txt)
        self.vis.coords(self.intent_txt, 26, hy_txt + 19)

    def _on_vis_resize(self, event):
        self.vw, self.vh = max(560, event.width), max(320, event.height)

        for gl in self.grid_lines:
            self.vis.delete(gl)
        self.grid_lines.clear()
        col = self.T["screen_grid"]
        for x in range(40, self.vw, 48):
            self.grid_lines.append(self.vis.create_line(x, 0, x, self.vh, fill=col))
        for y in range(36, self.vh, 48):
            self.grid_lines.append(self.vis.create_line(0, y, self.vw, y, fill=col))
        for gl in self.grid_lines:
            self.vis.tag_lower(gl)

        self._layout_geometry()
        step = (self.vw - 72) / (BARS - 1)
        for item in self.bar_items:
            self.vis.itemconfig(item, width=max(3, min(7, step * 0.45)))

    def _on_vis_motion(self, event):
        x, y = event.x, event.y
        mx, my = self.mic_center
        hx, hy = self.hist_btn_center

        # History button hover + force Mochi to look toward cursor when near History button
        near_hist = (x - hx) ** 2 + (y - hy) ** 2 <= 78 ** 2
        self.hist_btn_hover = (x - hx) ** 2 + (y - hy) ** 2 <= 25 ** 2

        self.avatar.set_pointer(x, y, force=near_hist)
        on_avatar = self.avatar.hit_test(x, y)
        self.avatar.set_hover(on_avatar)

        # Centered Mic hover
        self.mic_hover = (x - mx) ** 2 + (y - my) ** 2 <= 44 ** 2

        # Bubble close hover
        on_close = False
        if self.bubble_visible:
            cx, cy = self.bubble_close_pos
            on_close = (x - cx) ** 2 + (y - cy) ** 2 <= 14 ** 2
        self.bubble_hover_close = on_close

        # Hover zone under sound wave & mic for the 6 macro buttons
        self.macro_zone_hover = (y >= my - 34)
        self.macro_hover_idx = -1
        for idx, (x1, y1, x2, y2) in enumerate(self.macro_boxes):
            if x1 <= x <= x2 and y1 <= y <= y2:
                self.macro_hover_idx = idx
                self.macro_zone_hover = True
                break

        clickable = (
            on_avatar
            or on_close
            or self.hist_btn_hover
            or (self.mic_hover and self._mic_enabled())
            or (self.macro_hover_idx >= 0 and not self.busy)
        )
        self.vis.config(cursor="hand2" if clickable else "")

    def _on_vis_leave(self, event):
        self.avatar.set_pointer(None, None, force=False)
        self.avatar.set_hover(False)
        self.bubble_hover_close = False
        self.mic_hover = False
        self.hist_btn_hover = False
        self.macro_zone_hover = False
        self.macro_hover_idx = -1
        self.vis.config(cursor="")

    def _on_vis_click(self, event):
        x, y = event.x, event.y

        # 1. Close button on bubble
        if self.bubble_visible:
            cx, cy = self.bubble_close_pos
            if (x - cx) ** 2 + (y - cy) ** 2 <= 14 ** 2:
                self.bubble_visible = False
                return

        # 2. Circular Hourglass History button
        hx, hy = self.hist_btn_center
        if (x - hx) ** 2 + (y - hy) ** 2 <= 25 ** 2:
            self._toggle_history()
            return

        # 3. Centered Mic button in sound wave
        mx, my = self.mic_center
        if (x - mx) ** 2 + (y - my) ** 2 <= 44 ** 2:
            self.mic_press = 1.0
            self._on_listen()
            return

        # 4. 6 Hover-pop Macro buttons below the wave
        for idx, (x1, y1, x2, y2) in enumerate(self.macro_boxes):
            if x1 <= x <= x2 and y1 <= y <= y2:
                self._send_text(MACROS[idx][1])
                return

        # 5. Mochi poke interaction
        if self.avatar.hit_test(x, y):
            self.avatar.poke()
            if not self.busy:
                if self.history_open:
                    self._pop_bubble(self._memory_thought(), tag="MEMORY", style="thought")
                else:
                    self._pop_bubble(random.choice(POKE_QUIPS), tag="TIP", style="speech")
            elif not self.bubble_visible:
                self.bubble_visible = True
                self.bubble_scale = 0.25
                self.bubble_vel = 0.25

    # --------------------------------------------------------- bubble helpers
    def _pop_bubble(self, text, speak_it=False, tag="MOCHI", style="speech"):
        self.bubble_text = text
        self.bubble_tag = tag
        self.bubble_style = style
        self.bubble_t0 = time.time()
        self.bubble_mode = ("wait" if HAS_TTS_CALLBACK else "type") if speak_it else "full"
        self.bubble_visible = True
        self.bubble_scale = 0.20
        self.bubble_vel = 0.28
        self.bubble_shown = None

    # ----------------------------------------------------------------- state
    def _apply_state(self, name, sub=None):
        self.state = name
        self.state_t0 = time.time()
        color, title, line = self._state_meta(name)
        self.vis.itemconfig(self.title_item, text=title, fill=color)
        self.vis.itemconfig(self.sub_item, text=sub or line)
        self.pill.config(text=f"● {title}", fg=color)
        self.led_canvas.itemconfig(self.led_dot, fill=color)
        self._refresh_controls()

    def _mic_enabled(self):
        return not self.busy and self.listen is not None

    def _refresh_controls(self):
        free = not self.busy
        self._enable_key(self.send_btn, free)

    # ----------------------------------------- main thread: poll worker queue
    def _poll(self):
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "state":
                    self._apply_state(event[1])
                elif kind == "heard":
                    self._chat_add_you(event[1])
                    short = event[1] if len(event[1]) <= 42 else event[1][:39] + "..."
                    self.vis.itemconfig(self.heard_txt, text=f'> "{short}"')
                elif kind == "result":
                    self._chat_add_uvs(event[1], event[2])
                    col = self.T["red"] if ("UNKNOWN" in event[1] or event[1] == "-") else self.T["green"]
                    self.vis.itemconfig(self.intent_txt, text=f"[{event[1]}]", fill=col)
                elif kind == "note":
                    self._chat_add_note(event[1])
                elif kind == "ask":
                    self.confirming = True
                    self._confirm_box, self._confirm_done = event[2], event[3]
                    self._show_overlay(event[1], event[2], event[3])
                elif kind == "ask_voice":
                    self.confirming = True
                    self._confirm_box, self._confirm_done = None, None
                    self._show_overlay(event[1], None, None)
                elif kind == "ask_end":
                    self.confirming = False
                    self._confirm_box, self._confirm_done = None, None
                    self.overlay.place_forget()
                elif kind == "bubble":
                    tag = event[3] if len(event) > 3 else "MOCHI"
                    style = event[4] if len(event) > 4 else "speech"
                    self._pop_bubble(event[1], event[2], tag=tag, style=style)
                elif kind == "bubble_type":
                    self.bubble_mode = "type"
                elif kind == "bubble_done":
                    self.bubble_mode = "full"
                elif kind == "mood":
                    self.mood, self.mood_until = event[1], float("inf")
                elif kind == "ready":
                    if self.listen is None:
                        self._pop_bubble("Mic engine unavailable — type commands below!", tag="MODE")
                    self._apply_state("idle" if self.listen is not None else "typing")
                elif kind == "idle":
                    self.busy = False
                    self.confirming = False
                    self._confirm_box, self._confirm_done = None, None
                    self.overlay.place_forget()
                    if self.mood:
                        self.mood_until = time.time() + 2.0
                    self._apply_state("idle" if self.listen is not None else "typing")
        except queue.Empty:
            pass
        self.root.after(45, self._poll)

    def _show_overlay(self, question, box, done):
        text = question.replace(" Say yes or no.", "")
        if text.startswith("Are you sure you want to "):
            text = text[len("Are you sure you want to "):]
            text = text[:1].upper() + text[1:]
        self.ov_text.config(text=text)
        if box is None:
            self.ov_buttons.pack_forget()
            self.ov_hint.pack(pady=(6, 14))
        else:
            self.ov_hint.pack_forget()
            self.ov_buttons.pack(pady=(8, 14))
            self.ov_yes.cfg["command"] = lambda: self._answer(box, done, True)
            self.ov_no.cfg["command"] = lambda: self._answer(box, done, False)
            self.root.focus_set()
        self.overlay.place(relx=0.5, rely=0.56, anchor="center")

    def _answer(self, box, done, value):
        box["answer"] = value
        self.confirming = False
        self._confirm_box, self._confirm_done = None, None
        self.overlay.place_forget()
        done.set()

    # ---------------------------------------------------- animation (30 fps)
    def _mic_level(self, now):
        if not self.has_level:
            return 0.25 + 0.2 * math.sin(now * 6)
        if now - self.mic_t0 > 0.6:
            return 0.0
        index = max(0, min(int((now - self.mic_t0) / 0.0625), len(self.mic_levels) - 1))
        return min(1.0, max(0.0, self.mic_levels[index] - MIC_NOISE_FLOOR) * MIC_GAIN)

    def _speech_level(self, now):
        if self.env:
            index = int((now - self.env_t0) * FPS)
            return self.env[index] if 0 <= index < len(self.env) else 0.0
        if not HAS_TTS_CALLBACK:
            return 0.3 + 0.35 * abs(math.sin(now * 9)) * random.random()
        return 0.0

    def _expression(self, now):
        if self.mood and now > self.mood_until:
            self.mood = None
        if self.confirming:
            return "worried"
        if self.state in ("listening", "thinking"):
            return self.state
        if self.state == "error":
            return "dizzy"
        if self.state == "loading":
            return "sleepy"
        if self.mood:
            return self.mood
        if self.history_open:
            return "remembering"
        return "neutral"

    def _bubble_text_now(self, now):
        text, mode = self.bubble_text, self.bubble_mode
        if mode == "wait":
            return "." * (1 + int(now * 3.5) % 3)
        if mode == "type":
            duration = len(self.env) / FPS if self.env else len(text) * 0.065 + 0.35
            start = self.env_t0 if self.env else self.bubble_t0
            fraction = (now - start) / max(0.28, duration)
            return text[: int(len(text) * max(0.0, min(1.0, fraction * 1.05)))]
        return text

    def _targets(self, now):
        st, p, c = self.state, self.phase, BARS // 2
        out = [0.0] * BARS
        if st in ("listening", "speaking"):
            self.hist.appendleft(self._mic_level(now) if st == "listening" else self._speech_level(now))
            for i in range(BARS):
                k = abs(i - c)
                base = self.hist[k] if k < len(self.hist) else 0.0
                taper = 0.30 + 0.70 * math.cos(k / c * math.pi / 2)
                out[i] = base * taper * (0.85 + 0.15 * math.sin(p * 1.8 + i * 0.8))
        elif st == "thinking":
            for i in range(BARS):
                out[i] = 0.08 + 0.34 * max(0.0, math.sin(p * 1.5 - i * 0.3)) ** 2
        elif st == "confirm":
            for i in range(BARS):
                out[i] = 0.11 + 0.08 * math.sin(p * 1.3) + 0.14 * max(0.0, math.sin(p * 2.1 - abs(i - c) * 0.4))
        elif st == "loading":
            for i in range(BARS):
                out[i] = 0.06 + 0.10 * (0.5 + 0.5 * math.sin(p * 0.9 - i * 0.38))
        else:
            for i in range(BARS):
                out[i] = 0.03 + 0.025 * math.sin(p * 0.6 + i * 0.35)
        return out

    def _tick(self):
        try:
            self._frame()
        except Exception as error:
            print("[gui] animation error:", error)
        self.root.after(TICK_MS, self._tick)

    def _frame(self):
        now = time.time()
        T = self.T
        self.phase += 0.12
        self.mic_press *= 0.72

        if self.state in ("listening", "thinking", "speaking"):
            elapsed = now - self.state_t0
            color, title, _ = self._state_meta(self.state)
            self.pill.config(text=f"● {title} {elapsed:0.1f}s", fg=color)

        target_color = self._state_meta(self.state)[0]
        self.color_now = _mix(self.color_now, target_color, 0.18)

        led_col = self.color_now if (self.state != "listening" or int(now * 4) % 2 == 0) else T["bezel"]
        self.led_canvas.itemconfig(self.led_dot, fill=led_col)

        # Ambient dust motes
        w, h = self.vw, self.vh
        energy = 2.8 if self.state in ("listening", "speaking", "thinking") else 1.0
        for item, m in zip(self.mote_items, self.motes):
            m["x"] = (m["x"] + m["vx"] * energy * 0.08) % 1.0
            m["y"] = (m["y"] + m["vy"] * energy * 0.08) % 1.0
            mx, my = m["x"] * w, m["y"] * h
            r = m["r"] + 0.5 * math.sin(now * 2 + m["p"])
            self.vis.coords(item, mx - r, my - r, mx + r, my + r)
            self.vis.itemconfig(item, fill=_mix(T["screen_grid"], self.color_now, 0.45 if energy > 1 else 0.15))

        # Mochi
        self.mouth += ((self._speech_level(now) if self.state == "speaking" else 0.0) - self.mouth) * 0.6
        cur_level = self.hist[0] if self.state == "listening" else (self._speech_level(now) if self.state == "speaking" else 0.0)
        self.avatar.draw(
            now, self._expression(now), self.color_now,
            mouth=self.mouth,
            level=self.hist[0] if self.state == "listening" else 0.0,
        )

        # Pop-up Speech Bubble or Comic Cloud Thought Bubble
        self._draw_bubble(now)

        # Horizontal Sound Wave (with centered Mic parting smoothly in the middle)
        targets = self._targets(now)
        rate = 0.55 if self.state in ("listening", "speaking") else 0.25
        for i in range(BARS):
            self.disp[i] += (targets[i] - self.disp[i]) * rate

        pad = 34
        step = (w - 2 * pad) / (BARS - 1)
        mic_x, mic_y = self.mic_center
        max_half = 24 if h < 380 else 32

        wave_pts = []
        for i, item in enumerate(self.bar_items):
            x = pad + i * step
            dx_mid = abs(x - mic_x)
            # Smoothly taper/hide bars inside the centered Mic button halo
            if dx_mid < 50:
                self.vis.itemconfig(item, state="hidden")
                wave_pts.extend((x, mic_y))
                continue
            self.vis.itemconfig(item, state="normal")
            edge_fade = min(1.0, (dx_mid - 50) / 30.0)
            half = 2 + self.disp[i] * max_half * edge_fade
            self.vis.coords(item, x, mic_y - half, x, mic_y + half)
            self.vis.itemconfig(item, fill=_mix(self.color_now, T["accent2"], min(0.65, self.disp[i] * 0.75)))
            wave_pts.extend((x, mic_y + math.sin(self.phase * 1.4 + i * 0.35) * (2.5 + self.disp[i] * 13) * edge_fade))

        self.vis.coords(self.wave_line, *wave_pts)
        self.vis.itemconfig(self.wave_line, fill=_mix(T["screen_line"], self.color_now, 0.45))

        # Centered Mic in the wave + Hourglass History button + 6 Hover-pop macros + VU bar
        self._draw_mic(now)
        self._draw_history_btn(now)
        self._draw_macros(now)
        self._draw_vu(cur_level)

    def _draw_bubble(self, now):
        T = self.T
        speech_items = (self.bubble_shadow, self.bubble_shape, self.bubble_tail, self.bubble_bar)
        cloud_items = (
            self.cloud_out_lobes + self.cloud_in_lobes
            + [self.cloud_center, self.puff1_out, self.puff1_in, self.puff2_out, self.puff2_in]
        )
        shared_items = (self.bubble_tag_item, self.bubble_close_bg, self.bubble_close_txt, self.bubble_item)

        if not self.bubble_visible:
            for item in speech_items + tuple(cloud_items) + shared_items:
                self.vis.itemconfig(item, state="hidden")
            return

        self.bubble_vel += (1.0 - self.bubble_scale) * 0.28
        self.bubble_vel *= 0.68
        self.bubble_scale = max(0.15, self.bubble_scale + self.bubble_vel)
        s = self.bubble_scale

        mx, my = self.avatar.get_pos()
        bx1 = max(252, int(mx + 84))
        bx2 = max(bx1 + 220, self.vw - 26)
        by1 = 18
        wave_cy = self.mic_center[1]
        by2 = max(132, min(176, int(wave_cy - 76)))
        self.bubble_bounds = (bx1, by1, bx2, by2)

        ax, ay = bx1, max(by1 + 26, min(by2 - 26, my - 4))
        sx1 = ax + (bx1 - ax) * s
        sy1 = ay + (by1 - ay) * s
        sx2 = ax + (bx2 - ax) * s
        sy2 = ay + (by2 - ay) * s
        if sx2 - sx1 < 36 or sy2 - sy1 < 36:
            return

        for item in shared_items:
            self.vis.itemconfig(item, state="normal")

        if self.bubble_style == "thought":
            for item in speech_items:
                self.vis.itemconfig(item, state="hidden")
            for item in cloud_items:
                self.vis.itemconfig(item, state="normal")

            # Scalloped cloud lobes around perimeter (matching comic thought cloud)
            bw, bh = sx2 - sx1, sy2 - sy1
            cx_c, cy_c = (sx1 + sx2) / 2, (sy1 + sy2) / 2
            lobe_specs = [
                (-0.36, -0.34, 0.22, 0.40), (-0.12, -0.44, 0.24, 0.44),
                (0.14,  -0.44, 0.24, 0.44), (0.37,  -0.32, 0.22, 0.40),
                (0.45,   0.00, 0.16, 0.42), (0.36,   0.33, 0.22, 0.40),
                (0.12,   0.41, 0.24, 0.40), (-0.14,  0.41, 0.24, 0.40),
                (-0.37,  0.32, 0.22, 0.40), (-0.45,  0.00, 0.16, 0.42),
            ]
            outline_col = _mix(T["bubble_edge"], self.color_now, 0.45)
            for out_l, in_l, (fx, fy, rx_f, ry_f) in zip(self.cloud_out_lobes, self.cloud_in_lobes, lobe_specs):
                lx = cx_c + fx * bw
                ly = cy_c + fy * bh
                lrx = max(14, bw * rx_f)
                lry = max(14, bh * ry_f)
                self.vis.coords(out_l, lx - lrx - 2.5, ly - lry - 2.5, lx + lrx + 2.5, ly + lry + 2.5)
                self.vis.coords(in_l, lx - lrx, ly - lry, lx + lrx, ly + lry)
                self.vis.itemconfig(out_l, fill=outline_col)
                self.vis.itemconfig(in_l, fill=T["bubble_bg"])

            self.vis.coords(self.cloud_center, sx1 + bw * 0.12, sy1 + bh * 0.14, sx2 - bw * 0.12, sy2 - bh * 0.14)
            self.vis.itemconfig(self.cloud_center, fill=T["bubble_bg"])

            # 2 trailing thought circles toward Mochi
            p1x, p1y = sx1 - 14 * s, my - 10 + 2 * math.sin(now * 3)
            p2x, p2y = sx1 - 36 * s, my - 2 + 2 * math.cos(now * 3)
            r1, r2 = 10 * s, 6 * s
            self.vis.coords(self.puff1_out, p1x - r1 - 2, p1y - r1 - 2, p1x + r1 + 2, p1y + r1 + 2)
            self.vis.coords(self.puff1_in, p1x - r1, p1y - r1, p1x + r1, p1y + r1)
            self.vis.coords(self.puff2_out, p2x - r2 - 2, p2y - r2 - 2, p2x + r2 + 2, p2y + r2 + 2)
            self.vis.coords(self.puff2_in, p2x - r2, p2y - r2, p2x + r2, p2y + r2)
            self.vis.itemconfig(self.puff1_out, fill=outline_col)
            self.vis.itemconfig(self.puff2_out, fill=outline_col)

            tx_x, tx_y = sx1 + 42, sy1 + 22
            close_x, close_y = sx2 - 30, sy1 + 22
            self.vis.coords(self.bubble_tag_item, tx_x, tx_y)
            self.vis.itemconfig(self.bubble_tag_item, text=f"{self.bubble_tag}  //  REMEMBERING")
            self.vis.coords(self.bubble_item, tx_x, tx_y + 20)
            self.vis.itemconfig(self.bubble_item, width=max(140, (sx2 - sx1) - 96))
        else:
            for item in cloud_items:
                self.vis.itemconfig(item, state="hidden")
            for item in speech_items:
                self.vis.itemconfig(item, state="normal")

            rad = min(20, (sx2 - sx1) * 0.2, (sy2 - sy1) * 0.2)
            self.vis.coords(self.bubble_shadow, *_rounded(sx1 + 4, sy1 + 5, sx2 + 4, sy2 + 5, rad))
            self.vis.coords(self.bubble_shape, *_rounded(sx1, sy1, sx2, sy2, rad))
            self.vis.itemconfig(self.bubble_shape, outline=_mix(T["bubble_edge"], self.color_now, 0.45))

            tail_tip = max(mx + 46, ax - 24 * s)
            self.vis.coords(self.bubble_tail, sx1 + 3, ay - 12 * s, tail_tip, ay + 2, sx1 + 3, ay + 14 * s)
            self.vis.coords(self.bubble_bar, sx1 + 14, sy1 + 15, sx1 + 14, sy2 - 15)
            self.vis.itemconfig(self.bubble_bar, fill=self.color_now)

            self.vis.coords(self.bubble_tag_item, sx1 + 26, sy1 + 12)
            self.vis.itemconfig(self.bubble_tag_item, text=f"{self.bubble_tag}  //  {self._state_meta(self.state)[1]}")
            close_x, close_y = sx2 - 18, sy1 + 16
            self.vis.coords(self.bubble_item, sx1 + 26, sy1 + 32)
            self.vis.itemconfig(self.bubble_item, width=max(140, (sx2 - sx1) - 54))

        self.bubble_close_pos = (close_x, close_y)
        self.vis.coords(self.bubble_close_bg, close_x - 10, close_y - 10, close_x + 10, close_y + 10)
        self.vis.itemconfig(self.bubble_close_bg, fill=T["red"] if self.bubble_hover_close else T["screen_card"])
        self.vis.coords(self.bubble_close_txt, close_x, close_y - 1)
        self.vis.itemconfig(self.bubble_close_txt, fill="#FFFFFF" if self.bubble_hover_close else T["screen_muted"])

        nchars = len(self.bubble_text)
        b_size = 13 if nchars <= 105 else (11 if nchars <= 200 else 10)
        self.vis.itemconfig(self.bubble_item, font=(F, b_size))

        if s > 0.72:
            shown = self._bubble_text_now(now)
            if shown != self.bubble_shown:
                self.bubble_shown = shown
                self.vis.itemconfig(self.bubble_item, text=shown)
        elif self.bubble_shown != "":
            self.bubble_shown = ""
            self.vis.itemconfig(self.bubble_item, text="")

    def _draw_mic(self, now):
        T = self.T
        c = self.vis
        cx, cy = self.mic_center
        st = self.state
        color = self._state_meta(st)[0]
        ring = None

        if self._mic_enabled():
            fill = _mix(T["accent"], T["accent2"], 0.5) if self.mic_hover else T["accent"]
            icon = "#120E0A"
            r = (36 if self.mic_hover else 34) + 1.1 * math.sin(now * 2.4)
            press_y = 4 * self.mic_press
        elif st == "listening" and self.busy:
            fill, icon, r, ring, press_y = color, "#120E0A", 36, color, 3 * self.mic_press
        elif st in ("thinking", "speaking", "confirm"):
            fill, icon, r, ring, press_y = T["screen_card"], T["screen_muted"], 33, color, 0
        else:
            fill, icon, r, press_y = T["screen_card"], T["screen_line"], 33, 0

        # Circular dark halo behind mic so the sound wave splits cleanly around it
        hr = r + 14
        c.coords(self.mic_halo, cx - hr, cy - hr, cx + hr, cy + hr)

        orb_r = r + 8
        orbit_col = color if self._mic_enabled() or self.busy else T["screen_line"]
        speed = 190 if st in ("listening", "thinking", "speaking") else 36
        ang = (now * speed) % 360
        for idx, orbit in enumerate((self.mic_orbit1, self.mic_orbit2)):
            c.coords(orbit, cx - orb_r, cy - orb_r, cx + orb_r, cy + orb_r)
            c.itemconfig(orbit, outline=orbit_col, start=(ang + idx * 180) % 360)

        c.coords(self.mic_lip, cx - r, cy - r + 4, cx + r, cy + r + 4)
        my = cy + press_y
        c.coords(self.mic_base, cx - r, my - r, cx + r, my + r)
        c.itemconfig(self.mic_base, fill=fill)

        # Microphone glyph centered at (cx, my)
        c.coords(self.mic_parts[0], cx, my - 14, cx, my - 1)
        c.coords(self.mic_parts[1], cx - 15, my - 13, cx + 15, my + 14)
        c.coords(self.mic_parts[2], cx, my + 14, cx, my + 21)
        c.coords(self.mic_parts[3], cx - 9, my + 21, cx + 9, my + 21)
        for part in self.mic_parts:
            if c.type(part) == "arc":
                c.itemconfig(part, outline=icon)
            else:
                c.itemconfig(part, fill=icon)

        for index, item in enumerate((self.mic_ring1, self.mic_ring2)):
            if ring is None:
                c.itemconfig(item, state="hidden")
                continue
            p = (now * 0.95 + index * 0.5) % 1.0
            rr = r + 5 + p * 22
            c.coords(item, cx - rr, cy - rr, cx + rr, cy + rr)
            c.itemconfig(item, outline=_mix(ring, T["screen"], p ** 0.75), state="normal")

    def _draw_history_btn(self, now):
        T = self.T
        c = self.vis
        hx, hy = self.hist_btn_center
        r = 22 if self.hist_btn_hover or self.history_open else 20

        # Semi-transparent fill blended against OLED screen
        if self.history_open:
            bg = _mix(T["screen"], T["accent"], 0.42)
            edge = T["accent"]
            fg = "#FFFFFF"
        elif self.hist_btn_hover:
            bg = _mix(T["screen"], T["accent"], 0.28)
            edge = T["accent2"]
            fg = T["screen_text"]
        else:
            bg = _mix(T["screen"], T["screen_card"], 0.65)
            edge = _mix(T["screen_line"], T["accent"], 0.25)
            fg = T["screen_muted"]

        c.coords(self.hist_btn_bg, hx - r, hy - r, hx + r, hy + r)
        c.itemconfig(self.hist_btn_bg, fill=bg, outline=edge)

        if self.hist_btn_hover or self.history_open:
            gr = r + 4 + 1.5 * math.sin(now * 5)
            c.coords(self.hist_btn_glow, hx - gr, hy - gr, hx + gr, hy + gr)
            c.itemconfig(self.hist_btn_glow, outline=edge, state="normal")
        else:
            c.itemconfig(self.hist_btn_glow, state="hidden")

        # Vector hourglass icon
        c.coords(self.hg_cap_t, hx - 7, hy - 9, hx + 7, hy - 9)
        c.coords(self.hg_cap_b, hx - 7, hy + 9, hx + 7, hy + 9)
        c.coords(self.hg_top, hx - 6, hy - 8, hx + 6, hy - 8, hx, hy)
        c.coords(self.hg_bot, hx, hy, hx + 6, hy + 8, hx - 6, hy + 8)
        for part in (self.hg_cap_t, self.hg_cap_b):
            c.itemconfig(part, fill=fg)
        for part in (self.hg_top, self.hg_bot):
            c.itemconfig(part, outline=fg)

        # Tiny falling sand dot inside hourglass
        sand_y = hy - 2 + ((now * 2.0) % 1.0) * 6 if (self.hist_btn_hover or self.history_open) else hy + 4
        c.coords(self.hg_sand, hx - 1.5, sand_y - 1.5, hx + 1.5, sand_y + 1.5)
        c.itemconfig(self.hg_sand, fill=T["accent2"])

        if self.unread_history > 0 and not self.history_open:
            c.coords(self.hist_btn_dot, hx + r - 6, hy - r, hx + r + 2, hy - r + 8)
            c.itemconfig(self.hist_btn_dot, fill=T["accent"], state="normal")
        else:
            c.itemconfig(self.hist_btn_dot, state="hidden")

        if self.hist_btn_hover or self.history_open:
            c.coords(self.hist_btn_lbl, hx, hy + r + 11)
            c.itemconfig(self.hist_btn_lbl, text="CLOSE" if self.history_open else "HISTORY",
                         fill=edge, state="normal")
        else:
            c.itemconfig(self.hist_btn_lbl, state="hidden")

    def _draw_macros(self, now):
        """Draw the 6 semi-transparent quick macro pills that spring-pop on hover below the wave."""
        T = self.T
        target = 1.0 if self.macro_zone_hover else 0.0
        self.macro_pop += (target - self.macro_pop) * 0.24
        pop = self.macro_pop

        w, h = self.vw, self.vh
        mic_x = self.mic_center[0]
        gap = 8
        margin = 28
        left_w = max(180, mic_x - 58 - margin)
        right_start = mic_x + 58
        right_w = max(180, (w - margin) - right_start)

        bw_l = (left_w - 2 * gap) / 3.0
        bw_r = (right_w - 2 * gap) / 3.0

        # Base vertical slide: resting low & faint -> spring-pops up when mouse moves under wave
        cy = (h - 20) - pop * 10.0
        bh = 26 + pop * 4.0

        for idx, (bg_item, txt_item) in enumerate(self.macro_items):
            if idx < 3:
                x1 = margin + idx * (bw_l + gap)
                x2 = x1 + bw_l
            else:
                j = idx - 3
                x1 = right_start + j * (bw_r + gap)
                x2 = x1 + bw_r

            hovered = (idx == self.macro_hover_idx) and not self.busy
            lift = 3.0 if hovered else 0.0
            y1 = cy - bh / 2 - lift
            y2 = cy + bh / 2 - lift
            self.macro_boxes[idx] = (x1, y1 - 6, x2, y2 + 6)

            if hovered:
                fill = _mix(T["screen"], T["accent"], 0.40)
                edge = T["accent"]
                fg = "#FFFFFF"
            else:
                alpha = 0.22 + 0.45 * pop
                fill = _mix(T["screen"], T["screen_card"], alpha)
                edge = _mix(T["screen_grid"], T["screen_line"], 0.25 + 0.75 * pop)
                fg = _mix(T["screen_muted"], T["screen_text"], pop) if not self.busy else T["screen_grid"]

            self.vis.coords(bg_item, *_rounded(x1, y1, x2, y2, 10))
            self.vis.itemconfig(bg_item, fill=fill, outline=edge)
            self.vis.coords(txt_item, (x1 + x2) / 2, (y1 + y2) / 2)
            self.vis.itemconfig(txt_item, fill=fg)

    def _draw_vu(self, level):
        T = self.T
        if self.state == "thinking":
            level = 0.35 + 0.25 * math.sin(self.phase * 1.4)
        level = max(0.0, min(1.0, level))
        if level >= self.vu_peak:
            self.vu_peak = level
        else:
            self.vu_peak = max(0.0, self.vu_peak - 0.03)

        lit = int(round(level * 8))
        peak_idx = int(round(self.vu_peak * 8)) - 1
        for i, led in enumerate(self.vu_leds):
            on = i < lit or (i == peak_idx and self.vu_peak > 0.08)
            if not on:
                col = T["screen_grid"]
            elif i >= 6:
                col = T["red"]
            elif i >= 4:
                col = T["accent2"]
            else:
                col = T["green"]
            self.vu.itemconfig(led, fill=col)

    # ---------------------------------------------------------- user commands
    def _on_listen(self):
        if self._mic_enabled():
            self._start(self._voice_job)

    def _on_send(self):
        if self.entry_has_placeholder:
            return
        sentence = self.entry.get().strip()
        self._send_text(sentence)

    def _send_text(self, sentence):
        sentence = sentence.strip()
        if self.busy or not sentence:
            return
        if not self.entry_has_placeholder and self.entry.get().strip() == sentence:
            self.entry.delete(0, "end")
        self._start(lambda: self._handle(sentence, self._dialog_confirm))

    def _start(self, job):
        self.busy = True
        self.mood = None
        self._refresh_controls()
        threading.Thread(target=self._run_job, args=(job,), daemon=True).start()

    # ----------------------------------------------- worker thread: slow work
    def _state(self, name):
        self.events.put(("state", name))

    def _run_job(self, job):
        try:
            job()
        except Exception as error:
            print("[gui] error:", error)
            self._state("error")
            self._bubble("Oops, something went wrong.", tag="ERROR")
            self.events.put(("result", "-", "Something went wrong."))
            time.sleep(0.8)
        finally:
            self.events.put(("idle",))

    def _on_level(self, levels):
        self.mic_levels, self.mic_t0 = levels, time.time()

    def _listen(self, seconds=None):
        kwargs = {"max_seconds": seconds} if seconds else {}
        if self.has_level:
            kwargs["on_level"] = self._on_level
        return self.listen(**kwargs)

    def _bubble(self, text, speak_it=False, tag="MOCHI", style="speech"):
        self.events.put(("bubble", text, speak_it, tag, style))

    def _on_tts_audio(self, path):
        env = _load_envelope(path)
        self.env, self.env_t0 = env, time.time()
        self.events.put(("bubble_type",))

    def _say(self, text):
        if not text:
            return
        self._bubble(text, not self.muted, tag="REPLY")
        if self.muted:
            return
        self._state("speaking")
        self.env = None
        if HAS_TTS_CALLBACK:
            speak(text, on_start=self._on_tts_audio)
        else:
            speak(text)
        self.env = None
        self.events.put(("bubble_done",))

    def _voice_job(self):
        self._state("listening")
        self._bubble("I'm all ears...", tag="MIC")
        beep()
        sentence = self._listen()
        if not sentence:
            self.events.put(("note", "Nothing heard. Try again, closer to the microphone."))
            self._bubble("I didn't catch that. Try again a bit closer to the mic?", tag="RETRY")
            return
        self._handle(sentence, self._voice_confirm)

    def _handle(self, sentence, confirm):
        self.events.put(("heard", sentence))
        self._state("thinking")
        self._bubble("Hmm, let me think...", tag="WORK")
        intent, reply = process_sentence(sentence, confirm)
        self.events.put(("result", _intent_label(intent), reply))
        self.events.put(("mood", _mood_for(intent, reply)))
        self._say(reply)

    def _voice_confirm(self, question):
        self.events.put(("ask_voice", question))
        try:
            for _ in range(2):
                self._say(question)
                self._state("listening")
                beep()
                words = self._listen(5).lower().split()
                if any(word in NO_WORDS for word in words):
                    return False
                if any(word in YES_WORDS for word in words):
                    return True
            return False
        finally:
            self.events.put(("ask_end",))
            self._state("thinking")

    def _dialog_confirm(self, question):
        box = {"answer": False}
        done = threading.Event()
        self._bubble(question, tag="CONFIRM")
        self._state("confirm")
        self.events.put(("ask", question, box, done))
        done.wait()
        self._state("thinking")
        return box["answer"]

    def _load_speech(self):
        try:
            from stt import listen
            self.has_level = "on_level" in inspect.signature(listen).parameters
            self.listen = listen
            self.events.put(("ready",))
        except Exception as error:
            print("[gui] speech not available, typing only:", error)
            self.events.put(("ready",))


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
