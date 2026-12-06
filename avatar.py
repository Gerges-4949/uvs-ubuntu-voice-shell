"""
UVS - Ubuntu Voice Shell
File     : avatar.py  (Mochi - Interactive Squishy Cyber-Critter Mascot)
Uses     : tkinter, math, random, time (all built-in)

Features:
    * Organic 16-point spline body with real squash-and-stretch & jiggle physics
    * Autonomous gentle hopping when idle; centers attentively when active
    * Mouse-tracking catchlight eyes, wagging tail, springy sprout-antenna, floating paws
    * Reactive props: studio headphones (listening), spring reading glasses (reading),
      thought orbs (thinking), sweat drop & ! (worried), ? badge (confused), hearts/sparkles
    * Drop-in compatible with Avatar(canvas, cx, cy, font=...)
"""
import math
import random
import time
import tkinter as tk


DEFAULT_PALETTE = {
    "body": "#FF7A45",         # warm tangerine critter
    "body_dark": "#D95626",    # shading / ears / tail
    "belly": "#FFE3CC",        # soft cream belly
    "shine": "#FFB088",        # glossy top highlight
    "eye_bg": "#1A121B",       # deep pupil/iris
    "eye_glow": "#FFEAD5",     # catchlight
    "blush": "#FF4D79",
    "sprout": "#4ADE80",       # glowing leaf/antenna
    "amber": "#FFC845",
    "sky": "#5CE1E6",
    "red": "#FF4D6D",
    "shadow": "#090B0E",
    "muted": "#8D99AE",
    "headphone": "#2B303A",
}

EXPRESSIONS = {
    "neutral":     dict(open=(1.0, 1.0),   look=(0, 0),   mouth="cat",         ear=0.15),
    "listening":   dict(open=(1.18, 1.18), look=(0, -1),  mouth="small",       ear=0.85),
    "thinking":    dict(open=(0.95, 0.85), look=(6, -5),  mouth="flat_right",  ear=0.35),
    "remembering": dict(open=(0.82, 1.05), look=(6, -6),  mouth="hmm",         ear=0.30),
    "confused":    dict(open=(1.12, 0.70), look=(-3, 0),  mouth="wavy",        ear=-0.35),
    "worried":   dict(open=(1.22, 1.22), look=(-3, 3),  mouth="frown_small", ear=-0.70),
    "sorry":     dict(open=(0.82, 0.82), look=(0, 3),   mouth="frown",       ear=-0.80),
    "reading":   dict(open=(0.88, 0.88), look=(0, 4),   mouth="smile_small", ear=0.25),
    "happy":     dict(open=(1.0, 1.0),   look=(0, 0),   mouth="smile",       ear=0.90, happy_eyes=True),
    "excited":   dict(open=(1.15, 1.15), look=(0, -1),  mouth="smile",       ear=1.00, happy_eyes=True),
    "dizzy":     dict(open=(1.0, 1.0),   look=(0, 0),   mouth="wavy",        ear=-0.50, x_eyes=True),
    "sleepy":    dict(open=(0.25, 0.25), look=(0, 3),   mouth="small",       ear=-0.65),
}


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    ca = [int(a.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(ca, cb))


class Avatar:
    def __init__(self, canvas, cx, cy, font="Ubuntu", palette=None):
        self.c = canvas
        self.cx, self.cy = cx, cy
        self.cur_x, self.cur_y = float(cx), float(cy)
        self.font = font
        self.pal = dict(DEFAULT_PALETTE)
        if palette:
            self.pal.update(palette)

        self.cache = {}
        self.prev, self.t0 = None, 0.0
        self.blink_at, self.blink_t = time.time() + 2.4, -1.0

        # Physics state
        self.wander_x = 0.0
        self.wander_target = 0.0
        self.next_hop_at = time.time() + 2.2
        self.hop_y = 0.0
        self.hop_vy = 0.0

        self.jiggle = 0.0
        self.jiggle_v = 0.0
        self.ear_pos, self.ear_vel = 0.15, 0.0
        self.g, self.gv = 0.0, 0.0          # reading glasses spring
        self.hp, self.hp_v = 0.0, 0.0       # headphones spring
        self.poke_until = 0.0
        self.hovered = False
        self.pointer_x, self.pointer_y = None, None
        self.force_track = False
        self.gaze_x, self.gaze_y = 0.0, 0.0

        self._build()

    def _build(self):
        c, Z = self.c, (0, 0, 0, 0)
        p = self.pal
        line = lambda **kw: c.create_line(*Z, capstyle=tk.ROUND, **kw)
        oval = lambda **kw: c.create_oval(*Z, **kw)
        arc = lambda **kw: c.create_arc(*Z, style=tk.ARC, **kw)
        poly = lambda n, **kw: c.create_polygon(*([0] * n), smooth=True, **kw)
        text = lambda s, size, color: c.create_text(0, 0, text=s, fill=color, font=(self.font, size, "bold"))

        # Ground shadow & hover aura
        self.aura = oval(outline=p["amber"], width=2, fill="", dash=(4, 6), state="hidden")
        self.shadow = oval(fill=p["shadow"], outline="")

        # Curled wagging tail behind body
        self.tail = line(width=10, fill=p["body_dark"])
        self.tail_tip = oval(fill=p["belly"], outline="")

        # Critter ears (behind main squishy blob)
        self.ear_l = poly(8, fill=p["body_dark"], outline="")
        self.ear_r = poly(8, fill=p["body_dark"], outline="")
        self.ear_in_l = poly(6, fill=p["belly"], outline="")
        self.ear_in_r = poly(6, fill=p["belly"], outline="")

        # Springy sprout / cyber-antenna on top
        self.sprout_stem = line(width=3, fill=p["sprout"])
        self.sprout_leaf_l = poly(8, fill=p["sprout"], outline="")
        self.sprout_leaf_r = poly(8, fill=p["sprout"], outline="")
        self.sprout_glow = oval(fill=p["amber"], outline="", state="hidden")

        # Main 16-point deformable squishy body + belly + glossy shine
        self.body = poly(32, fill=p["body"], outline=p["body_dark"], width=2)
        self.belly = poly(16, fill=p["belly"], outline="")
        self.shine = oval(fill=p["shine"], outline="")

        # Blush cheeks
        self.blush = [oval(fill=p["blush"], outline=""), oval(fill=p["blush"], outline="")]

        # Eyes + dual catchlights + happy/dizzy variants + brows
        self.eyes = [oval(fill=p["eye_bg"], outline=""), oval(fill=p["eye_bg"], outline="")]
        self.glint_big = [oval(fill=p["eye_glow"], outline=""), oval(fill=p["eye_glow"], outline="")]
        self.glint_sm = [oval(fill=p["eye_glow"], outline=""), oval(fill=p["eye_glow"], outline="")]
        self.happy_eyes = [arc(start=20, extent=140, width=4, outline=p["eye_bg"]),
                           arc(start=20, extent=140, width=4, outline=p["eye_bg"])]
        self.x_eyes = [line(width=3.5, fill=p["eye_bg"]) for _ in range(4)]
        self.brows = [line(width=3, fill=p["body_dark"]), line(width=3, fill=p["body_dark"])]

        # Mouth variants (cat ":3" curve, flat, wavy, smile, frown, open)
        self.m_cat_l = arc(start=185, extent=165, width=3, outline=p["eye_bg"])
        self.m_cat_r = arc(start=190, extent=165, width=3, outline=p["eye_bg"])
        self.m_flat = line(width=3.5, fill=p["eye_bg"])
        self.m_wavy = line(width=3.5, fill=p["eye_bg"], smooth=True)
        self.m_smile = arc(start=200, extent=140, width=3.5, outline=p["eye_bg"])
        self.m_frown = arc(start=20, extent=140, width=3.5, outline=p["eye_bg"])
        self.m_open = oval(fill=p["eye_bg"], outline="")
        self.tongue = oval(fill=p["blush"], outline="", state="hidden")

        # Floating paws
        self.paw_l = oval(fill=p["body"], outline=p["body_dark"], width=2)
        self.paw_r = oval(fill=p["body"], outline=p["body_dark"], width=2)

        # Studio headphones (listening)
        self.hp_band = arc(start=15, extent=150, width=5, outline=p["headphone"])
        self.hp_cup_l = oval(fill=p["headphone"], outline=p["sky"], width=2)
        self.hp_cup_r = oval(fill=p["headphone"], outline=p["sky"], width=2)

        # Reading glasses (reading)
        self.lens = [oval(outline=p["amber"], width=3, fill=""), oval(outline=p["amber"], width=3, fill="")]
        self.bridge = line(width=3, fill=p["amber"])
        self.glints = [line(width=2, fill="#FFFFFF"), line(width=2, fill="#FFFFFF")]

        # Reaction badges & particles
        self.sweat = poly(10, fill=p["sky"], outline="")
        self.q_badge = oval(fill=p["amber"], outline="")
        self.b_badge = oval(fill=p["red"], outline="")
        self.qmark = text("?", 20, "#120D18")
        self.bang = text("!", 19, "#FFFFFF")
        self.dots = [oval(fill=p["amber"], outline="") for _ in range(3)]
        self.sparks = [(line(width=2.5, fill=p["amber"]), line(width=2.5, fill=p["amber"])) for _ in range(4)]
        self.heart = text("♥", 18, p["blush"])
        self.zzz = text("z Z", 14, p["muted"])

    # ---------------------------------------------------------- interaction
    def move(self, cx, cy):
        self.cx, self.cy = cx, cy

    def get_pos(self):
        return self.cur_x, self.cur_y

    def set_pointer(self, px, py, force=False):
        self.pointer_x, self.pointer_y = px, py
        self.force_track = bool(force)

    def set_hover(self, hovered):
        self.hovered = bool(hovered)

    def poke(self):
        """Squish and hop joyfully when poked/clicked."""
        self.hop_vy = -9.5
        self.jiggle_v = 0.45
        self.poke_until = time.time() + 1.25

    def hit_test(self, x, y):
        return (x - self.cur_x) ** 2 + (y - self.cur_y) ** 2 <= 68 ** 2

    def set_theme(self, palette):
        self.pal.update(palette)
        p = self.pal
        self._cfg(self.shadow, fill=p["shadow"])
        self._cfg(self.tail, fill=p["body_dark"])
        self._cfg(self.tail_tip, fill=p["belly"])
        self._cfg(self.ear_l, fill=p["body_dark"])
        self._cfg(self.ear_r, fill=p["body_dark"])
        self._cfg(self.ear_in_l, fill=p["belly"])
        self._cfg(self.ear_in_r, fill=p["belly"])
        self._cfg(self.body, fill=p["body"], outline=p["body_dark"])
        self._cfg(self.belly, fill=p["belly"])
        self._cfg(self.shine, fill=p["shine"])
        self._cfg(self.paw_l, fill=p["body"], outline=p["body_dark"])
        self._cfg(self.paw_r, fill=p["body"], outline=p["body_dark"])
        self._cfg(self.hp_band, outline=p["headphone"])
        self._cfg(self.hp_cup_l, fill=p["headphone"], outline=p["sky"])
        self._cfg(self.hp_cup_r, fill=p["headphone"], outline=p["sky"])
        self._cfg(self.q_badge, fill=p["amber"])
        self._cfg(self.b_badge, fill=p["red"])
        self._cfg(self.sweat, fill=p["sky"])
        self._cfg(self.heart, fill=p["blush"])
        self._cfg(self.zzz, fill=p["muted"])
        for item in self.blush:
            self._cfg(item, fill=p["blush"])
        for item in self.eyes + [self.m_flat, self.m_wavy, self.m_open]:
            self._cfg(item, fill=p["eye_bg"])
        for item in self.happy_eyes + [self.m_cat_l, self.m_cat_r, self.m_smile, self.m_frown]:
            self._cfg(item, outline=p["eye_bg"])
        for item in self.x_eyes:
            self._cfg(item, fill=p["eye_bg"])
        for item in self.brows:
            self._cfg(item, fill=p["body_dark"])
        for item in self.glint_big + self.glint_sm:
            self._cfg(item, fill=p["eye_glow"])
        for item in self.dots + self.lens + [self.bridge]:
            key = "outline" if item in self.lens else "fill"
            self._cfg(item, **{key: p["amber"]})
        for a, b in self.sparks:
            self._cfg(a, fill=p["amber"])
            self._cfg(b, fill=p["amber"])

    # -------------------------------------------------------------- helpers
    def _cfg(self, item, **opts):
        last = self.cache.setdefault(item, {})
        changed = {k: v for k, v in opts.items() if last.get(k) != v}
        if changed:
            self.c.itemconfig(item, **changed)
            last.update(changed)

    def _show(self, items, on):
        for item in (items if isinstance(items, (list, tuple)) else [items]):
            self._cfg(item, state="normal" if on else "hidden")

    # -------------------------------------------------------------- drawing
    def draw(self, now, expr, accent, mouth=0.0, level=0.0):
        c = self.c
        pal = self.pal
        poked = now < self.poke_until
        if poked and expr in ("neutral", "happy"):
            expr = "excited"
        if expr not in EXPRESSIONS:
            expr = "neutral"
        if expr != self.prev:
            self.prev, self.t0 = expr, now
            self.jiggle_v += 0.18
        t = now - self.t0
        p = EXPRESSIONS[expr]
        level = max(0.0, min(1.0, level))

        # Idle wandering hops (settles smoothly back to center when active)
        if expr == "neutral" and not self.hovered and not poked:
            if now >= self.next_hop_at:
                self.wander_target = random.uniform(-34, 34)
                self.hop_vy = -4.2
                self.next_hop_at = now + random.uniform(2.8, 5.2)
        else:
            self.wander_target = 0.0

        self.wander_x += (self.wander_target - self.wander_x) * 0.06

        # Vertical hop gravity & ground landing squash
        self.hop_vy += 0.65
        self.hop_y += self.hop_vy
        if self.hop_y > 0.0:
            if self.hop_vy > 2.2:
                self.jiggle_v -= min(0.32, self.hop_vy * 0.04)
            self.hop_y = 0.0
            self.hop_vy = 0.0

        # Jiggle spring
        self.jiggle_v += -0.24 * self.jiggle
        self.jiggle_v *= 0.80
        self.jiggle += self.jiggle_v

        # Pointer tracking: follows cursor when near Mochi or forced (e.g. near History button)
        target_gx, target_gy = 0.0, 0.0
        if self.pointer_x is not None and expr in ("neutral", "listening", "happy", "excited", "reading", "remembering"):
            dx = self.pointer_x - self.cur_x
            dy = self.pointer_y - self.cur_y
            dist = math.hypot(dx, dy) or 1.0
            if dist <= 240 or self.force_track:
                mag = min(1.0, dist / 160.0) if not self.force_track else 1.0
                strength = 7.2 if self.force_track else 6.0
                target_gx = (dx / dist) * strength * mag
                target_gy = (dy / dist) * (strength * 0.72) * mag
        self.gaze_x += (target_gx - self.gaze_x) * 0.20
        self.gaze_y += (target_gy - self.gaze_y) * 0.20

        # Base animated position
        tremble = 2.0 * math.sin(now * 21) if expr == "worried" else 0.0
        shake = 7.0 * math.exp(-t * 2.1) * math.sin(t * 24) if (expr == "confused" and t < 1.5) else 0.0
        breath = 2.2 * math.sin(now * 2.8)
        cx = self.cx + self.wander_x + tremble + shake + self.gaze_x * 0.35
        cy = self.cy + self.hop_y + breath * 0.5
        self.cur_x, self.cur_y = cx, cy

        # Squash & stretch ratios
        stretch_y = max(0.76, min(1.25, 1.0 - self.hop_vy * 0.02 + self.jiggle - 0.03 * math.sin(now * 2.8)))
        squash_x = 1.0 / math.sqrt(stretch_y)
        rx = 52 * squash_x
        ry = 44 * stretch_y

        # Hover / listening aura
        if self.hovered or expr in ("listening", "excited"):
            ar = 68 + 4 * math.sin(now * 4.5) + (12 * level if expr == "listening" else 0)
            c.coords(self.aura, cx - ar, cy - ar + 4, cx + ar, cy + ar + 4)
            self._cfg(self.aura, outline=_mix(accent, pal["amber"], 0.4), state="normal")
        else:
            self._cfg(self.aura, state="hidden")

        # Ground shadow
        sh_w = max(26, 48 * squash_x + self.hop_y * 0.45)
        c.coords(self.shadow, cx - sh_w, self.cy + 40, cx + sh_w, self.cy + 52)

        # Wagging tail
        wag_speed = 9.0 if expr in ("happy", "excited") or self.hovered else 3.2
        wag = math.sin(now * wag_speed) * 8
        tx0, ty0 = cx - rx * 0.8, cy + ry * 0.35
        tx1, ty1 = tx0 - 18, ty0 - 12 + wag * 0.5
        tx2, ty2 = tx0 - 26, ty0 - 24 + wag
        c.coords(self.tail, tx0, ty0, tx1, ty1, tx2, ty2)
        c.coords(self.tail_tip, tx2 - 5, ty2 - 5, tx2 + 5, ty2 + 5)

        # Ear tilt spring
        ear_t = p["ear"] + (0.25 if self.hovered else 0.0) + (0.25 * level if expr == "listening" else 0.0)
        self.ear_vel += (ear_t - self.ear_pos) * 0.22
        self.ear_vel *= 0.72
        self.ear_pos += self.ear_vel
        lift = self.ear_pos * 10.0

        # Rounded cat/critter ears
        c.coords(self.ear_l, cx - rx * 0.72, cy - ry * 0.55, cx - rx * 0.96, cy - ry * 1.18 - lift,
                 cx - rx * 0.34, cy - ry * 1.02 - lift * 0.4, cx - rx * 0.25, cy - ry * 0.72)
        c.coords(self.ear_r, cx + rx * 0.25, cy - ry * 0.72, cx + rx * 0.34, cy - ry * 1.02 - lift * 0.4,
                 cx + rx * 0.96, cy - ry * 1.18 - lift, cx + rx * 0.72, cy - ry * 0.55)
        c.coords(self.ear_in_l, cx - rx * 0.68, cy - ry * 0.66, cx - rx * 0.84, cy - ry * 1.04 - lift * 0.8,
                 cx - rx * 0.42, cy - ry * 0.92 - lift * 0.4)
        c.coords(self.ear_in_r, cx + rx * 0.42, cy - ry * 0.92 - lift * 0.4, cx + rx * 0.84, cy - ry * 1.04 - lift * 0.8,
                 cx + rx * 0.68, cy - ry * 0.66)

        # Springy sprout / antenna on crown
        sway = (cx - self.cx - self.wander_x) * 0.3 + 4 * math.sin(now * 3.4)
        sx0, sy0 = cx, cy - ry * 0.92
        sx1, sy1 = cx + sway, sy0 - 18 - 6 * level
        c.coords(self.sprout_stem, sx0, sy0, sx1, sy1)
        c.coords(self.sprout_leaf_l, sx1, sy1, sx1 - 12, sy1 - 9, sx1 - 17, sy1 - 2, sx1 - 7, sy1 + 3)
        c.coords(self.sprout_leaf_r, sx1, sy1, sx1 + 12, sy1 - 9, sx1 + 17, sy1 - 2, sx1 + 7, sy1 + 3)
        sp_col = _mix(pal["sprout"], accent, 0.7 if expr in ("listening", "thinking", "remembering", "excited") else 0.15)
        self._cfg(self.sprout_stem, fill=sp_col)
        self._cfg(self.sprout_leaf_l, fill=sp_col)
        self._cfg(self.sprout_leaf_r, fill=sp_col)
        if expr == "listening" and level > 0.08:
            gr = 5 + 7 * level
            c.coords(self.sprout_glow, sx1 - gr, sy1 - gr, sx1 + gr, sy1 + gr)
            self._cfg(self.sprout_glow, fill=accent, state="normal")
        else:
            self._cfg(self.sprout_glow, state="hidden")

        # 16-point deformable squishy body (pear-shaped + wobble)
        pts = []
        wob_amp = abs(self.jiggle) * 4.5 + (1.8 * mouth)
        for i in range(16):
            ang = (i / 16.0) * math.tau
            # Wider bottom pear factor
            pear = 1.0 + 0.12 * math.sin(ang)
            wob = 1.0 + 0.04 * wob_amp * math.sin(now * 14 + ang * 3)
            px = cx + math.cos(ang) * rx * pear * wob
            py = cy + math.sin(ang) * ry * wob
            pts.extend((px, py))
        c.coords(self.body, *pts)

        # Cream belly patch & glossy top shine
        b_pts = []
        for i in range(8):
            ang = (i / 8.0) * math.tau
            b_pts.extend((cx + math.cos(ang) * rx * 0.62, cy + ry * 0.34 + math.sin(ang) * ry * 0.52))
        c.coords(self.belly, *b_pts)
        c.coords(self.shine, cx - rx * 0.56, cy - ry * 0.72, cx - rx * 0.16, cy - ry * 0.44)

        # Face center shifts slightly with gaze
        fx = cx + self.gaze_x * 0.55
        fy = cy - ry * 0.06 + self.gaze_y * 0.4

        # Eyes & catchlights
        if now >= self.blink_at and self.blink_t < 0:
            self.blink_t = now
        blink = 1.0
        if self.blink_t >= 0:
            k = (now - self.blink_t) / 0.14
            if k >= 1:
                self.blink_t, self.blink_at = -1.0, now + random.uniform(2.2, 5.0)
            else:
                blink = max(0.08, abs(2 * k - 1))

        lx, ly = p["look"][0] + self.gaze_x * 0.45, p["look"][1] + self.gaze_y * 0.45
        happy = p.get("happy_eyes", False)
        dizzy = p.get("x_eyes", False)

        for side, sign in ((0, -1), (1, 1)):
            ex, ey = fx + sign * 20 + lx, fy - 4 + ly
            ew = 8.5
            eh = 10.5 * p["open"][side] * blink
            if happy:
                c.coords(self.happy_eyes[side], ex - 9, ey - 6, ex + 9, ey + 10)
            elif dizzy:
                a, b = self.x_eyes[side * 2], self.x_eyes[side * 2 + 1]
                c.coords(a, ex - 6, ey - 6, ex + 6, ey + 6)
                c.coords(b, ex - 6, ey + 6, ex + 6, ey - 6)
            else:
                c.coords(self.eyes[side], ex - ew, ey - eh, ex + ew, ey + eh)
                c.coords(self.glint_big[side], ex - 4.5, ey - eh * 0.62, ex + 0.5, ey - eh * 0.12)
                c.coords(self.glint_sm[side], ex + 1.5, ey + eh * 0.15, ex + 4.5, ey + eh * 0.45)

            c.coords(self.blush[side], fx + sign * 30 - 7, fy + 8, fx + sign * 30 + 7, fy + 15)
            # Subtle brows only for expressive non-neutral states
            show_brows = expr in ("thinking", "remembering", "confused", "worried", "sorry")
            if show_brows:
                y_off = -16 if expr != "worried" else -14
                if expr == "remembering":
                    tilt = -5 if side == 0 else 4
                elif expr == "worried":
                    tilt = 4 if side == 0 else -4
                else:
                    tilt = -4 if side == 0 else 2
                c.coords(self.brows[side], ex - 7, ey + y_off - tilt * 0.4, ex + 7, ey + y_off + tilt * 0.4)

        self._show(self.eyes, not happy and not dizzy)
        self._show(self.glint_big + self.glint_sm, not happy and not dizzy and blink > 0.35)
        self._show(self.happy_eyes, happy)
        self._show(self.x_eyes, dizzy)
        self._show(self.brows, expr in ("thinking", "remembering", "confused", "worried", "sorry"))
        self._show(self.blush, True)

        # Mouth
        my = fy + 12
        kind = "open" if mouth > 0.06 else p["mouth"]
        if kind == "cat":
            c.coords(self.m_cat_l, fx - 10, my - 4, fx, my + 4)
            c.coords(self.m_cat_r, fx, my - 4, fx + 10, my + 4)
        elif kind == "flat_right":
            c.coords(self.m_flat, fx - 2, my + 1, fx + 10, my - 1)
        elif kind == "hmm":
            c.coords(self.m_wavy, fx - 7, my + 1, fx - 2, my - 1, fx + 3, my + 2, fx + 8, my - 1, fx + 11, my + 1)
        elif kind == "wavy":
            c.coords(self.m_wavy, fx - 11, my, fx - 5, my - 3, fx, my + 3, fx + 5, my - 3, fx + 11, my)
        elif kind == "smile":
            c.coords(self.m_smile, fx - 10, my - 5, fx + 10, my + 8)
        elif kind == "smile_small":
            c.coords(self.m_smile, fx - 7, my - 4, fx + 7, my + 6)
        elif kind == "frown":
            c.coords(self.m_frown, fx - 9, my + 1, fx + 9, my + 12)
        elif kind == "frown_small":
            c.coords(self.m_frown, fx - 7, my + 2, fx + 7, my + 11)
        elif kind == "small":
            c.coords(self.m_open, fx - 3.5, my - 2, fx + 3.5, my + 5)
        else:
            mw = 12 + 8 * mouth
            mh = 4 + 15 * mouth
            c.coords(self.m_open, fx - mw / 2, my - 2, fx + mw / 2, my - 2 + mh)
            if mouth > 0.35:
                c.coords(self.tongue, fx - mw * 0.28, my + mh * 0.35, fx + mw * 0.28, my + mh * 0.82)

        self._show([self.m_cat_l, self.m_cat_r], kind == "cat")
        self._show(self.m_flat, kind == "flat_right")
        self._show(self.m_wavy, kind in ("wavy", "hmm"))
        self._show(self.m_smile, kind in ("smile", "smile_small"))
        self._show(self.m_frown, kind in ("frown", "frown_small"))
        self._show(self.m_open, kind in ("small", "open"))
        self._show(self.tongue, kind == "open" and mouth > 0.35)

        # Floating paws
        plx, ply = cx - rx * 0.96, cy + ry * 0.38 + 3 * math.sin(now * 3.0)
        prx, pry = cx + rx * 0.96, cy + ry * 0.38 + 3 * math.sin(now * 3.0 + 1.4)
        if expr == "listening":
            plx, ply = cx - rx * 1.05, cy - 6 - 3 * level
            prx, pry = cx + rx * 1.05, cy - 6 - 3 * level
        elif expr in ("thinking", "remembering"):
            prx, pry = fx + 20, fy + 22 + 2.5 * math.sin(now * 3.6)
        elif expr in ("happy", "excited") or self.hovered:
            prx, pry = cx + rx * 1.08, cy - 14 + 10 * math.sin(now * 10)
        elif expr == "worried":
            plx, ply = fx - 28, fy + 16
            prx, pry = fx + 28, fy + 16
        elif mouth > 0.08:
            prx, pry = cx + rx * 1.02, cy + 8 - 12 * mouth

        c.coords(self.paw_l, plx - 9, ply - 8, plx + 9, ply + 8)
        c.coords(self.paw_r, prx - 9, pry - 8, prx + 9, pry + 8)

        # Headphones (listening)
        self.hp_v += ((1.0 if expr == "listening" else 0.0) - self.hp) * 0.25
        self.hp_v *= 0.72
        self.hp += self.hp_v
        hp_on = self.hp > 0.05
        if hp_on:
            hy = (1.0 - self.hp) * -60
            c.coords(self.hp_band, cx - rx * 1.02, cy - ry * 1.08 + hy, cx + rx * 1.02, cy + ry * 0.6 + hy)
            c.coords(self.hp_cup_l, cx - rx * 1.12, cy - 14 + hy, cx - rx * 0.82, cy + 16 + hy)
            c.coords(self.hp_cup_r, cx + rx * 0.82, cy - 14 + hy, cx + rx * 1.12, cy + 16 + hy)
        self._show([self.hp_band, self.hp_cup_l, self.hp_cup_r], hp_on)

        # Reading glasses
        self.gv += ((1.0 if expr == "reading" else 0.0) - self.g) * 0.22
        self.gv *= 0.72
        self.g += self.gv
        glasses_on = self.g > 0.03
        if glasses_on:
            ey = fy - 4 + ly + (1.0 - self.g) * -70
            c.coords(self.lens[0], fx - 34, ey - 13, fx - 4, ey + 13)
            c.coords(self.lens[1], fx + 4, ey - 13, fx + 34, ey + 13)
            c.coords(self.bridge, fx - 4, ey - 1, fx + 4, ey - 1)
            c.coords(self.glints[0], fx - 28, ey - 6, fx - 22, ey - 10)
            c.coords(self.glints[1], fx + 10, ey - 6, fx + 16, ey - 10)
        self._show(self.lens + self.glints + [self.bridge], glasses_on)

        # Reaction badges
        k = min(1.0, t / 0.4)
        pop = 1 + 2.70158 * (k - 1) ** 3 + 1.70158 * (k - 1) ** 2
        size = int(20 * pop)
        confused = expr == "confused" and size >= 6
        if confused:
            r = 15 * min(1.15, pop)
            qx, qy = cx + 56, cy - 52
            c.coords(self.q_badge, qx - r, qy - r, qx + r, qy + r)
            c.coords(self.qmark, qx, qy)
            self._cfg(self.qmark, font=(self.font, size, "bold"))
        self._show([self.qmark, self.q_badge], confused)

        worried = expr == "worried"
        if worried:
            r = 14 + 2 * math.sin(now * 8)
            c.coords(self.b_badge, cx + 56 - r, cy - 52 - r, cx + 56 + r, cy - 52 + r)
            c.coords(self.bang, cx + 56, cy - 52)
            sx, sy = cx + 42, cy - 18 + ((now * 1.1) % 1.0) * 34
            c.coords(self.sweat, sx, sy - 8, sx + 5, sy + 2, sx + 3, sy + 7, sx - 3, sy + 7, sx - 5, sy + 2)
        self._show([self.bang, self.b_badge, self.sweat], worried)

        thinking = expr == "thinking"
        for i, dot in enumerate(self.dots):
            r = 3.5 + 2.5 * max(0.0, math.sin(now * 5 - i * 0.9))
            x, y = cx + 48 + i * 12, cy - 42 - i * 9
            c.coords(dot, x - r, y - r, x + r, y + r)
        self._show(self.dots, thinking)

        sparkling = (expr in ("happy", "excited") and t < 1.35) or poked
        if sparkling:
            s = math.sin(min(1.0, t / 1.35) * math.pi) if not poked else 0.9
            pts = ((cx - 64, cy - 42), (cx + 66, cy - 34), (cx + 58, cy + 28), (cx - 60, cy + 26))
            for (a, b), (px, py) in zip(self.sparks, pts):
                r = 9 * s
                c.coords(a, px - r, py, px + r, py)
                c.coords(b, px, py - r, px, py + r)
        self._show([s for pair in self.sparks for s in pair], sparkling)

        if poked:
            c.coords(self.heart, cx + 38, cy - 48 - 10 * math.sin(now * 6))
        self._show(self.heart, poked)

        sleepy = expr == "sleepy"
        if sleepy:
            c.coords(self.zzz, cx + 54, cy - 44 - 4 * math.sin(now * 2))
        self._show(self.zzz, sleepy)
