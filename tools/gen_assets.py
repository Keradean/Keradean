"""SVG-Grafiken fürs Profil im Stil von dennisdecol.de

Aufruf: python3 gen.py <Ausgabeordner>
"""
import base64, io, re, sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset

OUT = Path(sys.argv[1])
SITE = Path("/home/dennis/Dokumente/Dennis De Col/Portfolio_Website")

BG = "#111214"
CARD = "#18191b"
FG = "#ece9e2"
MUTE = "#8a8986"
LINE = "#2b2c2d"
ACCENT = "#7aa7f0"

# ---------- Schriften ----------
def load(path, axes=None):
    f = TTFont(SITE / path)
    if axes:
        f = instancer.instantiateVariableFont(f, axes)
    return f

FONTS = {
    "serif": load("fonts/Fraunces/Fraunces-opsz.woff2", {"wght": 350, "opsz": 72}),
    "mono": load("fonts/JetBrainsMono/JetBrainsMono-wght.woff2", {"wght": 500}),
    "sans": load("fonts/Inter/Inter_Regular.woff2"),
    "sansb": load("fonts/Inter/Inter_SemiBold.woff2"),
}


def width(font, text, size, spacing=0.0):
    f = FONTS[font]
    cmap = f.getBestCmap()
    hmtx = f["hmtx"]
    upm = f["head"].unitsPerEm
    w = 0
    for ch in text:
        g = cmap.get(ord(ch)) or cmap.get(ord("?"))
        w += hmtx[g][0]
    return w / upm * size + spacing * size * max(len(text) - 1, 0)


def face(font, chars):
    f = FONTS[font]
    buf = io.BytesIO()
    f2 = TTFont(io.BytesIO(_save(f)))
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    s = subset.Subsetter(opts)
    s.populate(text="".join(sorted(set(chars))) + " ")
    s.subset(f2)
    f2.flavor = "woff2"
    f2.save(buf)
    data = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:'dd-{font}';src:url(data:font/woff2;base64,{data}) format('woff2')}}"


def _save(f):
    b = io.BytesIO()
    f.flavor = None
    f.save(b)
    return b.getvalue()


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self, w, h, title, desc):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.parts = []
        self.used = {}
        self.css = ""

    def text(self, x, y, s, font, size, color, spacing=0.0, anchor="start", upper=False):
        if upper:
            s = s.upper()
        self.used.setdefault(font, set()).update(s)
        ls = f' letter-spacing="{spacing * size:.2f}"' if spacing else ""
        an = f' text-anchor="{anchor}"' if anchor != "start" else ""
        self.parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="dd-{font}" font-size="{size}" fill="{color}"{ls}{an}>{esc(s)}</text>'
        )
        return width(font, s, size, spacing)

    def raw(self, s):
        self.parts.append(s)

    def save(self, name):
        styles = "".join(face(f, c) for f, c in self.used.items()) + self.css
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="t d">'
            f'<title id="t">{esc(self.title)}</title><desc id="d">{esc(self.desc)}</desc>'
            f"<defs><style>{styles}</style></defs>" + "".join(self.parts) + "</svg>"
        )
        (OUT / name).write_text(svg, encoding="utf-8")


def card(svg, x, y, w, h, fill=BG, r=16):
    svg.raw(f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="{r}" fill="{fill}" stroke="{LINE}"/>')


MONO_PATH = re.search(r'<g transform="[^"]*">.*</g>', (SITE / "assets/icons/svg/ddc-monogramm.svg").read_text(), re.S).group(0)


def monogram(svg, x, y, h, color=FG):
    s = h / 1231.1
    svg.raw(f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.4f})" fill="{color}">{MONO_PATH}</g>')
    return 832.7 * s


# Monogramm in drei Ebenen wie im Hero der Website, zeichnet sich beim Laden
_hero = (SITE / "index.html").read_text(encoding="utf-8")
HERO_MARK = re.search(r'<svg class="hero__mark".*?</svg>', _hero, re.S).group(0)
DRAW_CSS = (
    "@keyframes draw{to{stroke-dashoffset:0}}"
    "@keyframes fill-in{to{fill-opacity:1;stroke-opacity:0}}"
    f".mark path{{fill:{FG}}}"
    "@media (prefers-reduced-motion:no-preference){"
    f".mark path{{stroke:{FG};stroke-opacity:.75;stroke-width:1.4;vector-effect:non-scaling-stroke;"
    "stroke-dasharray:1;stroke-dashoffset:1;fill-opacity:0;"
    "animation:draw 1.5s cubic-bezier(.65,0,.35,1) var(--d) forwards,fill-in 1s cubic-bezier(.2,.8,.2,1) calc(var(--d) + 1.2s) forwards}"
    ".mark__layer--oben{--d:.3s}.mark__layer--unten{--d:.65s}.mark__layer--c{--d:1s}}"
)


def monogram_drawn(svg, x, y, h):
    w = h * 872 / 1271
    inner = re.sub(r'^<svg class="hero__mark"', f'<svg class="mark" x="{x}" y="{y}" width="{w:.1f}" height="{h}"', HERO_MARK)
    inner = inner.replace(' aria-hidden="true" focusable="false"', "")
    svg.raw(inner)
    svg.css += DRAW_CSS
    return w


def dot(svg, x, y, r=4, color=ACCENT):
    svg.raw(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>')


def tags(svg, x, y, items, size=11, h=26, gap=8):
    for t in items:
        t = t.upper()
        w = width("mono", t, size, 0.08) + 22
        svg.raw(f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1:.1f}" height="{h - 1}" rx="6" fill="none" stroke="{LINE}"/>')
        svg.text(x + 11, y + h / 2 + size * 0.36, t, "mono", size, MUTE, 0.08)
        x += w + gap
    return x


# ---------- Header ----------
s = Svg(1000, 260, "Dennis De Col", "Staatlich anerkannter Informatiker. Spieleentwicklung, Webentwicklung, Linux und Self-Hosting")
card(s, 0, 0, 1000, 260)
monogram_drawn(s, 70, 45, 170)
dot(s, 254, 92)
s.text(268, 97, "Staatlich anerkannter Informatiker", "mono", 13, ACCENT, 0.16, upper=True)
s.text(250, 160, "Dennis De Col", "serif", 68, FG, -0.02)
s.text(252, 200, "Spieleentwicklung, Webentwicklung, Linux und Self-Hosting", "sans", 19, MUTE)
s.save("header.svg")

# ---------- Buttons ----------
def button(name, label, primary):
    size = 16
    tw = width("sansb", label, size)
    arrow = 12
    w = int(tw + 2 * 22 + arrow + 8)
    s = Svg(w, 46, label, f"Link: {label}")
    if primary:
        s.raw(f'<rect x="0" y="0" width="{w}" height="46" rx="23" fill="{FG}"/>')
        col = BG
    else:
        s.raw(f'<rect x=".5" y=".5" width="{w - 1}" height="45" rx="22.5" fill="{BG}" stroke="{LINE}"/>')
        col = FG
    s.text(22, 29, label, "sansb", size, col)
    ax = 22 + tw + 8
    s.raw(f'<path d="M{ax:.1f} 29 L{ax + 9:.1f} 20 M{ax + 2:.1f} 20 H{ax + 9:.1f} V27" fill="none" stroke="{col if primary else ACCENT}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    s.save(name)

button("btn-portfolio.svg", "Portfolio", True)
button("btn-linkedin.svg", "LinkedIn", False)
button("btn-itch.svg", "itch.io", False)

# ---------- Abschnittstitel ----------
def title(name, label):
    s = Svg(1000, 56, label, f"Abschnitt: {label}")
    w = s.text(0, 34, label, "mono", 14, ACCENT, 0.16, upper=True)
    s.raw(f'<line x1="{w + 20:.1f}" y1="29.5" x2="1000" y2="29.5" stroke="{ACCENT}" stroke-opacity=".35"/>')
    s.save(name)

title("title-about.svg", "Über mich")
title("title-projects.svg", "Projekte")
title("title-stack.svg", "Tech-Stack")
title("title-activity.svg", "Aktivität")

# ---------- Projektkarten ----------
def project(name, kind, ttl, sub, tag_list):
    s = Svg(490, 204, ttl, f"{ttl}: {sub}. {', '.join(tag_list)}")
    card(s, 0, 0, 490, 204, CARD)
    s.text(28, 44, kind, "mono", 11.5, ACCENT, 0.16, upper=True)
    s.text(27, 88, ttl, "serif", 32, FG, -0.01)
    s.text(28, 118, sub, "sans", 15, MUTE)
    tags(s, 28, 150, tag_list)
    s.raw(f'<circle cx="448.5" cy="163.5" r="17" fill="none" stroke="{LINE}"/>')
    s.raw(f'<path d="M443.5 168.5 L453.5 158.5 M446 158.5 H453.5 V166" fill="none" stroke="{FG}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    s.save(name)

project("project-green-horizons.svg", "Teamprojekt", "Green Horizons", "Nachhaltiger 3D-Stadtbau-Simulator", ["Unity 6", "URP", "5 Personen"])
project("project-fall-of-the-horde.svg", "Abschlussarbeit 2026", "The Fall of the Horde", "3D Tower Defense in einer Fantasy-Welt", ["Unity 6", "3 Level"])
project("project-mkon.svg", "Teamprojekt", "MKON", "Arcade Fun-Racer", ["Unity 6", "2 Personen", "5 Wochen"])
project("project-moonberry-knights.svg", "Prototyp", "Moonberry Knights", "2D Top-Down Action-RPG in Pixel Art", ["Unity 2022 LTS", "Cinemachine"])

# ---------- Tech-Stack ----------
rows = [
    ("Game", ["Unity", "C#", "Blender", "Aseprite", "MagicaVoxel"]),
    ("Web", ["HTML", "CSS", "JavaScript", "PHP", "MySQL"]),
    ("System", ["Linux", "Windows 10/11", "Unraid", "Docker", "Tailscale"]),
    ("Workflow", ["Git", "GitKraken", "GitHub Projects", "Claude", "Claude Code"]),
]
s = Svg(1000, 64 + 52 * (len(rows) - 1) + 28, "Tech-Stack", "; ".join(f"{a}: {', '.join(b)}" for a, b in rows))
card(s, 0, 0, 1000, s.h, CARD)
for i, (lab, items) in enumerate(rows):
    y = 32 + i * 52
    s.text(36, y + 18, lab, "mono", 12, ACCENT, 0.16, upper=True)
    tags(s, 180, y, items, size=11.5, h=28)
    if i < len(rows) - 1:
        s.raw(f'<line x1="36" y1="{y + 42}" x2="964" y2="{y + 42}" stroke="{LINE}"/>')
s.save("stack.svg")

# ---------- Footer ----------
s = Svg(1000, 150, "Danke fürs Vorbeischauen", "Monogramm Dennis De Col, dennisdecol.de")
card(s, 0, 0, 1000, 150)
mw = monogram(s, 0, 30, 90)
# Monogramm und Text gemeinsam mittig ausrichten
tw = max(width("serif", "Danke fürs Vorbeischauen", 30, -0.01), width("mono", "DENNISDECOL.DE", 12, 0.16))
total = mw + 32 + tw
x0 = (1000 - total) / 2
s.parts[-1] = s.parts[-1].replace("translate(0.0 30.0)", f"translate({x0:.1f} 30.0)")
s.text(x0 + mw + 32, 74, "Danke fürs Vorbeischauen", "serif", 30, FG, -0.01)
s.text(x0 + mw + 32, 104, "dennisdecol.de", "mono", 12, ACCENT, 0.16, upper=True)
s.save("footer.svg")

print("fertig:", sorted(p.name for p in OUT.glob("*.svg")))
