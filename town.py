"""Draws the profile picture: a leaf blows over the sea and lands in a town with one house per day worked.

python town.py            read the public calendar, update town.json, draw town-day.svg and town-dusk.svg
python town.py --offline  draw from town.json only
Standard library only. The same data always gives the same town.
"""
import datetime as dt, json, math, random, re, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
USER = "SazidCH"
TZ = dt.timezone(dt.timedelta(hours=6))
W, H, T = 1200, 1500, 30          # picture size, length of the leaf's loop in seconds
HORIZON = 560
TAU = math.tau


# ---------------------------------------------------------------- the days
def fetch(year):
    url = f"https://github.com/users/{USER}/contributions?from={year}-01-01&to={year}-12-31"
    req = urllib.request.Request(url, headers={"User-Agent": "profile-town"})
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf8")
    date = {}
    for td in re.findall(r"<td[^>]*data-date[^>]*>", page):
        date[re.search(r'id="([^"]+)"', td)[1]] = re.search(r'data-date="([^"]+)"', td)[1]
    if len(date) < 300:
        raise SystemExit("calendar page changed: town left as it was")
    out = {}
    for key, tip in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)<', page):
        n = re.match(r"\s*([\d,]+) contribution", tip)
        if n and key in date:
            out[date[key]] = int(n[1].replace(",", ""))
    active = len(re.findall(r'data-date="[^"]+"[^>]*data-level="[1-4]"', page))
    if active and not out:
        raise SystemExit("calendar labels changed: town left as it was")
    return out


def days(offline):
    store = HERE / "town.json"
    d = json.loads(store.read_text("utf8")) if store.exists() else {}
    if not offline:
        now = dt.datetime.now(TZ).year
        years = range(2023, now + 1) if not d else range(now - 1, now + 1)
        for y in years:
            for k, n in fetch(y).items():
                d[k] = max(n, d.get(k, 0))       # a house is never pulled down
        store.write_text(json.dumps(dict(sorted(d.items())), indent=0) + "\n", "utf8", newline="\n")
    return sorted(d.items())


# ---------------------------------------------------------------- colour
def rgb(c): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
def mix(a, b, t): return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(rgb(a), rgb(b)))


class Look:
    def __init__(s, dusk):
        s.dusk = dusk
        if dusk:
            s.sky = [(0, "#2c3a6e"), (.38, "#7a5a92"), (.68, "#e58a78"), (1, "#ffd39a")]
            s.sea = [(0, "#c9807f"), (.1, "#7d6696"), (.4, "#3f5b8f"), (.8, "#3a7d99"), (1, "#6fa7a6")]
            s.sun, s.halo, s.glint = "#ffe2a8", "#ffb27a", "#ffd9a0"
            s.sunpos = (330, 455)
            s.cloud, s.cloud2 = "#f3a68f", "#b9789a"
        else:
            s.sky = [(0, "#4fa9d8"), (.45, "#97d3e6"), (.8, "#dff0e4"), (1, "#fdeecb")]
            s.sea = [(0, "#5fb0c9"), (.08, "#2f8fb8"), (.4, "#1f93b0"), (.78, "#46bfbd"), (1, "#a5e5d3")]
            s.sun, s.halo, s.glint = "#fff6d6", "#fff0b8", "#fffbe6"
            s.sunpos = (330, 292)
            s.cloud, s.cloud2 = "#ffffff", "#d5ebf0"

    def c(s, col, k=.42):                       # colour of a solid thing in this light
        return mix(col, "#7a2f7c", k * .6) if s.dusk else col


# ---------------------------------------------------------------- small helpers
f = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
def poly(pts): return "M" + "L".join(f"{f(x)},{f(y)}" for x, y in pts) + "Z"


def smooth(pts, close=False):
    """Catmull-Rom through the points, as a path."""
    d = f"M{f(pts[0][0])},{f(pts[0][1])}"
    n = len(pts)
    get = (lambda i: pts[i % n]) if close else (lambda i: pts[max(0, min(n - 1, i))])
    for i in range(n if close else n - 1):
        a, b, c, e = get(i - 1), get(i), get(i + 1), get(i + 2)
        d += f"C{f(b[0]+(c[0]-a[0])/6)},{f(b[1]+(c[1]-a[1])/6)} {f(c[0]-(e[0]-b[0])/6)},{f(c[1]-(e[1]-b[1])/6)} {f(c[0])},{f(c[1])}"
    return d + ("Z" if close else "")


def p(d, fill, extra=""): return f'<path d="{d}" fill="{fill}" {extra}/>'
def r(x, y, w, h, fill, extra=""): return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{fill}" {extra}/>'
def el(x, y, a, b, fill, extra=""): return f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(a)}" ry="{f(b)}" fill="{fill}" {extra}/>'
def lens(x, y, w, h): return f"M{f(x-w)},{f(y)}Q{f(x)},{f(y-h)} {f(x+w)},{f(y)}Q{f(x)},{f(y+h)} {f(x-w)},{f(y)}Z"
def lerp(a, b, t): return a + (b - a) * t


# ---------------------------------------------------------------- sky and sea
def sky(L, css):
    o = [r(0, 0, W, HORIZON + 4, "url(#sky)")]
    x, y = L.sunpos
    o.append(f'<circle cx="{x}" cy="{y}" r="330" fill="url(#halo)" class="breathe"/>')
    o.append(f'<circle cx="{x}" cy="{y}" r="66" fill="{L.sun}"/>')
    css.append(f".breathe{{transform-origin:{x}px {y}px;animation:breathe 9s ease-in-out infinite alternate}}"
               "@keyframes breathe{from{transform:scale(.94)}to{transform:scale(1.07)}}")
    rnd = random.Random(5)

    def cloud(cx, cy, w, h, op, cls):
        lobes = [(-.7, .2), (-.4, .6), (-.02, 1), (.38, .66), (.7, .25)]
        if rnd.random() < .5:
            lobes = [(-u, v) for u, v in lobes[::-1]]
        def shape(grow, dy):
            out = f'<rect x="{f(cx-w*.93)}" y="{f(cy-h*.3+dy)}" width="{f(w*1.86)}" height="{f(h*.3)}" rx="{f(h*.15)}"/>'
            for u, v in lobes:
                out += el(cx + u * w * .84, cy - h * (.22 + .4 * v) + dy, w * (.2 + .13 * v) * grow, h * (.3 + .34 * v) * grow, "inherit").replace(' fill="inherit"', "")
            return out
        cid = f"k{int(cx)}"
        return (f'<g class="{cls}" opacity="{op}"><clipPath id="{cid}"><rect x="{f(cx-w*1.3)}" y="{f(cy-h*2)}" width="{f(w*2.6)}" height="{f(h*2)}"/></clipPath>'
                f'<g clip-path="url(#{cid})"><g fill="{L.cloud2}">{shape(1, 0)}</g><g fill="{L.cloud}">{shape(.9, -h*.16)}</g></g></g>')
    o.append(cloud(700, 188, 150, 66, .95, "c1"))
    o.append(cloud(95, 410, 120, 44, .8, "c2"))
    o.append(cloud(610, 452, 150, 36, .7, "c3"))
    o.append(cloud(1080, 118, 120, 50, .85, "c2"))
    for i, (a, s) in enumerate([(46, 38), (30, 31), (22, 47)], 1):
        css.append(f".c{i}{{animation:drift{i} {s}s ease-in-out infinite alternate}}"
                   f"@keyframes drift{i}{{from{{transform:translateX(-{a}px)}}to{{transform:translateX({a}px)}}}}")
    far = L.c("#7fb3c4", .35) if not L.dusk else "#a9718f"
    o.append(p(smooth([(-20, 566), (40, 530), (110, 520), (170, 536), (250, 548), (330, 566)]) + "Z", far, 'opacity=".75"'))
    o.append(p(smooth([(-20, 566), (30, 548), (90, 545), (150, 558), (190, 566)]) + "Z", mix(far, "#2f6f86", .25), 'opacity=".8"'))
    return o


def sea(L, css):
    o = [r(0, HORIZON, W, 780, "url(#sea)")]
    N = 17
    light, dark = ("#f7c9a8", "#2c3f74") if L.dusk else ("#c9f3ec", "#0f6f96")
    for i in range(N):                          # swell: ribbons that thin and thicken, near ones bigger and slower
        u = (i + .5) / N
        y = HORIZON + 8 + 690 * u ** 1.55
        wl = W / max(3, round(16 - 13 * u))
        amp, th = 1 + 9 * u, 2.5 + 20 * u
        ph = i * 2.1
        xs = [wl * k / 10 for k in range(-10, int((W + wl) / wl * 10) + 11)]
        top = [(x, y + amp * math.sin(TAU * x / wl + ph)) for x in xs]
        bot = [(x, y + amp * math.sin(TAU * x / wl + ph) + th * (.12 + .88 * (.5 + .5 * math.sin(TAU * x / wl + ph * 1.7 + 1)) ** 1.6)) for x in xs]
        d = smooth(top) + "L" + smooth(bot[::-1])[1:] + "Z"
        col, op = (light, .16 + .16 * u) if i % 2 else (dark, .20 + .06 * u)
        sign = -1 if i % 3 else 1
        o.append(f'<g class="w{i}">{p(d, col, f"""opacity="{op:.2f}" """)}</g>')
        css.append(f".w{i}{{animation:w{i} {9 + 9 * u:.1f}s linear infinite}}"
                   f"@keyframes w{i}{{to{{transform:translateX({f(sign * wl)}px)}}}}")
    rnd = random.Random(11)                     # sunlight on the water
    groups = [[] for _ in range(9)]
    for _ in range(230):
        u = rnd.random() ** 1.25
        y = HORIZON + 5 + 620 * u
        x = L.sunpos[0] + rnd.gauss(0, 26 + 105 * u)
        groups[rnd.randrange(9)].append(lens(x, y, (5 + 30 * u) * rnd.uniform(.5, 1.25), 1.3 + 4.6 * u))
    for _ in range(95):
        u = rnd.random()
        groups[rnd.randrange(9)].append(lens(rnd.uniform(0, W), HORIZON + 10 + 640 * u, (4 + 20 * u) * rnd.uniform(.5, 1.2), .8 + 2.2 * u))
    for i, g in enumerate(groups):
        o.append(p("".join(g), L.glint, f'class="tw" style="animation-delay:-{i * .83:.2f}s;animation-duration:{4.2 + i % 4 * .7:.1f}s"'))
    css.append(".tw{animation:tw 5s ease-in-out infinite}@keyframes tw{0%,100%{opacity:.12;transform:translateX(-5px)}50%{opacity:.92;transform:translateX(5px)}}")
    return o


def boats(L, css):
    o = []
    white, shade = L.c("#fffaf0", .22), L.c("#dfe6e2", .32)

    def sail(x, y, s, cls, hull, stripe):
        g = (p("M-46,0C-30,20 30,20 50,-3L-46,0Z", hull) + p("M-46,0L50,-3L48,2L-44,5Z", L.c("#fff5e2", .2))
             + r(-3, -118, 3.4, 118, L.c("#7a5236")) + p("M4,-114C40,-74 46,-36 44,-12L4,-10Z", white)
             + p("M4,-58C24,-50 40,-44 44,-40L45,-24L4,-34Z", stripe) + p("M-7,-104C-26,-66 -34,-34 -36,-12L-7,-12Z", shade))
        refl = p("M-40,8C-20,26 26,26 44,8C40,40 10,62 -4,70C-14,52 -34,34 -40,8Z", white, 'opacity=".22"')
        return f'<g transform="translate({x},{y}) scale({s})">{refl}<g class="{cls}">{g}</g></g>'
    o.append(f'<g class="far"><g opacity=".9">{sail(95, 584, .2, "b2", L.c("#c65b4a"), white)}{sail(505, 579, .15, "b1", L.c("#35607c"), white)}</g></g>')
    o.append(f'<g class="sailing">{sail(150, 760, 1.02, "b1", L.c("#2f6d8c"), L.c("#f2a541", .2))}</g>')
    css.append(".b1{animation:bob 5.4s ease-in-out infinite alternate}.b2{animation:bob 6.6s ease-in-out -2s infinite alternate}"
               "@keyframes bob{from{transform:translateY(-2.5px) rotate(-2.6deg)}to{transform:translateY(3px) rotate(2.4deg)}}"
               ".sailing{animation:sail 44s ease-in-out infinite alternate}@keyframes sail{from{transform:translateX(-22px)}to{transform:translateX(150px)}}"
               ".far{animation:sail 70s ease-in-out -20s infinite alternate}")
    return o


# ---------------------------------------------------------------- the hill and the town
EDGE = [(1190, 520), (1120, 548), (1040, 585), (960, 628), (880, 676), (800, 728), (720, 782), (640, 834), (560, 886), (490, 942), (440, 1000), (415, 1090), (430, 1200)]


def left_edge(y):
    pts = [q for q in EDGE if q[0] >= 415]
    for (y0, x0), (y1, x1) in zip(EDGE, EDGE[1:-1]):
        if y1 <= y <= y0:
            return lerp(x0, x1, (y0 - y) / (y0 - y1))
    return EDGE[0][1] if y > EDGE[0][0] else 1090


def slots(n):
    """Places for houses, from the quay up. When the hill is full the view steps back and everything gets smaller."""
    for s in (1, .8, .64, .52, .42, .34, .27, .22, .18, .14):
        out, y, row = [], 1172, 0
        rnd = random.Random(77)
        while y > 545:
            x = left_edge(y) + 26 + (row % 2) * 16 * s
            line = []
            while x < W - 22:
                w = rnd.choice([48, 54, 58, 64, 70]) * s
                line.append((x, y + rnd.uniform(-3, 3) * s, w, s))
                x += w + rnd.choice([3, 5, 9, 15]) * s
            rnd.shuffle(line)
            out.append(line)
            y -= 70 * s
            row += 1
        if sum(map(len, out)) >= n + 14:
            break
    return out, s


WALLS = ["#f6c9a0", "#f3a98a", "#fbe3b6", "#f7d28c", "#ee8f78", "#fdf0dc", "#f2b8a8", "#e9c7a4", "#cfe0d6", "#f6dcd0", "#f0b45f", "#b9d3da"]
SHUT = ["#3f7f8c", "#5b8f6a", "#2f6480", "#b5523f", "#7a9a5a", "#4d6f95"]
ROOF = ["#d0623f", "#c4553a", "#db7748", "#b94e3c"]


def house(L, x, y, w, s, date, n, today):
    rnd = random.Random(date)
    st = 1 if n < 3 else 2 if n < 8 else 3 if n < 20 else 4
    wall, shut, roof = L.c(rnd.choice(WALLS)), L.c(rnd.choice(SHUT)), L.c(rnd.choice(ROOF))
    sh = 24 * s
    h = st * sh + 9 * s
    top = y - h
    dim = mix(wall, "#5a3d62", .2)
    glass = L.c("#33536b", .5)
    o = [r(x, top, w, h + 6 * s, wall), r(x + w * .8, top, w * .2, h + 6 * s, dim)]
    if today:                                   # today's house stands on a plinth, clear of the roofs in front
        o.append(r(x - 3 * s, y + 4 * s, w + 6 * s, 38 * s, L.c("#d9bd9a")))
    kind = rnd.choice(["slope", "slope", "gable", "flat"]) if st < 4 else "tower"
    ov = 4 * s
    rd = mix(roof, "#4a2342", .24)
    if kind == "slope":
        rh = 15 * s
        o.append(p(poly([(x - ov, top + 1), (x + 5 * s, top - rh), (x + w - 5 * s, top - rh), (x + w + ov, top + 1)]), roof))
        o.append(p(poly([(x + w * .8, top + 1), (x + w * .8 - 2 * s, top - rh), (x + w - 5 * s, top - rh), (x + w + ov, top + 1)]), rd))
        lines = "".join(f"M{f(lerp(x-ov, x+5*s, .1)+k*(w+4*s)/7)},{f(top)}L{f(x+5*s+k*(w-10*s)/7)},{f(top-rh)}" for k in range(1, 7))
        o.append(f'<path d="{lines}" stroke="{rd}" stroke-width="{f(1.3*s)}" opacity=".55"/>')
        peak = top - rh
    elif kind == "gable":
        rh = 21 * s
        o.append(p(poly([(x, top + 1), (x + w / 2, top - rh + 4 * s), (x + w, top + 1)]), wall))
        o.append(p(poly([(x - ov, top + 3 * s), (x + w / 2, top - rh), (x + w / 2, top - rh + 6 * s), (x + 1, top + 5 * s)]), roof))
        o.append(p(poly([(x + w + ov, top + 3 * s), (x + w / 2, top - rh), (x + w / 2, top - rh + 6 * s), (x + w - 1, top + 5 * s)]), rd))
        o.append(f'<circle cx="{f(x+w/2)}" cy="{f(top-4*s)}" r="{f(3.4*s)}" fill="{glass}"/>')
        peak = top - rh * .6
    elif kind == "tower":
        rh = 24 * s
        o.append(p(poly([(x - ov, top + 1), (x + w / 2, top - rh), (x + w + ov, top + 1)]), roof))
        o.append(p(poly([(x + w * .62, top + 1), (x + w / 2, top - rh), (x + w + ov, top + 1)]), rd))
        peak = top - rh * .6
    else:
        o.append(r(x - 2 * s, top - 5 * s, w + 4 * s, 6 * s, mix(wall, "#ffffff", .35)))
        for k in range(3):
            px = x + w * (.2 + .28 * k) + rnd.uniform(-3, 3) * s
            o.append(el(px, top - 8 * s, 5 * s, 5.5 * s, L.c(["#5f9a5b", "#7bb068", "#e0607e"][k])))
        peak = top - 5 * s
    cols = max(2, round(w / (22 * s)))
    door = rnd.randrange(cols)
    lit_at = (st - 1, (door + 1) % cols)
    lit = []
    for fl in range(st):
        wy = y - fl * sh - 20 * s
        for c in range(cols):
            cx = x + w * (c + .5) / cols
            if fl == 0 and c == door:
                o.append(p(f"M{f(cx-4.6*s)},{f(y+4*s)}V{f(y-12*s)}A{f(4.6*s)},{f(4.6*s)} 0 0 1 {f(cx+4.6*s)},{f(y-12*s)}V{f(y+4*s)}Z", mix(shut, "#2a1d3a", .25)))
                continue
            here = today and (fl, c) == lit_at or (today and fl == lit_at[0] and c == (lit_at[1] + 1) % cols)
            if here:
                o.append(r(cx - 9.5 * s, wy - 4 * s, 19 * s, 18 * s, L.c("#7a3f3a")) + r(cx - 7.5 * s, wy - 2 * s, 15 * s, 14 * s, "#ffd84f") + r(cx - .8 * s, wy - 2 * s, 1.6 * s, 14 * s, L.c("#7a3f3a")))
                lit.append((cx, wy + 5 * s))
                continue
            o.append(r(cx - 3.8 * s, wy, 7.6 * s, 11.5 * s, glass))
            o.append(r(cx - 7.2 * s, wy - .5 * s, 3.3 * s, 12.5 * s, shut) + r(cx + 3.9 * s, wy - .5 * s, 3.3 * s, 12.5 * s, shut))
            if rnd.random() < .22 and fl:
                o.append(r(cx - 7 * s, wy + 12 * s, 14 * s, 2 * s, L.c("#8a5a44")) + el(cx - 3 * s, wy + 11.5 * s, 3.6 * s, 2.8 * s, L.c("#e0607e", .25)) + el(cx + 3 * s, wy + 11.5 * s, 3.8 * s, 2.8 * s, L.c("#5f9a5b")))
    if rnd.random() < .3 and w > 56 * s:         # awning
        aw, ay = w * .5, y - 15 * s
        ax = x + (w * .45 if door < cols / 2 else w * .05)
        a, b = L.c("#fff6e6", .25), L.c(rnd.choice(["#e2574c", "#3f8f9c", "#efab3a"]), .3)
        for k in range(6):
            o.append(p(poly([(ax + aw * k / 6, ay), (ax + aw * (k + 1) / 6, ay), (ax + aw * (k + 1) / 6 + 1 * s, ay + 8 * s), (ax + aw * k / 6 - 1 * s, ay + 8 * s)]), a if k % 2 else b))
    if today:
        chx = x + w * .68
        o.append(r(chx - 4 * s, peak - 12 * s, 8 * s, 20 * s, dim) + r(chx - 5.4 * s, peak - 14 * s, 10.8 * s, 3.6 * s, rd))
        o.insert(0, "".join(f'<g transform="translate({f(chx)},{f(peak - 16 * s)}) scale({f(s)})"><circle r="13" class="smoke" fill="{L.c("#ffffff", .15)}" style="animation-delay:-{k * 1.5}s"/></g>' for k in range(4)))
        for cx, cy in lit:
            o.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f((40 if L.dusk else 30) * s)}" fill="url(#lamp)" class="glow"/>')
    return "".join(o)


def tree(L, x, y, s, rnd):
    if rnd.random() < .42:                      # cypress
        h, w = rnd.uniform(48, 74) * s, rnd.uniform(7, 10) * s
        a, b = L.c("#2f6b58"), L.c("#1f5550")
        d = f"M{f(x)},{f(y-h)}C{f(x+w*1.1)},{f(y-h*.55)} {f(x+w)},{f(y-6)} {f(x)},{f(y)}C{f(x-w)},{f(y-6)} {f(x-w*1.1)},{f(y-h*.55)} {f(x)},{f(y-h)}Z"
        return p(d, a) + p(f"M{f(x)},{f(y-h)}C{f(x+w*1.1)},{f(y-h*.55)} {f(x+w)},{f(y-6)} {f(x)},{f(y)}C{f(x+w*.35)},{f(y-h*.3)} {f(x+w*.3)},{f(y-h*.6)} {f(x)},{f(y-h)}Z", b)
    R = rnd.uniform(13, 21) * s                 # olive or lemon
    a, b, c = L.c("#6fa564"), L.c("#8fbd72"), L.c("#4c8558")
    o = r(x - 2 * s, y - R, 4 * s, R, L.c("#7d5c48"))
    o += el(x + R * .35, y - R * 1.35, R * .85, R * .78, c) + el(x - R * .35, y - R * 1.3, R * .82, R * .74, a) + el(x - R * .3, y - R * 1.65, R * .6, R * .5, b)
    if rnd.random() < .35:
        o += "".join(f'<circle cx="{f(x+rnd.uniform(-.8,.8)*R)}" cy="{f(y-R*rnd.uniform(.95,1.7))}" r="{f(2.3*s)}" fill="{L.c("#f7c93c", .2)}"/>' for _ in range(6))
    return o


def town(L, css, data, today):
    o = []
    g1, g2, g3 = L.c("#9cc47c"), L.c("#84b26f"), L.c("#6d9f67")
    top = [(1090, 415), (1150, 408), (1215, 420), (1215, 1240)]
    face = [(x, y) for y, x in EDGE]
    outline = smooth([face[0]] + face[1:11] + [(1040, 428), (1100, 412), (1215, 424)]) + "L1215,1230L520,1230Z"
    for y, x in EDGE[:7]:
        o.append(p(lens(x - 6, y + 34, lerp(20, 46, (y - 800) / 390), 5) , L.c("#ffffff", .2), 'opacity=".8" class="tw"'))
    o.append(p(outline, "url(#hill)"))
    rows, s = slots(len(data))
    # rocks where the hill meets the sea
    rnd = random.Random(3)
    rk = [L.c(c) for c in ("#c9a78c", "#b18f7c", "#dcbf9f", "#98796f")]
    rocks = []
    for y, x in EDGE[:4]:
        for k in range(3):
            q = rnd.uniform(16, 32) * (1 if y > 900 else .75)
            cx, cy = x + rnd.uniform(-12, 22), y + rnd.uniform(-34, 34)
            rocks.append((cy, p(poly([(cx - q, cy + q * .7), (cx - q * .6, cy - q * .4), (cx + q * .1, cy - q * .8), (cx + q * .8, cy - q * .2), (cx + q, cy + q * .7)]), rk[k])
                          + p(poly([(cx + q * .1, cy - q * .8), (cx + q * .8, cy - q * .2), (cx + q, cy + q * .7), (cx + q * .25, cy + q * .7)]), rk[3], 'opacity=".55"')))
    for y, m in ((598, 2), (640, 5), (705, 3), (742, 2), (806, 6), (868, 4), (905, 5)):
        for k in range(m):
            q, yy = rnd.uniform(8, 21) * lerp(.65, 1, (y - 590) / 310), y + rnd.uniform(-20, 20)
            rocks.append((yy, el(left_edge(yy) + 4 + rnd.uniform(0, 30) * (k > 0), yy, q, q * rnd.uniform(.68, .88), L.c(rnd.choice(["#5f9a5b", "#4c8558", "#74ab66", "#86b96f"])))))
    # places in building order
    order = [(ri, sl) for ri, line in enumerate(rows) for sl in line]
    used = {}
    for (day, n), (ri, sl) in zip(data, order):
        used[(ri, sl)] = (day, n)
    last = data[-1][0] if data else None
    for ri in range(len(rows) - 1, -1, -1):
        line = sorted(rows[ri])
        if not line:
            continue
        y = 1172 - ri * 70 * s
        x0 = left_edge(y) + 8
        # terrace: grass lip and a low stone wall
        o.append(p(smooth([(x0 - 6, y + 8 * s), (x0 + 60, y - 5 * s), (x0 + 220, y - 7 * s), (W + 10, y - 5 * s)]) + f"L{W+10},{f(y+16*s)}L{f(x0-4)},{f(y+18*s)}Z", g1 if ri % 2 else g2))
        o.append(p(poly([(x0, y + 10 * s), (W + 10, y + 7 * s), (W + 10, y + 17 * s), (x0 - 4, y + 20 * s)]), L.c("#d9bd9a"), 'opacity=".9"'))
        rr = random.Random(ri * 31 + 9)
        for sl in line:
            x, yy, w, _ = sl
            if (ri, sl) in used:
                d, n = used[(ri, sl)]
                now = today and d == last
                o.append(house(L, x, yy - (36 * s if now else 0), w, s, d, n, now))
                if rr.random() < .3:
                    bx = x + w + 3 * s
                    o.append(el(bx, yy + 1 * s, 9 * s, 8 * s, g3) + el(bx - 3 * s, yy - 2 * s, 5 * s, 4 * s, L.c(rr.choice(["#7bb068", "#e0607e", "#d94f8a"]), .3)))
            else:
                for k in range(rr.choice([0, 1, 1, 2])):
                    o.append(tree(L, x + w * rr.uniform(.1, .9), yy + 4 * s, max(s, .6), rr))
    o += [q for _, q in sorted(rocks)]
    # lighthouse on the top
    lx, ly = 1066, 424
    wh, red = L.c("#fff8ec", .25), L.c("#dd5a45", .3)
    o.append(f'<g transform="translate({lx},{ly})">' + r(-26, -16, 60, 20, L.c("#f6dcc0")) + p("M-15,0L-9,-104H9L15,0Z", wh)
             + p("M-13.6,-24L-12,-52H12L13.6,-24Z", red) + p("M-10.4,-80L-9,-104H9L10.4,-80Z", red)
             + p("M4,0L3,-104H9L15,0Z", L.c("#6b4a68"), 'opacity=".2"') + r(-14, -108, 28, 5, L.c("#5d5a72"))
             + r(-7, -124, 14, 16, "#ffe28a" if L.dusk else L.c("#cfe9ee")) + p("M-10,-124Q0,-142 10,-124Z", red)
             + (f'<circle cy="-116" r="70" fill="url(#lamp)" class="glow"/>' if L.dusk else "") + "</g>")
    # quay
    st, st2 = L.c("#ecd3b0"), L.c("#cfae8d")
    o.append(p(poly([(500, 1183), (1215, 1177), (1215, 1206), (486, 1212)]), st))
    o.append(p(poly([(486, 1212), (1215, 1206), (1215, 1236), (490, 1240)]), st2))
    o.append(p(poly([(478, 1238), (1215, 1232), (1215, 1300), (478, 1300)]), mix(L.sea[-2][1], L.sea[-1][1], .55)))
    o.append(p("".join(lens(rnd.uniform(520, 1190), rnd.uniform(1240, 1256), rnd.uniform(12, 34), 2) for _ in range(22)), L.glint, 'class="tw" opacity=".7"'))
    b = "".join(f"M{x},{1213+k*16}h{26}" for k in range(2) for x in range(496 + k * 17, 1190, 52))
    o.append(f'<path d="{b}" stroke="{L.c("#a98a72")}" stroke-width="2" opacity=".45" stroke-linecap="round"/>')
    for x in (560, 742, 930, 1108):
        lampc = L.c("#3c4a5e")
        o.append(r(x - 1.6, 1140, 3.2, 52, lampc) + p(f"M{x-6},1128h12l-2,13h-8Z", "#ffe08a" if L.dusk else L.c("#fff3cf")) + p(f"M{x-8},1128Q{x},1118 {x+8},1128Z", lampc)
                 + (f'<circle cx="{x}" cy="1134" r="34" fill="url(#lamp)"/>' if L.dusk else ""))
    css.append(".smoke{opacity:0;animation:smoke 6s linear infinite}@keyframes smoke{0%{opacity:0;transform:translate(0,2px) scale(.35)}15%{opacity:.95}100%{opacity:0;transform:translate(34px,-74px) scale(2)}}"
               ".glow{animation:glow 3.6s ease-in-out infinite alternate}@keyframes glow{from{opacity:.65}to{opacity:1}}")
    return o


# ---------------------------------------------------------------- beach, wall and cat
def shore(L, css):
    o = []
    line = [(-20, 1262), (110, 1240), (250, 1240), (380, 1226), (480, 1236), (600, 1262), (800, 1272), (1000, 1268), (1220, 1276)]
    sand, wet = L.c("#f7dfb2", .34), L.c("#dcb98c", .4)
    o.append(p(smooth(line) + "L1220,1400L-20,1400Z", wet))
    o.append(p(smooth([(x, y + 26) for x, y in line]) + "L1220,1400L-20,1400Z", sand))
    rnd = random.Random(8)
    dots = "".join(f"M{f(rnd.uniform(0,W))},{f(rnd.uniform(1296,1345))}h{f(rnd.uniform(2,7))}" for _ in range(90))
    o.append(f'<path d="{dots}" stroke="{L.c("#d9b684")}" stroke-width="2.4" stroke-linecap="round" opacity=".7"/>')
    foam = L.c("#ffffff", .16)
    for i, (off, dur, dl) in enumerate([(8, 7.5, 0), (-6, 7.5, -3.4)]):
        edge = [(x, y + off + 6 * math.sin(x / 41 + i * 2)) for x, y in [(lerp(-20, 1220, k / 30), 0) for k in range(31)]]
        def base(x):
            for (a, b), (c, d) in zip(line, line[1:]):
                if a <= x <= c: return lerp(b, d, (x - a) / (c - a))
            return 1270
        edge = [(x, y + base(x)) for x, y in edge]
        body = smooth(edge) + smooth([(x, y - 34) for x, y in edge[::-1]]).replace("M", "L", 1) + "Z"
        lace = smooth(edge) + smooth([(x, y - 3 - 6 * (.5 + .5 * math.sin(x / 17 + i))) for x, y in edge[::-1]]).replace("M", "L", 1) + "Z"
        o.append(f'<g class="wash" style="animation-delay:{dl}s">{p(body, L.sea[-1][1], """opacity=".6" """)}{p(lace, foam, """opacity=".95" """)}</g>')
    css.append(".wash{animation:wash 7.5s ease-in-out infinite}@keyframes wash{0%,100%{transform:translateY(-13px);opacity:.35}45%{transform:translateY(17px);opacity:1}70%{opacity:.8}}")
    # rowing boats by the quay
    for x, y, c, cls in [(650, 1250, "#e2574c", "b1"), (806, 1254, "#f0a93c", "b2")]:
        o.append(f'<g transform="translate({x},{y})">{el(0, 12, 54, 6, L.c("#1f7f97"), """opacity=".35" """)}<g class="{cls}">'
                 + p("M-50,-10C-40,16 36,16 52,-12L-50,-10Z", L.c(c, .3)) + p("M-50,-10C-20,-3 24,-4 52,-12C26,-15 -24,-15 -50,-10Z", L.c("#7a4a3a")) + p("M-49,-7C-30,0 34,0 50,-8L49,-4C32,4 -30,4 -47,-3Z", L.c("#fff3dc", .2)) + "</g></g>")
    # parasol and towel
    o.append(f'<g transform="translate(930,1326)">' + p("M-96,-12L-6,-20L18,-4L-80,6Z", L.c("#3f9aa8", .3)) + p("M-66,-15L-46,-17L-28,1L-50,3Z", L.c("#fff3dc", .2))
             + p("M8,2L-8,-104L-4,-105L13,2Z", L.c("#8a644c")) + "".join(
                 p(f"M-10,-124Q{f(-88+k*31)},{f(-100-6*math.sin(k/5*math.pi))} {f(-88+k*31.2)},{f(-68-9*math.sin(k/5*math.pi)-k*3)}L{f(-88+(k+1)*31.2)},{f(-68-9*math.sin((k+1)/5*math.pi)-(k+1)*3)}Q{f(-88+(k+1)*31)},{f(-100-6*math.sin((k+1)/5*math.pi))} -10,-124Z",
                   L.c("#fff6e6", .22) if k % 2 else L.c("#ea6a54", .25)) for k in range(5)) + "</g>")
    # wall in front
    a, b, c = L.c("#f3dfc2", .38), L.c("#d9b996", .42), L.c("#b99478")
    o.append(r(-5, 1352, W + 10, 160, b))
    rnd = random.Random(21)
    tones = [L.c(t, .42) for t in ("#e2c5a2", "#cfad8b", "#dcbd98", "#c7a486", "#e8cfae")]
    y = 1382
    while y < 1500:
        x, h = -rnd.uniform(0, 60), rnd.uniform(34, 42)
        while x < W:
            w = rnd.uniform(58, 126)
            o.append(r(x, y, w - 5, h - 5, rnd.choice(tones), 'rx="7"'))
            x += w
        y += h
    o.append(r(-5, 1346, W + 10, 32, a) + r(-5, 1373, W + 10, 9, c, 'opacity=".5"'))
    o.append(f'<path d="{"".join(f"M{x},1348v24" for x in (150, 372, 610, 842, 1060))}" stroke="{c}" stroke-width="2.5" opacity=".5"/>')
    # flowers spilling over the right of the wall
    rnd = random.Random(14)
    leaves, blooms = [], []
    for _ in range(120):
        x = W + 20 - abs(rnd.gauss(0, 125))
        y = 1348 + (rnd.random() ** 1.6) * (150 * max(.12, 1 - (W - x) / 330)) - 16
        leaves.append(el(x, y, rnd.uniform(9, 16), rnd.uniform(7, 11), L.c(rnd.choice(["#4f8f58", "#6aa862", "#3f7a55"]))))
    for _ in range(95):
        x = W + 20 - abs(rnd.gauss(0, 118))
        y = 1344 + (rnd.random() ** 1.5) * (150 * max(.12, 1 - (W - x) / 320)) - 16
        blooms.append(el(x, y, rnd.uniform(5, 9), rnd.uniform(4.5, 8), L.c(rnd.choice(["#e4508e", "#f07bab", "#d23c7c", "#f7a3c4"]), .25)))
    o += leaves + blooms
    # pots
    for x, k in ((640, 1), (706, .8)):
        o.append(f'<g transform="translate({x},1348) scale({k})"><g class="sway">' + "".join(
            f'<path d="M0,-34Q{q*.5},-70 {q},{-84+abs(q)*.7}" stroke="{L.c("#4f8f58")}" stroke-width="4" fill="none"/>' + el(q, -86 + abs(q) * .7, 10, 9, L.c(col, .25))
            for q, col in ((-34, "#ffffff"), (-15, "#f7c93c"), (6, "#ffffff"), (24, "#f7c93c"), (40, "#ffffff"))) + "</g>"
            + p("M-24,-38H24L17,2H-17Z", L.c("#cf6a45")) + p("M6,-38H24L17,2H5Z", L.c("#a84c3a")) + r(-27, -44, 54, 10, L.c("#dd7d55"), 'rx="3"') + "</g>")
    css.append(".sway{transform-origin:0 -36px;animation:sway 5s ease-in-out infinite alternate}@keyframes sway{from{transform:rotate(-3deg)}to{transform:rotate(4deg)}}")
    return o


CAT = (300, 1348)      # where the cat lies
HEAD = (264, 1249)     # where the leaf comes to rest


def pct(t): return f"{t / T * 100:.2f}%"


def cat(L, css):
    a, b, c = L.c("#3b4058", .25), L.c("#2c3048", .25), L.c("#575d78", .25)
    x, y = CAT
    o = f'<g transform="translate({x},{y})">'
    o += el(8, 2, 128, 7, L.c("#9a7760"), 'opacity=".45"')
    o += f'<g transform="translate(104,-8)"><g class="tail"><path d="M-14,-4C26,2 34,34 26,66C22,86 34,98 46,92" stroke="{b}" stroke-width="19" fill="none" stroke-linecap="round"/></g></g>'
    o += '<g class="purr">' + p("M-92,2C-96,-34 -70,-58 -20,-68C40,-80 104,-66 116,-22C120,-6 118,2 112,2Z", a)
    o += p("M34,2C28,-26 54,-46 84,-38C108,-30 118,-10 112,2Z", b) + p("M-20,-68C40,-80 92,-68 110,-36C80,-60 30,-66 -20,-68Z", c, 'opacity=".7"') + "</g>"
    o += p("M-112,2C-116,-10 -104,-16 -90,-15H-46C-34,-14 -32,2 -44,2Z", c)
    # head: resting on the paws, lifts a little when the leaf lands
    o += '<g transform="translate(-70,-34)"><g class="head">'
    o += '<g transform="translate(20,-26)"><g>' + p("M-14,6C-8,-16 2,-34 8,-36C16,-26 20,-8 18,10Z", b) + p("M-4,2C0,-12 4,-20 8,-24C12,-16 13,-6 12,4Z", L.c("#c98a92", .3)) + "</g></g>"
    o += '<g transform="translate(-26,-26)"><g class="ear">' + p("M-16,8C-18,-14 -14,-32 -10,-36C0,-32 12,-18 18,-8Z", a) + p("M-10,0C-11,-14 -9,-22 -7,-25C-1,-21 6,-14 10,-8Z", L.c("#c98a92", .3)) + "</g></g>"
    o += p("M-50,2C-52,-26 -32,-42 -4,-42C26,-42 46,-24 44,2C42,22 22,32 -4,32C-32,32 -48,22 -50,2Z", a)
    o += p("M-24,14C-22,6 -12,6 -8,11C-4,6 6,6 8,14C8,24 -2,27 -8,27C-16,27 -24,24 -24,14Z", c)
    lid = f'stroke="{L.c("#171a2b", .1)}" stroke-width="3.6" fill="none" stroke-linecap="round"'
    o += f'<path class="shut" d="M-35,-2Q-26,6 -17,-2M4,-2Q13,6 22,-2" {lid}/>'
    eye = "#ffd35c"
    o += f'<g class="open">{el(-26, -4, 9.5, 9.5, eye)}{el(13, -4, 9.5, 9.5, eye)}<g class="look">{el(-26, -4, 3.6, 7.4, "#1c1f30")}{el(13, -4, 3.6, 7.4, "#1c1f30")}</g></g>'
    o += f'<path d="M-13,17Q-8,21 -8,17Q-8,21 -3,17" {lid.replace("3.6", "2.4")}/>'
    o += "</g></g></g>"
    css.append(".tail{animation:tail 6s ease-in-out infinite alternate}@keyframes tail{from{transform:rotate(-5deg)}to{transform:rotate(9deg)}}"
               ".purr{transform-origin:0 2px;animation:purr 3.8s ease-in-out infinite alternate}@keyframes purr{from{transform:scaleY(1)}to{transform:scaleY(1.035)}}")

    def key(name, prop, pts, base):
        css.append(f".{name}{{{base}animation:{name} {T}s linear infinite}}@keyframes {name}{{" + "".join(f"{pct(t)}{{{prop}:{v}}}" for t, v in pts) + "}")
    L1 = 22.0                                   # the leaf lands
    key("open", "opacity", [(0, 0), (L1 + .85, 0), (L1 + .95, 1), (27.6, 1), (27.7, 0), (T, 0)], "opacity:0;")
    key("shut", "opacity", [(0, 1), (L1 + .85, 1), (L1 + .95, 0), (27.6, 0), (27.7, 1), (T, 1)], "")
    key("look", "transform", [(0, "translate(0,-3px)"), (L1 + 2, "translate(0,-3px)"), (L1 + 2.3, "translate(-3px,-3px)"), (25.2, "translate(-3px,-3px)"), (26, "translate(4px,-4px)"), (T, "translate(4px,-4px)")], "")
    key("ear", "transform", [(0, "rotate(0)"), (9, "rotate(0)"), (9.15, "rotate(-14deg)"), (9.35, "rotate(0)"), (L1 + .1, "rotate(0)"), (L1 + .25, "rotate(20deg)"), (L1 + .45, "rotate(-4deg)"), (L1 + .6, "rotate(14deg)"), (L1 + .8, "rotate(0)"), (T, "rotate(0)")], "")
    key("head", "transform", [(0, "translateY(0)"), (L1, "translateY(0)"), (L1 + .12, "translateY(3px)"), (L1 + .4, "translateY(0)"), (L1 + .9, "translateY(0)"), (L1 + 1.5, "translateY(-5px)"), (27.4, "translateY(-5px)"), (28.4, "translateY(0)"), (T, "translateY(0)")], "")
    return [o]


# ---------------------------------------------------------------- gulls
def gull(L, css):
    body, back, tip, dk = L.c("#ffffff", .16), L.c("#c3d0d6", .3), L.c("#3d4654", .3), L.c("#a9bac3", .32)
    beak = L.c("#f3a02f", .2)

    def fly(dur, delay):
        wing = lambda col: p("M-17,2C-24,-22 -44,-46 -80,-60C-52,-56 -14,-40 15,1C6,8 -8,8 -17,2Z", col) + p("M-80,-60C-64,-58 -50,-53 -39,-47C-46,-43 -52,-41 -57,-41C-66,-49 -74,-55 -80,-60Z", tip)
        st = f'style="animation-duration:{dur}s;animation-delay:{delay}s"'
        return (f'<g transform="translate(9,-7) scale(.86,.9)"><g class="flap" {st}>{wing(dk)}</g></g>'
                + p("M-52,3L-30,-5C-8,-13 22,-14 36,-8C46,-9 52,-3 49,2C44,9 14,14 -10,11C-26,9 -40,7 -52,8Z", body) + p("M49,-3L63,1L49,4Z", beak) + '<circle cx="42" cy="-3" r="1.9" fill="#26303c"/>'
                + f'<g transform="translate(0,-5)"><g class="flap" {st}>{wing(back)}</g></g>')
    css.append(".flap{animation:flap 3.2s ease-in-out infinite}@keyframes flap{0%,46%,100%{transform:scaleY(.78)}8%,24%,40%{transform:scaleY(1.05)}16%,32%{transform:scaleY(-.42)}72%{transform:scaleY(.7)}}")

    def route(name, pts, period, scale, dur, delay, kinds=""):
        ks, n = [], 36
        for q in range(n + 1):
            k = 100 * q / n
            i = max(m for m in range(len(pts) - 1) if pts[m][0] <= k)
            a, b, z, e = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
            u, span = (k - b[0]) / (z[0] - b[0]), z[0] - b[0]
            v = []
            for c in (1, 2, 3):
                m0, m1 = (z[c] - a[c]) / (z[0] - a[0]) * span, (e[c] - b[c]) / (e[0] - b[0]) * span
                v.append((2*u**3-3*u*u+1)*b[c] + (u**3-2*u*u+u)*m0 + (3*u*u-2*u**3)*z[c] + (u**3-u*u)*m1)
            ks.append(f"{k:.1f}%{{transform:translate({f(v[0])}px,{f(v[1])}px) rotate({f(v[2])}deg)}}")
        css.append(f".{name}{{animation:{name} {period}s linear {delay}s infinite}}@keyframes {name}{{" + "".join(ks) + "}")
        x, y = pts[0][1:3]
        return f'<g class="{name}"><g transform="scale({scale})">{fly(dur, delay)}</g></g>'
    o = [route("g1", [(0, -120, 330, -6), (22, 180, 215, -8), (45, 520, 262, 4), (62, 700, 330, 0), (80, 980, 250, -8), (100, 1330, 150, -8)], 30, .62, 3.4, -22),
         route("g2", [(0, -160, 440, -4), (30, 160, 372, -6), (60, 560, 392, 3), (100, 1330, 300, -6)], 60, .42, 3.0, -24),
         route("g4", [(0, -100, 100, 4), (35, 330, 150, 5), (70, 820, 60, -6), (100, 1320, 20, -6)], 60, .36, 2.8, -42)]
    # the curious one: follows the leaf over the water, misses it
    big = [(0, -200, 560), (8.2, -170, 560), (9.6, 120, 560), (10.6, 330, 610), (11.6, 520, 640), (12.8, 720, 520), (14.6, 1010, 300), (16.4, 1350, 170), (T, 1350, 170)]
    ks = []
    for i, (t, x, y) in enumerate(big):
        rot = [0, 0, 4, 10, 2, -18, -20, -14, -14][i]
        ks.append(f"{pct(t)}{{transform:translate({x}px,{y}px) rotate({rot}deg)}}")
    css.append(f".g3{{animation:g3 {T}s linear infinite}}@keyframes g3{{" + "".join(ks) + "}")
    o3 = f'<g class="g3"><g transform="scale(1.12)">{fly(2.4, -.4)}</g></g>'
    # one on a post
    px, py = 92, 1196
    post = (el(px + 6, py + 95, 30, 6, L.c("#b98f66"), 'opacity=".5"') + r(px - 11, py, 22, 96, L.c("#8b6650")) + r(px + 3, py, 8, 96, L.c("#6d4c42")) + el(px, py, 11, 4, L.c("#b58c6c"))
            + f'<g transform="translate({px},{py - 2})">' + f'<path d="M-3,0V-13M6,0V-13" stroke="{beak}" stroke-width="3"/>'
            + p("M-44,-16C-30,-34 -4,-46 16,-40C26,-34 24,-16 10,-11C-8,-6 -26,-10 -44,-16Z", body) + p("M-50,-13C-36,-30 -14,-38 6,-32C10,-22 -4,-14 -20,-13C-32,-12 -42,-10 -50,-13Z", back) + p("M-50,-13C-44,-20 -38,-24 -31,-27C-26,-20 -28,-15 -33,-12.6C-40,-11 -46,-11 -50,-13Z", tip)
            + f'<g transform="translate(14,-38)"><g class="nod">' + p("M-10,6C-11,-10 -4,-22 7,-22C18,-22 21,-12 17,-5C13,2 12,6 11,10Z", body) + p("M17,-15L33,-10L17,-7Z", beak) + '<circle cx="10" cy="-13" r="2" fill="#26303c"/></g></g></g>')
    css.append(".nod{animation:nod 11s ease-in-out infinite}@keyframes nod{0%,30%,100%{transform:none}33%,52%{transform:rotate(-13deg)}56%,70%{transform:rotate(9deg) translateY(2px)}74%{transform:none}}")
    return o, [o3], [post]


# ---------------------------------------------------------------- the leaf
WAY = [(0, -90, 150, 1.15), (1.5, 110, 205, 1.1), (3, 400, 120, .98), (4.3, 575, 215, .9), (5.5, 485, 345, .84), (6.7, 322, 300, .8), (8, 235, 430, .84), (9.5, 390, 575, .84),
       (11, 575, 660, .84), (12.3, 470, 775, .84), (13.3, 385, 862, .86), (14.5, 300, 866, .86), (15.6, 170, 800, .86), (16.8, 215, 930, .88), (18.1, 415, 1010, .92), (19.3, 380, 1110, .95), (20.7, 246, 1150, .9),
       (22, *HEAD, .74), (25.2, *HEAD, .74), (26, 325, 1175, .88), (27.1, 425, 1065, .92), (28.2, 330, 950, .92), (29.6, -110, 850, .95), (T, -110, 850, .95)]


def leaf_at(t):
    i = max(k for k, w in enumerate(WAY) if w[0] <= t and k < len(WAY) - 1)
    a, b = WAY[i], WAY[i + 1]
    pa, pn = WAY[max(0, i - 1)], WAY[min(len(WAY) - 1, i + 2)]
    u, dt_ = (t - a[0]) / (b[0] - a[0]), b[0] - a[0]
    rest = {16, 17, 21}                         # waypoints where it is still
    out = []
    for k in (1, 2, 3):
        ma = 0 if i in rest else (b[k] - pa[k]) / (b[0] - pa[0]) * dt_ if i else (b[k] - a[k])
        mb = 0 if i + 1 in rest else (pn[k] - a[k]) / (pn[0] - a[0]) * dt_
        out.append((2*u**3-3*u*u+1)*a[k] + (u**3-2*u*u+u)*ma + (-2*u**3+3*u*u)*b[k] + (u**3-u*u)*mb)
    x, y, s = out
    calm = 1.0                                  # 0 while resting on the cat
    if 20.6 < t < 22: calm = (22 - t) / 1.4
    elif 22 <= t <= 25.2: calm = 0
    elif 25.2 < t < 26: calm = (t - 25.2) / .8
    x += calm * 13 * math.sin(t * 2.6)
    y += calm * 7 * math.sin(t * 5.2)
    rot = -62 * (1 - calm) + calm * (34 * math.sin(t * 2.6 + .6) + 22 * math.sin(t * 1.1))
    tum = 1 - calm * .36 * (.5 + .5 * math.sin(t * 3.3 + 1)) ** 2
    if 22 <= t <= 25.2: rot += 5 * math.exp(-(t - 22) * 2) * math.sin((t - 22) * 9)
    return x, y, s, rot, tum


def leaf(L, css):
    half = [(0, -54), (4, -43), (9, -35), (18, -40), (15, -27), (14, -14), (22, -21), (28, -29), (31, -21), (45, -24), (41, -12), (48, -6), (36, 3), (24, 12), (28, 21), (14, 19), (2, 20)]
    def edge(pts):
        d = ""
        for (a, b), (c, e) in zip(pts, pts[1:]):
            d += f"Q{f((a+c)/2*.94)},{f((b+e)/2*.94)} {f(c)},{f(e)}"
        return d
    right = "M0,-54" + edge(half) + "L0,20Z"
    left = "M0,-54" + edge([(-a, b) for a, b in half]) + "L0,20Z"
    c1, c2, c3 = ("#ee6a1f", "#cf4c17", "#ffb05c")
    g = f'<path d="M0,14C1,28 4,38 9,48" stroke="{c2}" stroke-width="4" fill="none" stroke-linecap="round"/>' + p(left, c1) + p(right, c2)
    g += f'<path d="M0,20V-42M0,16L30,-14M0,16L-30,-14M0,18L20,14M0,18L-20,14M0,-10L10,-26M0,-10L-10,-26" stroke="{c3}" stroke-width="1.8" fill="none" stroke-linecap="round" opacity=".8"/>'
    ks = []
    N = 150
    for i in range(N + 1):
        t = T * i / N
        x, y, s, rot, tum = leaf_at(t)
        ks.append(f"{i/N*100:.2f}%{{transform:translate({f(x)}px,{f(y)}px) rotate({f(rot)}deg) scale({s*tum:.2f},{s:.2f})}}")
    css.append(f".leaf{{transform:translate({HEAD[0]}px,{HEAD[1]}px) rotate(-62deg) scale(.74);animation:leaf {T}s linear infinite}}@keyframes leaf{{" + "".join(ks) + "}")
    rip = ""                                    # rings where the stem brushes the water
    for k, a in enumerate((13.25, 13.7, 14.15, 14.55)):
        x, y, s, *_ = leaf_at(a)
        rip += f'<g transform="translate({f(x)},{f(y+44*s)})"><ellipse class="rip" rx="64" ry="14" fill="none" stroke="{L.glint}" stroke-width="4.5" style="animation-name:rip{k}"/></g>'
        css.append(f"@keyframes rip{k}{{0%,{pct(a)}{{opacity:0;transform:scale(.1)}}{pct(a+.1)}{{opacity:1;transform:scale(.2)}}{pct(a+2.4)}{{opacity:0;transform:scale(1.35)}}100%{{opacity:0;transform:scale(1.35)}}}}")
    css.append(f".rip{{opacity:0;animation-duration:{T}s;animation-timing-function:ease-out;animation-iteration-count:infinite}}")
    return [rip], [f'<g class="leaf">{g}</g>']


# ---------------------------------------------------------------- the whole picture
def draw(data, dusk, today):
    L, css = Look(dusk), []
    grad = lambda i, st, y2=1: f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="{y2}">' + "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in st) + "</linearGradient>"
    defs = grad("sky", L.sky) + grad("sea", L.sea) + grad("hill", [(0, L.c("#a9cd86")), (.5, L.c("#8ab873")), (1, L.c("#6f9f68"))])
    defs += f'<radialGradient id="halo"><stop offset="0" stop-color="{L.halo}" stop-opacity=".95"/><stop offset=".3" stop-color="{L.halo}" stop-opacity=".42"/><stop offset="1" stop-color="{L.halo}" stop-opacity="0"/></radialGradient>'
    defs += '<radialGradient id="lamp"><stop offset="0" stop-color="#ffdf7a" stop-opacity=".85"/><stop offset=".35" stop-color="#ffcf5a" stop-opacity=".34"/><stop offset="1" stop-color="#ffc04a" stop-opacity="0"/></radialGradient>'
    defs += f'<clipPath id="card"><rect width="{W}" height="{H}" rx="26"/></clipPath>'
    far, chase, post = gull(L, css)
    ripple, lf = leaf(L, css)
    parts = sky(L, css) + far + sea(L, css) + boats(L, css) + ripple + chase + town(L, css, data, today) + shore(L, css) + post + cat(L, css) + lf
    css.append("@media(prefers-reduced-motion:reduce){*{animation:none!important}.g1,.g2,.g3,.g4{display:none}.tw{opacity:.6}}")
    n = len(data)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="A maple leaf blows over a sunny sea and lands on a sleeping cat, beside a hillside town of {n} houses">'
            f'<defs>{defs}</defs><style>{"".join(css)}</style><g clip-path="url(#card)">{"".join(parts)}</g></svg>\n')


if __name__ == "__main__":
    data = days("--offline" in sys.argv)
    now = dt.datetime.now(TZ).date().isoformat()
    today = bool(data) and data[-1][0] == now
    for name, dusk in (("town-day.svg", False), ("town-dusk.svg", True)):
        svg = draw(data, dusk, today)
        (HERE / name).write_text(svg, "utf8", newline="\n")
        print(name, len(svg) // 1024, "KB")
    print(len(data), "houses, worked today:", today)
