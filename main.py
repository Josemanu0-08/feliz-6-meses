# Feliz 6 meses — una experiencia interactiva por capítulos, hecha en Python
# (PyScript / MicroPython, dibujada en un <canvas>).
#
#   0. Un sobre con su nombre que se abre al tocarlo (empieza la música).
#   1. Nuestra constelación: unir estrellas con el dedo hasta descubrir un corazón.
#   2. Nuestro tiempo: contador en directo y 6 luces (una por mes) que abren recuerdos.
#   3. Un jardín para ti: plantar flores que crecen, con luciérnagas que siguen el dedo.
#   4. Llena mi corazón: mantener pulsado hasta llenarlo, y fuegos artificiales.
#   5. La carta: se escribe sola mientras suben corazones.
#
# Todo el texto se cambia en contenido.txt.
import math
import random
from pyscript import document, window
from pyscript.ffi import create_proxy

TAU = math.pi * 2


def rnd(a, b):
    return a + (b - a) * random.random()


def pick(seq):
    return seq[int(random.random() * len(seq))]


def clamp01(t):
    return 0.0 if t < 0 else (1.0 if t > 1 else t)


def ease(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def ease_back(t):
    t = clamp01(t)
    c1 = 1.70158
    return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2


# =====================================================================
#  Contenido (contenido.txt)
# =====================================================================
CFG = {
    "nombre": "María",
    "inicio": "2026-06-27",
    "abrir": "",
    "cancion": "iquhBgM-Qv0",
    "titulo_cancion": "Adore You · Harry Styles",
    "firma": "Con todo mi amor ❤️",
}
MEMORIES = [
    "El mes de los nervios bonitos: cada mensaje tuyo me sacaba una sonrisa tonta.",
    "Me di cuenta de que mi parte favorita del día eras tú.",
    "Aprendí tus gestos, tus manías y tu forma de reír.",
    "Contigo hasta el plan más normal se convirtió en un plan perfecto.",
    "Ya no imagino mis días sin ti. Eres mi lugar seguro.",
    "Seis meses y te sigo eligiendo cada día. Lo mejor todavía está por llegar.",
]
LETTER = ("Hace seis meses empezó lo más bonito que me ha pasado.\n\n"
          "Gracias por cada risa, por cada abrazo y por cada momento juntos.\n\n"
          "Feliz 6 meses, mi amor. Te quiero muchísimo.")


def load_config():
    global LETTER
    try:
        with open("contenido.txt") as f:
            raw = f.read()
    except Exception:
        return
    carta = None
    for line in raw.split("\n"):
        s = line.strip()
        if carta is not None:
            if not s.startswith("#"):
                carta.append(line.rstrip())
            continue
        if not s or s.startswith("#"):
            continue
        if s.lower() == "[carta]":
            carta = []
            continue
        if ":" in s:
            k, v = s.split(":", 1)
            k = k.strip().lower().replace("ó", "o").replace("í", "i")
            v = v.strip()
            if k.startswith("mes") and k[3:].isdigit():
                i = int(k[3:]) - 1
                if 0 <= i < 6 and v:
                    MEMORIES[i] = v
            else:
                CFG[k] = v
    if carta is not None:
        text = "\n".join(carta).strip()
        if text:
            LETTER = text


load_config()

MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
          "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def parse_date(s):
    try:
        y, m, d = s.strip().split("-")
        return (int(y), int(m), int(d))
    except Exception:
        return None


def secs_until(ymd):
    """Segundos que faltan (negativo si ya pasó) hasta las 00:00 locales de esa fecha.
    La resta se hace en JavaScript: los milisegundos desde 1970 no caben en los enteros
    pequeños que MicroPython recibe de JS."""
    return int(window.eval("Math.floor((new Date({},{},{}).getTime() - Date.now()) / 1000)".format(
        ymd[0], ymd[1] - 1, ymd[2])))


def month_after(ymd, n):
    m0 = ymd[1] - 1 + n
    return (ymd[0] + m0 // 12, m0 % 12 + 1, ymd[2])


def date_text(ymd):
    return "{} de {} de {}".format(ymd[2], MONTHS[ymd[1] - 1], ymd[0])


def now_ms():
    return window.performance.now()


START = parse_date(CFG.get("inicio", ""))
OPEN = parse_date(CFG.get("abrir", ""))
NAME = CFG.get("nombre", "") or "mi amor"
document.title = "Para " + NAME + " ❤️"

# =====================================================================
#  Lienzo, sprites y utilidades de dibujo
# =====================================================================
canvas = document.getElementById("c")
ctx = canvas.getContext("2d")
W = H = 0
DPR = 1
MOBILE = False
SAFE_B = 0
HAS_MUSIC = bool(CFG.get("cancion", ""))
PROXIES = []


def el(i):
    return document.getElementById(i)


def listen(target, ev, fn):
    p = create_proxy(fn)
    PROXIES.append(p)
    target.addEventListener(ev, p)


def show(i, on=True):
    e = el(i)
    if on:
        e.classList.add("show")
    else:
        e.classList.remove("show")


def make_canvas(w, h):
    c = document.createElement("canvas")
    c.width = max(1, int(w))
    c.height = max(1, int(h))
    return c


def glow_sprite(r, g, b, size=64):
    c = make_canvas(size, size)
    x = c.getContext("2d")
    h = size / 2
    gr = x.createRadialGradient(h, h, 0, h, h, h)
    gr.addColorStop(0, "rgba({},{},{},1)".format(r, g, b))
    gr.addColorStop(0.22, "rgba({},{},{},0.6)".format(r, g, b))
    gr.addColorStop(1, "rgba({},{},{},0)".format(r, g, b))
    x.fillStyle = gr
    x.fillRect(0, 0, size, size)
    return c


def heart_path(c, cx, cy, s):
    """Corazón con curvas de Bézier, centrado en (cx, cy), semiancho s (alto ≈ 1.9·s)."""
    w = 2 * s
    h = 1.9 * s
    x = cx - s
    y = cy - h * 0.52
    c.beginPath()
    c.moveTo(x + s, y + h * 0.3)
    c.bezierCurveTo(x + s, y, x, y, x, y + h * 0.3)
    c.bezierCurveTo(x, y + h * 0.6, x + s, y + h * 0.8, x + s, y + h)
    c.bezierCurveTo(x + s, y + h * 0.8, x + w, y + h * 0.6, x + w, y + h * 0.3)
    c.bezierCurveTo(x + w, y, x + s, y, x + s, y + h * 0.3)
    c.closePath()


def heart_sprite(c1, c2, size=64):
    c = make_canvas(size, size)
    x = c.getContext("2d")
    gr = x.createLinearGradient(0, 0, size, size)
    gr.addColorStop(0, c1)
    gr.addColorStop(1, c2)
    x.fillStyle = gr
    heart_path(x, size / 2, size / 2 + size * 0.03, size * 0.44)
    x.fill()
    return c


def petal_sprite(size=32):
    c = make_canvas(size, size)
    x = c.getContext("2d")
    x.translate(size / 2, size / 2)
    x.rotate(0.6)
    gr = x.createLinearGradient(0, -size / 2, 0, size / 2)
    gr.addColorStop(0, "#ffd6e6")
    gr.addColorStop(1, "#ff7aa8")
    x.fillStyle = gr
    x.beginPath()
    x.ellipse(0, 0, size * 0.24, size * 0.44, 0, 0, TAU)
    x.fill()
    return c


def flower_sprite(n, c_in, c_out, size=128):
    c = make_canvas(size, size)
    x = c.getContext("2d")
    x.translate(size / 2, size / 2)
    r = size * 0.47
    for (rr, rot0, inner, outer) in ((r, 0, c_in, c_out), (r * 0.66, math.pi / n, "#ffffff", c_in)):
        for i in range(n):
            x.save()
            x.rotate(rot0 + TAU * i / n)
            gr = x.createLinearGradient(0, 0, 0, -rr)
            gr.addColorStop(0, inner)
            gr.addColorStop(1, outer)
            x.fillStyle = gr
            x.beginPath()
            x.ellipse(0, -rr * 0.52, rr * 0.27, rr * 0.5, 0, 0, TAU)
            x.fill()
            x.restore()
    gr = x.createRadialGradient(0, 0, 0, 0, 0, r * 0.2)
    gr.addColorStop(0, "#fff6c2")
    gr.addColorStop(1, "#e3a000")
    x.fillStyle = gr
    x.beginPath()
    x.arc(0, 0, r * 0.18, 0, TAU)
    x.fill()
    x.fillStyle = "rgba(120,70,0,0.7)"
    for i in range(9):
        a = random.random() * TAU
        d = random.random() * r * 0.11
        x.beginPath()
        x.arc(math.cos(a) * d, math.sin(a) * d, size * 0.012, 0, TAU)
        x.fill()
    return c


def round_rect(x, y, w, h, r):
    ctx.beginPath()
    ctx.moveTo(x + r, y)
    ctx.arcTo(x + w, y, x + w, y + h, r)
    ctx.arcTo(x + w, y + h, x, y + h, r)
    ctx.arcTo(x, y + h, x, y, r)
    ctx.arcTo(x, y, x + w, y, r)
    ctx.closePath()


GLOW_W = glow_sprite(255, 255, 255)
GLOW_PINK = glow_sprite(255, 110, 170)
GLOW_ROSE = glow_sprite(255, 60, 120)
GLOW_GOLD = glow_sprite(255, 205, 120)
GLOW_LILAC = glow_sprite(190, 140, 255)
GLOW_BLUE = glow_sprite(130, 190, 255)
GLOW_FLY = glow_sprite(215, 255, 140)
FW_GLOWS = [GLOW_PINK, GLOW_ROSE, GLOW_GOLD, GLOW_LILAC, GLOW_BLUE, GLOW_W]
MONTH_GLOWS = [GLOW_PINK, GLOW_GOLD, GLOW_LILAC, GLOW_BLUE, GLOW_ROSE, GLOW_W]
HEARTS = [heart_sprite("#ffb0d0", "#ff3d7f"), heart_sprite("#ffd6e6", "#ff6fa5"),
          heart_sprite("#ff7b9b", "#c2185b"), heart_sprite("#ffffff", "#ffb3cf")]
PETAL = petal_sprite()
FLOWER_COLORS = [("#ffe3ee", "#ff4d8d", 6), ("#ffffff", "#ffa3c4", 8), ("#f5e6ff", "#a45cff", 5),
                 ("#fff4d6", "#ff9f1c", 7), ("#ffe0e3", "#e0203f", 6), ("#e6f3ff", "#5aa9ff", 5),
                 ("#fff0f6", "#ff6f91", 11)]

# =====================================================================
#  Cielo de fondo
# =====================================================================
BG = None
TWINKLES = []
SHOOT = []


def build_background():
    global BG, TWINKLES
    BG = make_canvas(W * DPR, H * DPR)
    b = BG.getContext("2d")
    b.scale(DPR, DPR)
    gr = b.createLinearGradient(0, 0, 0, H)
    gr.addColorStop(0, "#05031a")
    gr.addColorStop(0.55, "#140a30")
    gr.addColorStop(1, "#2b0f38")
    b.fillStyle = gr
    b.fillRect(0, 0, W, H)
    random.seed(3)
    for col in ("255,80,160", "150,90,255", "80,120,255", "255,120,180", "190,80,220"):
        x = rnd(0, W)
        y = rnd(0, H)
        r = rnd(0.3, 0.6) * max(W, H)
        g2 = b.createRadialGradient(x, y, 0, x, y, r)
        g2.addColorStop(0, "rgba({},0.13)".format(col))
        g2.addColorStop(1, "rgba({},0)".format(col))
        b.fillStyle = g2
        b.fillRect(0, 0, W, H)
    for i in range(int(W * H / 1700)):
        a = rnd(0.15, 0.85)
        s = 1.7 if random.random() < 0.08 else 1.0
        b.fillStyle = "rgba(255,255,255,{})".format(a)
        b.fillRect(rnd(0, W), rnd(0, H), s, s)
    TWINKLES = [[rnd(0, W), rnd(0, H * 0.85), rnd(10, 24), rnd(0, TAU), rnd(0.8, 2.6)] for _ in range(40)]
    random.seed(int(now_ms()) % 100000)


def spawn_shooting(x=None, y=None):
    if x is None:
        x = rnd(W * 0.1, W * 0.9)
        y = rnd(0, H * 0.35)
    d = 1 if random.random() < 0.5 else -1
    a = rnd(0.35, 0.6)
    sp = rnd(700, 1000)
    SHOOT.append([x, y, math.cos(a) * sp * d, math.sin(a) * sp, 0.9, 0.9])


def update_sky(dt):
    global SHOOT
    if random.random() < dt * 0.12:
        spawn_shooting()
    alive = []
    for s in SHOOT:
        s[0] += s[2] * dt
        s[1] += s[3] * dt
        s[4] -= dt
        if s[4] > 0:
            alive.append(s)
    SHOOT = alive


def draw_sky(t):
    ctx.drawImage(BG, 0, 0, W, H)
    ctx.globalCompositeOperation = "lighter"
    for (x, y, s, ph, sp) in TWINKLES:
        ctx.globalAlpha = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(t * sp + ph)) ** 3
        ctx.drawImage(GLOW_W, x - s / 2, y - s / 2, s, s)
    ctx.globalAlpha = 1
    ctx.lineWidth = 2
    ctx.lineCap = "round"
    for (x, y, vx, vy, life, mx) in SHOOT:
        a = life / mx
        tx = x - vx * 0.14
        ty = y - vy * 0.14
        gr = ctx.createLinearGradient(x, y, tx, ty)
        gr.addColorStop(0, "rgba(255,255,255,{})".format(a))
        gr.addColorStop(1, "rgba(255,200,230,0)")
        ctx.strokeStyle = gr
        ctx.beginPath()
        ctx.moveTo(x, y)
        ctx.lineTo(tx, ty)
        ctx.stroke()
        ctx.drawImage(GLOW_W, x - 6, y - 6, 12, 12)
    ctx.globalCompositeOperation = "source-over"


# =====================================================================
#  Partículas y fuegos artificiales
# =====================================================================
P = []
MAXP = 520
ROCKETS = []


def spawn(x, y, vx, vy, life, size, spr, grav=0.0, drag=1.0, add=True, grow=0.0):
    if len(P) < MAXP:
        P.append([x, y, vx, vy, life, life, size, spr, grav, drag, add, grow])


def burst(x, y, n=30, sprites=None, sp=(60, 260), life=(0.7, 1.4), size=(8, 20), grav=40, add=True):
    sprites = sprites or [GLOW_PINK, GLOW_W, GLOW_GOLD]
    for i in range(n):
        a = random.random() * TAU
        v = rnd(sp[0], sp[1])
        spawn(x, y, math.cos(a) * v, math.sin(a) * v, rnd(life[0], life[1]), rnd(size[0], size[1]),
              pick(sprites), grav, 0.97, add)


def heart_burst(x, y, n=24, sp=(80, 300), size=(12, 28)):
    burst(x, y, n, HEARTS, sp, (1.0, 1.9), size, 90, False)


def update_particles(dt):
    global P
    f = dt * 60
    alive = []
    for p in P:
        p[4] -= dt
        if p[4] <= 0:
            continue
        if p[9] != 1.0:
            k = 1 - (1 - p[9]) * f
            p[2] *= k
            p[3] *= k
        p[3] += p[8] * dt
        p[0] += p[2] * dt
        p[1] += p[3] * dt
        p[6] += p[11] * dt
        alive.append(p)
    P = alive


def draw_particles():
    for add in (True, False):
        ctx.globalCompositeOperation = "lighter" if add else "source-over"
        for p in P:
            if p[10] == add:
                a = p[4] / p[5] * 2
                ctx.globalAlpha = 1 if a > 1 else a
                s = p[6]
                ctx.drawImage(p[7], p[0] - s / 2, p[1] - s / 2, s, s)
    ctx.globalAlpha = 1
    ctx.globalCompositeOperation = "source-over"


def launch(tx, ty, heart=None):
    if heart is None:
        heart = random.random() < 0.35
    ROCKETS.append([tx + rnd(-60, 60), H + 10, tx, ty, heart, pick(FW_GLOWS)])


def explode(x, y, heart, spr):
    spawn(x, y, 0, 0, 0.35, 170, spr)
    if heart:
        n = 60
        for i in range(n):
            t = TAU * i / n
            hx = 16 * math.sin(t) ** 3
            hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
            k = rnd(8.5, 9.6)
            spawn(x, y, hx * k, hy * k, rnd(1.4, 1.9), rnd(10, 16), spr, 30, 0.986)
    else:
        for i in range(64):
            a = random.random() * TAU
            v = 230 if i % 2 else rnd(40, 230)
            spawn(x, y, math.cos(a) * v, math.sin(a) * v, rnd(1.1, 1.8), rnd(9, 16),
                  spr if i % 3 else GLOW_W, 70, 0.982)


def update_rockets(dt):
    for r in ROCKETS[:]:
        r[1] -= max(260, (r[1] - r[3]) * 2.8) * dt
        r[0] += (r[2] - r[0]) * 2.5 * dt
        spawn(r[0], r[1], rnd(-15, 15), rnd(20, 60), 0.45, 9, GLOW_GOLD, 0, 0.96)
        if r[1] <= r[3] + 3:
            ROCKETS.remove(r)
            explode(r[0], r[1], r[4], r[5])


# =====================================================================
#  Interfaz (HTML) y escenas
# =====================================================================
def set_chapter(kicker, title, sub):
    el("ch-kicker").textContent = kicker
    el("ch-title").textContent = title
    el("ch-sub").textContent = sub
    show("chapter")


def set_sub(text):
    el("ch-sub").textContent = text


def hint(text):
    el("hint").textContent = text
    show("hint", bool(text))


def next_btn(label):
    el("next").textContent = label
    show("next")


def hide_ui():
    for i in ("chapter", "hint", "next", "letter", "memory", "lock", "letter-actions"):
        show(i, False)
    el("counter").classList.remove("on")


def chapter_bottom():
    e = el("chapter")
    return e.offsetTop + e.offsetHeight


def view_bottom():
    return H - SAFE_B - (100 if MOBILE else 92)


POINTER = {"down": False, "x": 0.0, "y": 0.0}


class Scene:
    def __init__(self):
        self.t = 0.0

    def enter(self):
        pass

    def resize(self):
        pass

    def update(self, dt):
        pass

    def draw(self):
        pass

    def down(self, x, y):
        pass

    def move(self, x, y):
        pass

    def up(self, x, y):
        pass


# ---------------------------------------------------------------------
#  0. El sobre
# ---------------------------------------------------------------------
class Intro(Scene):
    def enter(self):
        self.open_t = -1.0
        self.burst_done = False
        self.left = False
        self.cy = H / 2
        self.eh = 200
        set_chapter("", "Para " + NAME, "Tengo algo para ti…")
        hint("Toca el sobre 💌")

    def down(self, x, y):
        if self.open_t < 0:
            self.open_t = self.t
            start_music()
            show("chapter", False)
            hint("")

    def update(self, dt):
        if random.random() < dt * 2.2:
            spawn(rnd(0, W), H + 20, rnd(-10, 10), rnd(-60, -30), 12, rnd(10, 22), pick(HEARTS), 0, 1.0, False)
        if self.open_t >= 0:
            k = self.t - self.open_t
            if k > 1.6 and not self.burst_done:
                self.burst_done = True
                heart_burst(W / 2, self.cy - self.eh * 0.9, 40)
                burst(W / 2, self.cy - self.eh * 0.9, 40)
            if k > 4.6 and not self.left:
                self.left = True
                go(1)

    def draw(self):
        t = self.t
        cx = W / 2
        cy = (chapter_bottom() + view_bottom()) / 2 + math.sin(t * 1.6) * 6
        if self.open_t >= 0:
            cy += ease((t - self.open_t - 0.6) / 1.2) * min(90, H * 0.12)
        ew = min(W * 0.72, 360)
        eh = ew * 0.64
        self.cy = cy
        self.eh = eh
        x0 = cx - ew / 2
        y0 = cy - eh / 2
        k = (t - self.open_t) if self.open_t >= 0 else 0.0
        flap = 1 - 2 * ease(k / 0.7) if self.open_t >= 0 else 1.0
        rise = ease((k - 0.6) / 1.2) if self.open_t >= 0 else 0.0

        ctx.globalCompositeOperation = "lighter"
        ctx.globalAlpha = 0.45 + 0.15 * math.sin(t * 2)
        ctx.drawImage(GLOW_PINK, cx - ew, cy - ew, ew * 2, ew * 2)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"

        ctx.fillStyle = "#d48aa5"
        round_rect(x0, y0, ew, eh, 10)
        ctx.fill()
        if flap < 0:
            self.draw_flap(x0, y0, ew, eh, flap)
        if rise > 0:
            cw2 = ew * 0.86
            chh = eh * 0.92
            cl = cx - cw2 / 2
            ct = y0 + eh * 0.06 - rise * eh * 0.8
            ctx.fillStyle = "#fffaf4"
            round_rect(cl, ct, cw2, chh, 8)
            ctx.fill()
            ctx.fillStyle = "#c2185b"
            ctx.textAlign = "center"
            ctx.textBaseline = "middle"
            ctx.font = "700 {}px 'Dancing Script', cursive".format(int(eh * 0.19))
            ctx.fillText("Feliz", cx, ct + chh * 0.17)
            ctx.font = "700 {}px 'Dancing Script', cursive".format(int(eh * 0.29))
            ctx.fillText("6 meses", cx, ct + chh * 0.42)
        gr = ctx.createLinearGradient(0, y0, 0, y0 + eh)
        gr.addColorStop(0, "#ffe3ec")
        gr.addColorStop(1, "#efb3c7")
        ctx.fillStyle = gr
        ctx.beginPath()
        ctx.moveTo(x0, y0 + eh * 0.3)
        ctx.lineTo(cx, y0 + eh * 0.66)
        ctx.lineTo(x0 + ew, y0 + eh * 0.3)
        ctx.lineTo(x0 + ew, y0 + eh - 8)
        ctx.quadraticCurveTo(x0 + ew, y0 + eh, x0 + ew - 8, y0 + eh)
        ctx.lineTo(x0 + 8, y0 + eh)
        ctx.quadraticCurveTo(x0, y0 + eh, x0, y0 + eh - 8)
        ctx.closePath()
        ctx.fill()
        ctx.strokeStyle = "rgba(150,50,90,0.22)"
        ctx.lineWidth = 1.5
        ctx.beginPath()
        ctx.moveTo(x0 + 4, y0 + eh - 4)
        ctx.lineTo(cx, y0 + eh * 0.58)
        ctx.lineTo(x0 + ew - 4, y0 + eh - 4)
        ctx.stroke()
        if flap >= 0:
            self.draw_flap(x0, y0, ew, eh, flap)

    def draw_flap(self, x0, y0, ew, eh, flap):
        tip = y0 + eh * 0.6 * flap
        ctx.fillStyle = "#f7c9d8" if flap >= 0 else "#e2a0b8"
        ctx.beginPath()
        ctx.moveTo(x0, y0 + 2)
        ctx.lineTo(x0 + ew, y0 + 2)
        ctx.lineTo(x0 + ew / 2, tip)
        ctx.closePath()
        ctx.fill()
        ctx.strokeStyle = "rgba(150,50,90,0.25)"
        ctx.lineWidth = 1.5
        ctx.stroke()
        if flap > 0.3:
            s = 40 + 4 * math.sin(self.t * 4)
            ctx.drawImage(HEARTS[2], x0 + ew / 2 - s / 2, tip - s * 0.6, s, s)


# ---------------------------------------------------------------------
#  1. Nuestra constelación
# ---------------------------------------------------------------------
class Constellation(Scene):
    N = 18

    def enter(self):
        self.k = 0
        self.times = []
        self.done_t = -1.0
        self.celebrated = False
        self.next_shown = False
        self.finger = None
        set_chapter("Capítulo 1 de 5", "Nuestra constelación", "Entre todas las estrellas hay una forma escondida…")
        hint("Toca la estrella que parpadea, o ve arrastrando el dedo de una a otra ✨")
        self.layout()

    def resize(self):
        self.layout()

    def layout(self):
        top = chapter_bottom() + 20
        bot = view_bottom() - 10
        self.cy = (top + bot) / 2
        s = min(W * 0.84 / 32, (bot - top) / 30)
        self.s = s
        random.seed(5)
        self.pts = []
        for i in range(self.N):
            t = TAU * i / self.N
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            self.pts.append((W / 2 + (x + rnd(-0.35, 0.35)) * s, self.cy - (y + 2.5 + rnd(-0.35, 0.35)) * s))
        self.poly = []
        for i in range(60):
            t = TAU * i / 60
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            self.poly.append((W / 2 + x * s, self.cy - (y + 2.5) * s))
        random.seed(int(now_ms()) % 100000)
        self.R = max(34, s * 2.4)

    def try_connect(self, x, y):
        if self.k >= self.N:
            return
        px, py = self.pts[self.k]
        if (x - px) ** 2 + (y - py) ** 2 < self.R * self.R:
            self.times.append(self.t)
            self.k += 1
            burst(px, py, 12, [GLOW_W, GLOW_PINK], (30, 120), (0.4, 0.9), (6, 14), 0)
            if self.k == self.N:
                self.done_t = self.t
                hint("")

    def down(self, x, y):
        self.finger = (x, y)
        self.try_connect(x, y)

    def move(self, x, y):
        if POINTER["down"]:
            self.finger = (x, y)
            self.try_connect(x, y)

    def up(self, x, y):
        self.finger = None

    def update(self, dt):
        if self.done_t >= 0 and not self.celebrated and self.t > self.done_t + 0.45:
            self.celebrated = True
            for (x, y) in self.pts:
                burst(x, y, 8, [GLOW_W, GLOW_PINK, GLOW_GOLD], (40, 160), (0.6, 1.3), (6, 16), 20)
            heart_burst(W / 2, self.cy, 30)
            set_sub("Tú y yo, escritos en las estrellas ✨")
        if self.celebrated and not self.next_shown and self.t > self.done_t + 2.4:
            self.next_shown = True
            next_btn("Siguiente capítulo →")

    def draw(self):
        t = self.t
        pts = self.pts
        n = self.N
        k = self.k
        if self.done_t >= 0:
            a = ease((t - self.done_t - 0.3) / 1.6)
            if a > 0:
                gr = ctx.createRadialGradient(W / 2, self.cy - self.s * 3, 0, W / 2, self.cy, self.s * 18)
                gr.addColorStop(0, "rgba(255,120,180,{})".format(0.42 * a))
                gr.addColorStop(1, "rgba(255,60,130,{})".format(0.12 * a))
                ctx.fillStyle = gr
                ctx.beginPath()
                for i, (x, y) in enumerate(self.poly):
                    if i == 0:
                        ctx.moveTo(x, y)
                    else:
                        ctx.lineTo(x, y)
                ctx.closePath()
                ctx.fill()
        segs = []
        for i in range(1, k):
            segs.append((pts[i - 1], pts[i], ease_out((t - self.times[i]) / 0.35)))
        if self.done_t >= 0:
            segs.append((pts[n - 1], pts[0], ease_out((t - self.done_t) / 0.45)))
        ctx.lineCap = "round"
        if segs:
            for (w, col) in ((9, "rgba(255,110,175,0.2)"), (2.2, "rgba(255,228,242,0.95)")):
                ctx.lineWidth = w
                ctx.strokeStyle = col
                ctx.beginPath()
                for (a, b, p) in segs:
                    ctx.moveTo(a[0], a[1])
                    ctx.lineTo(a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p)
                ctx.stroke()
        if self.finger and 0 < k < n:
            a = pts[k - 1]
            ctx.lineWidth = 1.5
            ctx.strokeStyle = "rgba(255,200,225,0.35)"
            ctx.beginPath()
            ctx.moveTo(a[0], a[1])
            ctx.lineTo(self.finger[0], self.finger[1])
            ctx.stroke()
        if k < n:
            x, y = pts[k]
            ph = (t * 1.1) % 1.0
            ctx.strokeStyle = "rgba(255,190,220,{})".format(0.85 * (1 - ph))
            ctx.lineWidth = 1.6
            ctx.beginPath()
            ctx.arc(x, y, 8 + ph * self.R, 0, TAU)
            ctx.stroke()
        ctx.globalCompositeOperation = "lighter"
        for i in range(n):
            x, y = pts[i]
            if i < k:
                s = 28 + 4 * math.sin(t * 3 + i)
                spr = GLOW_PINK if self.done_t >= 0 and i % 2 else GLOW_W
                ctx.globalAlpha = 1
            elif i == k:
                s = 34 + 16 * (0.5 + 0.5 * math.sin(t * 5))
                spr = GLOW_PINK
                ctx.globalAlpha = 1
            else:
                s = 16
                spr = GLOW_W
                ctx.globalAlpha = 0.3 + 0.25 * math.sin(t * 2 + i * 1.7)
            ctx.drawImage(spr, x - s / 2, y - s / 2, s, s)
            ctx.drawImage(GLOW_W, x - 4, y - 4, 8, 8)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"


# ---------------------------------------------------------------------
#  2. Nuestro tiempo
# ---------------------------------------------------------------------
class Together(Scene):
    def enter(self):
        self.opened = [False] * 6
        self.modal = False
        self.done = False
        self.last_sec = -1
        set_chapter("Capítulo 2 de 5", "Nuestro tiempo", "")
        el("counter").classList.add("on")
        el("since").textContent = ("juntos desde el " + date_text(START)) if START else ""
        hint("Toca cada luz para abrir un recuerdo de cada mes 💫")
        self.layout()

    def resize(self):
        self.layout()

    def layout(self):
        top = chapter_bottom() + 10
        bot = view_bottom()
        self.cx = W / 2
        self.cy = (top + bot) / 2
        self.rx = min(W * 0.40, 340)
        self.ry = max(40, min(self.rx * 0.55, (bot - top) / 2 - 36))

    def orbs(self):
        out = []
        for i in range(6):
            a = TAU * i / 6 + self.t * 0.07 - math.pi / 2
            depth = (math.sin(a) + 1) / 2
            sc = 0.72 + 0.5 * depth
            out.append((depth, i, self.cx + math.cos(a) * self.rx, self.cy + math.sin(a) * self.ry, sc))
        out.sort()
        return out

    def down(self, x, y):
        if self.modal:
            return
        best = None
        for (d, i, ox, oy, sc) in self.orbs():
            dd = (x - ox) ** 2 + (y - oy) ** 2
            r = 44 * sc + 12
            if dd < r * r and (best is None or dd < best[0]):
                best = (dd, i, ox, oy)
        if best:
            self.open(best[1], best[2], best[3])

    def open(self, i, x, y):
        self.opened[i] = True
        burst(x, y, 34, [MONTH_GLOWS[i], GLOW_W], (60, 240), (0.6, 1.4), (8, 20), 30)
        heart_burst(x, y, 10, (60, 200), (10, 20))
        el("mem-title").textContent = "Mes {}".format(i + 1)
        el("mem-date").textContent = date_text(month_after(START, i + 1)) if START else ""
        el("mem-text").textContent = MEMORIES[i]
        show("memory")
        self.modal = True

    def closed(self):
        self.modal = False
        if all(self.opened) and not self.done:
            self.done = True
            set_sub("Seis meses, seis motivos para seguir sumando ✨")
            hint("")
            for i in range(8):
                heart_burst(rnd(W * 0.2, W * 0.8), rnd(H * 0.3, H * 0.7), 6)
            next_btn("Siguiente capítulo →")

    def update(self, dt):
        if START:
            sec = -secs_until(START)
            if sec != self.last_sec and sec >= 0:
                self.last_sec = sec
                el("cd").textContent = str(sec // 86400)
                el("ch").textContent = "{:02d}".format((sec // 3600) % 24)
                el("cm").textContent = "{:02d}".format((sec // 60) % 60)
                el("cs").textContent = "{:02d}".format(sec % 60)

    def draw(self):
        t = self.t
        orbs = self.orbs()
        b = math.sin(t * TAU * 1.1)
        beat = 1 + 0.06 * b ** 16 + 0.03 * math.sin(t * TAU * 1.1 - 0.6) ** 16
        hs = max(26, min(self.rx * 0.2, self.ry * 0.55)) * beat
        for (d, i, x, y, sc) in orbs:
            if d < 0.5:
                self.draw_orb(i, x, y, sc)
        ctx.globalCompositeOperation = "lighter"
        ctx.globalAlpha = 0.55
        ctx.drawImage(GLOW_ROSE, self.cx - hs * 3, self.cy - hs * 3, hs * 6, hs * 6)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"
        gr = ctx.createLinearGradient(self.cx - hs, self.cy - hs, self.cx + hs, self.cy + hs)
        gr.addColorStop(0, "#ff9cc4")
        gr.addColorStop(1, "#d81b60")
        ctx.fillStyle = gr
        heart_path(ctx, self.cx, self.cy, hs)
        ctx.fill()
        n = sum(1 for o in self.opened if o)
        ctx.fillStyle = "rgba(255,255,255,0.92)"
        ctx.textAlign = "center"
        ctx.textBaseline = "middle"
        ctx.font = "700 {}px Quicksand, sans-serif".format(int(hs * 0.42))
        ctx.fillText("{}/6".format(n), self.cx, self.cy + hs * 0.05)
        for (d, i, x, y, sc) in orbs:
            if d >= 0.5:
                self.draw_orb(i, x, y, sc)

    def draw_orb(self, i, x, y, sc):
        t = self.t
        ctx.globalCompositeOperation = "lighter"
        if not self.opened[i]:
            s = (70 + 10 * math.sin(t * 3 + i)) * sc
            ctx.globalAlpha = 0.95
            ctx.drawImage(MONTH_GLOWS[i], x - s / 2, y - s / 2, s, s)
            ctx.drawImage(GLOW_W, x - s * 0.18, y - s * 0.18, s * 0.36, s * 0.36)
        else:
            s = 46 * sc
            ctx.globalAlpha = 0.5
            ctx.drawImage(MONTH_GLOWS[i], x - s / 2, y - s / 2, s, s)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"
        if self.opened[i]:
            s = 30 * sc
            ctx.drawImage(HEARTS[i % 4], x - s / 2, y - s / 2, s, s)
        ctx.fillStyle = "rgba(255,240,248,{})".format(0.55 + 0.4 * sc / 1.22)
        ctx.font = "700 {}px Quicksand, sans-serif".format(int(11 + 3 * sc))
        ctx.textAlign = "center"
        ctx.textBaseline = "top"
        ctx.fillText("Mes {}".format(i + 1), x, y + 22 * sc + 6)


# ---------------------------------------------------------------------
#  3. Un jardín para ti
# ---------------------------------------------------------------------
class Garden(Scene):
    def enter(self):
        self.flowers = []
        self.seeds = []
        self.done_t = -1.0
        self.next_shown = False
        self.petal_acc = 0.0
        set_chapter("Capítulo 3 de 5", "Un jardín para ti", "Cada mes contigo ha florecido algo nuevo")
        self.layout()
        self.flies = [[rnd(0, W), rnd(self.top, self.gy), 0.0, 0.0, rnd(0, TAU)] for _ in range(28)]
        self.update_hint()

    def resize(self):
        self.layout()

    def layout(self):
        self.top = chapter_bottom() + 10
        self.gy = H - SAFE_B * 0.6 - (78 if MOBILE else 70)
        self.ground = [(x, self.ground_y(x)) for x in range(-20, int(W) + 40, 20)]
        random.seed(9)
        self.blades = []
        step = 12 if MOBILE else 14
        for i in range(int(W / step) + 2):
            x = i * step + rnd(-4, 4)
            self.blades.append((x, self.ground_y(x) + 2, rnd(10, 26), rnd(0, TAU)))
        random.seed(int(now_ms()) % 100000)

    def ground_y(self, x):
        return self.gy + math.sin(x * 0.008) * 12 + math.sin(x * 0.021 + 1) * 6

    def update_hint(self):
        n = len(self.flowers) + len(self.seeds)
        if n < 6:
            hint("Toca la pantalla para plantar una flor por cada mes 🌷  {}/6".format(n))
        elif self.done_t < 0:
            hint("Mira cómo florecen… 🌸")
        else:
            hint("Puedes plantar más flores si quieres 🌼")

    def down(self, x, y):
        if len(self.flowers) + len(self.seeds) >= 16:
            return
        self.seeds.append([x, min(y, self.ground_y(x) - 6), 0.0])
        self.update_hint()

    def update(self, dt):
        for s in self.seeds[:]:
            s[2] += 900 * dt
            s[1] += s[2] * dt
            gy = self.ground_y(s[0])
            if s[1] >= gy:
                self.seeds.remove(s)
                c_in, c_out, n = pick(FLOWER_COLORS)
                h = rnd(0.2, 0.36) * (self.gy - self.top) + 40
                self.flowers.append({
                    "x": s[0], "y": gy, "h": h, "bend": rnd(-0.35, 0.35), "age": 0.0,
                    "size": rnd(46, 70) * (0.8 if MOBILE else 1.0), "ph": rnd(0, TAU),
                    "spr": flower_sprite(n, c_in, c_out), "glow": pick([GLOW_PINK, GLOW_GOLD, GLOW_LILAC]),
                    "bloomed": False,
                })
                burst(s[0], gy, 10, [GLOW_GOLD, GLOW_W], (30, 120), (0.4, 0.8), (5, 10), 80)
        for f in self.flowers:
            f["age"] += dt
            if not f["bloomed"] and f["age"] > 1.5:
                f["bloomed"] = True
                hx, hy = self.head(f)
                burst(hx, hy, 14, [f["glow"], GLOW_W], (40, 140), (0.5, 1.1), (6, 14), 10)
        bloomed = sum(1 for f in self.flowers if f["bloomed"])
        if bloomed >= 6 and self.done_t < 0:
            self.done_t = self.t
            set_sub("Gracias por hacer que todo florezca 🌸")
            self.update_hint()
        if self.done_t >= 0:
            self.petal_acc += dt
            while self.petal_acc > 0.12:
                self.petal_acc -= 0.12
                spawn(rnd(-40, W), -20, rnd(10, 45), rnd(35, 70), 11, rnd(10, 18), PETAL, 0, 1.0, False)
            if not self.next_shown and self.t > self.done_t + 2.5:
                self.next_shown = True
                next_btn("Siguiente capítulo →")
        for f in self.flies:
            f[2] += rnd(-1, 1) * 80 * dt
            f[3] += rnd(-1, 1) * 80 * dt
            if POINTER["down"]:
                f[2] += (POINTER["x"] - f[0]) * 1.6 * dt
                f[3] += (POINTER["y"] - f[1]) * 1.6 * dt
                mx = 240
            else:
                mx = 60
            sp = math.sqrt(f[2] * f[2] + f[3] * f[3])
            if sp > mx:
                f[2] *= mx / sp
                f[3] *= mx / sp
            f[0] += f[2] * dt
            f[1] += f[3] * dt
            if f[0] < -10:
                f[0] = W + 10
            elif f[0] > W + 10:
                f[0] = -10
            if f[1] < self.top:
                f[3] = abs(f[3])
            elif f[1] > self.gy + 10:
                f[3] = -abs(f[3])

    def head(self, f):
        g = ease_out(f["age"] / 1.3)
        sway = math.sin(self.t * 1.3 + f["ph"]) * 0.05 * f["h"]
        return (f["x"] + f["bend"] * f["h"] * 0.3 * g + sway * g, f["y"] - f["h"] * g)

    def draw(self):
        t = self.t
        ctx.globalCompositeOperation = "lighter"
        ctx.globalAlpha = 0.35
        ctx.drawImage(GLOW_LILAC, W / 2 - W * 0.6, self.gy - W * 0.25, W * 1.2, W * 0.5)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"
        # tallos y hojas
        ctx.lineCap = "round"
        for f in self.flowers:
            g = ease_out(f["age"] / 1.3)
            hx, hy = self.head(f)
            ctx.strokeStyle = "#3f9e6c"
            ctx.lineWidth = 3
            ctx.beginPath()
            ctx.moveTo(f["x"], f["y"])
            ctx.quadraticCurveTo(f["x"] + f["bend"] * f["h"] * 0.45 * g, f["y"] - f["h"] * 0.5 * g, hx, hy)
            ctx.stroke()
            lg = ease_back((f["age"] - 0.5) / 0.6)
            if lg > 0:
                ctx.fillStyle = "#4fb07d"
                for side in (-1, 1):
                    ctx.save()
                    ctx.translate(f["x"] + f["bend"] * f["h"] * 0.12 * g, f["y"] - f["h"] * (0.3 if side < 0 else 0.42) * g)
                    ctx.rotate(side * 0.9)
                    ctx.beginPath()
                    ctx.ellipse(side * 9 * lg, 0, 10 * lg, 4 * lg, 0, 0, TAU)
                    ctx.fill()
                    ctx.restore()
        # flores
        for f in self.flowers:
            b = ease_back((f["age"] - 1.1) / 0.9)
            if b <= 0:
                continue
            hx, hy = self.head(f)
            s = f["size"] * b
            ctx.globalCompositeOperation = "lighter"
            ctx.globalAlpha = 0.45
            ctx.drawImage(f["glow"], hx - s, hy - s, s * 2, s * 2)
            ctx.globalAlpha = 1
            ctx.globalCompositeOperation = "source-over"
            ctx.save()
            ctx.translate(hx, hy)
            ctx.rotate(math.sin(t * 0.8 + f["ph"]) * 0.15 + f["age"] * 0.05)
            ctx.drawImage(f["spr"], -s / 2, -s / 2, s, s)
            ctx.restore()
        # semillas cayendo
        ctx.globalCompositeOperation = "lighter"
        for s in self.seeds:
            ctx.drawImage(GLOW_GOLD, s[0] - 9, s[1] - 9, 18, 18)
        ctx.globalCompositeOperation = "source-over"
        # suelo y hierba
        gr = ctx.createLinearGradient(0, self.gy - 20, 0, H)
        gr.addColorStop(0, "#1a0c2c")
        gr.addColorStop(1, "#06020d")
        ctx.fillStyle = gr
        ctx.beginPath()
        ctx.moveTo(-20, H)
        for (x, y) in self.ground:
            ctx.lineTo(x, y)
        ctx.lineTo(W + 40, H)
        ctx.closePath()
        ctx.fill()
        ctx.strokeStyle = "#2c5c46"
        ctx.lineWidth = 2
        ctx.beginPath()
        for (x, y, h, ph) in self.blades:
            sw = math.sin(t * 1.5 + ph + x * 0.01) * 5
            ctx.moveTo(x, y)
            ctx.quadraticCurveTo(x + sw * 0.4, y - h * 0.6, x + sw, y - h)
        ctx.stroke()
        # luciérnagas
        ctx.globalCompositeOperation = "lighter"
        for f in self.flies:
            a = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 3 + f[4])) ** 2
            ctx.globalAlpha = a
            ctx.drawImage(GLOW_FLY, f[0] - 9, f[1] - 9, 18, 18)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"


# ---------------------------------------------------------------------
#  4. Llena mi corazón
# ---------------------------------------------------------------------
class FillHeart(Scene):
    def enter(self):
        self.level = 0.0
        self.done_t = -1.0
        self.holding = False
        self.fx = W / 2
        self.fy = H / 2
        self.next_shown = False
        self.fw_next = 0.0
        set_chapter("Capítulo 4 de 5", "Llena mi corazón", "Hay un sitio que solo tú sabes llenar")
        hint("Mantén el dedo pulsado en la pantalla 💗")
        self.layout()

    def resize(self):
        self.layout()

    def layout(self):
        top = chapter_bottom() + 16
        bot = view_bottom() - 6
        self.s = max(40, min(W * 0.3, (bot - top) / 2.1))
        self.cx = W / 2
        self.cy = (top + bot) / 2

    def down(self, x, y):
        if self.done_t < 0:
            self.holding = True
            self.fx = x
            self.fy = y
        else:
            launch(x, y, random.random() < 0.5)

    def move(self, x, y):
        self.fx = x
        self.fy = y

    def up(self, x, y):
        self.holding = False

    def update(self, dt):
        if self.done_t < 0:
            if self.holding:
                self.level += dt / 4.2
                for i in range(3):
                    vx = (self.cx - self.fx) * rnd(1.4, 2.0) + rnd(-40, 40)
                    vy = (self.cy - self.fy) * rnd(1.4, 2.0) + rnd(-40, 40)
                    spawn(self.fx, self.fy, vx, vy, 0.5, rnd(8, 16), pick([GLOW_PINK, GLOW_ROSE, GLOW_W]))
                a = random.random() * TAU
                r = max(W, H) * 0.6
                sx = self.cx + math.cos(a) * r
                sy = self.cy + math.sin(a) * r
                spawn(sx, sy, (self.cx - sx) * 1.1, (self.cy - sy) * 1.1, 0.9, rnd(10, 18), pick([GLOW_PINK, GLOW_GOLD]))
            else:
                self.level = max(0.0, self.level - dt / 9)
            if self.level >= 1:
                self.level = 1.0
                self.done_t = self.t
                self.holding = False
                heart_burst(self.cx, self.cy, 60, (120, 460), (14, 34))
                burst(self.cx, self.cy, 60, [GLOW_PINK, GLOW_W, GLOW_GOLD, GLOW_ROSE], (100, 420), (0.8, 1.6), (10, 24), 50)
                for i in range(3):
                    launch(rnd(W * 0.15, W * 0.85), rnd(H * 0.12, H * 0.4), i == 1)
                set_sub("Así de lleno me tienes el corazón ❤️")
                hint("Toca el cielo para lanzar fuegos artificiales 🎆")
        else:
            since = self.t - self.done_t
            if since > self.fw_next:
                self.fw_next = since + (1.3 if since < 7 else 3.5)
                launch(rnd(W * 0.12, W * 0.88), rnd(H * 0.1, H * 0.42))
            if not self.next_shown and since > 3:
                self.next_shown = True
                next_btn("Último capítulo →")

    def draw(self):
        t = self.t
        lv = self.level
        b = math.sin(t * TAU * (1.0 + lv * 0.6))
        beat = 1 + (0.02 + 0.04 * lv) * b ** 16
        s = self.s * beat
        cx, cy = self.cx, self.cy
        ctx.globalCompositeOperation = "lighter"
        ctx.globalAlpha = 0.18 + 0.55 * lv
        ctx.drawImage(GLOW_ROSE, cx - s * 2.6, cy - s * 2.6, s * 5.2, s * 5.2)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"
        ctx.save()
        heart_path(ctx, cx, cy, s)
        ctx.fillStyle = "rgba(255,255,255,0.05)"
        ctx.fill()
        ctx.clip()
        h = 1.9 * s
        top = cy - h * 0.52
        bottom = top + h
        ly = bottom - lv * h * 1.04
        for (amp, off, c1, c2) in ((0.05, 0.0, "#ff8fc0", "#c2185b"), (0.03, 1.7, "rgba(255,190,220,0.5)", "rgba(255,120,170,0.15)")):
            ctx.beginPath()
            ctx.moveTo(cx - s - 4, bottom + 4)
            ctx.lineTo(cx - s - 4, ly)
            for i in range(25):
                x = cx - s + i * (2 * s / 24)
                ctx.lineTo(x, ly + off * 4 + math.sin(i * 0.7 + t * 3.5 + off) * s * amp)
            ctx.lineTo(cx + s + 4, bottom + 4)
            ctx.closePath()
            gr = ctx.createLinearGradient(0, ly, 0, bottom)
            gr.addColorStop(0, c1)
            gr.addColorStop(1, c2)
            ctx.fillStyle = gr
            ctx.fill()
        ctx.restore()
        heart_path(ctx, cx, cy, s)
        ctx.lineWidth = 3
        ctx.strokeStyle = "rgba(255,200,222,0.95)"
        ctx.shadowColor = "rgba(255,80,150,0.9)"
        ctx.shadowBlur = 18
        ctx.stroke()
        ctx.shadowBlur = 0
        ctx.textAlign = "center"
        ctx.textBaseline = "middle"
        if self.done_t < 0:
            ctx.fillStyle = "rgba(255,255,255,0.95)"
            ctx.font = "700 {}px Quicksand, sans-serif".format(int(s * 0.32))
            ctx.fillText("{}%".format(int(lv * 100)), cx, cy + s * 0.05)
        else:
            a = ease((self.t - self.done_t) / 1.2)
            ctx.fillStyle = "rgba(255,255,255,{})".format(a)
            ctx.font = "700 {}px 'Dancing Script', cursive".format(int(s * 0.42))
            ctx.fillText(NAME, cx, cy + s * 0.02)


# ---------------------------------------------------------------------
#  5. La carta
# ---------------------------------------------------------------------
class Letter(Scene):
    def enter(self):
        self.shown = False
        self.typed = 0
        self.acc = 0.0
        self.finished = False
        self.heart_acc = 0.0
        self.fw = 3.0
        hint("")
        el("letter-title").textContent = "Feliz 6 meses, " + NAME
        el("letter-text").textContent = ""
        el("letter-sign").textContent = ""
        el("paper").scrollTop = 0

    def skip(self):
        if self.shown and not self.finished:
            self.typed = len(LETTER)

    def down(self, x, y):
        heart_burst(x, y, 14, (60, 220), (10, 22))

    def update(self, dt):
        self.heart_acc += dt
        while self.heart_acc > 0.22:
            self.heart_acc -= 0.22
            spawn(rnd(0, W), H + 20, rnd(-12, 12), rnd(-70, -35), 14, rnd(10, 26), pick(HEARTS), 0, 1.0, False)
        if self.t > self.fw:
            self.fw = self.t + rnd(3.5, 6)
            launch(rnd(W * 0.1, W * 0.9), rnd(H * 0.08, H * 0.3))
        if not self.shown and self.t > 0.7:
            self.shown = True
            show("letter")
        if self.shown and not self.finished:
            self.acc += dt
            n = max(self.typed, int((self.acc - 0.8) * 30))
            if n > self.typed or self.typed >= len(LETTER):
                self.typed = min(len(LETTER), n)
                el("letter-text").textContent = LETTER[:self.typed]
                paper = el("paper")
                paper.scrollTop = paper.scrollHeight
                if self.typed >= len(LETTER):
                    self.finished = True
                    el("letter-sign").textContent = CFG.get("firma", "")
                    show("letter-actions")
                    for i in range(4):
                        launch(rnd(W * 0.15, W * 0.85), rnd(H * 0.1, H * 0.35), True)


# =====================================================================
#  Pantalla de cuenta atrás (si hay fecha de apertura)
# =====================================================================
class Lock(Scene):
    def enter(self):
        el("lock-name").textContent = NAME
        show("lock")
        self.last = -1

    def update(self, dt):
        s = secs_until(OPEN)
        if s <= 0:
            go(0)
            return
        if s != self.last:
            self.last = s
            el("lock-count").textContent = "{} días · {:02d} h · {:02d} min · {:02d} s".format(
                s // 86400, (s // 3600) % 24, (s // 60) % 60, s % 60)
        if random.random() < dt * 1.5:
            spawn(rnd(0, W), H + 20, rnd(-10, 10), rnd(-50, -25), 14, rnd(10, 20), pick(HEARTS), 0, 1.0, False)


# =====================================================================
#  Música
# =====================================================================
music_tries = [0.0]


def setup_music():
    vid = CFG.get("cancion", "")
    if not vid:
        return
    if vid != "iquhBgM-Qv0":
        el("music").src = ("https://www.youtube.com/embed/{0}?enablejsapi=1&playsinline=1&rel=0"
                           "&loop=1&playlist={0}").format(vid)
    el("now-title").textContent = CFG.get("titulo_cancion", "")
    el("card").style.display = "block"
    document.body.classList.add("music")


def start_music():
    if HAS_MUSIC:
        music_tries[0] = 6.0
        send_play()
        el("card").classList.add("playing")


def send_play():
    try:
        el("music").contentWindow.postMessage('{"event":"command","func":"playVideo","args":""}', "*")
    except Exception:
        pass


# =====================================================================
#  Gestor de escenas, transición y bucle principal
# =====================================================================
SCENES = [Intro(), Constellation(), Together(), Garden(), FillHeart(), Letter()]
STATE = {"scene": None, "index": 0, "fade": 1.0, "dir": -1, "target": 0}


def switch(i):
    global P
    P = []
    while ROCKETS:
        ROCKETS.pop()
    hide_ui()
    sc = SCENES[i]
    sc.t = 0.0
    STATE["scene"] = sc
    STATE["index"] = i
    sc.enter()


def go(i):
    if STATE["dir"] == 1:
        return
    STATE["dir"] = 1
    STATE["target"] = i
    hide_ui()


def update_fade(dt):
    if STATE["dir"] == 1:
        STATE["fade"] += dt / 0.75
        if STATE["fade"] >= 1:
            STATE["fade"] = 1.0
            switch(STATE["target"])
            STATE["dir"] = -1
    elif STATE["dir"] == -1:
        STATE["fade"] -= dt / 0.9
        if STATE["fade"] <= 0:
            STATE["fade"] = 0.0
            STATE["dir"] = 0


def resize(*args):
    global W, H, DPR, MOBILE, SAFE_B
    DPR = min(2, window.devicePixelRatio or 1)
    W = max(50, window.innerWidth)
    H = max(50, window.innerHeight)
    canvas.width = int(W * DPR)
    canvas.height = int(H * DPR)
    canvas.style.width = "{}px".format(W)
    canvas.style.height = "{}px".format(H)
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0)
    MOBILE = W < 700
    SAFE_B = 150 if (MOBILE and HAS_MUSIC) else 0
    document.body.style.setProperty("--safe-b", "{}px".format(SAFE_B))
    build_background()
    if STATE["scene"]:
        STATE["scene"].resize()


T = [0.0, None]
ERRORS = [0]


def frame(ts):
    window.requestAnimationFrame(frame_proxy)
    try:
        step(ts)
    except Exception as e:
        ERRORS[0] += 1
        if ERRORS[0] < 5:
            window.console.error("frame error: " + repr(e))


def step(ts):
    now = ts / 1000
    if T[1] is None:
        T[1] = now
    dt = now - T[1]
    T[1] = now
    if dt > 0.05:
        dt = 0.05
    T[0] += dt
    sc = STATE["scene"]
    sc.t += dt
    if music_tries[0] > 0:
        before = music_tries[0]
        music_tries[0] -= dt
        if int(before) != int(music_tries[0]):
            send_play()
    sc.update(dt)
    update_sky(dt)
    update_rockets(dt)
    update_particles(dt)
    update_fade(dt)

    ctx.globalAlpha = 1
    ctx.globalCompositeOperation = "source-over"
    draw_sky(T[0])
    sc = STATE["scene"]
    sc.draw()
    if ROCKETS:
        ctx.globalCompositeOperation = "lighter"
        for r in ROCKETS:
            ctx.drawImage(GLOW_W, r[0] - 8, r[1] - 8, 16, 16)
        ctx.globalCompositeOperation = "source-over"
    draw_particles()
    if STATE["fade"] > 0:
        ctx.fillStyle = "rgba(7,4,26,{})".format(STATE["fade"])
        ctx.fillRect(0, 0, W, H)


frame_proxy = create_proxy(frame)


def on_down(evt):
    evt.preventDefault()
    x = evt.clientX
    y = evt.clientY
    POINTER["down"] = True
    POINTER["x"] = x
    POINTER["y"] = y
    if STATE["dir"] != 0:
        return
    for i in range(6):
        spawn(x, y, rnd(-70, 70), rnd(-70, 70), rnd(0.4, 0.8), rnd(6, 12), GLOW_W, 0, 0.95)
    STATE["scene"].down(x, y)


def on_move(evt):
    x = evt.clientX
    y = evt.clientY
    POINTER["x"] = x
    POINTER["y"] = y
    if STATE["dir"] == 0:
        STATE["scene"].move(x, y)


def on_up(evt):
    POINTER["down"] = False
    STATE["scene"].up(evt.clientX, evt.clientY)


def on_next(evt):
    go(STATE["index"] + 1)


def on_mem_close(evt):
    show("memory", False)
    sc = STATE["scene"]
    if isinstance(sc, Together):
        sc.closed()


def on_paper(evt):
    sc = STATE["scene"]
    if isinstance(sc, Letter):
        sc.skip()


def on_again(evt):
    go(0)


listen(canvas, "pointerdown", on_down)
listen(canvas, "pointermove", on_move)
listen(canvas, "pointerup", on_up)
listen(canvas, "pointercancel", on_up)
listen(el("next"), "click", on_next)
listen(el("mem-close"), "click", on_mem_close)
listen(el("paper"), "click", on_paper)
listen(el("again"), "click", on_again)
listen(window, "resize", resize)

setup_music()
resize()
locked = OPEN is not None and secs_until(OPEN) > 0 and "ver" not in str(window.location.search)
SEARCH = str(window.location.search)
first = 0
if "cap=" in SEARCH:          # ?cap=3 abre directamente ese capítulo (para revisar)
    try:
        first = max(0, min(len(SCENES) - 1, int(SEARCH.split("cap=")[1][:1])))
    except Exception:
        first = 0
if locked:
    STATE["scene"] = Lock()
    STATE["scene"].enter()
else:
    switch(first)
el("loading").remove()
window.requestAnimationFrame(frame_proxy)
