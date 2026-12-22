#!/usr/bin/env python3
"""Draw the harbor for the README: one boat for each star, in a picture that moves by itself.

    python3 scripts/harbor.py 128 > website/harbor.svg

GitHub shows pictures without their scripts, so everything here moves with CSS. The land is
lighthouse.svg, and the rest is drawn here. The Website workflow runs this every hour.
"""
import math
import random
import re
import sys
from pathlib import Path

LAND = Path(__file__).parents[1] / "website/harbor/lighthouse.svg"
WIDTH, HEIGHT = 1280, 620
PART = 0.875                                   # the size of the land in this picture
LEFT, TOP = WIDTH - 580 * PART, HEIGHT - 640 * PART
LAMP = (LEFT + 350 * PART, TOP + 164 * PART)
SEA, SHORE = TOP + 446 * PART, LEFT + 10 * PART
ROUND = 26                                     # seconds until the light starts over
STEPS = 26
LOST = (0.36, 0.05)                            # here waits the next one, in the dark
FIRST = [(0.64, 0.34), (0.27, 0.56), (0.86, 0.64), (0.1, 0.27), (0.52, 0.84), (0.44, 0.24), (0.13, 0.86), (0.92, 0.4), (0.4, 0.42), (0.71, 0.92)]
MOST = 44
CURSOR = "M3.52 8.11A3.6 3.6 0 0 1 8.11 3.52L31.58 11.83A4.6 4.6 0 0 1 31.27 20.59L24.66 22.44A3.2 3.2 0 0 0 22.44 24.66L20.59 31.27A4.6 4.6 0 0 1 11.83 31.58Z"


def n(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def mix(a, b, t):
    return a + (b - a) * t


def spot(across, near):
    """A place on the water: from the left edge to the shore, and from the horizon to you."""
    return across * SHORE, SEA + (HEIGHT - SEA) * (0.025 + 0.9 * near ** 1.35), 0.44 + 0.96 * near


def aim(t):
    """Where the light looks at the time t (0 to 1). It rests on the lost boat for a moment."""
    x, y, _ = spot(0.5 - 0.44 * math.cos(2 * math.pi * t), 0.42 + 0.3 * math.sin(4 * math.pi * t))
    lost = spot(*LOST)
    rest = math.exp(-((t - 0.8) / 0.075) ** 4)
    return mix(x, lost[0], rest), mix(y, lost[1] - 2, rest)


def reach(y):
    deep = (y - SEA) / (HEIGHT - SEA)
    return mix(105, 190, deep), mix(8, 46, deep)


def harbor(stars):
    chance = random.Random(12)
    places = list(FIRST)
    while len(places) < MOST:
        tries = [(0.03 + chance.random() * 0.94, 0.12 + chance.random() * 0.84) for _ in range(24)]
        places.append(max(tries, key=lambda one: min(math.hypot((one[0] - x) * 1.7, one[1] - y) for x, y in [*places, LOST])))
    fleet = sorted(places[:stars], key=lambda place: place[1])
    small = mix(1, 0.62, min(1, max(0, (len(fleet) - 12) / 32)))
    looks = [aim(step / STEPS) for step in range(STEPS + 1)]
    css, body = [], []

    def frames(name, values):
        css.append(f"@keyframes {name}{{" + "".join(f"{n(100 * i / STEPS)}%{{{value}}}" for i, value in enumerate(values)) + "}")

    def puff(x, y, rx, ry, colour, strength, extra=""):
        return f'<ellipse cx="{n(x)}" cy="{n(y)}" rx="{n(rx)}" ry="{n(ry)}" fill="url(#{colour})" opacity="{n(strength)}"{extra}/>'

    # Sky
    body.append(f'<path fill="url(#sky)" d="M0 0H{WIDTH}V{n(SEA + 1)}H0z"/>')
    for k in range(210):
        x, y = chance.random() * WIDTH, chance.random() ** 1.5 * 0.86 * SEA
        size, light = 0.4 + chance.random() ** 5 * 1.3, 0.25 + chance.random() * 0.6
        if x < 660 and 70 < y < 250:
            continue
        kind = f' class="t{k % 4}"' if size > 0.75 else ""
        body.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(size)}" fill="{"#ffe2b2" if k % 5 == 0 else "#d6e0ff"}" opacity="{n(light * (1 - y / SEA))}"{kind}/>')
    figure = [(LAMP[0] - 330 + x * 88, LAMP[1] - 72 + y * 88) for x, y in ((0, 0), (0.47, 0.17), (0.96, 0.36), (0.66, 0.66), (0.36, 0.96), (0.17, 0.47))]
    body.append('<path fill="none" stroke="#becdff" stroke-opacity=".2" d="M' + "L".join(f"{n(x)} {n(y)}" for x, y in figure) + 'Z"/>')
    for k, (x, y) in enumerate(figure):
        body.append(puff(x, y, 5 if k % 2 else 9, 5 if k % 2 else 9, "white", 0.5) + f'<circle cx="{n(x)}" cy="{n(y)}" r="{0.9 if k % 2 else 1.6}" fill="#fff" class="t{k % 4}"/>')
    body.append(puff(WIDTH * 0.36, SEA, WIDTH * 0.55, SEA * 0.34, "dusk", 0.3))
    for x, y, rx, ry, colour, strength in (
        (0.12, 0.80, 0.26, 0.018, "cloud", 0.9), (0.22, 0.812, 0.2, 0.007, "dusk", 0.55), (0.55, 0.73, 0.3, 0.02, "cloud", 0.8), (0.6, 0.745, 0.22, 0.007, "rose", 0.5),
        (0.36, 0.885, 0.24, 0.014, "plum", 0.85), (0.42, 0.895, 0.19, 0.006, "dusk", 0.65), (0.86, 0.84, 0.22, 0.016, "cloud", 0.85), (0.05, 0.92, 0.16, 0.008, "plum", 0.7)):
        body.append(puff(x * WIDTH, y * SEA, rx * WIDTH, ry * SEA, colour, strength))
    for k, (count, tall) in enumerate(((14, 0.105), (20, 0.05))):
        tops = [SEA - tall * SEA * (0.15 + 0.85 * chance.random() * (0.55 + 0.45 * math.cos(i / count * math.pi * 2.4 + k))) for i in range(count + 1)]
        step = WIDTH / (count - 1)
        body.append(f'<path fill="url(#hill{k})" d="M0 {n(SEA)}V{n(tops[0])}' + "".join(f"Q{n(i * step)} {n(tops[i])} {n((i + 0.5) * step)} {n((tops[i] + tops[i + 1]) / 2)}" for i in range(count)) + f'V{n(SEA)}z"/>')
    for _ in range(16):
        x, y = (chance.random() * 0.62 + 0.04) * WIDTH, SEA - 3 - chance.random() * 8
        body.append(puff(x, y, 5, 5, "glow", 0.55) + f'<circle cx="{n(x)}" cy="{n(y)}" r=".8" fill="#ffe2a0"/>')

    # Water
    body.append(f'<path fill="url(#sea)" d="M0 {n(SEA)}H{WIDTH}V{HEIGHT}H0z"/>')
    waves = {}
    for k in range(230):
        near = chance.random() ** 1.25
        x, y = chance.random() * WIDTH, SEA + (HEIGHT - SEA) * (0.008 + near ** 1.5)
        long, thick = (0.4 + chance.random() * 1.1) * mix(7, 28, near), mix(0.55, 1.7, near)
        waves.setdefault((k % 6, near < 0.24), []).append(f"M{n(x - long)} {n(y)}q{n(long)}-{n(thick)} {n(2 * long)} 0q-{n(long)} {n(thick)}-{n(2 * long)} 0")
    for (group, dusk), paths in sorted(waves.items()):
        body.append(f'<path class="w w{group}" fill="{"#ffb874" if dusk else "#8fa1d0"}" fill-opacity="{0.6 if dusk else 0.3}" d="{"".join(paths)}"/>')

    # The light: a cone that turns around the lamp, and the place on the water where it lands.
    base = 600
    turns, pools = [], []
    for x, y in looks:
        dx, dy = x - LAMP[0], y - LAMP[1]
        far, (rx, ry) = math.hypot(dx, dy), reach(y)
        half = math.hypot(rx * dy, ry * dx) / far
        turns.append(f"transform:rotate({n(math.degrees(math.atan2(dy, dx)) % 360)}deg) scale({n(far / base)},{n(half / 50)})")
        pools.append(f"transform:translate({n(x)}px,{n(y)}px) scale({n(rx / 100)},{n(ry / 20)})")
    frames("turn", turns)
    frames("pool", pools)
    gold = "".join(f"M{n(x - long)} {n(y)}q{n(long)}-.5 {n(2 * long)} 0q-{n(long)} .5-{n(2 * long)} 0" for x, y, long in ((chance.gauss(0, 42), chance.gauss(0, 7), 4 + chance.random() * 9) for _ in range(34)))
    body.append(f'<g class="pool"><ellipse rx="135" ry="30" fill="url(#glow)" opacity=".5"/><path class="w w1" fill="#ffe6a0" d="{gold}"/></g>')
    cones = 11
    for name, long, strength in (("", base * 1.14, 1), (' class="back"', base * 0.62, 0.45)):
        body.append(f'<g transform="translate({n(LAMP[0])} {n(LAMP[1])})"{name}><g class="turn" fill="url(#ray)" opacity="{strength}">' + "".join(
            f'<path d="M0-{n(1.6 * w)}L{n(long)}-{n(50 * w * long / base)}V{n(50 * w * long / base)}L0 {n(1.6 * w)}z"/>' for w in (1.3 * (1 - k / cones) ** 1.25 + 0.03 for k in range(cones))) + "</g></g>")

    # Boats. Each one shines when the light passes over it.
    def boat(place, k, sprite, dark=False):
        x, y, size = spot(*place)
        size *= 1 if dark else small
        shine = []
        for lx, ly in looks:
            rx, ry = reach(ly)
            shine.append(math.exp(-(((x - lx) / rx) ** 2 + ((y - ly) / ry) ** 2) * 1.1))
        frames(f"b{k}", [f"opacity:{n(value * (0.95 if dark else 0.6))}" for value in shine])
        late = f"animation-delay:-{n(k * 1.37 % 5)}s"
        glow = puff(0, -24, 62, 52, "glow", 1, f' style="animation:b{k} {ROUND}s linear infinite"')
        found = f'<g style="animation:b{k} {ROUND}s linear infinite" opacity="0"><use href="#bright"/></g>' if dark else ""
        return (f'<g transform="translate({n(x)} {n(y)}) scale({n(size)})"><g class="mirror" style="{late}" opacity=".36"><use href="#{sprite}" transform="translate(0 12) scale(1 -.6)"/></g>'
                + ("" if dark else puff(0, -24, 58, 48, "glow", 0.15)) + glow + f'<g class="rock" style="{late}"><use href="#{sprite}"/>{found}</g><path fill="none" stroke="{"#59607c" if dark else "#f3dcae"}" stroke-opacity=".8" d="M-25 6.500q25 3 48-.5"/></g>'.replace("6.500", "6.5"))

    body.append(boat(LOST, 0, "dark", dark=True))
    body.extend(boat(place, k + 1, "bright") for k, place in enumerate(fleet))

    land = LAND.read_text(encoding="utf-8")
    land = re.sub(r"^<svg [^>]*>", f'<svg x="{n(LEFT)}" y="{n(TOP)}" width="{n(580 * PART)}" height="{n(640 * PART)}" viewBox="-20 0 580 640">', land.strip())
    body.append(land)
    body.append(puff(*LAMP, 180, 180, "lamp", 0.85, ' class="lamp"'))
    body.append(f'<g class="words"><text x="56" y="128">{stars:,} {"boat has" if stars == 1 else "boats have"}</text><text x="56" y="200">found the way</text></g>')

    def shade(name, *stops, line='x2="0" y2="1"'):
        return f'<linearGradient id="{name}" {line}>' + "".join(f'<stop offset="{at}" stop-color="{colour}"/>' for at, colour in stops) + "</linearGradient>"

    def soft(name, colour, *stops):
        return f'<radialGradient id="{name}">' + "".join(f'<stop offset="{at}" stop-color="{colour}" stop-opacity="{light}"/>' for at, light in stops or ((0, 1), (0.5, 0.45), (1, 0))) + "</radialGradient>"

    sail = f'transform="translate(1 -51) rotate(45) scale(1.2) translate(-2.6 -2.6)" d="{CURSOR}" stroke-linejoin="round"'
    hull = "M-23-6Q-2 0 26-9Q22 2 15 7H-14Q-21 3-23-6Z"
    defs = "".join((
        f'<clipPath id="card"><rect width="{WIDTH}" height="{HEIGHT}" rx="22"/></clipPath>',
        shade("sky", (0, "#0b0d13"), (0.36, "#11172a"), (0.62, "#1f2440"), (0.8, "#44364f"), (0.91, "#8a4f4b"), (0.97, "#c9743f"), (1, "#eba04a")),
        shade("sea", (0, "#c57a4a"), (0.035, "#7d5050"), (0.12, "#3d3448"), (0.32, "#1d2135"), (0.65, "#111624"), (1, "#0b0e17")),
        shade("hill0", (0, "#4a3850"), (1, "#8d544c")), shade("hill1", (0, "#262438"), (1, "#3a2c3c")),
        shade("sail", (0, "#fff3bd"), (0.45, "#ffd95a"), (1, "#f0a23a"), line='x2="1" y2="1"'), shade("wood", (0, "#fff8ea"), (0.55, "#d9c8b4"), (1, "#8a7468")),
        soft("white", "#cddaff"), soft("dusk", "#ffa854"), soft("rose", "#cd765c"), soft("cloud", "#221f38"), soft("plum", "#422a3a"), soft("glow", "#ffbe5a"),
        soft("lamp", "#ffd278", (0, 1), (0.12, 0.5), (0.4, 0.14), (1, 0)),
        f'<linearGradient id="ray" gradientUnits="userSpaceOnUse" x2="{base * 1.14}"><stop stop-color="#ffd98c" stop-opacity=".2"/><stop offset=".3" stop-color="#ffd080" stop-opacity=".095"/><stop offset=".72" stop-color="#ffc870" stop-opacity=".045"/><stop offset="1" stop-color="#ffc060" stop-opacity="0"/></linearGradient>',
        f'<g id="bright"><path stroke="#6b4a35" stroke-width="1.6" d="M1 0v-48"/><path fill="url(#sail)" stroke="#fff" stroke-width="4.4" paint-order="stroke" {sail}/><path fill="none" stroke="#96540c" stroke-opacity=".3" stroke-width=".8" d="M-6-37q7 3 14 0M-11-27q12 4 24 0"/><path fill="url(#wood)" d="{hull}"/><path fill="#b8452f" d="M-18.600 3H19.500L15 7H-14z"/><path fill="none" stroke="#7a4a34" stroke-width="1.3" d="M-23-6Q-2 0 26-9"/><circle cx="-18" cy="-9" r="1.7" fill="#fff3c4"/></g>'.replace(".600", ".6").replace(".500", ".5"),
        f'<g id="dark"><path stroke="#0c0e15" stroke-width="1.6" d="M1 0v-48"/><path fill="#171a27" stroke="#4b4f66" stroke-width="1.4" paint-order="stroke" {sail}/><path fill="#10131c" d="{hull}"/><path fill="none" stroke="#2b2f40" stroke-width="1.3" d="M-23-6Q-2 0 26-9"/></g>',
    ))
    style = "".join((
        "text{font:600 68px Onest,ui-sans-serif,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;letter-spacing:-.035em;fill:#f7f7f5}",
        f".turn{{animation:turn {ROUND}s linear infinite}}.back{{rotate:180deg;transform-box:view-box}}.pool{{animation:pool {ROUND}s linear infinite}}",
        ".rock{animation:rock 4.4s ease-in-out infinite alternate}.mirror{animation:mirror 2.6s ease-in-out infinite alternate}.w{animation:wave 3.4s ease-in-out infinite alternate}",
        "".join(f".w{k}{{animation-delay:-{n(k * 1.13)}s;animation-duration:{n(2.6 + k * 0.45)}s}}" for k in range(6)),
        "".join(f".t{k}{{animation:star {n(1.9 + k * 0.7)}s ease-in-out -{k}s infinite alternate}}" for k in range(4)),
        "@keyframes rock{from{transform:translateY(-.8px) rotate(-2.6deg)}to{transform:translateY(.8px) rotate(2.6deg)}}@keyframes mirror{from{transform:skewX(-4deg)}to{transform:skewX(5deg)}}",
        "@keyframes wave{from{opacity:.12}to{opacity:1}}@keyframes star{from{opacity:.15}}", *css,
        "@media (prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}",
    ))
    label = f"A lighthouse at dusk. {stars:,} {'boat' if stars == 1 else 'boats'} with golden sails, one for each star on GitHub."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img"><title>{label}</title><style>{style}</style><defs>{defs}</defs>'
            f'<g clip-path="url(#card)">{"".join(body)}</g></svg>\n')


if __name__ == "__main__":
    print(harbor(int(sys.argv[1])), end="")
