#!/usr/bin/env python3
"""Generates the animated SVGs used in the GitHub profile README.

Each graphic is made in a dark and a light version; the README picks the right
one with <picture> and prefers-color-scheme. GitHub shows SVGs as images, which
plays their CSS/SMIL animations but runs no scripts and loads no web fonts, so
everything here uses system fonts and pure SVG animation.

Run:  python3 scripts/build_svgs.py
"""
from pathlib import Path
import random

OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(exist_ok=True)

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": dict(
        bg1="#0a0e1a", bg2="#121b36", card="#0f1629", card2="#161f38", border="#26314f",
        text="#e8edf7", text2="#aab4c8", muted="#7d89a3", acc="#7c9cff", acc2="#3dd6f5",
        dot="#7c9cff", chip="#18223f", chipText="#dfe6f5",
        kw="#c792ea", ty="#ffcb6b", st="#c3e88d", nu="#f78c6c", cm="#697098", fn="#82aaff", an="#89ddff", pn="#a6accd",
        ok="#3ddc84",
    ),
    "light": dict(
        bg1="#f6f9ff", bg2="#e6eeff", card="#ffffff", card2="#f3f6fc", border="#d5ddef",
        text="#10172a", text2="#3c4a66", muted="#6b7794", acc="#3056a6", acc2="#18a0c4",
        dot="#3056a6", chip="#ffffff", chipText="#1c2742",
        kw="#7c3aed", ty="#b45309", st="#15803d", nu="#c2410c", cm="#8a94ad", fn="#1d4ed8", an="#0e7490", pn="#475569",
        ok="#15a34a",
    ),
}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cycle(n, i, total, hold_in=0.06, hold_out=0.03):
    """keyTimes/values (0..1 visibility) for slot i of n in one looping cycle."""
    a, b = i / n, (i + 1) / n
    kt = [0, a, a + hold_in, b - hold_out, b, 1]
    vals = [0, 0, 1, 1, 0, 0]
    # merge duplicate leading/trailing times
    pts = []
    for t, v in zip(kt, vals):
        t = round(t, 4)
        if pts and pts[-1][0] == t:
            pts[-1] = (t, v)
        else:
            pts.append((t, v))
    if pts[0][0] != 0:
        pts.insert(0, (0, 0))
    if pts[-1][0] != 1:
        pts.append((1, 0))
    return [p[0] for p in pts], [p[1] for p in pts]



# ---------------------------------------------------------------- 3D globe
import math


def globe(t, cx, cy, R, labels, frames=36, dur=14):
    """A rotating 3D particle sphere with labels orbiting its equator.

    GitHub can't run WebGL in a README, so the 3D is pre-computed here: every
    point is rotated and perspective-projected for each frame, and the SVG
    plays those frames with SMIL <animate> (position, size and opacity give depth).
    """
    tilt = math.radians(-22)         # look slightly down on the globe (near side sits lower)
    dist = 4.2 * R                   # camera distance for perspective

    def project(x, y, z):
        # tilt around the X axis
        y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
        k = dist / (dist - z)
        return cx + x * k, cy + y * k, (z / R + 1) / 2   # depth 0 = back, 1 = front

    def spin(x, y, z, a):
        return x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a)

    keys = ""  # evenly spaced frames: no keyTimes needed
    anim = lambda attr, vals: (f'<animate attributeName="{attr}" values="{";".join(vals)}" '
                               f'dur="{dur}s" repeatCount="indefinite"/>')

    out = []
    # soft glow + equator ring (a ring around the spin axis looks the same in every frame)
    ry = 1.32 * R * abs(math.sin(tilt))
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{R*1.25:.0f}" fill="url(#globeGlow)"/>')
    ring = f'<ellipse cx="{cx}" cy="{cy}" rx="{1.32*R*1.02:.1f}" ry="{ry:.1f}" fill="none" stroke="{t["acc"]}" stroke-opacity="0.35" stroke-dasharray="3 6"/>'

    # Fibonacci sphere points
    N = 110
    golden = math.pi * (3 - math.sqrt(5))
    pts = []
    for i in range(N):
        y = 1 - 2 * (i + 0.5) / N
        r = math.sqrt(1 - y * y)
        a = golden * i
        pts.append((math.cos(a) * r * R, y * R, math.sin(a) * r * R))

    back, front = [], []
    for i, (x, y, z) in enumerate(pts):
        xs, ys, rs, os = [], [], [], []
        for f in range(frames + 1):
            X, Y, D = project(*spin(x, y, z, 2 * math.pi * f / frames))
            xs.append(f"{X:.0f}"); ys.append(f"{Y:.0f}")
            rs.append(f"{1.1 + 2.5 * D:.1f}"); os.append(f"{0.12 + 0.88 * D ** 1.5:.1f}")
        col = t["acc2"] if (i % 3 == 0) else t["acc"]
        out.append(f'<circle fill="{col}" cx="{xs[0]}" cy="{ys[0]}" r="{rs[0]}" opacity="{os[0]}">'
                   + anim("cx", xs) + anim("cy", ys) + anim("r", rs) + anim("opacity", os) + '</circle>')

    # a few latitude rings drawn as faint ellipses for structure
    for lat in (-0.55, 0, 0.55):
        rr = R * math.sqrt(1 - lat * lat)
        _, py, _ = project(0, lat * R, 0)
        out.append(f'<ellipse cx="{cx}" cy="{py:.1f}" rx="{rr:.1f}" ry="{rr*abs(math.sin(tilt)):.1f}" fill="none" '
                   f'stroke="{t["acc"]}" stroke-opacity="0.12"/>')

    out.append(ring)
    # labels orbiting on the equator ring, sized and faded by depth
    for k, name in enumerate(labels):
        base = 2 * math.pi * k / len(labels)
        xs, ys, fs, os = [], [], [], []
        for f in range(frames + 1):
            X, Y, D = project(*spin(1.32 * R, 0, 0, base + 2 * math.pi * f / frames))
            xs.append(f"{X:.1f}"); ys.append(f"{Y + 4:.1f}")
            fs.append(f"{9 + 6 * D:.1f}"); os.append(f"{0.25 + 0.75 * D:.2f}")
        out.append(f'<text text-anchor="middle" font-family="{SANS}" font-weight="700" fill="{t["chipText"]}" '
                   f'x="{xs[0]}" y="{ys[0]}" font-size="{fs[0]}" opacity="{os[0]}">{esc(name)}'
                   + anim("x", xs) + anim("y", ys) + anim("font-size", fs) + anim("opacity", os) + '</text>')
    return "".join(out)

# ---------------------------------------------------------------- banner
def banner(t):
    W, H = 1200, 320
    random.seed(7)
    dots = []
    for _ in range(34):
        x, y = random.randint(20, W - 20), random.randint(20, H - 20)
        r = random.choice([1.2, 1.6, 2, 2.4])
        d = random.uniform(5, 11)
        dy = random.choice([-14, -10, 10, 14])
        dots.append(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="{t["dot"]}" opacity="0.35">'
            f'<animate attributeName="cy" values="{y};{y+dy};{y}" dur="{d:.1f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.15;0.55;0.15" dur="{d*0.8:.1f}s" repeatCount="indefinite"/></circle>'
        )
    # faint network lines between a few dots
    lines = []
    for _ in range(10):
        x1, y1 = random.randint(40, 640), random.randint(30, 290)
        x2, y2 = x1 + random.randint(-120, 120), y1 + random.randint(-70, 70)
        lines.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{t["dot"]}" stroke-width="0.6" opacity="0.12"/>')

    roles = ["Senior Flutter Developer", "Android &amp; iOS Engineer", "FinTech App Builder", "AI Chatbot App Developer"]
    widths = [329, 319, 268, 354]  # measured text widths at 30px semibold (macOS); clip adds slack for wider Windows fonts
    n, dur = len(roles), 12
    role_svg = []
    for i, (r, w) in enumerate(zip(roles, widths)):
        kt, v = cycle(n, i, dur, hold_in=0.07, hold_out=0.04)
        ws = ";".join(str(int(x * w * 1.15)) for x in v)
        kts = ";".join(str(k) for k in kt)
        role_svg.append(
            f'<clipPath id="rc{i}"><rect x="60" y="168" height="44" width="0">'
            f'<animate attributeName="width" values="{ws}" keyTimes="{kts}" dur="{dur}s" repeatCount="indefinite" calcMode="linear"/></rect></clipPath>'
            f'<text x="60" y="200" clip-path="url(#rc{i})" font-family="{SANS}" font-size="30" font-weight="600" fill="{t["text2"]}">{r}</text>'
            f'<rect y="174" width="3" height="32" rx="1.5" fill="{t["acc"]}" x="60" opacity="{v[0]}">'
            f'<animate attributeName="x" values="{";".join(str(60 + int(x * w) + 6) for x in v)}" keyTimes="{kts}" dur="{dur}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="{";".join("1" if x else "0" for x in v)}" keyTimes="{kts}" dur="{dur}s" repeatCount="indefinite" calcMode="discrete"/></rect>'
        )

    # orbiting chips (right side)
    cx, cy = 960, 160

    def ring(rx, ry, chips, period, reverse=False, tag=""):
        path = f"M {cx-rx},{cy} a {rx},{ry} 0 1,{0 if reverse else 1} {2*rx},0 a {rx},{ry} 0 1,{0 if reverse else 1} {-2*rx},0"
        out = [f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{t["acc"]}" stroke-opacity="0.28" stroke-dasharray="4 6"/>']
        for k, name in enumerate(chips):
            w = 14 + len(name) * 8.2
            begin = -period * k / len(chips)
            out.append(
                f'<g><g transform="translate({-w/2:.1f},-14)">'
                f'<rect width="{w:.1f}" height="28" rx="14" fill="{t["chip"]}" stroke="{t["border"]}"/>'
                f'<text x="{w/2:.1f}" y="19" text-anchor="middle" font-family="{SANS}" font-size="13" font-weight="600" fill="{t["chipText"]}">{name}</text></g>'
                f'<animateMotion dur="{period}s" begin="{begin:.2f}s" repeatCount="indefinite" path="{path}"/></g>'
            )
        return "".join(out)

    orbit = globe(t, 965, 158, 108, ["Flutter", "Dart", "Firebase", "BLoC", "Kotlin", "Swift", "WebSockets", "REST"])

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Pavithran M, Senior Flutter Developer">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t["bg1"]}"/><stop offset="1" stop-color="{t["bg2"]}"/></linearGradient>
  <linearGradient id="nameG" x1="0" y1="0" x2="1" y2="0" spreadMethod="repeat">
    <stop offset="0" stop-color="{t["acc"]}"/><stop offset="0.5" stop-color="{t["acc2"]}"/><stop offset="1" stop-color="{t["acc"]}"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="-1 0;1 0" dur="5s" repeatCount="indefinite"/>
  </linearGradient>
  <radialGradient id="globeGlow"><stop offset="0" stop-color="{t["acc2"]}" stop-opacity="0.22"/><stop offset="0.7" stop-color="{t["acc"]}" stop-opacity="0.08"/><stop offset="1" stop-color="{t["acc"]}" stop-opacity="0"/></radialGradient>
  <radialGradient id="coreG"><stop offset="0" stop-color="{t["acc2"]}"/><stop offset="1" stop-color="{t["acc"]}"/></radialGradient>
  <radialGradient id="glow" cx="0.8" cy="0.5" r="0.5"><stop offset="0" stop-color="{t["acc"]}" stop-opacity="0.22"/><stop offset="1" stop-color="{t["acc"]}" stop-opacity="0"/></radialGradient>
  {"".join(role_svg[i].split("</clipPath>")[0] + "</clipPath>" for i in range(n))}
</defs>
<rect width="{W}" height="{H}" rx="22" fill="url(#bg)"/>
<rect width="{W}" height="{H}" rx="22" fill="url(#glow)"/>
{"".join(lines)}{"".join(dots)}
<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur="0.8s" fill="freeze"/>
  <text x="60" y="92" font-family="{SANS}" font-size="26" font-weight="500" fill="{t["text2"]}">Hi there, I'm <tspan>👋</tspan></text>
</g>
<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="0.3s" dur="0.9s" fill="freeze"/>
  <animateTransform attributeName="transform" type="translate" from="0 18" to="0 0" begin="0.3s" dur="0.9s" fill="freeze"/>
  <text x="58" y="150" font-family="{SANS}" font-size="60" font-weight="800" fill="url(#nameG)" letter-spacing="-1">Pavithran M</text>
</g>
{"".join(r.split("</clipPath>")[1] for r in role_svg)}
<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="0.9s" dur="0.8s" fill="freeze"/>
  <text x="60" y="262" font-family="{SANS}" font-size="17" fill="{t["muted"]}">5.5+ years  ·  10+ apps on Play Store &amp; App Store  ·  60K+ downloads  ·  Hyderabad, India</text>
</g>
{orbit}
</svg>'''


# ---------------------------------------------------------------- code editor
def code_card(t):
    W, H = 560, 380
    L = [
        [("kw", "class "), ("ty", "Pavithran "), ("kw", "extends "), ("ty", "Developer "), ("pn", "{")],
        [("pn", "  "), ("kw", "final "), ("id", "role "), ("pn", "= "), ("st", "'Senior Flutter Dev'"), ("pn", ";")],
        [("pn", "  "), ("kw", "final "), ("id", "experience "), ("pn", "= "), ("nu", "5.5"), ("pn", ";  "), ("cm", "// years")],
        [("pn", "  "), ("kw", "final "), ("id", "platforms "), ("pn", "= ["), ("st", "'Android'"), ("pn", ", "), ("st", "'iOS'"), ("pn", "];")],
        [("pn", "  "), ("kw", "final "), ("id", "domains "), ("pn", "= ["), ("st", "'FinTech'"), ("pn", ", "), ("st", "'AI'"), ("pn", ", "), ("st", "'POS'"), ("pn", "];")],
        [("pn", "  "), ("kw", "final "), ("id", "stack "), ("pn", "= ["), ("st", "'BLoC'"), ("pn", ", "), ("st", "'Firebase'"), ("pn", ", "), ("st", "'WebSockets'"), ("pn", "];")],
        [],
        [("pn", "  "), ("an", "@override")],
        [("pn", "  "), ("ty", "Widget "), ("fn", "build"), ("pn", "(context) => "), ("ty", "App"), ("pn", "(")],
        [("pn", "    "), ("id", "quality"), ("pn", ": "), ("ty", "Quality"), ("pn", "."), ("id", "production"), ("pn", ",")],
        [("pn", "  );")],
        [("pn", "}")],
    ]
    color = {"id": t["text"], **{k: t[k] for k in ("kw", "ty", "st", "nu", "cm", "fn", "an", "pn")}}
    dur, n = 12, len(L)
    y0, lh, x0 = 78, 21, 58
    rows = []
    for i, toks in enumerate(L):
        y = y0 + i * lh
        start = 0.02 + i * 0.042
        end = start + 0.035
        kt = f"0;{start:.3f};{end:.3f};0.93;0.97;1"
        rows.append(f'<text x="22" y="{y}" font-family="{MONO}" font-size="12.5" fill="{t["muted"]}" text-anchor="start" opacity="0.6">{i+1:>2}</text>')
        if not toks:
            continue
        spans = "".join(f'<tspan fill="{color[k]}">{esc(s)}</tspan>' for k, s in toks)
        rows.append(
            f'<clipPath id="cl{i}"><rect x="{x0}" y="{y-15}" height="20" width="0">'
            f'<animate attributeName="width" values="0;0;480;480;0;0" keyTimes="{kt}" dur="{dur}s" repeatCount="indefinite"/></rect></clipPath>'
            f'<text x="{x0}" y="{y}" clip-path="url(#cl{i})" font-family="{MONO}" font-size="13.5" xml:space="preserve">{spans}</text>'
        )
    # blinking caret that walks down the lines
    cy_vals = ";".join(str(y0 + i * lh - 13) for i in range(n))
    cy_kts = ";".join(["0"] + [f"{0.02 + i * 0.042:.3f}" for i in range(1, n)])
    caret = (f'<rect x="{x0 - 10}" width="3" height="16" fill="{t["acc"]}" y="{y0-13}">'
             f'<animate attributeName="y" values="{cy_vals}" keyTimes="{cy_kts}" dur="{dur}s" repeatCount="indefinite" calcMode="discrete"/>'
             f'<animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>')
    ty = y0 + n * lh + 22
    term = f'''
<rect x="16" y="{ty-24}" width="{W-32}" height="70" rx="10" fill="{t["card2"]}" stroke="{t["border"]}"/>
<text x="32" y="{ty}" font-family="{MONO}" font-size="13" fill="{t["muted"]}">$ flutter run --release</text>
<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;0.55;0.58;0.93;0.97;1" dur="{dur}s" repeatCount="indefinite"/>
  <rect x="32" y="{ty+10}" width="0" height="6" rx="3" fill="{t["acc"]}"><animate attributeName="width" values="0;0;{W-64};{W-64};0" keyTimes="0;0.56;0.68;0.97;1" dur="{dur}s" repeatCount="indefinite"/></rect>
</g>
<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;0.69;0.72;0.93;0.97;1" dur="{dur}s" repeatCount="indefinite"/>
  <text x="32" y="{ty+34}" font-family="{MONO}" font-size="13" fill="{t["ok"]}">✓ Shipped 10+ apps  ·  60K+ downloads  ·  4.6★</text>
</g>'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Animated Dart code describing Pavithran">
<defs><filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#000" flood-opacity="0.18"/></filter></defs>
<rect x="8" y="6" width="{W-16}" height="{H-16}" rx="16" fill="{t["card"]}" stroke="{t["border"]}" filter="url(#sh)"/>
<circle cx="32" cy="30" r="6" fill="#ff5f57"/><circle cx="52" cy="30" r="6" fill="#febc2e"/><circle cx="72" cy="30" r="6" fill="#28c840"/>
<rect x="96" y="18" width="130" height="24" rx="7" fill="{t["card2"]}"/>
<text x="110" y="35" font-family="{MONO}" font-size="12" fill="{t["text2"]}">pavithran.dart</text>
<line x1="8" y1="52" x2="{W-8}" y2="52" stroke="{t["border"]}"/>
{"".join(rows)}
{caret}
{term}
</svg>'''


# ---------------------------------------------------------------- stats tiles
def stats(t):
    W, H = 1200, 150
    items = [("5.5+", "Years of experience", 0.75), ("10+", "Apps published", 0.85), ("60K+", "App downloads", 0.95), ("5,000+", "Live stocks streamed", 0.9)]
    tw, gap = 270, 20
    out = []
    for i, (v, label, frac) in enumerate(items):
        x = i * (tw + gap) + 10
        b = 0.15 + i * 0.18
        out.append(f'''<g opacity="0" transform="translate({x},20)">
  <animate attributeName="opacity" from="0" to="1" begin="{b:.2f}s" dur="0.6s" fill="freeze"/>
  <animateTransform attributeName="transform" type="translate" from="{x} 44" to="{x} 20" begin="{b:.2f}s" dur="0.6s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.22 1 0.36 1"/>
  <rect width="{tw}" height="110" rx="16" fill="{t["card"]}" stroke="{t["border"]}"/>
  <text x="22" y="52" font-family="{SANS}" font-size="34" font-weight="800" fill="url(#sg)">{v}</text>
  <text x="22" y="78" font-family="{SANS}" font-size="14" fill="{t["text2"]}">{label}</text>
  <rect x="22" y="90" width="{tw-44}" height="5" rx="2.5" fill="{t["card2"]}"/>
  <rect x="22" y="90" width="0" height="5" rx="2.5" fill="url(#sg)"><animate attributeName="width" from="0" to="{(tw-44)*frac:.0f}" begin="{b+0.3:.2f}s" dur="1.2s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.22 1 0.36 1"/></rect>
</g>''')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="5.5+ years, 10+ apps, 60K+ downloads, 5,000+ live stocks">
<defs><linearGradient id="sg" x1="0" x2="1"><stop offset="0" stop-color="{t["acc"]}"/><stop offset="1" stop-color="{t["acc2"]}"/></linearGradient></defs>
{"".join(out)}
</svg>'''


# ---------------------------------------------------------------- experience timeline
def timeline(t):
    W, H = 1200, 210
    y = 70
    nodes = [
        (200, "06/2021", "Mobile Application Developer", "Wethink · Bengaluru", "Metal Pe · On Road · Lavendel"),
        (600, "12/2023", "Senior Flutter Developer", "9X Technology · Hyderabad", "9x Trader · AI GPT suite · Restaurant POS"),
        (1000, "Now", "Building what's next", "Open to new challenges", "FinTech · AI · Real-time apps"),
    ]
    out = [
        f'<line x1="200" y1="{y}" x2="1000" y2="{y}" stroke="{t["border"]}" stroke-width="4" stroke-linecap="round"/>',
        f'<line x1="200" y1="{y}" x2="1000" y2="{y}" stroke="url(#tg)" stroke-width="4" stroke-linecap="round" stroke-dasharray="800" stroke-dashoffset="800">'
        f'<animate attributeName="stroke-dashoffset" from="800" to="0" dur="2.4s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.65 0 0.35 1"/></line>',
    ]
    for k, (x, when, role, org, work) in enumerate(nodes):
        b = 0.2 + k * 1.0
        last = k == len(nodes) - 1
        out.append(f'''<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{b:.1f}s" dur="0.5s" fill="freeze"/>
  <circle cx="{x}" cy="{y}" r="11" fill="{t["card"]}" stroke="{t["acc"]}" stroke-width="4"/>
  <circle cx="{x}" cy="{y}" r="4" fill="{t["acc2"]}"/>
  {f'<circle cx="{x}" cy="{y}" r="11" fill="none" stroke="{t["acc"]}" stroke-width="2"><animate attributeName="r" values="11;26" dur="1.8s" repeatCount="indefinite"/><animate attributeName="opacity" values="0.8;0" dur="1.8s" repeatCount="indefinite"/></circle>' if last else ''}
  <rect x="{x-46}" y="{y-52}" width="92" height="26" rx="13" fill="{t["card2"]}" stroke="{t["border"]}"/>
  <text x="{x}" y="{y-34}" text-anchor="middle" font-family="{SANS}" font-size="13" font-weight="700" fill="{t["acc"]}">{when}</text>
  <text x="{x}" y="{y+44}" text-anchor="middle" font-family="{SANS}" font-size="22" font-weight="700" fill="{t["text"]}">{esc(role)}</text>
  <text x="{x}" y="{y+70}" text-anchor="middle" font-family="{SANS}" font-size="17" fill="{t["text2"]}">{esc(org)}</text>
  <text x="{x}" y="{y+94}" text-anchor="middle" font-family="{SANS}" font-size="15" fill="{t["muted"]}">{esc(work)}</text>
</g>''')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Experience: Wethink 2021, 9X Technology 2023 to now">
<defs><linearGradient id="tg" x1="0" x2="1"><stop offset="0" stop-color="{t["acc"]}"/><stop offset="1" stop-color="{t["acc2"]}"/></linearGradient></defs>
{"".join(out)}
</svg>'''


# ---------------------------------------------------------------- footer wave
def footer(t):
    W, H = 1200, 150

    def wave(amp, length, y):
        d = f"M0 {y}"
        x = 0
        while x < W * 2 + length:
            d += f" q {length/4} {-amp} {length/2} 0 t {length/2} 0"
            x += length
        return d + f" V {H} H 0 Z"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Thanks for visiting">
<defs><linearGradient id="fg" x1="0" x2="1"><stop offset="0" stop-color="{t["acc"]}"/><stop offset="1" stop-color="{t["acc2"]}"/></linearGradient>
<clipPath id="fc"><rect width="{W}" height="{H}" rx="22"/></clipPath></defs>
<g clip-path="url(#fc)">
  <path d="{wave(14, 300, 70)}" fill="url(#fg)" opacity="0.35"><animateTransform attributeName="transform" type="translate" from="0 0" to="-600 0" dur="9s" repeatCount="indefinite"/></path>
  <path d="{wave(18, 400, 85)}" fill="url(#fg)" opacity="0.6"><animateTransform attributeName="transform" type="translate" from="-800 0" to="0 0" dur="12s" repeatCount="indefinite"/></path>
  <path d="{wave(10, 240, 100)}" fill="url(#fg)"><animateTransform attributeName="transform" type="translate" from="0 0" to="-480 0" dur="7s" repeatCount="indefinite"/></path>
</g>
<text x="600" y="134" text-anchor="middle" font-family="{SANS}" font-size="18" font-weight="700" fill="#ffffff">Thanks for visiting  ·  pavithranm.web.app</text>
</svg>'''


for name, fn in [("banner", banner), ("code", code_card), ("stats", stats), ("timeline", timeline), ("footer", footer)]:
    for theme, t in THEMES.items():
        (OUT / f"{name}-{theme}.svg").write_text(fn(t), encoding="utf-8")
print("wrote", sorted(p.name for p in OUT.glob("*.svg")))
