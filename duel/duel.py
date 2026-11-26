"""duel - two knights, two laser swords, one terminal.

Usage: python duel.py [--inline] [--mute]
  --inline  Windows only: run in the current console instead of a new window
            (useful for recording with asciinema/VHS/Windows Terminal)
  --mute    skip audio generation and playback
"""
import array, ctypes, math, os, random, shutil, subprocess, sys, tempfile, time, wave

SPEED = 1.3  # 1.0 = normale, più alto = più veloce
BLADE = 8
RST = "\033[0m"
CHILD = "--child" in sys.argv
INLINE = "--inline" in sys.argv
MUTE = "--mute" in sys.argv

# Su Windows: apre una nuova finestra di terminale (salvo --inline)
if os.name == "nt":
    os.system("")  # abilita ANSI
    if not CHILD and not INLINE:
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "--child"]
                         + (["--mute"] if MUTE else []),
                         creationflags=subprocess.CREATE_NEW_CONSOLE)
        sys.exit()
    ctypes.windll.kernel32.SetConsoleTitleW("Duel")  # titolo neutro al posto del percorso di python

def col(n): return f"\033[38;5;{n}m"

# ---------- audio (generato da zero, nessuna dipendenza esterna) ----------
SR = 22050
TAU = 2 * math.pi

def _save(path, buf):
    a = array.array("h", (int(math.tanh(s * 1.1) * 30000) for s in buf))
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(a.tobytes())

def _note(buf, t0, dur, f, vol, kind, decay=3.0):
    i0 = int(t0 * SR)
    for i in range(int(dur * SR)):
        j = i0 + i
        if j >= len(buf): break
        t = i / SR
        ph = (t * f) % 1.0
        w = (1.0 if ph < 0.5 else -1.0) if kind == "sq" else (2 * ph - 1 if kind == "saw" else 4 * abs(ph - 0.5) - 1)
        buf[j] += w * vol * math.exp(-decay * t) * min(1.0, t * 200) * min(1.0, (dur - t) * 80)

def _drum(buf, t0, kind):
    i0 = int(t0 * SR)
    n = int({"kick": 0.25, "snare": 0.2, "hat": 0.06}[kind] * SR)
    for i in range(n):
        j = i0 + i
        if j >= len(buf): break
        t = i / SR
        if kind == "kick":
            buf[j] += 0.55 * math.sin(TAU * (40 * t + 100 * (1 - math.exp(-30 * t)) / 30)) * math.exp(-14 * t)
        elif kind == "snare":
            buf[j] += 0.28 * (random.random() * 2 - 1) * math.exp(-22 * t)
        else:
            buf[j] += 0.07 * (random.random() * 2 - 1) * math.exp(-70 * t)

def _hz(m): return 440.0 * 2 ** ((m - 69) / 12)

def make_music(path, loops=6):
    beat = 60 / 140
    eighth = beat / 2
    bar = beat * 4
    chords = [(57, 60, 64), (53, 57, 60), (60, 64, 67), (55, 59, 62),
              (57, 60, 64), (53, 57, 60), (52, 56, 59), (52, 56, 59)]
    bass = [45, 41, 48, 43, 45, 41, 40, 40]
    lead = [[76, 76, 81, 79], [77, 77, 81, 79], [79, 79, 84, 83], [79, 74, 79, 83],
            [81, 81, 84, 83], [81, 77, 81, 84], [83, 80, 76, 80], [83, 0, 80, 0]]
    buf = [0.0] * int(bar * 8 * SR)
    for b in range(8):
        t0 = b * bar
        for e in range(8):
            te = t0 + e * eighth
            _note(buf, te, eighth * 0.9, _hz(bass[b] + (12 if e % 2 else 0)), 0.20, "saw", 6)
            _note(buf, te, eighth * 0.95, _hz(chords[b][(0, 1, 2, 1)[e % 4]] + 12), 0.15, "tri", 4)
            _drum(buf, te, "hat")
        for q in range(4):
            if lead[b][q]:
                _note(buf, t0 + q * beat, beat * 0.9, _hz(lead[b][q]), 0.15, "sq", 2.5)
        _drum(buf, t0, "kick"); _drum(buf, t0 + 2 * beat, "kick")
        _drum(buf, t0 + beat, "snare"); _drum(buf, t0 + 3 * beat, "snare")
    _save(path, buf * loops)

def make_clash(path):  # scontro di spade laser: ronzio + sweep discendente + scintilla
    buf, ph = [0.0] * int(0.6 * SR), 0.0
    for i in range(len(buf)):
        t = i / SR
        ph += (1100 * math.exp(-5 * t) + 220) / SR
        env = math.exp(-5 * t)
        s = math.sin(TAU * ph + 2.5 * math.sin(TAU * 70 * t)) * env
        s += 0.35 * (random.random() * 2 - 1) * math.exp(-25 * t)
        s += 0.25 * (1.0 if (t * 140) % 1 < 0.5 else -1.0) * env
        buf[i] = s * 0.8
    _save(path, buf)

def make_hit(path):  # colpo a segno, più cupo
    buf, ph = [0.0] * int(0.5 * SR), 0.0
    for i in range(len(buf)):
        t = i / SR
        ph += (500 * math.exp(-6 * t) + 90) / SR
        s = math.sin(TAU * ph + 3 * math.sin(TAU * 45 * t)) * math.exp(-6 * t)
        s += 0.6 * (random.random() * 2 - 1) * math.exp(-12 * t)
        buf[i] = s * 0.8
    _save(path, buf)

def make_ignite(path):  # accensione: ronzio che sale
    d = 0.8
    buf, ph = [0.0] * int(d * SR), 0.0
    for i in range(len(buf)):
        t = i / SR
        ph += (90 + 900 * (t / d) ** 2) / SR
        env = min(1.0, t * 15) * (1 - 0.4 * t / d) * min(1.0, (d - t) * 10)
        s = math.sin(TAU * ph + 2 * math.sin(TAU * 40 * t)) * env
        s += 0.2 * (1.0 if (t * 100) % 1 < 0.5 else -1.0) * env
        s += 0.12 * (random.random() * 2 - 1) * env
        buf[i] = s * 0.7
    _save(path, buf)

def make_whoosh(path):  # fendente nell'aria
    d = 0.3
    buf, lp, ph = [0.0] * int(d * SR), 0.0, 0.0
    for i in range(len(buf)):
        t = i / SR
        lp += 0.18 * ((random.random() * 2 - 1) - lp)
        ph += (400 - 150 * t / d) / SR
        env = math.sin(math.pi * t / d)
        buf[i] = (lp * 1.6 + 0.25 * math.sin(TAU * ph + 2 * math.sin(TAU * 60 * t))) * env * 0.7
    _save(path, buf)

def make_fanfare(path):
    buf = [0.0] * int(2.4 * SR)
    for k, m in enumerate((69, 72, 76, 81)):
        _note(buf, k * 0.18, 0.3, _hz(m), 0.3, "sq", 3)
    for m in (69, 76, 81, 88):
        _note(buf, 0.75, 1.6, _hz(m), 0.18, "sq", 1.3)
        _note(buf, 0.75, 1.6, _hz(m - 12), 0.12, "tri", 1.3)
    _save(path, buf)

class Audio:
    COPIES = {"music": 1, "clash": 3, "hit": 2, "ignite": 2, "whoosh": 3, "fanfare": 1}

    def __init__(self):
        self.ok = False
        self.dir = tempfile.mkdtemp(prefix="duello_")
        self.n = {}
        self.procs = []
        try:
            makers = {"music": make_music, "clash": make_clash, "hit": make_hit,
                      "ignite": make_ignite, "whoosh": make_whoosh, "fanfare": make_fanfare}
            self.path = {}
            for name, fn in makers.items():
                self.path[name] = os.path.join(self.dir, name + ".wav")
                fn(self.path[name])
            if os.name == "nt":
                self.mci = ctypes.windll.winmm.mciSendStringW
                for name, c in self.COPIES.items():
                    for i in range(c):
                        self.mci(f'open "{self.path[name]}" type waveaudio alias {name}{i}', None, 0, None)
            else:
                self.player = next((p for p in ("afplay", "paplay", "aplay") if shutil.which(p)), None)
                if not self.player:
                    raise RuntimeError("nessun player audio")
            self.ok = True
        except Exception:
            self.ok = False

    def play(self, name):
        if not self.ok: return
        try:
            i = self.n.get(name, 0)
            self.n[name] = (i + 1) % self.COPIES[name]
            if os.name == "nt":
                self.mci(f"play {name}{i} from 0", None, 0, None)
            else:
                cmd = [self.player] + (["-q"] if self.player == "aplay" else []) + [self.path[name]]
                self.procs.append(subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        except Exception:
            pass

    def close(self):
        try:
            if os.name == "nt":
                self.mci("close all", None, 0, None)
            else:
                for p in self.procs: p.terminate()
        except Exception:
            pass
        shutil.rmtree(self.dir, ignore_errors=True)

AUD = None
def snd(name):
    if AUD: AUD.play(name)

# ---------- sprite base (poi ingranditi in base al terminale) ----------
MIRROR = str.maketrans("\\/[]()<>", "/\\][)(><")
def mirror(s): return s[::-1].translate(MIRROR)

SPR_W = [
    "   ^    ",
    "  _|_   ",
    " [___]  ",
    "  |_|   ",
    "##|=|\\o",
    "##|=|   ",
    " /|=|   ",
    "  | |   ",
]
LEGS_W = [" _| |_  ", "  /|\\   "]

KP = {
    "w": {"body": 255, "#": 250, "^": 15, "o": 15},
    "b": {"body": 240, "#": 238, "^": 244, "o": 244},  # nero = grigio molto scuro, visibile sul fondo
}
PAL = {
    "w": {"in": [226, 229, 214], "out": [208, 202, 196], "spark": [255, 226, 208, 196]},
    "b": {"in": [255, 159, 51], "out": [45, 39, 27], "spark": [255, 159, 51, 27]},
}
POSES = {"up": (0, -1), "back": (-1, -1), "fwd_up": (1, -1),
         "fwd": (1, 0), "fwd_down": (1, 1), "down": (0, 1)}
FCH = "^*'`;,"

# ---------- dimensioni (calcolate in setup() dal terminale) ----------
W = H = GROUND = SX = SY = XW = XB = IDLE_W = IDLE_B = 0
FR = {}
GR = []
S = {}
SP = []

def setup():
    global W, H, GROUND, SX, SY, XW, XB, IDLE_W, IDLE_B, FR, GR, S
    size = shutil.get_terminal_size((120, 30))
    W, H = max(60, size.columns - 1), max(24, size.lines - 1)
    GROUND = H - 3
    SY = max(1, (H - 3) // 18)
    SX = max(1, min(W // 40, 2 * SY))
    def scale(lines):
        out = []
        for l in lines:
            row = "".join(ch * SX for ch in l)
            out += [row] * SY
        return out
    FR = {"w": [scale(SPR_W + [LEGS_W[i]]) for i in range(2)],
          "b": [scale([mirror(l) for l in SPR_W] + [mirror(LEGS_W[i])]) for i in range(2)]}
    cx = W // 2
    XB = cx + 4 * SX                    # mano nera
    XW = cx - 4 * SX - (8 * SX - 1)     # sprite bianco (mano a 8 colonne dalla nera)
    IDLE_W = W // 8
    IDLE_B = W - W // 8 - 8 * SX
    GR = [(random.choice("~^,."), random.choice("#%:")) for _ in range(W)]
    S = dict(xw=-8 * SX, xb=W, pw="up", pb="up", lw=0.0, lb=0.0, dw=0, db=0,
             leg=0, fw=False, fb=False, inv=False)

def hand(k):
    return (S["xw"] + 8 * SX - 1 if k == "w" else S["xb"],
            GROUND - 9 * SY + S["d" + k] + 4 * SY)

def blade(k):
    hx, hy = hand(k)
    dx, dy = POSES[S["p" + k]]
    L = BLADE * SX if dy == 0 else max(BLADE * SY, 4 * SX + 4)
    dx *= 1 if k == "w" else -1
    return [(hx + dx * i, hy + dy * i) for i in range(1, L + 2)], (dx, dy)

def blade_char(dx, dy):
    if dx == 0: return "|"
    if dy == 0: return "-"
    return "/" if dx * dy < 0 else "\\"

# ---------- disegno ----------
def draw_knight(put, k):
    x = S["xw"] if k == "w" else S["xb"]
    y0 = GROUND - 9 * SY + S["d" + k]
    for r, line in enumerate(FR[k][S["leg"]]):
        for c, ch in enumerate(line):
            if ch != " ":
                put(x + c, y0 + r, ch, 226 if S["f" + k] else KP[k].get(ch, KP[k]["body"]))

def draw_sword(put, k):
    cells, (dx, dy) = blade(k)
    put(*cells[0], "+", 220)
    for cx, cy in cells[1:]:
        put(cx, cy, blade_char(dx, dy), 255 if k == "w" else 250)
    lv = S["l" + k]
    if lv <= 0:
        return
    pal = PAL[k]
    n = int(len(cells) * min(lv, 1))
    use = cells[1:n]
    ext = []
    if lv >= 1:
        bx, by = cells[-1]
        ext = [(bx + dx * i, by + dy * i) for i in range(1, 3 * max(SX, SY) + 1)]
    solid = set(cells)
    for cx, cy in ext:
        if random.random() < 0.7:
            put(cx, cy, random.choice(FCH), random.choice(pal["in"]))
    p_in = 1.14 * lv / (2 * SX + 1)
    for cx, cy in use:
        for ox in range(-SX, SX + 1):
            for oy in (-1, 0, 1):
                p = (cx + ox, cy + oy)
                if (ox or oy) and p not in solid and random.random() < p_in:
                    put(*p, random.choice(FCH), random.choice(pal["in"]))
        for ox, oy in ((-2 * SX, 0), (2 * SX, 0), (0, -2), (0, -3)):
            if random.random() < 0.13 * lv:
                put(cx + ox, cy + oy, random.choice(FCH), random.choice(pal["out"]))
        if random.random() < 0.3 * lv:
            put(cx, cy - 1, random.choice(FCH), random.choice(pal["in"]))

def burst(x, y, n, pal, life=(6, 14), power=1.8):
    for _ in range(n):
        a = random.uniform(0, 2 * math.pi)
        v = random.uniform(0.4, power)
        SP.append([x, y, math.cos(a) * v * 1.6, math.sin(a) * v * 0.8 - 0.3,
                   random.randint(*life), random.choice(pal)])

def draw():
    g = {}
    def put(x, y, ch, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            g[(x, y)] = (ch, 15 if S["inv"] else c)
    for x in range(W):
        put(x, GROUND, GR[x][0], 94)
        put(x, GROUND + 1, GR[x][1], 130)
        put(x, GROUND + 2, GR[x][1], 94)
    draw_knight(put, "w"); draw_knight(put, "b")
    draw_sword(put, "w"); draw_sword(put, "b")
    for s in SP:
        put(s[0], s[1], random.choice(".*'+"), s[5])
        s[0] += s[2]; s[1] += s[3]; s[3] += 0.12; s[4] -= 1
    SP[:] = [s for s in SP if s[4] > 0 and s[1] < GROUND]
    out = ["\033[H"]
    for y in range(H):
        for x in range(W):
            ch, c = g.get((x, y), (" ", 0))
            out.append(col(c) + ch if ch != " " else " ")
        out.append(RST + ("\n" if y < H - 1 else ""))
    sys.stdout.write("".join(out)); sys.stdout.flush()

def show(n=1, d=0.07, **kw):
    S.update(kw)
    for _ in range(n):
        draw(); time.sleep(d / SPEED)

# ---------- coreografia ----------
def other(k): return "b" if k == "w" else "w"

def cross():
    hw, hb = hand("w"), hand("b")
    k = (hb[0] - hw[0]) / 2
    return hw[0] + k, hw[1] - k

def engage(speed=None):
    speed = speed or 2 * SX
    while S["xw"] != XW or S["xb"] != XB:
        S["xw"] += max(-speed, min(speed, XW - S["xw"]))
        S["xb"] += max(-speed, min(speed, XB - S["xb"]))
        S["leg"] ^= 1
        show(1, 0.06)
    S["leg"] = 0

def walk_in():
    while S["xw"] < IDLE_W or S["xb"] > IDLE_B:
        S["xw"] = min(IDLE_W, S["xw"] + SX)
        S["xb"] = max(IDLE_B, S["xb"] - SX)
        S["leg"] ^= 1
        show(1, 0.09)
    S["leg"] = 0
    show(10)

def ignite(k):
    snd("ignite")
    lv = 0.0
    while lv < 1.0:
        lv += 0.05
        show(1, 0.06, **{"l" + k: min(lv, 1.0)})
    show(8)

def clash_round(att):
    d = other(att)
    S["p" + att], S["p" + d] = "back", "up"; show(3)
    S["p" + att] = "up"; show(1)
    snd("whoosh")
    S["pw"] = S["pb"] = "fwd_up"; show(1, 0.05)
    x, y = cross()
    snd("clash")
    burst(x, y, 28, [255, 226, 208, 51, 39])
    S["inv"] = True; show(1, 0.05)
    S["inv"] = False; show(2, 0.08)
    for s in (1, -1, 1, -1):
        S["xw"] += s * SX; S["xb"] -= s * SX; show(1, 0.05)
    S["pw"] = S["pb"] = "up"
    for _ in range(3):
        S["xw"] -= SX; S["xb"] += SX; show(1, 0.06)
    engage()
    show(4)

def hit_round(att):
    d = other(att)
    f = 1 if att == "w" else -1
    S["p" + att], S["p" + d] = "back", "up"; show(4)
    snd("whoosh")
    for _ in range(3):
        S["x" + att] += f * SX; show(1, 0.05)
    S["p" + att] = "fwd"; show(1, 0.05)
    snd("hit")
    burst(S["x" + d] + 4 * SX, GROUND - 5 * SY, 34, PAL[att]["spark"], power=2.2)
    for _ in range(3):
        S["f" + d] = True; show(1, 0.05)
        S["f" + d] = False; show(1, 0.05)
    S["l" + d] = 0.4
    S["p" + d] = "back"
    for _ in range(4):
        S["x" + d] += f * SX; show(1, 0.06)
    S["p" + att] = "fwd_down"; show(2)
    S["pw"] = S["pb"] = "up"
    for _ in range(8):
        S["l" + d] = min(1.0, S["l" + d] + 0.08); show(1, 0.06)
    engage()
    show(4)

def double_clash():
    S["pw"] = S["pb"] = "back"; show(5, 0.09)
    for _ in range(2):
        S["pw"] = S["pb"] = "fwd_up"; show(1, 0.05)
        x, y = cross()
        snd("clash")
        burst(x, y, 40, [255, 226, 208, 51, 39], power=2.4)
        S["inv"] = True; show(1, 0.05)
        S["inv"] = False; show(2, 0.06)
        S["pw"] = S["pb"] = "back"; show(2, 0.06)
    S["pw"] = S["pb"] = "up"
    show(4)

def finale():
    S["pw"] = S["pb"] = "back"; show(6, 0.1)
    S["pw"] = S["pb"] = "fwd_up"; show(1, 0.05)
    for i in range(7):
        x, y = cross()
        if i % 2 == 0: snd("clash")
        burst(x, y, 36, [255, 226, 208, 196, 51, 39, 27], power=2.6)
        S["inv"] = i % 2 == 0
        S["xw"] += SX if i % 2 else -SX
        S["xb"] += -SX if i % 2 else SX
        show(1, 0.06)
    S["inv"] = False
    win = random.choice("wb")
    lose = other(win)
    f = 1 if win == "w" else -1
    S["pw"] = S["pb"] = "up"; show(3)
    S["p" + win] = "fwd"
    S["x" + win] += f * 3 * SX; show(2, 0.05)
    snd("hit")
    burst(S["x" + lose] + 4 * SX, GROUND - 5 * SY, 50, PAL[win]["spark"], power=2.6)
    for _ in range(4):
        S["f" + lose] = True; show(1, 0.05)
        S["f" + lose] = False; show(1, 0.05)
    S["p" + lose] = "down"
    for _ in range(6):
        S["x" + lose] += f * SX
        S["l" + lose] = max(0.0, S["l" + lose] - 0.2); show(1, 0.07)
    S["l" + lose] = 0.0
    S["d" + lose] = SY
    show(10)
    S["p" + win] = "up"
    snd("fanfare")
    for i in range(70):
        S["l" + win] = min(1.7, S["l" + win] + 0.1)
        if i % 4 == 0:
            burst(random.randint(W // 6, W - W // 6), random.randint(2, max(3, H // 3)), 26,
                  random.choice([[226, 208, 196], [255, 159, 51], [213, 207, 201], [46, 82, 118]]),
                  life=(10, 18), power=1.5)
        show(1, 0.09)

ROUNDS = ["c:w", "c:b", "h:w", "h:b", "c:b", "h:w", "h:b", "d", "c:w", "h:b", "h:w", "c:b"]

def main():
    global AUD
    setup()
    if not MUTE:
        AUD = Audio()  # genera i suoni (qualche secondo) prima di partire
    sys.stdout.write("\033[2J\033[?25l")
    snd("music")
    try:
        walk_in()
        ignite("w")
        ignite("b")
        engage(); show(8)
        for r in ROUNDS:
            if r[0] == "c": clash_round(r[2])
            elif r[0] == "h": hit_round(r[2])
            else: double_clash()
        finale()
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RST + "\033[?25h\n")
        if AUD: AUD.close()
    if CHILD:  # finestra aperta da noi: tienila aperta finché l'utente non chiude
        try:
            input("Press Enter to close...")
        except (EOFError, KeyboardInterrupt):
            pass

if __name__ == "__main__":
    main()
