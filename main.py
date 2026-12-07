# =====================================================================
#  Feliz 6 meses · Nuestro universo
#  Una experiencia interactiva por capítulos, hecha en Python
#  (PyScript / MicroPython, dibujada en un <canvas>).
#
#    0. El sobre                       5. Las piezas de mi corazón (puzle)
#    1. Nuestra constelación           6. Un secreto (frotar para descubrir)
#    2. Nuestro tiempo                 7. Llena mi corazón
#    3. Lluvia de deseos               8. Una carta para ti
#    4. Un jardín para ti              ∞. Nuestro universo: el final, se queda ahí
#
#  Todo el texto se cambia en contenido.txt.
# =====================================================================
import math
import random
from pyscript import document, window
from pyscript.ffi import create_proxy

TAU = math.pi * 2
INTRO_T = 2.6          # segundos que dura la presentación de cada capítulo


def rnd(a, b):
    return a + (b - a) * random.random()


def pick(seq):
    return seq[int(random.random() * len(seq))]


def clamp01(t):
    return 0.0 if t < 0 else (1.0 if t > 1 else t)


def lerp(a, b, t):
    return a + (b - a) * t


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


def beat(t, speed=1.1, amp=0.05):
    a = math.sin(t * TAU * speed)
    b = math.sin(t * TAU * speed - 0.6)
    return 1 + amp * a ** 16 + amp * 0.5 * b ** 16


def dist_seg(px, py, ax, ay, bx, by):
    dx = bx - ax
    dy = by - ay
    l2 = dx * dx + dy * dy
    u = 0.0 if l2 <= 0 else clamp01(((px - ax) * dx + (py - ay) * dy) / l2)
    qx = ax + dx * u
    qy = ay + dy * u
    return math.sqrt((px - qx) ** 2 + (py - qy) ** 2)


def reseed():
    random.seed(int(window.performance.now() * 1000) % 1000003)


# =====================================================================
#  Contenido (se cambia en contenido.txt)
# =====================================================================
CFG = {
    "nombre": "María",
    "inicio": "2026-06-27",
    "abrir": "",
    "cancion": "6E0PpTgReDE",
    "titulo_cancion": "Yo Quiero Vivir · Manuel Carrasco",
    "firma": "Con todo mi amor ❤️",
    "secreto": "Eres mi persona favorita de todo el universo",
    "final": "Te quiero en este universo y en todos los demás",
}
MEMORIES = [
    "El mes de los nervios bonitos: cada mensaje tuyo me sacaba una sonrisa tonta.",
    "Me di cuenta de que mi parte favorita del día eras tú.",
    "Aprendí tus gestos, tus manías y tu forma de reír.",
    "Contigo hasta el plan más normal se convirtió en un plan perfecto.",
    "Ya no imagino mis días sin ti. Eres mi lugar seguro.",
    "Seis meses y te sigo eligiendo cada día. Lo mejor todavía está por llegar.",
]
DAY1 = ["El día en el que dejamos de ser casualidad y empezamos a ser nosotros."]
PROMISES = [
    "Prometo seguir haciéndote reír, incluso en los días grises.",
    "Prometo cuidarte, escucharte y estar siempre de tu lado.",
    "Prometo muchos más planes, viajes y aventuras contigo.",
    "Prometo quererte bonito, sin prisa y sin pausa.",
    "Prometo elegirte cada día, una y otra vez.",
]
WORDS = ["te quiero", "mi vida", "amor", "siempre", "contigo", "mi cielo", "preciosa", "mi sol",
         "mi luna", "tú y yo", "para siempre", "mi lugar", "mi paz", "mi hogar", "mi todo", "cariño",
         "te amo", "abrazos", "besos", "sonrisas", "mi suerte", "infinito", "nosotros", "magia",
         "ternura", "bonita", "corazón", "destino", "felicidad", "mi calma", "mi estrella",
         "mi favorita", "mi universo", "mi alegría", "mi amor", "6 meses", "y más", "eres tú"]
LETTER = ("Hace seis meses empezó lo más bonito que me ha pasado.\n\n"
          "Gracias por cada risa, por cada abrazo y por cada momento juntos.\n\n"
          "Feliz 6 meses, mi amor. Te quiero muchísimo.")


def load_config():
    global LETTER, WORDS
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
        if ":" not in s:
            continue
        k, v = s.split(":", 1)
        k = k.strip().lower().replace("ó", "o").replace("í", "i").replace("á", "a")
        v = v.strip()
        if k.startswith("mes") and k[3:].isdigit():
            i = int(k[3:]) - 1
            if 0 <= i < len(MEMORIES) and v:
                MEMORIES[i] = v
        elif k == "dia1":
            if v:
                DAY1[0] = v
        elif k.startswith("promesa") and k[7:].isdigit():
            i = int(k[7:]) - 1
            if 0 <= i < len(PROMISES) and v:
                PROMISES[i] = v
        elif k == "palabras":
            ws = [w.strip() for w in v.split(",") if w.strip()]
            if ws:
                WORDS = ws
        else:
            CFG[k] = v
    if carta is not None:
        text = "\n".join(carta).strip()
        if text:
            LETTER = text


load_config()

MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
          "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII"]
N_CHAPTERS = 8


def parse_date(s):
    try:
        y, m, d = s.strip().split("-")
        return (int(y), int(m), int(d))
    except Exception:
        return None


def secs_until(ymd):
    """Segundos hasta las 00:00 locales de esa fecha (negativo si ya pasó).
    La resta se hace en JavaScript: los milisegundos desde 1970 no caben en los
    enteros pequeños que MicroPython recibe de JS."""
    # Se compara con la hora del reloj (sin contar el cambio de hora de verano/invierno),
    # para que el contador marque las mismas horas que el reloj del móvil.
    return int(window.eval(
        "(function(){{var n=new Date();"
        "var now=Date.UTC(n.getFullYear(),n.getMonth(),n.getDate(),n.getHours(),n.getMinutes(),n.getSeconds());"
        "return Math.floor((Date.UTC({},{},{}) - now) / 1000);}})()".format(ymd[0], ymd[1] - 1, ymd[2])))


def month_after(ymd, n):
    m0 = ymd[1] - 1 + n
    return (ymd[0] + m0 // 12, m0 % 12 + 1, ymd[2])


def date_text(ymd):
    return "{} de {} de {}".format(ymd[2], MONTHS[ymd[1] - 1], ymd[0])


NAME = CFG.get("nombre", "") or "mi amor"
START = parse_date(CFG.get("inicio", ""))
OPEN = parse_date(CFG.get("abrir", ""))
document.title = "Para " + NAME + " ❤️"

# =====================================================================
#  Lienzo y utilidades
# =====================================================================
canvas = document.getElementById("c")
ctx = canvas.getContext("2d")
W = 800
H = 600
DPR = 1
MOBILE = False
SAFE_B = 0
HAS_MUSIC = bool(CFG.get("cancion", "") or CFG.get("audio", ""))
PROXIES = []
DT = [0.016]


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


def rgba(c, a):
    return "rgba({},{},{},{})".format(int(c[0]), int(c[1]), int(c[2]), a)


def rr_path(c, x, y, w, h, r):
    c.beginPath()
    c.moveTo(x + r, y)
    c.arcTo(x + w, y, x + w, y + h, r)
    c.arcTo(x + w, y + h, x, y + h, r)
    c.arcTo(x, y + h, x, y, r)
    c.arcTo(x, y, x + w, y, r)
    c.closePath()


def poly_path(c, pts, ox=0.0, oy=0.0):
    c.beginPath()
    first = True
    for (x, y) in pts:
        if first:
            c.moveTo(x + ox, y + oy)
            first = False
        else:
            c.lineTo(x + ox, y + oy)
    c.closePath()


def heart_xy(t):
    """Curva clásica del corazón, centrada (x de -16 a 16, y de -14.5 a 14.5, y hacia abajo)."""
    x = 16 * math.sin(t) ** 3
    y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) - 2.5
    return x, y


def heart_points(cx, cy, s, n=72):
    k = s / 16
    out = []
    for i in range(n):
        x, y = heart_xy(TAU * i / n)
        out.append((cx + x * k, cy + y * k))
    return out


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


MEASURE = make_canvas(8, 8).getContext("2d")


def wrap_lines(text, max_w, max_h, family, weight=""):
    fs = int(max_h / 1.5)
    while fs > 12:
        MEASURE.font = ("{} {}px {}".format(weight, fs, family)).strip()
        lines = []
        cur = ""
        for w in text.split():
            test = (cur + " " + w).strip()
            if not cur or MEASURE.measureText(test).width <= max_w:
                cur = test
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        widest = 0
        for ln in lines:
            widest = max(widest, MEASURE.measureText(ln).width)
        if len(lines) * fs * 1.18 <= max_h and widest <= max_w:
            return lines, fs
        fs -= 2
    return [text], 12


# =====================================================================
#  Sprites (se dibujan una vez y luego se copian, mucho más rápido)
# =====================================================================
WHITE = (255, 255, 255)
PINK = (255, 110, 170)
ROSE = (255, 60, 120)
GOLD = (255, 205, 120)
LILAC = (190, 140, 255)
BLUE = (130, 190, 255)
FLY = (215, 255, 140)


def glow_sprite(c, size=64):
    cv = make_canvas(size, size)
    x = cv.getContext("2d")
    h = size / 2
    gr = x.createRadialGradient(h, h, 0, h, h, h)
    gr.addColorStop(0, rgba(c, 1))
    gr.addColorStop(0.22, rgba(c, 0.6))
    gr.addColorStop(1, rgba(c, 0))
    x.fillStyle = gr
    x.fillRect(0, 0, size, size)
    return cv


def flare_sprite(c, size=96):
    """Estrella con cuatro destellos."""
    cv = make_canvas(size, size)
    x = cv.getContext("2d")
    h = size / 2
    x.globalCompositeOperation = "lighter"
    gr = x.createRadialGradient(h, h, 0, h, h, h * 0.42)
    gr.addColorStop(0, "rgba(255,255,255,1)")
    gr.addColorStop(0.3, rgba(c, 0.8))
    gr.addColorStop(1, rgba(c, 0))
    x.fillStyle = gr
    x.fillRect(0, 0, size, size)
    for horiz in (True, False):
        if horiz:
            lg = x.createLinearGradient(0, h, size, h)
        else:
            lg = x.createLinearGradient(h, 0, h, size)
        lg.addColorStop(0, rgba(c, 0))
        lg.addColorStop(0.5, "rgba(255,255,255,0.95)")
        lg.addColorStop(1, rgba(c, 0))
        x.fillStyle = lg
        if horiz:
            x.fillRect(0, h - 1, size, 2)
        else:
            x.fillRect(h - 1, 0, 2, size)
    return cv


def bokeh_sprite(c, size=128):
    cv = make_canvas(size, size)
    x = cv.getContext("2d")
    h = size / 2
    gr = x.createRadialGradient(h, h, 0, h, h, h)
    gr.addColorStop(0, rgba(c, 0.5))
    gr.addColorStop(0.6, rgba(c, 0.35))
    gr.addColorStop(0.85, rgba(c, 0.12))
    gr.addColorStop(1, rgba(c, 0))
    x.fillStyle = gr
    x.fillRect(0, 0, size, size)
    return cv


def heart_sprite(c1, c2, size=64):
    cv = make_canvas(size, size)
    x = cv.getContext("2d")
    gr = x.createLinearGradient(0, 0, size, size)
    gr.addColorStop(0, c1)
    gr.addColorStop(1, c2)
    x.fillStyle = gr
    heart_path(x, size / 2, size / 2 + size * 0.03, size * 0.44)
    x.fill()
    return cv


def petal_sprite(size=32):
    cv = make_canvas(size, size)
    x = cv.getContext("2d")
    x.translate(size / 2, size / 2)
    x.rotate(0.6)
    gr = x.createLinearGradient(0, -size / 2, 0, size / 2)
    gr.addColorStop(0, "#ffd6e6")
    gr.addColorStop(1, "#ff7aa8")
    x.fillStyle = gr
    x.beginPath()
    x.ellipse(0, 0, size * 0.24, size * 0.44, 0, 0, TAU)
    x.fill()
    return cv


def flower_sprite(n, c_in, c_out, size=140):
    cv = make_canvas(size, size)
    x = cv.getContext("2d")
    x.translate(size / 2, size / 2)
    r = size * 0.47
    layers = ((r, 0.0, c_in, c_out, 0.96), (r * 0.74, math.pi / n, "#ffffff", c_out, 0.92),
              (r * 0.48, 0.0, "#ffffff", c_in, 0.95))
    for (rr, rot0, inner, outer, al) in layers:
        x.globalAlpha = al
        for i in range(n):
            x.save()
            x.rotate(rot0 + TAU * i / n)
            gr = x.createLinearGradient(0, 0, 0, -rr)
            gr.addColorStop(0, inner)
            gr.addColorStop(1, outer)
            x.fillStyle = gr
            x.beginPath()
            x.moveTo(0, 0)
            x.bezierCurveTo(rr * 0.42, -rr * 0.25, rr * 0.32, -rr * 0.92, 0, -rr)
            x.bezierCurveTo(-rr * 0.32, -rr * 0.92, -rr * 0.42, -rr * 0.25, 0, 0)
            x.fill()
            x.strokeStyle = "rgba(255,255,255,0.35)"
            x.lineWidth = size * 0.006
            x.beginPath()
            x.moveTo(0, -rr * 0.12)
            x.lineTo(0, -rr * 0.78)
            x.stroke()
            x.restore()
    x.globalAlpha = 1
    gr = x.createRadialGradient(0, 0, 0, 0, 0, r * 0.2)
    gr.addColorStop(0, "#fff6c2")
    gr.addColorStop(1, "#e3a000")
    x.fillStyle = gr
    x.beginPath()
    x.arc(0, 0, r * 0.17, 0, TAU)
    x.fill()
    x.fillStyle = "rgba(120,70,0,0.7)"
    for i in range(9):
        a = random.random() * TAU
        d = random.random() * r * 0.1
        x.beginPath()
        x.arc(math.cos(a) * d, math.sin(a) * d, size * 0.011, 0, TAU)
        x.fill()
    return cv


def planet_sprite(base, size=96):
    cv = make_canvas(size, size)
    x = cv.getContext("2d")
    h = size / 2
    r = size * 0.4
    light = (min(255, base[0] + 90), min(255, base[1] + 90), min(255, base[2] + 90))
    dark = (base[0] // 3, base[1] // 3, base[2] // 3)
    gr = x.createRadialGradient(h - r * 0.35, h - r * 0.4, r * 0.05, h, h, r)
    gr.addColorStop(0, rgba(light, 1))
    gr.addColorStop(0.55, rgba(base, 1))
    gr.addColorStop(1, rgba(dark, 1))
    x.fillStyle = gr
    x.beginPath()
    x.arc(h, h, r, 0, TAU)
    x.fill()
    x.save()
    x.beginPath()
    x.arc(h, h, r, 0, TAU)
    x.clip()
    for i in range(4):
        x.fillStyle = "rgba(255,255,255,{})".format(0.05 + 0.03 * (i % 2))
        x.fillRect(0, h - r + r * 0.42 * i + r * 0.2, size, r * 0.13)
    x.restore()
    x.strokeStyle = rgba(light, 0.6)
    x.lineWidth = size * 0.015
    x.beginPath()
    x.arc(h, h, r, 0, TAU)
    x.stroke()
    return cv


def moon_sprite(size=220):
    cv = make_canvas(size, size)
    x = cv.getContext("2d")
    h = size / 2
    r = h * 0.92
    gr = x.createRadialGradient(h - r * 0.3, h - r * 0.3, r * 0.1, h, h, r)
    gr.addColorStop(0, "#fffdf2")
    gr.addColorStop(0.6, "#f6ecc8")
    gr.addColorStop(1, "#d8c48e")
    x.fillStyle = gr
    x.beginPath()
    x.arc(h, h, r, 0, TAU)
    x.fill()
    for i in range(9):
        a = rnd(0, TAU)
        d = rnd(0, r * 0.68)
        cr = rnd(r * 0.05, r * 0.16)
        cx = h + math.cos(a) * d
        cy = h + math.sin(a) * d
        g2 = x.createRadialGradient(cx, cy, 0, cx, cy, cr)
        g2.addColorStop(0, "rgba(150,130,80,0.3)")
        g2.addColorStop(1, "rgba(150,130,80,0)")
        x.fillStyle = g2
        x.beginPath()
        x.arc(cx, cy, cr, 0, TAU)
        x.fill()
    return cv


def rays_sprite(size=256):
    cv = make_canvas(size, size)
    x = cv.getContext("2d")
    h = size / 2
    x.translate(h, h)
    for i in range(30):
        x.save()
        x.rotate(TAU * i / 30 + rnd(-0.05, 0.05))
        ln = h * rnd(0.55, 1.0)
        gr = x.createLinearGradient(0, 0, 0, -ln)
        gr.addColorStop(0, "rgba(255,215,140,0.6)")
        gr.addColorStop(1, "rgba(255,150,200,0)")
        x.fillStyle = gr
        x.beginPath()
        x.moveTo(-h * 0.03, 0)
        x.lineTo(0, -ln)
        x.lineTo(h * 0.03, 0)
        x.closePath()
        x.fill()
        x.restore()
    return cv


def nebula_texture(size=256):
    cv = make_canvas(size, size)
    x = cv.getContext("2d")
    x.globalCompositeOperation = "lighter"
    for i in range(26):
        col = pick([PINK, LILAC, BLUE, ROSE, GOLD])
        px = rnd(0, size)
        py = rnd(0, size)
        r = rnd(size * 0.12, size * 0.42)
        g = x.createRadialGradient(px, py, 0, px, py, r)
        g.addColorStop(0, rgba(col, 0.32))
        g.addColorStop(1, rgba(col, 0))
        x.fillStyle = g
        x.fillRect(0, 0, size, size)
    for i in range(170):
        x.fillStyle = "rgba(255,255,255,{})".format(rnd(0.2, 0.9))
        x.fillRect(rnd(0, size), rnd(0, size), rnd(0.6, 1.6), rnd(0.6, 1.6))
    return cv


def galaxy_texture(size=512):
    """Disco de la galaxia con tres brazos en espiral (la misma forma que las palabras)."""
    cv = make_canvas(size, size)
    x = cv.getContext("2d")
    h = size / 2
    x.globalCompositeOperation = "lighter"
    g = x.createRadialGradient(h, h, 0, h, h, h * 0.55)
    g.addColorStop(0, "rgba(255,225,190,0.85)")
    g.addColorStop(0.3, "rgba(255,140,200,0.32)")
    g.addColorStop(1, "rgba(150,90,255,0)")
    x.fillStyle = g
    x.fillRect(0, 0, size, size)
    sprites = [GLOW_PINK, GLOW_LILAC, GLOW_BLUE, GLOW_W, GLOW_GOLD]
    for i in range(1400):
        arm = i % 3
        rn = random.random() ** 1.25
        th = arm * TAU / 3 + rn * 3.4 + rnd(-0.5, 0.5) * (1.15 - rn)
        px = h + math.cos(th) * rn * h * 0.909
        py = h + math.sin(th) * rn * h * 0.909
        s = rnd(4, 18) * (1.2 - rn * 0.6)
        x.globalAlpha = rnd(0.05, 0.22)
        x.drawImage(pick(sprites), px - s / 2, py - s / 2, s, s)
    x.globalAlpha = 1
    return cv


WORD_CACHE = {}


def word_sprite(text, color, size=40, family="Quicksand, sans-serif", weight="600"):
    key = "{}|{}|{}|{}".format(text, color, size, family)
    if key in WORD_CACHE:
        return WORD_CACHE[key]
    fnt = "{} {}px {}".format(weight, size, family)
    MEASURE.font = fnt
    tw = MEASURE.measureText(text).width
    pad = size * 0.7
    w = tw + pad * 2
    h = size * 2.0
    cv = make_canvas(w, h)
    x = cv.getContext("2d")
    x.font = fnt
    x.textAlign = "center"
    x.textBaseline = "middle"
    x.shadowColor = color
    x.shadowBlur = size * 0.55
    x.fillStyle = color
    x.fillText(text, w / 2, h / 2)
    x.fillText(text, w / 2, h / 2)
    x.shadowBlur = 0
    x.globalAlpha = 0.45
    x.fillStyle = "#ffffff"
    x.fillText(text, w / 2, h / 2)
    res = (cv, w, h)
    WORD_CACHE[key] = res
    return res


def draw_seal(x, y, r):
    """Sello de lacre con un corazón en relieve."""
    gr = ctx.createRadialGradient(x - r * 0.3, y - r * 0.3, 0, x, y, r * 1.1)
    gr.addColorStop(0, "#ff6a88")
    gr.addColorStop(0.55, "#c4143e")
    gr.addColorStop(1, "#7a0a25")
    ctx.fillStyle = gr
    ctx.beginPath()
    for i in range(22):
        a = TAU * i / 22
        rr = r * (1 + 0.07 * math.sin(i * 2.7) + 0.04 * math.sin(i * 5.1))
        if i == 0:
            ctx.moveTo(x + math.cos(a) * rr, y + math.sin(a) * rr)
        else:
            ctx.lineTo(x + math.cos(a) * rr, y + math.sin(a) * rr)
    ctx.closePath()
    ctx.fill()
    ctx.strokeStyle = "rgba(255,200,210,0.35)"
    ctx.lineWidth = r * 0.08
    ctx.beginPath()
    ctx.arc(x, y, r * 0.72, 0, TAU)
    ctx.stroke()
    heart_path(ctx, x, y + r * 0.05, r * 0.38)
    ctx.fillStyle = "rgba(110,0,28,0.5)"
    ctx.fill()
    heart_path(ctx, x - r * 0.02, y, r * 0.36)
    ctx.fillStyle = "rgba(255,170,190,0.55)"
    ctx.fill()


GLOW_W = glow_sprite(WHITE)
GLOW_PINK = glow_sprite(PINK)
GLOW_ROSE = glow_sprite(ROSE)
GLOW_GOLD = glow_sprite(GOLD)
GLOW_LILAC = glow_sprite(LILAC)
GLOW_BLUE = glow_sprite(BLUE)
GLOW_FLY = glow_sprite(FLY)
FLARE_W = flare_sprite(WHITE)
FLARE_PINK = flare_sprite(PINK)
FLARE_GOLD = flare_sprite(GOLD)
FLARE_BLUE = flare_sprite(BLUE)
BOKEHS = [bokeh_sprite(PINK), bokeh_sprite(LILAC), bokeh_sprite(BLUE), bokeh_sprite(GOLD)]
FW_GLOWS = [GLOW_PINK, GLOW_ROSE, GLOW_GOLD, GLOW_LILAC, GLOW_BLUE, GLOW_W]
MONTH_GLOWS = [GLOW_W, GLOW_PINK, GLOW_GOLD, GLOW_LILAC, GLOW_BLUE, GLOW_ROSE, GLOW_W]
HEARTS = [heart_sprite("#ffb0d0", "#ff3d7f"), heart_sprite("#ffd6e6", "#ff6fa5"),
          heart_sprite("#ff7b9b", "#c2185b"), heart_sprite("#ffffff", "#ffb3cf")]
PETAL = petal_sprite()
random.seed(4)
MOON = moon_sprite()
RAYS = rays_sprite()
NEB = nebula_texture()
PLANET_COLORS = [(255, 236, 190), (255, 120, 175), (255, 190, 100), (180, 130, 255), (110, 170, 255), (255, 90, 120), (240, 220, 255)]
PLANETS = [planet_sprite(c) for c in PLANET_COLORS]
FLOWER_COLORS = [("#ffe3ee", "#ff4d8d", 6), ("#ffffff", "#ffa3c4", 8), ("#f5e6ff", "#a45cff", 5),
                 ("#fff4d6", "#ff9f1c", 7), ("#ffe0e3", "#e0203f", 6), ("#e6f3ff", "#5aa9ff", 5),
                 ("#fff0f6", "#ff6f91", 11)]
WORD_COLORS = ["#fff3f8", "#ffb6d5", "#ffd98a", "#dcc4ff", "#b7dcff"]
DUST_COLORS = ["rgba(255,255,255,0.45)", "rgba(255,255,255,0.9)", "rgba(255,170,215,0.45)",
               "rgba(255,170,215,0.9)", "rgba(170,200,255,0.45)", "rgba(170,200,255,0.9)"]
reseed()

# =====================================================================
#  Cielo de fondo: degradado, nebulosas, 3 capas de estrellas, bokeh, destellos
# =====================================================================
BG = None
LAYERS = []
VIGNETTE = None
TWINKLES = []
BOKEH = []
SHOOT = []
PAR = [0.0, 0.0]


def build_background():
    global BG, LAYERS, VIGNETTE, TWINKLES, BOKEH
    random.seed(3)
    bw = W + 60
    bh = H + 60
    BG = make_canvas(bw, bh)
    b = BG.getContext("2d")
    gr = b.createLinearGradient(0, 0, 0, bh)
    gr.addColorStop(0, "#04021a")
    gr.addColorStop(0.45, "#0e0730")
    gr.addColorStop(0.8, "#23093c")
    gr.addColorStop(1, "#3a0d40")
    b.fillStyle = gr
    b.fillRect(0, 0, bw, bh)
    b.globalCompositeOperation = "lighter"
    for col in ((255, 70, 160), (140, 80, 255), (70, 110, 255), (255, 120, 190),
                (200, 70, 220), (90, 60, 200), (255, 150, 120)):
        x = rnd(0, bw)
        y = rnd(0, bh)
        r = rnd(0.25, 0.55) * max(bw, bh)
        g2 = b.createRadialGradient(x, y, 0, x, y, r)
        g2.addColorStop(0, rgba(col, rnd(0.08, 0.15)))
        g2.addColorStop(1, rgba(col, 0))
        b.fillStyle = g2
        b.fillRect(0, 0, bw, bh)
    b.save()
    b.translate(bw / 2, bh / 2)
    b.rotate(-0.5)
    b.scale(1, 0.22)
    g3 = b.createRadialGradient(0, 0, 0, 0, 0, max(bw, bh) * 0.75)
    g3.addColorStop(0, "rgba(210,170,255,0.16)")
    g3.addColorStop(1, "rgba(210,170,255,0)")
    b.fillStyle = g3
    b.fillRect(-bw * 2, -bh * 4, bw * 4, bh * 8)
    b.restore()
    LAYERS = []
    tints = ("255,255,255", "255,220,240", "210,220,255", "255,240,210")
    for (dens, smin, smax, amin, amax) in ((900, 0.5, 1.1, 0.2, 0.65), (3200, 0.9, 1.7, 0.35, 0.85),
                                           (11000, 1.5, 2.4, 0.55, 1.0)):
        L = make_canvas(W, H + 80)
        lx = L.getContext("2d")
        for i in range(int(W * (H + 80) / dens)):
            lx.fillStyle = "rgba({},{})".format(pick(tints), rnd(amin, amax))
            lx.beginPath()
            lx.arc(rnd(0, W), rnd(0, H + 80), rnd(smin, smax) / 2, 0, TAU)
            lx.fill()
        LAYERS.append(L)
    VIGNETTE = make_canvas(W, H)
    v = VIGNETTE.getContext("2d")
    g4 = v.createRadialGradient(W / 2, H * 0.45, min(W, H) * 0.3, W / 2, H * 0.45, max(W, H) * 0.85)
    g4.addColorStop(0, "rgba(0,0,0,0)")
    g4.addColorStop(1, "rgba(3,0,12,0.62)")
    v.fillStyle = g4
    v.fillRect(0, 0, W, H)
    TWINKLES = [[rnd(0, W), rnd(0, H * 0.9), rnd(16, 34), rnd(0, TAU), rnd(0.7, 2.4),
                 pick([FLARE_W, FLARE_W, FLARE_PINK, FLARE_BLUE])] for _ in range(26)]
    BOKEH = [[rnd(0, W), rnd(0, H), rnd(60, 180), rnd(-6, 6), rnd(-5, 2), pick(BOKEHS), rnd(0.04, 0.11)]
             for _ in range(9)]
    reseed()


def draw_background(t):
    px = PAR[0]
    py = PAR[1]
    ctx.drawImage(BG, -30 - px * 14 + math.sin(t * 0.05) * 12, -30 - py * 14 + math.cos(t * 0.04) * 10, W + 60, H + 60)
    for i in range(3):
        L = LAYERS[i]
        speed = (2.5, 6.0, 11.0)[i]
        depth = (8.0, 18.0, 34.0)[i]
        ox = -(t * speed) - px * depth
        ox = ox - math.floor(ox / W) * W
        oy = -40 - py * depth
        ctx.drawImage(L, ox, oy)
        ctx.drawImage(L, ox - W, oy)
    ctx.globalCompositeOperation = "lighter"
    dt = DT[0]
    for bk in BOKEH:
        bk[0] += bk[3] * dt
        bk[1] += bk[4] * dt
        s = bk[2]
        if bk[1] < -s:
            bk[1] = H + s
        if bk[0] < -s:
            bk[0] = W + s
        elif bk[0] > W + s:
            bk[0] = -s
        ctx.globalAlpha = bk[6]
        ctx.drawImage(bk[5], bk[0] - s / 2 - px * 40, bk[1] - s / 2 - py * 40, s, s)
    for (x, y, s, ph, sp, spr) in TWINKLES:
        a = (0.5 + 0.5 * math.sin(t * sp + ph)) ** 3
        ctx.globalAlpha = 0.2 + 0.8 * a
        ss = s * (0.7 + 0.3 * a)
        ctx.drawImage(spr, x - ss / 2 - px * 20, y - ss / 2 - py * 20, ss, ss)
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


def spawn_shooting():
    d = 1 if random.random() < 0.5 else -1
    a = rnd(0.35, 0.6)
    sp = rnd(700, 1000)
    SHOOT.append([rnd(W * 0.1, W * 0.9), rnd(0, H * 0.35), math.cos(a) * sp * d, math.sin(a) * sp, 0.9, 0.9])


def update_sky(dt):
    global SHOOT
    if random.random() < dt * 0.1:
        spawn_shooting()
    alive = []
    for s in SHOOT:
        s[0] += s[2] * dt
        s[1] += s[3] * dt
        s[4] -= dt
        if s[4] > 0:
            alive.append(s)
    SHOOT = alive


# =====================================================================
#  Partículas y fuegos artificiales
# =====================================================================
P = []
MAXP = 600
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
        heart = random.random() < 0.4
    ROCKETS.append([tx + rnd(-60, 60), H + 10, tx, ty, heart, pick(FW_GLOWS)])


def explode(x, y, heart, spr):
    spawn(x, y, 0, 0, 0.35, 180, spr)
    if heart:
        n = 60
        for i in range(n):
            t = TAU * i / n
            hx, hy = heart_xy(t)
            k = rnd(8.5, 9.6)
            spawn(x, y, hx * k, (hy + 2.5) * k, rnd(1.4, 1.9), rnd(10, 16), spr, 30, 0.986)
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


def draw_rockets():
    if ROCKETS:
        ctx.globalCompositeOperation = "lighter"
        for r in ROCKETS:
            ctx.drawImage(FLARE_W, r[0] - 12, r[1] - 12, 24, 24)
        ctx.globalCompositeOperation = "source-over"


# =====================================================================
#  Viaje por el hiperespacio entre capítulos
# =====================================================================
WARP = [[rnd(0, TAU), random.random(), rnd(0.6, 1.4), i % 3] for i in range(150)]
WARP_COLS = ("rgba(255,255,255,{})", "rgba(255,150,210,{})", "rgba(175,155,255,{})")


def update_warp(dt, w):
    if w <= 0.001:
        return
    for s in WARP:
        s[1] += dt * s[2] * (0.12 + 2.0 * w)
        if s[1] > 1:
            s[1] = rnd(0.0, 0.15)
            s[0] = rnd(0, TAU)


def draw_warp(w):
    cx = W / 2
    cy = H / 2
    R = max(W, H) * 0.75
    ctx.globalCompositeOperation = "lighter"
    ctx.lineCap = "round"
    for c in range(3):
        ctx.strokeStyle = WARP_COLS[c].format(0.9 * w)
        ctx.lineWidth = 1.2 + 1.6 * w
        ctx.beginPath()
        for s in WARP:
            if s[3] != c:
                continue
            r0 = s[1] * s[1] * R
            ln = (12 + 280 * w) * s[1]
            ca = math.cos(s[0])
            sa = math.sin(s[0])
            ctx.moveTo(cx + ca * r0, cy + sa * r0)
            ctx.lineTo(cx + ca * (r0 + ln), cy + sa * (r0 + ln))
        ctx.stroke()
    ctx.globalCompositeOperation = "source-over"


# =====================================================================
#  Interfaz (HTML)
# =====================================================================
def set_progress(num):
    e = el("progress")
    if num <= 0:
        e.innerHTML = ""
        return
    html = ""
    for i in range(1, N_CHAPTERS + 1):
        cls = "done" if i < num else ("cur" if i == num else "")
        html += '<span class="{}">✦</span>'.format(cls)
    e.innerHTML = html


def reset_header(top):
    e = el("chapter")
    e.classList.add("notrans")
    if top:
        e.classList.add("top")
    else:
        e.classList.remove("top")
    e.offsetHeight
    e.classList.remove("notrans")


def set_chapter(num, title, sub):
    reset_header(False)
    set_progress(num)
    el("ch-kicker").textContent = "Capítulo " + ROMAN[num]
    el("ch-title").textContent = title
    el("ch-sub").textContent = sub
    show("chapter")


def set_header(title, sub):
    reset_header(True)
    set_progress(0)
    el("ch-kicker").textContent = ""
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
    for i in ("chapter", "hint", "next", "wish", "memory", "letter", "letter-actions", "lock", "whisper"):
        show(i, False)
    el("counter").classList.remove("on")


def chapter_bottom():
    return 14 + el("chapter").offsetHeight


def view_bottom():
    return H - SAFE_B - (100 if MOBILE else 92)


POINTER = {"down": False, "x": 0.0, "y": 0.0, "seen": False}
POINTERS = {}


# =====================================================================
#  Escenas
# =====================================================================
class Scene:
    chapter = 0
    title = ""
    sub = ""

    def __init__(self):
        self.t = 0.0
        self.ready = True
        self.header_up = False

    def begin(self):
        self.t = 0.0
        self.header_up = False
        self.ready = not self.chapter
        if self.chapter:
            set_chapter(self.chapter, self.title, self.sub)
        self.enter()
        self.layout()

    def tick(self, dt):
        self.t += dt
        if self.chapter:
            if not self.header_up and self.t > INTRO_T:
                self.header_up = True
                el("chapter").classList.add("top")
            if not self.ready and self.t > INTRO_T + 0.6:
                self.ready = True
                self.on_ready()
        self.update(dt)

    def appear(self):
        if not self.chapter:
            return 1.0
        return ease((self.t - INTRO_T + 0.2) / 1.0)

    def enter(self):
        pass

    def layout(self):
        pass

    def on_ready(self):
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
#  0 · El sobre
# ---------------------------------------------------------------------
class Intro(Scene):
    def enter(self):
        self.open_t = -1.0
        self.cracked = False
        self.card_burst = False
        self.left = False
        self.seal = (W / 2, H / 2)
        self.card_c = (W / 2, H / 2)
        set_header("Para " + NAME, "Un pequeño viaje por nuestros seis meses")
        hint("Sube el volumen 🔊 y toca el sello 💌")

    def down(self, x, y):
        if self.open_t < 0:
            self.open_t = self.t
            start_music()
            show("chapter", False)
            hint("")

    def update(self, dt):
        if random.random() < dt * 2.0:
            spawn(rnd(0, W), H + 20, rnd(-12, 12), rnd(-55, -28), 14, rnd(10, 22), pick(HEARTS), 0, 1.0, False)
        if self.open_t < 0:
            return
        k = self.t - self.open_t
        if not self.cracked:
            self.cracked = True
            sx, sy = self.seal
            burst(sx, sy, 28, [GLOW_ROSE, GLOW_PINK, GLOW_GOLD], (80, 280), (0.5, 1.1), (6, 14), 220)
            heart_burst(sx, sy, 10, (60, 220), (10, 20))
        if k > 2.0 and not self.card_burst:
            self.card_burst = True
            cx, cy = self.card_c
            burst(cx, cy, 56, [GLOW_W, GLOW_PINK, GLOW_GOLD, FLARE_W], (60, 320), (0.8, 1.8), (8, 24), 20)
        if k > 4.8 and not self.left:
            self.left = True
            go(1)

    def draw(self):
        t = self.t
        k = (t - self.open_t) if self.open_t >= 0 else -1.0
        cx = W / 2
        top = chapter_bottom() if k < 0 else 60
        cy = (top + view_bottom()) / 2 + math.sin(t * 1.4) * 6
        if k >= 0:
            cy += ease((k - 0.5) / 1.3) * min(120, H * 0.15)
        ew = min(W * 0.78, 380)
        eh = ew * 0.64
        flap = 1.0 if k < 0 else 1 - 2 * ease((k - 0.1) / 0.7)
        rise = 0.0 if k < 0 else ease((k - 0.7) / 1.3)
        tilt = PAR[0] * 0.10 + math.sin(t * 0.9) * 0.015

        ctx.globalCompositeOperation = "lighter"
        ctx.globalAlpha = 0.38 + 0.12 * math.sin(t * 2)
        ctx.drawImage(GLOW_PINK, cx - ew * 1.1, cy - ew * 1.1, ew * 2.2, ew * 2.2)
        for i in range(8):
            a = t * 0.45 + TAU * i / 8
            px = cx + math.cos(a) * ew * 0.74
            py = cy + math.sin(a) * eh * 0.9
            s = 20 + 8 * math.sin(t * 3 + i)
            ctx.globalAlpha = 0.45 + 0.45 * math.sin(t * 2.3 + i * 1.3)
            ctx.drawImage(FLARE_PINK if i % 2 else FLARE_W, px - s / 2, py - s / 2, s, s)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"

        ctx.save()
        ctx.translate(cx, cy)
        ctx.rotate(tilt)
        x0 = -ew / 2
        y0 = -eh / 2
        ctx.fillStyle = "rgba(0,0,0,0.35)"
        ctx.beginPath()
        ctx.ellipse(0, eh * 0.66, ew * 0.42, eh * 0.07, 0, 0, TAU)
        ctx.fill()
        gr = ctx.createLinearGradient(0, y0, 0, y0 + eh)
        gr.addColorStop(0, "#c97b98")
        gr.addColorStop(1, "#9c4b6e")
        ctx.fillStyle = gr
        rr_path(ctx, x0, y0, ew, eh, 12)
        ctx.fill()
        if flap < 0:
            self.draw_flap(x0, y0, ew, eh, flap)
        if rise > 0:
            cw2 = ew * 0.88
            chh = eh * 0.94
            cl = -cw2 / 2
            ct = y0 + eh * 0.05 - rise * eh * 0.92
            g2 = ctx.createLinearGradient(0, ct, 0, ct + chh)
            g2.addColorStop(0, "#fffaf2")
            g2.addColorStop(1, "#ffeaf1")
            ctx.fillStyle = g2
            rr_path(ctx, cl, ct, cw2, chh, 9)
            ctx.fill()
            ctx.strokeStyle = "rgba(205,150,60,0.75)"
            ctx.lineWidth = 1.4
            rr_path(ctx, cl + 8, ct + 8, cw2 - 16, chh - 16, 6)
            ctx.stroke()
            ctx.textAlign = "center"
            ctx.textBaseline = "middle"
            ctx.fillStyle = "#c2185b"
            ctx.font = "{}px 'Great Vibes', cursive".format(int(eh * 0.25))
            ctx.fillText("Feliz 6 meses", 0, ct + chh * 0.3)
            ctx.fillStyle = "#8a4a64"
            ctx.font = "italic 600 {}px 'Cormorant Garamond', serif".format(int(eh * 0.085))
            ctx.fillText("un viaje por nuestro universo", 0, ct + chh * 0.55)
            self.card_c = (cx, cy + ct + chh * 0.35)
        g3 = ctx.createLinearGradient(0, y0, 0, y0 + eh)
        g3.addColorStop(0, "#ffe7f0")
        g3.addColorStop(1, "#f1b3c8")
        ctx.fillStyle = g3
        ctx.beginPath()
        ctx.moveTo(x0, y0 + eh * 0.3)
        ctx.lineTo(0, y0 + eh * 0.66)
        ctx.lineTo(x0 + ew, y0 + eh * 0.3)
        ctx.lineTo(x0 + ew, y0 + eh - 12)
        ctx.quadraticCurveTo(x0 + ew, y0 + eh, x0 + ew - 12, y0 + eh)
        ctx.lineTo(x0 + 12, y0 + eh)
        ctx.quadraticCurveTo(x0, y0 + eh, x0, y0 + eh - 12)
        ctx.closePath()
        ctx.fill()
        ctx.strokeStyle = "rgba(150,50,90,0.2)"
        ctx.lineWidth = 1.4
        ctx.beginPath()
        ctx.moveTo(x0 + 6, y0 + eh - 6)
        ctx.lineTo(0, y0 + eh * 0.58)
        ctx.lineTo(x0 + ew - 6, y0 + eh - 6)
        ctx.stroke()
        ctx.fillStyle = "rgba(170,50,100,0.78)"
        ctx.textAlign = "center"
        ctx.textBaseline = "middle"
        ctx.font = "{}px 'Great Vibes', cursive".format(int(eh * 0.17))
        ctx.fillText("Para " + NAME, 0, y0 + eh * 0.83)
        if flap >= 0:
            self.draw_flap(x0, y0, ew, eh, flap)
        ctx.restore()
        self.seal = (cx, cy + y0 + eh * 0.6 * max(0.0, flap))

    def draw_flap(self, x0, y0, ew, eh, flap):
        tip = y0 + eh * 0.6 * flap
        g = ctx.createLinearGradient(0, y0, 0, tip if abs(tip - y0) > 1 else y0 + 1)
        if flap >= 0:
            g.addColorStop(0, "#fbd3e0")
            g.addColorStop(1, "#eaa9c0")
        else:
            g.addColorStop(0, "#d98aa8")
            g.addColorStop(1, "#b96a8c")
        ctx.fillStyle = g
        ctx.beginPath()
        ctx.moveTo(x0, y0 + 2)
        ctx.lineTo(x0 + ew, y0 + 2)
        ctx.lineTo(0, tip)
        ctx.closePath()
        ctx.fill()
        ctx.strokeStyle = "rgba(150,50,90,0.22)"
        ctx.lineWidth = 1.4
        ctx.stroke()
        if flap > 0.25 and not self.cracked:
            r = eh * 0.12
            if self.open_t < 0:
                ph = (self.t * 0.8) % 1.0
                ctx.strokeStyle = "rgba(255,210,230,{})".format(0.8 * (1 - ph))
                ctx.lineWidth = 2
                ctx.beginPath()
                ctx.arc(0, tip, r * (1.2 + ph * 1.6), 0, TAU)
                ctx.stroke()
            draw_seal(0, tip, r)


# ---------------------------------------------------------------------
#  I · Nuestra constelación
# ---------------------------------------------------------------------
class Constellation(Scene):
    chapter = 1
    title = "Nuestra constelación"
    sub = "Entre todas las estrellas, hay una forma escondida…"
    N = 18

    def enter(self):
        self.k = 0
        self.times = []
        self.done_t = -1.0
        self.celebrated = False
        self.next_shown = False
        self.finger = None

    def on_ready(self):
        hint("Toca la estrella que brilla, o ve arrastrando el dedo de una a otra ✨")

    def layout(self):
        top = chapter_bottom() + 24
        bot = view_bottom() - 12
        s = min(W * 0.84 / 32, (bot - top) / 32)
        self.s = s
        self.cy = (top + bot) / 2 - s * 1.0
        random.seed(5)
        self.pts = []
        for i in range(self.N):
            hx, hy = heart_xy(TAU * i / self.N)
            self.pts.append((W / 2 + (hx + rnd(-0.35, 0.35)) * s, self.cy + (hy + rnd(-0.35, 0.35)) * s))
        reseed()
        self.poly = heart_points(W / 2, self.cy, s * 16, 72)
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
        if self.celebrated and not self.next_shown and self.t > self.done_t + 2.6:
            self.next_shown = True
            next_btn("Siguiente capítulo →")

    def draw(self):
        t = self.t
        pts = self.pts
        n = self.N
        k = self.k
        s = self.s
        if self.done_t >= 0:
            a = ease((t - self.done_t - 0.3) / 1.8)
            if a > 0:
                ctx.save()
                poly_path(ctx, self.poly)
                ctx.clip()
                ctx.globalCompositeOperation = "lighter"
                ctx.globalAlpha = 0.62 * a
                ctx.drawImage(NEB, W / 2 - s * 17, self.cy - s * 15.5, s * 34, s * 31)
                ctx.restore()
                ctx.globalAlpha = a
                ctx.fillStyle = "rgba(255,228,240,0.9)"
                ctx.textAlign = "center"
                ctx.textBaseline = "middle"
                ctx.font = "italic 600 {}px 'Cormorant Garamond', serif".format(int(max(14, s * 1.15)))
                ctx.fillText("✦  Constelación de nosotros  ✦", W / 2, self.cy + s * 16.6)
                ctx.globalAlpha = 1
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
            ctx.globalCompositeOperation = "lighter"
            i = 0
            for (a, b, p) in segs:
                if p >= 1:
                    q = (t * 0.55 + i * 0.37) % 1.0
                    ctx.drawImage(GLOW_W, a[0] + (b[0] - a[0]) * q - 6, a[1] + (b[1] - a[1]) * q - 6, 12, 12)
                i += 1
            ctx.globalCompositeOperation = "source-over"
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
            ctx.strokeStyle = "rgba(255,215,150,{})".format(0.85 * (1 - ph))
            ctx.lineWidth = 1.6
            ctx.beginPath()
            ctx.arc(x, y, 8 + ph * self.R, 0, TAU)
            ctx.stroke()
        ctx.globalCompositeOperation = "lighter"
        for i in range(n):
            x, y = pts[i]
            if i < k or self.done_t >= 0:
                ss = 34 + 5 * math.sin(t * 3 + i)
                spr = FLARE_PINK if (self.done_t >= 0 and i % 2) else FLARE_W
                ctx.globalAlpha = 1
            elif i == k:
                ss = 46 + 18 * (0.5 + 0.5 * math.sin(t * 5))
                spr = FLARE_GOLD
                ctx.globalAlpha = 1
            else:
                ss = 30
                spr = FLARE_PINK
                ctx.globalAlpha = 0.7 + 0.25 * math.sin(t * 2 + i * 1.7)
            ctx.drawImage(spr, x - ss / 2, y - ss / 2, ss, ss)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"


# ---------------------------------------------------------------------
#  II · Nuestro tiempo
# ---------------------------------------------------------------------
def orb_label(i):
    return "Día 1" if i == 0 else "Mes {}".format(i)


class Together(Scene):
    chapter = 2
    title = "Nuestro tiempo"
    sub = "Cada segundo contigo cuenta"

    def enter(self):
        self.opened = [False] * 7
        self.modal = False
        self.done = False
        self.shown_sec = -1
        self.count_t = -1.0
        el("counter").classList.add("on")
        el("since").textContent = ("juntos desde el " + date_text(START)) if START else ""
        for i in ("cd", "ch", "cm", "cs"):
            el(i).textContent = "0" if i == "cd" else "00"

    def on_ready(self):
        self.count_t = self.t
        hint("Toca cada planeta para abrir su recuerdo 🪐")

    def layout(self):
        top = chapter_bottom() + 6
        bot = view_bottom()
        self.cx = W / 2
        self.cy = (top + bot) / 2
        self.rx = min(W * 0.40, 340)
        self.ry = max(40, min(self.rx * 0.55, (bot - top) / 2 - 40))

    def orbs(self):
        out = []
        for i in range(7):
            a = TAU * i / 7 + self.t * 0.07 - math.pi / 2
            depth = (math.sin(a) + 1) / 2
            out.append((depth, i, self.cx + math.cos(a) * self.rx, self.cy + math.sin(a) * self.ry, 0.72 + 0.5 * depth))
        out.sort()
        return out

    def down(self, x, y):
        if self.modal:
            return
        best = None
        for (d, i, ox, oy, sc) in self.orbs():
            dd = (x - ox) ** 2 + (y - oy) ** 2
            r = 46 * sc + 14
            if dd < r * r and (best is None or dd < best[0]):
                best = (dd, i, ox, oy)
        if best:
            self.open(best[1], best[2], best[3])

    def open(self, i, x, y):
        self.opened[i] = True
        burst(x, y, 34, [MONTH_GLOWS[i], GLOW_W, FLARE_W], (60, 240), (0.6, 1.4), (8, 20), 30)
        heart_burst(x, y, 10, (60, 200), (10, 20))
        # El planeta 0 es el primer día; el resto, un recuerdo por mes
        el("mem-title").textContent = orb_label(i)
        el("mem-date").textContent = date_text(month_after(START, i)) if START else ""
        el("mem-text").textContent = DAY1[0] if i == 0 else MEMORIES[i - 1]
        show("memory")
        self.modal = True

    def closed(self):
        self.modal = False
        if all(self.opened) and not self.done:
            self.done = True
            set_sub("Un primer día y seis meses que guardo como un tesoro ✨")
            hint("")
            for i in range(8):
                heart_burst(rnd(W * 0.2, W * 0.8), rnd(H * 0.3, H * 0.7), 6)
            next_btn("Siguiente capítulo →")

    def update(self, dt):
        if START and self.count_t >= 0:
            sec = -secs_until(START)
            k = ease_out((self.t - self.count_t) / 2.4)
            shown = sec if k >= 1 else int(sec * k)
            if shown != self.shown_sec and shown >= 0:
                self.shown_sec = shown
                el("cd").textContent = str(shown // 86400)
                el("ch").textContent = "{:02d}".format((shown // 3600) % 24)
                el("cm").textContent = "{:02d}".format((shown // 60) % 60)
                el("cs").textContent = "{:02d}".format(shown % 60)

    def draw(self):
        t = self.t
        orbs = self.orbs()
        ctx.fillStyle = "rgba(255,220,240,0.3)"
        for i in range(64):
            a = TAU * i / 64
            ctx.fillRect(self.cx + math.cos(a) * self.rx - 1, self.cy + math.sin(a) * self.ry - 1, 2, 2)
        for (d, i, x, y, sc) in orbs:
            if d < 0.5:
                self.draw_orb(i, x, y, sc)
        hs = max(26, min(self.rx * 0.2, self.ry * 0.55)) * beat(t, 1.1, 0.06)
        ctx.save()
        ctx.translate(self.cx, self.cy)
        ctx.rotate(t * 0.12)
        ctx.globalCompositeOperation = "lighter"
        ctx.globalAlpha = 0.5
        R = hs * 3.3
        ctx.drawImage(RAYS, -R, -R, 2 * R, 2 * R)
        ctx.restore()
        ctx.globalCompositeOperation = "lighter"
        ctx.globalAlpha = 0.6
        ctx.drawImage(GLOW_ROSE, self.cx - hs * 2.6, self.cy - hs * 2.6, hs * 5.2, hs * 5.2)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"
        gr = ctx.createLinearGradient(self.cx - hs, self.cy - hs, self.cx + hs, self.cy + hs)
        gr.addColorStop(0, "#ffa6cb")
        gr.addColorStop(0.55, "#ff3f80")
        gr.addColorStop(1, "#a3104a")
        ctx.fillStyle = gr
        heart_path(ctx, self.cx, self.cy, hs)
        ctx.fill()
        ctx.fillStyle = "rgba(255,255,255,0.22)"
        ctx.beginPath()
        ctx.ellipse(self.cx - hs * 0.45, self.cy - hs * 0.42, hs * 0.2, hs * 0.32, -0.6, 0, TAU)
        ctx.fill()
        n = sum(1 for o in self.opened if o)
        ctx.fillStyle = "rgba(255,255,255,0.95)"
        ctx.textAlign = "center"
        ctx.textBaseline = "middle"
        ctx.font = "700 {}px Quicksand, sans-serif".format(int(hs * 0.4))
        ctx.fillText("{}/7".format(n), self.cx, self.cy + hs * 0.05)
        for (d, i, x, y, sc) in orbs:
            if d >= 0.5:
                self.draw_orb(i, x, y, sc)

    def draw_orb(self, i, x, y, sc):
        t = self.t
        s = 54 * sc
        ctx.globalCompositeOperation = "lighter"
        ctx.globalAlpha = 0.7 if not self.opened[i] else 0.35
        g = s * (1.9 + 0.15 * math.sin(t * 2.5 + i))
        ctx.drawImage(MONTH_GLOWS[i], x - g / 2, y - g / 2, g, g)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"
        if i % 3 == 1:
            ctx.strokeStyle = "rgba(255,235,210,0.55)"
            ctx.lineWidth = 1.5 * sc
            ctx.beginPath()
            ctx.ellipse(x, y, s * 0.8, s * 0.22, -0.35, 0, TAU)
            ctx.stroke()
        ctx.drawImage(PLANETS[i], x - s / 2, y - s / 2, s, s)
        if self.opened[i]:
            hs = 26 * sc
            ctx.drawImage(HEARTS[3], x - hs / 2, y - hs / 2, hs, hs)
        else:
            ctx.globalCompositeOperation = "lighter"
            ss = (18 + 8 * math.sin(t * 4 + i)) * sc
            ctx.drawImage(FLARE_W, x + s * 0.25 - ss / 2, y - s * 0.28 - ss / 2, ss, ss)
            ctx.globalCompositeOperation = "source-over"
        ctx.fillStyle = "rgba(255,240,248,{})".format(0.55 + 0.4 * sc / 1.22)
        ctx.font = "700 {}px Quicksand, sans-serif".format(int(11 + 3 * sc))
        ctx.textAlign = "center"
        ctx.textBaseline = "top"
        ctx.fillText(orb_label(i), x, y + s * 0.5 + 4)


# ---------------------------------------------------------------------
#  III · Lluvia de deseos
# ---------------------------------------------------------------------
class Wishes(Scene):
    chapter = 3
    title = "Lluvia de deseos"
    sub = "Cada estrella fugaz guarda una promesa"

    def enter(self):
        self.stars = []
        self.flyers = []
        self.caught = 0
        self.filled = [False] * len(PROMISES)
        self.spawn_in = 0.4
        self.wish_hide = -1.0
        self.done_t = -1.0
        self.next_shown = False

    def layout(self):
        self.top = chapter_bottom() + 10
        self.bot = view_bottom() - 30
        n = len(PROMISES)
        sp = min(52, (W - 60) / max(1, n))
        self.slots = [(W / 2 + (i - (n - 1) / 2) * sp, view_bottom() - 2) for i in range(n)]

    def on_ready(self):
        hint("Toca las estrellas fugaces para atraparlas 🌠")

    def spawn_star(self):
        d = 1 if random.random() < 0.5 else -1
        x = rnd(-0.15 * W, 0.45 * W) if d > 0 else rnd(0.55 * W, 1.15 * W)
        y = rnd(self.top - 30, self.top + (self.bot - self.top) * 0.35)
        a = rnd(0.32, 0.62)
        sp = rnd(210, 300) * (0.85 if MOBILE else 1.0)
        self.stars.append([x, y, math.cos(a) * sp * d, math.sin(a) * sp])

    def down(self, x, y):
        if self.caught >= len(PROMISES):
            burst(x, y, 10, [GLOW_W, GLOW_GOLD], (30, 120), (0.4, 0.9), (6, 12), 0)
            return
        for s in self.stars:
            tx = s[0] - s[2] * 0.3
            ty = s[1] - s[3] * 0.3
            if dist_seg(x, y, s[0], s[1], tx, ty) < (62 if MOBILE else 54):
                self.catch(s)
                return

    def catch(self, s):
        self.stars.remove(s)
        i = self.caught
        self.caught += 1
        burst(s[0], s[1], 40, [GLOW_W, GLOW_GOLD, GLOW_PINK, FLARE_W], (60, 300), (0.6, 1.4), (8, 22), 40)
        self.flyers.append([s[0], s[1], i, self.t, s[0], s[1]])
        el("wish-k").textContent = "Promesa {} de {}".format(i + 1, len(PROMISES))
        el("wish-t").textContent = PROMISES[i]
        show("wish")
        self.wish_hide = self.t + 4.8
        if self.caught >= len(PROMISES):
            hint("")
        else:
            hint("Atrapa otra estrella fugaz 🌠  {}/{}".format(self.caught, len(PROMISES)))

    def update(self, dt):
        if self.ready and self.caught < len(PROMISES):
            self.spawn_in -= dt
            if self.spawn_in <= 0 and len(self.stars) < 3:
                self.spawn_star()
                self.spawn_in = rnd(1.1, 1.9)
        alive = []
        for s in self.stars:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            if -260 < s[0] < W + 260 and s[1] < H + 120:
                alive.append(s)
            if random.random() < dt * 26:
                spawn(s[0], s[1], rnd(-20, 20) - s[2] * 0.06, rnd(-20, 20) - s[3] * 0.06, rnd(0.4, 0.9),
                      rnd(4, 9), pick([GLOW_W, GLOW_GOLD, GLOW_PINK]), 20, 0.97)
        self.stars = alive
        for f in self.flyers[:]:
            k = (self.t - f[3]) / 1.1
            tx, ty = self.slots[f[2]]
            e = ease(k)
            f[0] = lerp(f[4], tx, e)
            f[1] = lerp(f[5], ty, e) - math.sin(e * math.pi) * 90
            spawn(f[0], f[1], rnd(-15, 15), rnd(-15, 15), 0.6, rnd(6, 12), GLOW_GOLD, 0, 0.95)
            if k >= 1:
                self.flyers.remove(f)
                self.filled[f[2]] = True
                burst(tx, ty, 16, [GLOW_W, GLOW_GOLD], (30, 120), (0.4, 0.9), (6, 14), 0)
        if self.wish_hide > 0 and self.t > self.wish_hide:
            self.wish_hide = -1.0
            show("wish", False)
            if self.caught >= len(PROMISES) and self.done_t < 0:
                self.done_t = self.t
                set_sub("Todos mis deseos llevan tu nombre ✨")
                launch(W * 0.3, H * 0.3, True)
                launch(W * 0.7, H * 0.25, True)
        if self.done_t >= 0 and not self.next_shown and self.t > self.done_t + 1.8:
            self.next_shown = True
            next_btn("Siguiente capítulo →")

    def draw(self):
        ctx.lineCap = "round"
        for s in self.stars:
            hx = s[0]
            hy = s[1]
            tx = hx - s[2] * 0.8
            ty = hy - s[3] * 0.8
            gr = ctx.createLinearGradient(hx, hy, tx, ty)
            gr.addColorStop(0, "rgba(255,255,255,0.95)")
            gr.addColorStop(0.25, "rgba(255,190,225,0.55)")
            gr.addColorStop(1, "rgba(255,120,190,0)")
            ctx.strokeStyle = gr
            ctx.globalAlpha = 0.35
            ctx.lineWidth = 12
            ctx.beginPath()
            ctx.moveTo(hx, hy)
            ctx.lineTo(tx, ty)
            ctx.stroke()
            ctx.globalAlpha = 1
            ctx.lineWidth = 3.2
            ctx.stroke()
            ctx.globalCompositeOperation = "lighter"
            ctx.drawImage(GLOW_PINK, hx - 38, hy - 38, 76, 76)
            ctx.drawImage(FLARE_W, hx - 24, hy - 24, 48, 48)
            ctx.globalCompositeOperation = "source-over"
        t = self.t
        for i in range(len(self.slots)):
            x, y = self.slots[i]
            if self.filled[i]:
                ctx.globalCompositeOperation = "lighter"
                ss = 30 + 6 * math.sin(t * 3 + i)
                ctx.drawImage(GLOW_GOLD, x - 22, y - 22, 44, 44)
                ctx.drawImage(FLARE_GOLD, x - ss / 2, y - ss / 2, ss, ss)
                ctx.globalCompositeOperation = "source-over"
            else:
                ctx.strokeStyle = "rgba(255,220,240,{})".format(0.3 * self.appear())
                ctx.lineWidth = 1.4
                ctx.beginPath()
                ctx.arc(x, y, 7, 0, TAU)
                ctx.stroke()
        ctx.globalCompositeOperation = "lighter"
        for f in self.flyers:
            ctx.drawImage(FLARE_GOLD, f[0] - 20, f[1] - 20, 40, 40)
        ctx.globalCompositeOperation = "source-over"


# ---------------------------------------------------------------------
#  IV · Un jardín para ti
# ---------------------------------------------------------------------
class Garden(Scene):
    chapter = 4
    title = "Un jardín para ti"
    sub = "Cada mes contigo ha florecido algo nuevo"

    def enter(self):
        self.flowers = []
        self.seeds = []
        self.flies = []
        self.done_t = -1.0
        self.next_shown = False
        self.petal_acc = 0.0

    def layout(self):
        self.top = chapter_bottom() + 10
        self.gy = H - SAFE_B * 0.6 - (78 if MOBILE else 70)
        self.ground = [(x, self.ground_y(x)) for x in range(-20, int(W) + 40, 20)]
        self.hill1 = [(x, self.gy - 70 - 45 * math.sin(x * 0.0035 + 1.3) - 22 * math.sin(x * 0.011))
                      for x in range(-20, int(W) + 40, 24)]
        self.hill2 = [(x, self.gy - 28 - 26 * math.sin(x * 0.006 + 2.2) - 10 * math.sin(x * 0.017 + 0.5))
                      for x in range(-20, int(W) + 40, 24)]
        self.moon_r = min(64, W * 0.11)
        self.moon = (W * (0.8 if not MOBILE else 0.76), self.top + self.moon_r + 10)
        random.seed(9)
        self.blades = []
        step = 12 if MOBILE else 14
        for i in range(int(W / step) + 2):
            x = i * step + rnd(-4, 4)
            self.blades.append((x, self.ground_y(x) + 2, rnd(10, 26), rnd(0, TAU)))
        reseed()
        if not self.flies:
            self.flies = [[rnd(0, W), rnd(self.top, self.gy), 0.0, 0.0, rnd(0, TAU)] for _ in range(30)]

    def ground_y(self, x):
        return self.gy + math.sin(x * 0.008) * 12 + math.sin(x * 0.021 + 1) * 6

    def on_ready(self):
        self.update_hint()

    def update_hint(self):
        n = len(self.flowers) + len(self.seeds)
        if n < 6:
            hint("Toca la pantalla para plantar una flor por cada mes 🌷  {}/6".format(n))
        elif self.done_t < 0:
            hint("Mira cómo florecen… 🌸")
        else:
            hint("Toca una flor para que suelte polen, o planta más 🌼")

    def head(self, f):
        g = ease_out(f["age"] / 1.3)
        sway = math.sin(self.t * 1.3 + f["ph"]) * 0.05 * f["h"]
        return (f["x"] + f["bend"] * f["h"] * 0.3 * g + sway * g, f["y"] - f["h"] * g)

    def down(self, x, y):
        for f in self.flowers:
            if f["bloomed"]:
                hx, hy = self.head(f)
                if (x - hx) ** 2 + (y - hy) ** 2 < (f["size"] * 0.55) ** 2:
                    for i in range(18):
                        spawn(hx + rnd(-10, 10), hy + rnd(-10, 10), rnd(-40, 40), rnd(-90, -20), rnd(1.0, 2.0),
                              rnd(5, 10), pick([GLOW_GOLD, GLOW_W, GLOW_FLY]), -10, 0.98)
                    return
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
                self.flowers.append({
                    "x": s[0], "y": gy, "h": rnd(0.2, 0.36) * (self.gy - self.top) + 40,
                    "bend": rnd(-0.35, 0.35), "age": 0.0, "size": rnd(48, 72) * (0.8 if MOBILE else 1.0),
                    "ph": rnd(0, TAU), "spr": flower_sprite(n, c_in, c_out),
                    "glow": pick([GLOW_PINK, GLOW_GOLD, GLOW_LILAC]), "bloomed": False,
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

    def draw(self):
        t = self.t
        mx, my = self.moon
        mr = self.moon_r
        ctx.globalCompositeOperation = "lighter"
        ctx.globalAlpha = 0.32
        ctx.drawImage(GLOW_GOLD, mx - mr * 3.2, my - mr * 3.2, mr * 6.4, mr * 6.4)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"
        ctx.drawImage(MOON, mx - mr, my - mr, mr * 2, mr * 2)
        for (pts, c1, c2) in ((self.hill1, "#24103f", "#120829"), (self.hill2, "#1b0b34", "#0c0520")):
            g = ctx.createLinearGradient(0, self.gy - 120, 0, H)
            g.addColorStop(0, c1)
            g.addColorStop(1, c2)
            ctx.fillStyle = g
            ctx.beginPath()
            ctx.moveTo(-20, H)
            for (x, y) in pts:
                ctx.lineTo(x, y)
            ctx.lineTo(W + 40, H)
            ctx.closePath()
            ctx.fill()
        ctx.globalCompositeOperation = "lighter"
        span = W + 700
        for (sp, yo, al) in ((14.0, -70, 0.16), (9.0, -25, 0.12)):
            fx = (t * sp) % span - 350
            ctx.globalAlpha = al
            ctx.drawImage(GLOW_LILAC, fx - 350, self.gy + yo - 70, 700, 140)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"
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
        for f in self.flowers:
            b = ease_back((f["age"] - 1.1) / 0.9)
            if b <= 0:
                continue
            hx, hy = self.head(f)
            s = f["size"] * b
            ctx.globalCompositeOperation = "lighter"
            ctx.globalAlpha = 0.45 + 0.15 * math.sin(t * 2 + f["ph"])
            ctx.drawImage(f["glow"], hx - s, hy - s, s * 2, s * 2)
            ctx.globalAlpha = 1
            ctx.globalCompositeOperation = "source-over"
            ctx.save()
            ctx.translate(hx, hy)
            ctx.rotate(math.sin(t * 0.8 + f["ph"]) * 0.15 + f["age"] * 0.05)
            ctx.drawImage(f["spr"], -s / 2, -s / 2, s, s)
            ctx.restore()
        ctx.globalCompositeOperation = "lighter"
        for s in self.seeds:
            ctx.drawImage(GLOW_GOLD, s[0] - 9, s[1] - 9, 18, 18)
        ctx.globalCompositeOperation = "source-over"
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
        ctx.globalCompositeOperation = "lighter"
        for f in self.flies:
            ctx.globalAlpha = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 3 + f[4])) ** 2
            ctx.drawImage(GLOW_FLY, f[0] - 9, f[1] - 9, 18, 18)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"


# ---------------------------------------------------------------------
#  V · Las piezas de mi corazón (puzle)
# ---------------------------------------------------------------------
class Puzzle(Scene):
    chapter = 5
    title = "Las piezas de mi corazón"
    sub = "Es todo tuyo… pero antes tienes que juntar sus piezas"

    def enter(self):
        self.pieces = []
        self.order = []
        self.drag = -1
        self.gx = 0.0
        self.gy = 0.0
        self.break_t = -1.0
        self.cracked = False
        self.done_t = -1.0
        self.celebrated = False
        self.next_shown = False
        self.built = False

    def layout(self):
        top = chapter_bottom() + 16
        bot = view_bottom() - 8
        self.area = (top, bot)
        self.s = max(55, min(W * 0.3, (bot - top) / 2.3))
        self.hcx = W / 2
        self.hcy = (top + bot) / 2
        if self.built:
            self.build()

    def on_ready(self):
        self.build()
        self.break_t = self.t

    def build(self):
        s = self.s
        pad = s * 0.1
        iw = 2 * s + 2 * pad
        ih = 1.81 * s + 2 * pad
        self.iw = iw
        self.ih = ih
        self.hx0 = self.hcx - iw / 2
        self.hy0 = self.hcy - ih / 2
        self.snap = max(28, s * 0.22)
        img = make_canvas(iw * DPR, ih * DPR)
        x = img.getContext("2d")
        x.scale(DPR, DPR)
        hcx = iw / 2
        hcy = ih / 2
        pts = heart_points(hcx, hcy, s, 96)
        poly_path(x, pts)
        gr = x.createLinearGradient(hcx - s, hcy - s, hcx + s, hcy + s)
        gr.addColorStop(0, "#ffa6cb")
        gr.addColorStop(0.5, "#ff3f80")
        gr.addColorStop(1, "#a3104a")
        x.fillStyle = gr
        x.fill()
        x.save()
        poly_path(x, pts)
        x.clip()
        rg = x.createRadialGradient(hcx - s * 0.45, hcy - s * 0.5, 0, hcx - s * 0.45, hcy - s * 0.5, s * 1.2)
        rg.addColorStop(0, "rgba(255,255,255,0.5)")
        rg.addColorStop(1, "rgba(255,255,255,0)")
        x.fillStyle = rg
        x.fillRect(0, 0, iw, ih)
        for i in range(90):
            x.fillStyle = "rgba(255,255,255,{})".format(rnd(0.1, 0.45))
            x.beginPath()
            x.arc(rnd(0, iw), rnd(0, ih), rnd(0.5, 1.6), 0, TAU)
            x.fill()
        x.restore()
        poly_path(x, pts)
        x.lineWidth = 3
        x.strokeStyle = "rgba(255,225,238,0.95)"
        x.stroke()
        x.textAlign = "center"
        x.textBaseline = "middle"
        x.shadowColor = "rgba(110,0,40,0.55)"
        x.shadowBlur = 10
        x.fillStyle = "#ffffff"
        x.font = "{}px 'Great Vibes', cursive".format(int(s * 0.46))
        x.fillText(NAME, hcx, hcy - s * 0.12)
        x.font = "700 {}px Quicksand, sans-serif".format(int(max(11, s * 0.1)))
        x.fillText("♥  6 meses  ♥", hcx, hcy + s * 0.3)
        x.shadowBlur = 0
        self.img = img
        self.pts = pts
        n = 6
        random.seed(13)
        base = -math.pi / 2 + rnd(-0.25, 0.25)
        angs = [base + TAU * i / n + rnd(-0.16, 0.16) for i in range(n)]
        px0 = hcx + rnd(-s * 0.06, s * 0.06)
        py0 = hcy + s * 0.08
        R = 3 * s
        self.pieces = []
        for i in range(n):
            a0 = angs[i]
            a1 = angs[(i + 1) % n] + (TAU if i == n - 1 else 0)
            pc = make_canvas(iw * DPR, ih * DPR)
            y = pc.getContext("2d")
            y.scale(DPR, DPR)
            y.save()
            y.beginPath()
            y.moveTo(px0, py0)
            for k in range(9):
                a = a0 + (a1 - a0) * k / 8
                y.lineTo(px0 + math.cos(a) * R, py0 + math.sin(a) * R)
            y.closePath()
            y.clip()
            poly_path(y, pts)
            y.clip()
            y.drawImage(img, 0, 0, iw, ih)
            y.strokeStyle = "rgba(255,245,250,0.85)"
            y.lineWidth = 2.4
            y.beginPath()
            y.moveTo(px0, py0)
            y.lineTo(px0 + math.cos(a0) * R, py0 + math.sin(a0) * R)
            y.moveTo(px0, py0)
            y.lineTo(px0 + math.cos(a1) * R, py0 + math.sin(a1) * R)
            y.stroke()
            y.restore()
            sx = 0.0
            sy = 0.0
            m = 0
            for (qx, qy) in pts:
                a = math.atan2(qy - py0, qx - px0)
                while a < a0:
                    a += TAU
                while a >= a0 + TAU:
                    a -= TAU
                if a <= a1:
                    sx += qx
                    sy += qy
                    m += 1
            if m:
                mx = sx / m
                my = sy / m
            else:
                am = (a0 + a1) / 2
                mx = px0 + math.cos(am) * s * 0.8
                my = py0 + math.sin(am) * s * 0.8
            self.pieces.append({"cv": pc, "g": y, "c": (px0 + (mx - px0) * 0.62, py0 + (my - py0) * 0.62),
                                "ox": 0.0, "oy": 0.0, "rot": 0.0, "tx": 0.0, "ty": 0.0, "trot": 0.0,
                                "placed": False, "free": False})
        # Las piezas se reparten en un anillo alrededor del corazón,
        # cada una en el lado contrario a su sitio (así hay que cruzarlas)
        top, bot = self.area
        rx = min(W * 0.36, s * 1.9)
        ry = (bot - top) * 0.34
        for i in range(n):
            p = self.pieces[i]
            hx = self.hx0 + p["c"][0]
            hy = self.hy0 + p["c"][1]
            ang = math.atan2(hy - self.hcy, hx - self.hcx) + math.pi + rnd(-0.25, 0.25)
            qx = self.hcx + math.cos(ang) * rx
            qy = self.hcy + math.sin(ang) * ry
            qx = max(s * 0.62, min(W - s * 0.62, qx))
            qy = max(top + s * 0.3, min(bot - s * 0.3, qy))
            p["tx"] = qx - hx
            p["ty"] = qy - hy
            p["trot"] = rnd(-0.55, 0.55)
        reseed()
        self.order = list(range(n))
        self.built = True

    def center(self, p):
        return (self.hx0 + p["c"][0] + p["ox"], self.hy0 + p["c"][1] + p["oy"])

    def hit(self, p, x, y):
        cx, cy = self.center(p)
        dx = x - cx
        dy = y - cy
        if dx * dx + dy * dy < (self.s * 0.22) ** 2:
            return True
        cr = math.cos(-p["rot"])
        sr = math.sin(-p["rot"])
        lx = dx * cr - dy * sr + p["c"][0]
        ly = dx * sr + dy * cr + p["c"][1]
        if lx < 0 or ly < 0 or lx >= self.iw or ly >= self.ih:
            return False
        try:
            return p["g"].getImageData(int(lx * DPR), int(ly * DPR), 1, 1).data[3] > 10
        except Exception:
            return dx * dx + dy * dy < (self.s * 0.45) ** 2

    def down(self, x, y):
        if self.done_t >= 0 or not self.built:
            return
        for idx in reversed(self.order):
            p = self.pieces[idx]
            if p["placed"] or not p["free"]:
                continue
            if self.hit(p, x, y):
                self.drag = idx
                cx, cy = self.center(p)
                self.gx = x - cx
                self.gy = y - cy
                self.order.remove(idx)
                self.order.append(idx)
                return

    def move(self, x, y):
        if self.drag < 0:
            return
        p = self.pieces[self.drag]
        p["ox"] = x - self.gx - self.hx0 - p["c"][0]
        p["oy"] = y - self.gy - self.hy0 - p["c"][1]

    def up(self, x, y):
        if self.drag < 0:
            return
        p = self.pieces[self.drag]
        self.drag = -1
        if p["ox"] ** 2 + p["oy"] ** 2 < self.snap ** 2:
            p["placed"] = True
            hx = self.hx0 + p["c"][0]
            hy = self.hy0 + p["c"][1]
            burst(hx, hy, 20, [GLOW_W, GLOW_PINK, GLOW_GOLD, FLARE_W], (40, 180), (0.5, 1.1), (6, 16), 0)
            n = sum(1 for q in self.pieces if q["placed"])
            if n < len(self.pieces):
                hint("Arrastra cada pieza a su sitio 🧩  {}/{}".format(n, len(self.pieces)))
            else:
                hint("")
                self.done_t = self.t + 0.4

    def update(self, dt):
        if not self.built:
            return
        if self.break_t >= 0:
            k = (self.t - self.break_t - 0.9) / 1.1
            if k >= 0 and not self.cracked:
                self.cracked = True
                burst(self.hcx, self.hcy, 50, [GLOW_W, GLOW_PINK, GLOW_ROSE, FLARE_W], (80, 380), (0.6, 1.3), (8, 22), 30)
                hint("Arrastra cada pieza a su sitio 🧩  0/6")
            if k >= 0:
                e = ease_out(k)
                for p in self.pieces:
                    if not p["free"]:
                        p["ox"] = p["tx"] * e
                        p["oy"] = p["ty"] * e
                        p["rot"] = p["trot"] * e + math.sin(e * math.pi) * 0.7
                        if k >= 1:
                            p["free"] = True
        f = max(0.0, 1 - dt * 12)
        for i in range(len(self.pieces)):
            p = self.pieces[i]
            if p["placed"]:
                p["ox"] *= f
                p["oy"] *= f
                p["rot"] *= f
            elif i == self.drag:
                p["rot"] *= max(0.0, 1 - dt * 8)
        if self.done_t >= 0 and self.t >= self.done_t and not self.celebrated:
            self.celebrated = True
            heart_burst(self.hcx, self.hcy, 40, (120, 420), (14, 30))
            burst(self.hcx, self.hcy, 50, [GLOW_W, GLOW_PINK, GLOW_GOLD], (100, 380), (0.8, 1.6), (10, 24), 40)
            set_sub("Ahora está completo… y es todo tuyo ❤️")
        if self.celebrated and not self.next_shown and self.t > self.done_t + 2.4:
            self.next_shown = True
            next_btn("Siguiente capítulo →")

    def draw(self):
        if not self.built:
            return
        t = self.t
        poly_path(ctx, self.pts, self.hx0, self.hy0)
        ctx.fillStyle = "rgba(255,255,255,0.04)"
        ctx.fill()
        ctx.strokeStyle = "rgba(255,190,220,0.35)"
        ctx.lineWidth = 1.5
        ctx.stroke()
        if self.celebrated:
            b = beat(t, 1.1, 0.05)
            ctx.globalCompositeOperation = "lighter"
            ctx.globalAlpha = 0.55
            g = self.s * 4.6 * b
            ctx.drawImage(GLOW_ROSE, self.hcx - g / 2, self.hcy - g / 2, g, g)
            ctx.globalAlpha = 1
            ctx.globalCompositeOperation = "source-over"
            ctx.save()
            ctx.translate(self.hcx, self.hcy)
            ctx.scale(b, b)
            ctx.drawImage(self.img, -self.iw / 2, -self.ih / 2, self.iw, self.ih)
            ctx.restore()
            return
        if not self.cracked:
            ctx.globalAlpha = ease((t - self.break_t) / 0.4)
            ctx.drawImage(self.img, self.hx0, self.hy0, self.iw, self.ih)
            ctx.globalAlpha = 1
            return
        for idx in self.order:
            if self.pieces[idx]["placed"]:
                self.draw_piece(self.pieces[idx], False)
        for idx in self.order:
            p = self.pieces[idx]
            if not p["placed"]:
                self.draw_piece(p, idx == self.drag)

    def draw_piece(self, p, lifted):
        cx, cy = self.center(p)
        ctx.save()
        ctx.translate(cx, cy)
        ctx.rotate(p["rot"])
        if lifted:
            ctx.shadowColor = "rgba(0,0,0,0.5)"
            ctx.shadowBlur = 26
            ctx.shadowOffsetY = 12
            ctx.scale(1.05, 1.05)
        ctx.drawImage(p["cv"], -p["c"][0], -p["c"][1], self.iw, self.ih)
        ctx.restore()


# ---------------------------------------------------------------------
#  VI · Un secreto (frotar para descubrir)
# ---------------------------------------------------------------------
class Secret(Scene):
    chapter = 6
    title = "Un secreto"
    sub = "Frota el polvo de estrellas para descubrirlo"
    R = 26

    def enter(self):
        self.reveal_t = -1.0
        self.next_shown = False
        self.last = None
        self.cover = None
        self.lines = []
        self.fs = 24

    def layout(self):
        top = chapter_bottom() + 20
        bot = view_bottom() - 10
        self.w = min(W * 0.88, 540)
        self.h = max(170, min(320, (bot - top) * 0.62))
        self.x0 = W / 2 - self.w / 2
        self.y0 = (top + bot) / 2 - self.h / 2
        self.layout_text()
        if self.reveal_t < 0:
            self.build_cover()

    def layout_text(self):
        self.lines, self.fs = wrap_lines(CFG.get("secreto", ""), self.w * 0.84, self.h * 0.72, "'Great Vibes', cursive")

    def on_ready(self):
        self.layout_text()
        hint("Pasa el dedo por la tarjeta ✨")

    def build_cover(self):
        w = self.w
        h = self.h
        c = make_canvas(w * DPR, h * DPR)
        x = c.getContext("2d")
        x.scale(DPR, DPR)
        rr_path(x, 0, 0, w, h, 18)
        x.save()
        x.clip()
        gr = x.createLinearGradient(0, 0, w, h)
        gr.addColorStop(0, "#cdb8ff")
        gr.addColorStop(0.35, "#f5bfe0")
        gr.addColorStop(0.7, "#bfd3ff")
        gr.addColorStop(1, "#f8d8ee")
        x.fillStyle = gr
        x.fillRect(0, 0, w, h)
        for i in range(5):
            sx = w * (i / 4.0)
            lg = x.createLinearGradient(sx - 60, 0, sx + 60, h)
            lg.addColorStop(0, "rgba(255,255,255,0)")
            lg.addColorStop(0.5, "rgba(255,255,255,0.28)")
            lg.addColorStop(1, "rgba(255,255,255,0)")
            x.fillStyle = lg
            x.fillRect(sx - 60, 0, 120, h)
        for i in range(300):
            x.fillStyle = "rgba(255,255,255,{})".format(rnd(0.2, 0.8))
            x.fillRect(rnd(0, w), rnd(0, h), rnd(0.8, 2.2), rnd(0.8, 2.2))
        for i in range(12):
            hs = rnd(10, 20)
            x.globalAlpha = 0.45
            x.drawImage(HEARTS[3], rnd(0, w - hs), rnd(0, h - hs), hs, hs)
        x.globalAlpha = 1
        x.fillStyle = "rgba(90,40,110,0.6)"
        x.textAlign = "center"
        x.textBaseline = "middle"
        x.font = "700 {}px Quicksand, sans-serif".format(int(max(15, min(22, w * 0.045))))
        x.fillText("✨ Frota aquí ✨", w / 2, h / 2)
        x.restore()
        self.cover = c
        self.cg = x
        self.gw = 18
        self.gh = 8
        self.grid = bytearray(self.gw * self.gh)
        self.count = 0

    def mark(self, qx, qy):
        cw = self.w / self.gw
        chh = self.h / self.gh
        r = self.R
        gx0 = max(0, int((qx - r) / cw))
        gx1 = min(self.gw - 1, int((qx + r) / cw))
        gy0 = max(0, int((qy - r) / chh))
        gy1 = min(self.gh - 1, int((qy + r) / chh))
        for gy in range(gy0, gy1 + 1):
            for gx in range(gx0, gx1 + 1):
                ccx = (gx + 0.5) * cw
                ccy = (gy + 0.5) * chh
                if (ccx - qx) ** 2 + (ccy - qy) ** 2 <= r * r * 1.3:
                    i = gy * self.gw + gx
                    if not self.grid[i]:
                        self.grid[i] = 1
                        self.count += 1

    def scratch(self, x, y):
        lx = x - self.x0
        ly = y - self.y0
        if lx < -20 or ly < -20 or lx > self.w + 20 or ly > self.h + 20:
            self.last = None
            return
        px, py = self.last if self.last else (lx, ly)
        g = self.cg
        g.save()
        g.globalCompositeOperation = "destination-out"
        g.strokeStyle = "#000"
        g.fillStyle = "#000"
        g.lineCap = "round"
        g.lineJoin = "round"
        g.lineWidth = self.R * 2
        g.beginPath()
        g.moveTo(px, py)
        g.lineTo(lx, ly)
        g.stroke()
        g.beginPath()
        g.arc(lx, ly, self.R, 0, TAU)
        g.fill()
        g.restore()
        steps = int(max(abs(lx - px), abs(ly - py)) / 8) + 1
        for i in range(steps + 1):
            self.mark(px + (lx - px) * i / steps, py + (ly - py) * i / steps)
        self.last = (lx, ly)
        for i in range(2):
            spawn(x + rnd(-8, 8), y + rnd(-8, 8), rnd(-30, 30), rnd(-40, 10), rnd(0.5, 1.0), rnd(5, 10),
                  pick([GLOW_W, GLOW_PINK, GLOW_LILAC, GLOW_GOLD]), 160, 0.98)
        if self.reveal_t < 0 and self.count >= self.gw * self.gh * 0.55:
            self.reveal()

    def reveal(self):
        self.reveal_t = self.t
        hint("")
        for i in range(40):
            spawn(rnd(self.x0, self.x0 + self.w), rnd(self.y0, self.y0 + self.h), rnd(-60, 60), rnd(-120, 20),
                  rnd(0.8, 1.6), rnd(6, 14), pick([GLOW_W, GLOW_PINK, GLOW_LILAC, GLOW_GOLD, FLARE_W]), 120, 0.98)
        set_sub("Ahora ya lo sabes ✨")

    def down(self, x, y):
        if self.reveal_t < 0 and self.cover:
            self.last = None
            self.scratch(x, y)

    def move(self, x, y):
        if POINTER["down"] and self.reveal_t < 0 and self.cover:
            self.scratch(x, y)

    def up(self, x, y):
        self.last = None

    def update(self, dt):
        if self.reveal_t >= 0 and not self.next_shown and self.t > self.reveal_t + 2.4:
            self.next_shown = True
            next_btn("Siguiente capítulo →")
        if self.reveal_t < 0 and self.ready and random.random() < dt * 3:
            spawn(rnd(self.x0, self.x0 + self.w), rnd(self.y0, self.y0 + self.h), 0, 0, 0.8, rnd(10, 18), FLARE_W)

    def draw(self):
        t = self.t
        x0 = self.x0
        y0 = self.y0
        w = self.w
        h = self.h
        ctx.save()
        ctx.shadowColor = "rgba(255,80,160,0.45)"
        ctx.shadowBlur = 34
        rr_path(ctx, x0, y0, w, h, 18)
        gr = ctx.createLinearGradient(x0, y0, x0 + w, y0 + h)
        gr.addColorStop(0, "#2c0f40")
        gr.addColorStop(1, "#150624")
        ctx.fillStyle = gr
        ctx.fill()
        ctx.restore()
        ctx.strokeStyle = "rgba(246,212,138,0.55)"
        ctx.lineWidth = 1.5
        rr_path(ctx, x0 + 7, y0 + 7, w - 14, h - 14, 13)
        ctx.stroke()
        glow = (0.6 + 0.4 * math.sin(t * 2.2)) if self.reveal_t >= 0 else 0.4
        ctx.save()
        ctx.shadowColor = "rgba(255,110,180,0.95)"
        ctx.shadowBlur = 14 + 12 * glow
        ctx.fillStyle = "#fff4f8"
        ctx.textAlign = "center"
        ctx.textBaseline = "middle"
        ctx.font = "{}px 'Great Vibes', cursive".format(int(self.fs))
        lh = self.fs * 1.12
        start = y0 + h / 2 - (len(self.lines) - 1) * lh / 2
        for i in range(len(self.lines)):
            ctx.fillText(self.lines[i], W / 2, start + i * lh)
        ctx.restore()
        if self.cover:
            ca = 1.0 if self.reveal_t < 0 else 1 - ease((t - self.reveal_t) / 0.9)
            if ca > 0:
                ctx.globalAlpha = ca
                ctx.drawImage(self.cover, x0, y0, w, h)
                ctx.globalAlpha = 1


# ---------------------------------------------------------------------
#  VII · Llena mi corazón
# ---------------------------------------------------------------------
class FillHeart(Scene):
    chapter = 7
    title = "Llena mi corazón"
    sub = "Hay un sitio que solo tú sabes llenar"

    def enter(self):
        self.level = 0.0
        self.done_t = -1.0
        self.holding = False
        self.fx = W / 2
        self.fy = H / 2
        self.next_shown = False
        self.fw_next = 0.0
        self.bubbles = []
        self.waves = []

    def layout(self):
        top = chapter_bottom() + 16
        bot = view_bottom() - 6
        self.s = max(46, min(W * 0.3, (bot - top) / 2.15))
        self.cx = W / 2
        self.cy = (top + bot) / 2 + self.s * 0.05

    def on_ready(self):
        hint("Mantén el dedo pulsado en la pantalla 💗")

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
                self.level += dt / 4.5
                for i in range(3):
                    vx = (self.cx - self.fx) * rnd(1.4, 2.0) + rnd(-40, 40)
                    vy = (self.cy - self.fy) * rnd(1.4, 2.0) + rnd(-40, 40)
                    spawn(self.fx, self.fy, vx, vy, 0.5, rnd(8, 16), pick([GLOW_PINK, GLOW_ROSE, GLOW_W]))
                a = random.random() * TAU
                r = max(W, H) * 0.6
                sx = self.cx + math.cos(a) * r
                sy = self.cy + math.sin(a) * r
                spawn(sx, sy, (self.cx - sx) * 1.1, (self.cy - sy) * 1.1, 0.9, rnd(10, 18), pick([GLOW_PINK, GLOW_GOLD]))
                if random.random() < dt * 14:
                    self.bubbles.append([rnd(-0.6, 0.6), 1.0, rnd(2, 5), rnd(0.25, 0.5)])
            else:
                self.level = max(0.0, self.level - dt / 9)
            if self.level >= 1:
                self.level = 1.0
                self.done_t = self.t
                self.holding = False
                self.waves.append(self.t)
                self.waves.append(self.t + 0.25)
                heart_burst(self.cx, self.cy, 60, (120, 460), (14, 34))
                burst(self.cx, self.cy, 60, [GLOW_PINK, GLOW_W, GLOW_GOLD, GLOW_ROSE, FLARE_W], (100, 420), (0.8, 1.6), (10, 24), 50)
                for i in range(3):
                    launch(rnd(W * 0.15, W * 0.85), rnd(H * 0.12, H * 0.4), i == 1)
                set_sub("Así de lleno me tienes el corazón ❤️")
                hint("Toca el cielo para lanzar fuegos artificiales 🎆")
        else:
            since = self.t - self.done_t
            if since > self.fw_next:
                self.fw_next = since + (1.2 if since < 7 else 3.5)
                launch(rnd(W * 0.12, W * 0.88), rnd(H * 0.1, H * 0.42))
            if not self.next_shown and since > 3:
                self.next_shown = True
                next_btn("Último capítulo →")
        alive = []
        surface = 1 - self.level * 1.04 + 0.02
        for b in self.bubbles:
            b[1] -= b[3] * dt
            if b[1] > surface:
                alive.append(b)
        self.bubbles = alive[-40:]

    def draw(self):
        t = self.t
        lv = self.level
        s = self.s * beat(t, 1.0 + lv * 0.6, 0.02 + 0.04 * lv)
        cx = self.cx
        cy = self.cy
        h = 1.9 * s
        top = cy - h * 0.52
        bottom = top + h
        ctx.globalCompositeOperation = "lighter"
        ctx.globalAlpha = 0.16 + 0.55 * lv
        ctx.drawImage(GLOW_ROSE, cx - s * 2.7, cy - s * 2.7, s * 5.4, s * 5.4)
        if self.holding:
            ctx.globalAlpha = 0.85
            for i in range(12):
                a = t * 1.7 + TAU * i / 12
                ss = 18 + 8 * math.sin(t * 6 + i)
                ctx.drawImage(FLARE_PINK, cx + math.cos(a) * s * 1.3 - ss / 2, cy + math.sin(a) * s * 1.2 - ss / 2, ss, ss)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"
        ctx.save()
        heart_path(ctx, cx, cy, s)
        ctx.fillStyle = "rgba(255,255,255,0.05)"
        ctx.fill()
        ctx.clip()
        ly = bottom - lv * h * 1.04
        for (amp, off, c1, c2) in ((0.05, 0.0, "#ff8fc0", "#b0124f"),
                                   (0.03, 1.7, "rgba(255,200,226,0.55)", "rgba(255,120,170,0.12)")):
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
        ctx.strokeStyle = "rgba(255,255,255,0.45)"
        ctx.lineWidth = 1.2
        for b in self.bubbles:
            ctx.beginPath()
            ctx.arc(cx + b[0] * s + math.sin(t * 3 + b[2]) * 3, top + b[1] * h, b[2], 0, TAU)
            ctx.stroke()
        ctx.fillStyle = "rgba(255,255,255,0.13)"
        ctx.beginPath()
        ctx.ellipse(cx - s * 0.5, cy - s * 0.42, s * 0.2, s * 0.36, -0.65, 0, TAU)
        ctx.fill()
        ctx.restore()
        heart_path(ctx, cx, cy, s)
        ctx.lineWidth = 3
        ctx.strokeStyle = "rgba(255,200,222,0.95)"
        ctx.shadowColor = "rgba(255,80,150,0.9)"
        ctx.shadowBlur = 18
        ctx.stroke()
        ctx.shadowBlur = 0
        for t0 in self.waves:
            k = (t - t0) / 1.4
            if 0 <= k < 1:
                ctx.strokeStyle = "rgba(255,200,230,{})".format(1 - k)
                ctx.lineWidth = 3 * (1 - k) + 0.5
                ctx.beginPath()
                ctx.arc(cx, cy, s * (1 + k * 2.6), 0, TAU)
                ctx.stroke()
        ctx.textAlign = "center"
        ctx.textBaseline = "middle"
        if self.done_t < 0:
            ctx.fillStyle = "rgba(255,255,255,0.95)"
            ctx.font = "700 {}px Quicksand, sans-serif".format(int(s * 0.32))
            ctx.fillText("{}%".format(int(lv * 100)), cx, cy + s * 0.05)
        else:
            ctx.fillStyle = "rgba(255,255,255,{})".format(ease((t - self.done_t) / 1.2))
            ctx.font = "{}px 'Great Vibes', cursive".format(int(s * 0.5))
            ctx.fillText(NAME, cx, cy + s * 0.02)


# ---------------------------------------------------------------------
#  VIII · Una carta para ti
# ---------------------------------------------------------------------
class Letter(Scene):
    chapter = 8
    title = "Una carta para ti"
    sub = "Léela despacito"

    def enter(self):
        self.shown = False
        self.typed = 0
        self.acc = 0.0
        self.finished = False
        self.heart_acc = 0.0
        self.fw = INTRO_T + 4.0
        el("letter-title").textContent = "Feliz 6 meses, " + NAME
        el("letter-text").textContent = ""
        el("letter-sign").textContent = ""
        el("paper").scrollTop = 0

    def skip(self):
        if self.shown and not self.finished:
            self.typed = len(LETTER)
            self.acc = 999

    def down(self, x, y):
        heart_burst(x, y, 14, (60, 220), (10, 22))

    def update(self, dt):
        self.heart_acc += dt
        while self.heart_acc > 0.22:
            self.heart_acc -= 0.22
            if random.random() < 0.7:
                spawn(rnd(0, W), H + 20, rnd(-12, 12), rnd(-70, -35), 14, rnd(10, 26), pick(HEARTS), 0, 1.0, False)
            else:
                spawn(rnd(-40, W), -20, rnd(10, 40), rnd(35, 65), 14, rnd(10, 16), PETAL, 0, 1.0, False)
        if self.t > self.fw:
            self.fw = self.t + rnd(3.5, 6)
            launch(rnd(W * 0.1, W * 0.9), rnd(H * 0.08, H * 0.3))
        if not self.shown and self.t > INTRO_T + 0.4:
            self.shown = True
            show("chapter", False)
            show("letter")
        if self.shown and not self.finished:
            self.acc += dt
            # Ritmo de lectura tranquila (~20 letras/s) con pequeñas pausas en
            # comas, puntos y saltos de párrafo, como si alguien lo fuera escribiendo
            n = self.typed
            if self.acc > 0.9:
                while n < len(LETTER) and self.acc > 0.9:
                    ch = LETTER[n]
                    cost = 1 / 20
                    if ch in ".!?":
                        cost += 0.35
                    elif ch == ",":
                        cost += 0.15
                    elif ch == "\n":
                        cost += 0.3
                    if self.acc - 0.9 < cost:
                        break
                    self.acc -= cost
                    n += 1
            if n > self.typed or self.typed >= len(LETTER):
                self.typed = min(len(LETTER), n)
                el("letter-text").textContent = LETTER[:self.typed]
                paper = el("paper")
                paper.scrollTop = paper.scrollHeight
                if self.typed >= len(LETTER):
                    self.finished = True
                    el("letter-sign").textContent = CFG.get("firma", "")
                    show("letter-actions")
                    paper.scrollTop = paper.scrollHeight
                    for i in range(4):
                        launch(rnd(W * 0.15, W * 0.85), rnd(H * 0.1, H * 0.35), True)


# ---------------------------------------------------------------------
#  ∞ · Nuestro universo (el final: se queda aquí para siempre)
# ---------------------------------------------------------------------
class Universe(Scene):
    def enter(self):
        FINAL[0] = True
        set_progress(0)
        hint("")
        self.built = False
        self.yaw = -1.4
        self.pitch = 1.12
        self.vyaw = 0.0
        self.uzoom = 1.0
        self.zoom = 0.2
        self.dragging = False
        self.last = (0.0, 0.0)
        self.moved = 0.0
        self.down_t = 0.0
        self.pinch = None
        self.flash = {}
        self.hits = []
        self.whisper_until = -1.0
        self.final_shown = False
        self.hint_state = 0
        self.interacted = False
        el("fin-title").textContent = "Feliz 6 meses, " + NAME
        el("fin-sub").textContent = CFG.get("final", "")

    def build(self):
        random.seed(21)
        n = 110 if MOBILE else 150
        self.items = []
        for i in range(n):
            wi = i % len(WORDS)
            w = WORDS[wi]
            spr = word_sprite(w, WORD_COLORS[wi % len(WORD_COLORS)])
            if random.random() < 0.8:
                arm = i % 3
                rn = 0.24 + 0.76 * random.random() ** 0.8
                th = arm * TAU / 3 + rn * 3.4 + rnd(-0.32, 0.32)
                y = rnd(-1, 1) * 0.07 * (1.25 - rn)
                x = math.cos(th) * rn
                z = math.sin(th) * rn
            else:
                u = rnd(-1, 1)
                a = rnd(0, TAU)
                rr = rnd(1.1, 1.55)
                sq = math.sqrt(1 - u * u)
                x = sq * math.cos(a) * rr
                y = u * rr * 0.55
                z = sq * math.sin(a) * rr
            self.items.append([x, y, z, spr, rnd(0, TAU), rnd(0.6, 1.8), i, w])
        self.dust = []
        for i in range(260 if MOBILE else 420):
            arm = i % 3
            rn = random.random() ** 1.5
            th = arm * TAU / 3 + rn * 3.4 + rnd(-0.55, 0.55) * (1.15 - rn)
            self.dust.append((math.cos(th) * rn, rnd(-1, 1) * 0.05, math.sin(th) * rn,
                              int(random.random() * 3), rnd(1.0, 2.6)))
        self.galaxy = galaxy_texture()
        self.name_spr = word_sprite(NAME, "#ffe2a6", 80, "'Great Vibes', cursive", "400")
        reseed()
        self.built = True

    def update(self, dt):
        t = self.t
        if not self.built:
            if str(document.fonts.status) == "loaded" or t > 2.0:
                self.build()
            return
        self.zoom = lerp(0.22, 1.0, ease_out(t / 5.5)) * self.uzoom
        if not self.dragging:
            self.yaw += (0.05 + self.vyaw) * dt
            self.vyaw *= max(0.0, 1 - dt * 1.6)
        if t > 4.0 and not self.final_shown:
            self.final_shown = True
            show("finale")
        if self.hint_state == 0 and t > 7.5 and not self.interacted:
            self.hint_state = 1
            hint("Arrastra para girar nuestro universo · toca una palabra ✨")
        if self.hint_state == 1 and (self.interacted or t > 22):
            self.hint_state = 2
            hint("")
        if self.whisper_until > 0 and t > self.whisper_until:
            self.whisper_until = -1.0
            show("whisper", False)
        if random.random() < dt * 0.2:
            spawn_shooting()

    def draw(self):
        if not self.built:
            return
        t = self.t
        cyw = math.cos(self.yaw)
        syw = math.sin(self.yaw)
        cp = math.cos(self.pitch)
        sp = math.sin(self.pitch)
        cx = W / 2
        cy = (H - SAFE_B) * 0.56
        SC = min(W * 0.48, (H - SAFE_B) * 0.42) * self.zoom
        D = 2.7
        appear = clamp01(t / 3.0)
        ctx.save()
        ctx.globalCompositeOperation = "lighter"
        ctx.globalAlpha = 0.9 * appear
        ctx.translate(cx, cy)
        ctx.scale(SC, -SC * sp)
        ctx.rotate(-self.yaw)
        ctx.drawImage(self.galaxy, -1.1, -1.1, 2.2, 2.2)
        ctx.restore()
        buckets = [[], [], [], [], [], []]
        for (x, y, z, b, s) in self.dust:
            x1 = x * cyw + z * syw
            z1 = z * cyw - x * syw
            y2 = y * cp - z1 * sp
            z2 = y * sp + z1 * cp
            k = D / (D + z2)
            buckets[b * 2 + (1 if z2 < 0 else 0)].append((cx + x1 * k * SC, cy + y2 * k * SC, s * k))
        ctx.globalAlpha = appear
        for bi in range(6):
            lst = buckets[bi]
            if lst:
                ctx.fillStyle = DUST_COLORS[bi]
                for (px, py, s) in lst:
                    ctx.fillRect(px, py, s, s)
        proj = []
        for it in self.items:
            x1 = it[0] * cyw + it[2] * syw
            z1 = it[2] * cyw - it[0] * syw
            y2 = it[1] * cp - z1 * sp
            z2 = it[1] * sp + z1 * cp
            d = D + z2
            if d < 0.5:
                continue
            k = D / d
            proj.append((d, cx + x1 * k * SC, cy + y2 * k * SC, k, it))
        proj.sort(key=lambda p: -p[0])
        base = (13 if MOBILE else 17) * (0.6 + 0.4 * min(1.6, self.zoom))
        hits = []
        core = False
        ctx.globalCompositeOperation = "lighter"
        for (d, px, py, k, it) in proj:
            if not core and d < D:
                core = True
                self.draw_core(cx, cy, SC, appear)
            spr = it[3]
            fl = 0.0
            f0 = self.flash.get(it[6])
            if f0 is not None:
                fl = max(0.0, 1 - (t - f0) / 2.2)
            hh = base * k * (1 + 0.9 * fl) * 2.0
            ww = spr[1] * hh / spr[2]
            a = (0.28 + 0.72 * clamp01((D + 1.3 - d) / 2.4)) * (0.72 + 0.28 * math.sin(t * it[5] + it[4]))
            ctx.globalAlpha = min(1.0, a + fl) * appear
            ctx.drawImage(spr[0], px - ww / 2, py - hh / 2, ww, hh)
            hits.append((px - ww * 0.36, py - hh * 0.3, px + ww * 0.36, py + hh * 0.3, it, px, py))
        if not core:
            self.draw_core(cx, cy, SC, appear)
        ctx.globalAlpha = 1
        ctx.globalCompositeOperation = "source-over"
        self.hits = hits

    def draw_core(self, cx, cy, SC, appear):
        t = self.t
        p = 1 + 0.06 * math.sin(t * 2.2)
        ctx.globalCompositeOperation = "lighter"
        for (spr, f, a) in ((GLOW_PINK, 1.0, 0.42), (GLOW_GOLD, 0.45, 0.6), (GLOW_W, 0.13, 0.55)):
            s = SC * f * p
            ctx.globalAlpha = a * appear
            ctx.drawImage(spr, cx - s / 2, cy - s / 2, s, s)
        ctx.globalCompositeOperation = "source-over"
        hs = max(22, SC * 0.12) * beat(t, 1.1, 0.07)
        ctx.globalAlpha = appear
        ctx.drawImage(HEARTS[0], cx - hs / 2, cy - hs / 2, hs, hs)
        # su nombre, encima del corazón (sin mezcla aditiva para que se lea bien)
        spr = self.name_spr
        nh = max(56, SC * 0.3)
        nw = spr[1] * nh / spr[2]
        ny = cy - hs * 0.5 - nh * 0.42
        ctx.globalAlpha = 0.85 * appear
        ctx.drawImage(GLOW_ROSE, cx - nw * 0.55, ny - nh * 0.45, nw * 1.1, nh * 0.9)
        ctx.globalAlpha = appear
        ctx.drawImage(spr[0], cx - nw / 2, ny - nh / 2, nw, nh)
        ctx.globalCompositeOperation = "lighter"

    def down(self, x, y):
        self.dragging = True
        self.last = (x, y)
        self.moved = 0.0
        self.down_t = self.t
        self.vyaw = 0.0
        self.interacted = True

    def move(self, x, y):
        if not self.dragging or self.pinch is not None:
            return
        dx = x - self.last[0]
        dy = y - self.last[1]
        self.last = (x, y)
        self.moved += abs(dx) + abs(dy)
        self.yaw += dx * 0.0065
        self.pitch = max(0.3, min(1.5, self.pitch - dy * 0.0045))
        self.vyaw = dx * 0.0065 / max(0.016, DT[0]) * 0.25

    def up(self, x, y):
        if self.dragging and self.pinch is None and self.moved < 10 and self.t - self.down_t < 0.45:
            self.tap(x, y)
        self.dragging = False

    def pinch_start(self, d):
        self.pinch = (d, self.uzoom)
        self.dragging = False

    def pinch_move(self, d):
        if self.pinch is not None:
            self.uzoom = max(0.55, min(2.6, self.pinch[1] * d / max(1.0, self.pinch[0])))

    def pinch_end(self):
        self.pinch = None

    def tap(self, x, y):
        for (x0, y0, x1, y1, it, sx, sy) in reversed(self.hits):
            if x0 <= x <= x1 and y0 <= y <= y1:
                self.flash[it[6]] = self.t
                burst(sx, sy, 22, [GLOW_W, GLOW_PINK, GLOW_GOLD, FLARE_W], (40, 200), (0.6, 1.3), (8, 18), 0)
                el("whisper").textContent = it[7]
                show("whisper")
                self.whisper_until = self.t + 2.4
                return
        burst(x, y, 12, [GLOW_W, GLOW_PINK, FLARE_W], (30, 140), (0.5, 1.0), (6, 12), 0)


# =====================================================================
#  Cuenta atrás (si hay fecha de apertura en contenido.txt)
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
    audio = CFG.get("audio", "")
    if not vid and not audio:
        return
    if audio:
        window.__music.useFile(audio)
    else:
        window.__music.setup(vid)
    el("now-title").textContent = CFG.get("titulo_cancion", "")
    el("card").style.display = "block"
    document.body.classList.add("music")


def send_play():
    try:
        window.__music.play()
    except Exception:
        pass


def start_music():
    if HAS_MUSIC:
        music_tries[0] = 6.0
        send_play()
        el("card").classList.add("playing")


# =====================================================================
#  Gestor de escenas, transición y bucle principal
# =====================================================================
SCENES = [Intro(), Constellation(), Together(), Wishes(), Garden(), Puzzle(), Secret(),
          FillHeart(), Letter(), Universe()]
STATE = {"scene": None, "index": 0}
TR = {"phase": 2, "t": 0.0, "target": 0, "w": 1.0, "flash": 0.0}
FINAL = [False]


def switch(i):
    global P
    P = []
    while ROCKETS:
        ROCKETS.pop()
    hide_ui()
    sc = SCENES[i]
    STATE["scene"] = sc
    STATE["index"] = i
    sc.begin()


def go(i):
    if TR["phase"] != 0 or FINAL[0] or i >= len(SCENES):
        return
    TR["phase"] = 1
    TR["t"] = 0.0
    TR["target"] = i
    hide_ui()


def update_transition(dt):
    if TR["phase"] == 1:
        TR["t"] += dt
        TR["w"] = ease(TR["t"] / 1.0)
        if TR["t"] >= 1.0:
            switch(TR["target"])
            TR["phase"] = 2
            TR["t"] = 0.0
            TR["flash"] = 0.55
    elif TR["phase"] == 2:
        TR["t"] += dt
        TR["w"] = 1 - ease(TR["t"] / 1.1)
        if TR["t"] >= 1.1:
            TR["phase"] = 0
            TR["w"] = 0.0
    if TR["flash"] > 0:
        TR["flash"] = max(0.0, TR["flash"] - dt * 1.2)


def resize(*args):
    global W, H, DPR, MOBILE, SAFE_B, MAXP
    DPR = min(2, window.devicePixelRatio or 1)
    W = max(50, window.innerWidth)
    H = max(50, window.innerHeight)
    canvas.width = int(W * DPR)
    canvas.height = int(H * DPR)
    canvas.style.width = "{}px".format(W)
    canvas.style.height = "{}px".format(H)
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0)
    MOBILE = W < 700
    MAXP = 420 if MOBILE else 600
    SAFE_B = 150 if (MOBILE and HAS_MUSIC) else 0
    document.body.style.setProperty("--safe-b", "{}px".format(SAFE_B))
    build_background()
    if STATE["scene"]:
        STATE["scene"].layout()


T = [0.0, None]
ERRORS = [0]


def step(ts):
    now = ts / 1000
    if T[1] is None:
        T[1] = now
    dt = now - T[1]
    T[1] = now
    if dt > 0.05:
        dt = 0.05
    if dt < 0:
        dt = 0.0
    DT[0] = dt
    T[0] += dt
    t = T[0]
    if music_tries[0] > 0:
        before = music_tries[0]
        music_tries[0] -= dt
        if int(before) != int(music_tries[0]):
            send_play()
    if POINTER["seen"]:
        tx = (POINTER["x"] - W / 2) / W
        ty = (POINTER["y"] - H / 2) / H
        k = min(1.0, dt * 2)
        PAR[0] += (tx - PAR[0]) * k
        PAR[1] += (ty - PAR[1]) * k
    STATE["scene"].tick(dt)
    update_sky(dt)
    update_rockets(dt)
    update_particles(dt)
    update_transition(dt)
    update_warp(dt, TR["w"])

    ctx.globalAlpha = 1
    ctx.globalCompositeOperation = "source-over"
    ctx.shadowBlur = 0
    draw_background(t)
    sc = STATE["scene"]
    sc.draw()
    ctx.globalAlpha = 1
    ctx.globalCompositeOperation = "source-over"
    ctx.shadowBlur = 0
    ctx.shadowOffsetY = 0
    draw_rockets()
    draw_particles()
    if sc.chapter:
        a = sc.appear()
        if a < 1:
            ctx.fillStyle = "rgba(4,2,18,{})".format(0.6 * (1 - a))
            ctx.fillRect(0, 0, W, H)
    w = TR["w"]
    if w > 0.005:
        ctx.fillStyle = "rgba(5,2,20,{})".format(0.85 * w)
        ctx.fillRect(0, 0, W, H)
        draw_warp(w)
    if TR["flash"] > 0:
        ctx.fillStyle = "rgba(255,228,242,{})".format(TR["flash"])
        ctx.fillRect(0, 0, W, H)
    ctx.drawImage(VIGNETTE, 0, 0, W, H)


def frame(ts):
    window.requestAnimationFrame(frame_proxy)
    try:
        step(ts)
    except Exception as e:
        ERRORS[0] += 1
        if ERRORS[0] < 6:
            window.console.error("frame error: " + repr(e))


frame_proxy = create_proxy(frame)


# =====================================================================
#  Entrada: ratón y dedo (incluido pellizcar en el universo)
# =====================================================================
TRAIL = [0.0, 0.0]


def pinch_dist():
    pts = list(POINTERS.values())
    if len(pts) < 2:
        return 0.0
    return math.sqrt((pts[0][0] - pts[1][0]) ** 2 + (pts[0][1] - pts[1][1]) ** 2)


def on_down(evt):
    evt.preventDefault()
    x = evt.clientX
    y = evt.clientY
    POINTERS[evt.pointerId] = (x, y)
    POINTER["down"] = True
    POINTER["x"] = x
    POINTER["y"] = y
    POINTER["seen"] = True
    TRAIL[0] = x
    TRAIL[1] = y
    if TR["phase"] != 0:
        return
    sc = STATE["scene"]
    if len(POINTERS) == 2 and isinstance(sc, Universe):
        sc.pinch_start(pinch_dist())
        return
    for i in range(6):
        spawn(x, y, rnd(-70, 70), rnd(-70, 70), rnd(0.4, 0.8), rnd(6, 12), GLOW_W, 0, 0.95)
    if sc.ready:
        sc.down(x, y)


def on_move(evt):
    x = evt.clientX
    y = evt.clientY
    if evt.pointerId in POINTERS:
        POINTERS[evt.pointerId] = (x, y)
    POINTER["x"] = x
    POINTER["y"] = y
    POINTER["seen"] = True
    if POINTER["down"] or str(evt.pointerType) == "mouse":
        if (x - TRAIL[0]) ** 2 + (y - TRAIL[1]) ** 2 > 100:
            TRAIL[0] = x
            TRAIL[1] = y
            spawn(x, y, rnd(-20, 20), rnd(-30, 10), rnd(0.4, 0.8), rnd(5, 10),
                  pick([GLOW_W, GLOW_PINK, GLOW_GOLD]), 30, 0.96)
    if TR["phase"] != 0:
        return
    sc = STATE["scene"]
    if isinstance(sc, Universe) and sc.pinch is not None and len(POINTERS) >= 2:
        sc.pinch_move(pinch_dist())
        return
    if sc.ready:
        sc.move(x, y)


def on_up(evt):
    pid = evt.pointerId
    if pid in POINTERS:
        del POINTERS[pid]
    POINTER["down"] = len(POINTERS) > 0
    sc = STATE["scene"]
    if isinstance(sc, Universe) and sc.pinch is not None:
        if len(POINTERS) < 2:
            sc.pinch_end()
        return
    if sc.ready:
        sc.up(evt.clientX, evt.clientY)


def on_wheel(evt):
    sc = STATE["scene"]
    if isinstance(sc, Universe):
        sc.uzoom = max(0.55, min(2.6, sc.uzoom * math.exp(-evt.deltaY * 0.0012)))
        sc.interacted = True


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


def on_universe(evt):
    evt.stopPropagation()
    go(len(SCENES) - 1)


def debug_info(*args):
    """Solo con ?debug en el enlace: posiciones de las piezas del puzle (para pruebas)."""
    sc = STATE["scene"]
    out = []
    if isinstance(sc, Puzzle) and sc.built:
        for p in sc.pieces:
            cx, cy = sc.center(p)
            out.append("[{:.1f},{:.1f},{:.1f},{:.1f},{}]".format(
                cx, cy, sc.hx0 + p["c"][0], sc.hy0 + p["c"][1], 1 if p["placed"] else 0))
    return "[" + ",".join(out) + "]"


if "debug" in str(window.location.search):
    window.__dbg = create_proxy(debug_info)

listen(canvas, "pointerdown", on_down)
listen(canvas, "pointermove", on_move)
listen(canvas, "pointerup", on_up)
listen(canvas, "pointercancel", on_up)
listen(canvas, "wheel", on_wheel)
listen(el("next"), "click", on_next)
listen(el("mem-close"), "click", on_mem_close)
listen(el("paper"), "click", on_paper)
listen(el("to-universe"), "click", on_universe)
listen(window, "resize", resize)

# =====================================================================
#  Arranque
# =====================================================================
setup_music()
resize()
SEARCH = str(window.location.search)
first = 0
if "cap=" in SEARCH:          # ?cap=3 abre directamente ese capítulo (para revisar); ?cap=9 el universo
    try:
        first = max(0, min(len(SCENES) - 1, int(SEARCH.split("cap=")[1][:1])))
    except Exception:
        first = 0
locked = OPEN is not None and secs_until(OPEN) > 0 and "ver" not in SEARCH
if locked:
    STATE["scene"] = Lock()
    STATE["scene"].begin()
else:
    switch(first)
el("loading").classList.add("gone")
window.requestAnimationFrame(frame_proxy)
