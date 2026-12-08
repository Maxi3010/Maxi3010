"""Render the animated SVG cards for the profile README.

Reads data/cards.json (texts, tiles, repos) and data/contributions.json
(filled daily by fetch_contributions.py) and writes everything into cards/.

The cards are shown through <img>, so they can only use an inline <style>
block with CSS keyframes and fonts embedded as base64 data URIs. Every
animation is switched off under prefers-reduced-motion.

STATIC=1 python scripts/render_readme_cards.py  -> final frame, no animation
"""

import base64
import datetime as dt
import html
import json
import os
import pathlib
import textwrap

ROOT = pathlib.Path(__file__).resolve().parent.parent
CARDS = ROOT / "cards"
STATIC = os.environ.get("STATIC") == "1"

CFG = json.loads((ROOT / "data" / "cards.json").read_text(encoding="utf-8"))

INK = "#e6edf3"
MUTED = "#8fa0b2"
CYAN = "#3fd3e8"
PANEL = "#0b0f14"
LINE = "#1f2937"
GRAPH = ["#161b22", "#0e4a55", "#13788a", "#22a9bf", "#3fd3e8"]

FONTS = {
    "bebas": ("Bebas Neue", 400, "bebas-neue-400.woff"),
    "inter": ("Inter", 400, "inter-400.woff"),
    "inter6": ("Inter", 600, "inter-600.woff"),
    "mono": ("JetBrains Mono", 400, "jetbrains-mono-400.woff"),
}

KEYFRAMES = """
@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes pop{from{opacity:0;transform:scale(.2)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleY(0)}to{transform:none}}
@keyframes curtain-top{from{transform:translateY(134px)}to{transform:none}}
@keyframes curtain-bottom{from{transform:translateY(-134px)}to{transform:none}}
@keyframes swing{0%{opacity:0;transform:translateY(60px) rotate(-7deg)}65%{opacity:1;transform:translateY(-6px) rotate(1.5deg)}100%{opacity:1;transform:none}}
@keyframes shine{0%{opacity:1;transform:translateX(-420px)}35%,100%{opacity:1;transform:translateX(980px)}}
@keyframes nudge{0%,100%{transform:none}50%{transform:translateX(4px)}}
@keyframes ring{0%{opacity:.7;transform:scale(.4)}100%{opacity:0;transform:scale(2.6)}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
"""

BASE_CSS = """
*{transform-box:fill-box}
.a{animation-fill-mode:both;animation-timing-function:cubic-bezier(.2,.7,.2,1)}
@media (prefers-reduced-motion: reduce){*{animation:none!important}}
"""


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def font_css(keys) -> str:
    rules = []
    for key in keys:
        family, weight, file = FONTS[key]
        b64 = base64.b64encode((ROOT / "fonts" / file).read_bytes()).decode()
        rules.append(
            f"@font-face{{font-family:'{family}';font-weight:{weight};"
            f"src:url(data:font/woff;base64,{b64}) format('woff')}}"
        )
    return "".join(rules)


def anim(name: str, dur: float, delay: float, extra: str = "") -> str:
    """Inline animation style. Empty in STATIC mode, so the final frame shows."""
    if STATIC:
        return ""
    timing = extra or "cubic-bezier(.2,.7,.2,1)"
    return f'style="animation:{name} {dur}s {delay:.3f}s both {timing}"'


def svg(name: str, w: int, h: int, label: str, fonts, body: str, css: str = "") -> None:
    animations = "" if STATIC else KEYFRAMES
    out = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">
<title>{esc(label)}</title>
<style>{font_css(fonts)}{BASE_CSS}{animations}
.bebas{{font-family:'Bebas Neue',Impact,sans-serif}}
.inter{{font-family:Inter,'Segoe UI',Helvetica,Arial,sans-serif}}
.mono{{font-family:'JetBrains Mono',Consolas,monospace}}
{css}</style>
{body}
</svg>
"""
    (CARDS / name).write_text(out, encoding="utf-8")


def wrap(text: str, width: int, max_lines: int) -> list[str]:
    lines = textwrap.wrap(text, width)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,;: ") + "…"
    return lines


# ---------------------------------------------------------------- data

def load_days() -> list[dict]:
    path = ROOT / "data" / "contributions.json"
    if not path.exists():
        raise SystemExit("data/contributions.json missing: run scripts/fetch_contributions.py first")
    days = json.loads(path.read_text(encoding="utf-8"))["days"]
    return [d | {"d": dt.date.fromisoformat(d["date"])} for d in days]


def stats(days: list[dict]) -> dict:
    total = sum(d["count"] for d in days)
    active = sum(1 for d in days if d["count"] > 0)
    busiest = max(days, key=lambda d: d["count"])

    longest = run = 0
    for d in days:
        run = run + 1 if d["count"] > 0 else 0
        longest = max(longest, run)

    current = 0
    for d in reversed(days):
        if d["count"] > 0:
            current += 1
        elif d is days[-1]:
            continue  # today can still be empty
        else:
            break

    last = days[-1]["d"]
    months = []
    y, m = last.year, last.month
    for _ in range(12):
        months.append((y, m))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    months.reverse()
    per_month = [
        (dt.date(y, m, 1).strftime("%b"), sum(d["count"] for d in days if (d["d"].year, d["d"].month) == (y, m)))
        for y, m in months
    ]
    return {
        "total": total,
        "active": active,
        "busiest": busiest,
        "longest": longest,
        "current": current,
        "months": per_month,
        "days": len(days),
    }


# ---------------------------------------------------------------- portrait

MONOGRAM = {
    "M": ["1000001", "1100011", "1010101", "1001001", "1000001", "1000001", "1000001"],
    "K": ["1000011", "1000110", "1001100", "1111000", "1001100", "1000110", "1000011"],
}


def portrait_rows() -> list[str]:
    """data/portrait.txt if it exists (see make_ascii_portrait.py), else an MK monogram."""
    path = ROOT / "data" / "portrait.txt"
    if path.exists():
        rows = path.read_text(encoding="utf-8").rstrip("\n").split("\n")
        if rows:
            return rows
    rows = []
    for r in range(7):
        line = ""
        for ch in "MK":
            for bit in MONOGRAM[ch][r]:
                line += "##" if bit == "1" else " ."
            line += "   "
        rows.append(line.rstrip())
        rows.append(line.rstrip())
    return rows


# ---------------------------------------------------------------- cards

def hero(s: dict) -> None:
    w, h = 840, 300
    rows = portrait_rows()
    box_w, box_h = 212, 240
    cols = max(len(r) for r in rows)
    size = min(box_h / (len(rows) * 1.12), box_w / (cols * 0.6), 11)
    line_h = size * 1.12
    px = w - 28 - box_w
    py = (h - len(rows) * line_h) / 2 + size
    ascii_rows = "".join(
        f'<text x="{px}" y="{py + i * line_h:.1f}" class="mono a" font-size="{size:.2f}" fill="{MUTED}" '
        f'xml:space="preserve" {anim("fade", .25, 0.9 + i * 0.018)}>{esc(row)}</text>'
        for i, row in enumerate(rows)
    )
    year = dt.date.today().year
    body = f"""
<defs>
  <clipPath id="frame"><rect width="{w}" height="{h}" rx="12"/></clipPath>
  <clipPath id="title2"><text x="36" y="182" class="bebas" font-size="64" letter-spacing="1">ONE PERSON.</text></clipPath>
  <linearGradient id="gl" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>
<g clip-path="url(#frame)">
  <rect width="{w}" height="{h}" fill="#07090c"/>
  <text x="36" y="58" class="mono a" font-size="12" letter-spacing="3" fill="{MUTED}" {anim("fade", .8, .7)}>NOW PLAYING · SEASON {year}</text>
  <text x="36" y="124" class="bebas a" font-size="64" letter-spacing="1" fill="{INK}" {anim("rise", .9, .9)}>THREE SIDES.</text>
  <g class="a" {anim("rise", .9, 1.15)}>
    <text x="36" y="182" class="bebas" font-size="64" letter-spacing="1" fill="{CYAN}">ONE PERSON.</text>
    <g clip-path="url(#title2)"><rect class="a" x="0" y="120" width="140" height="70" fill="url(#gl)" opacity="0" {anim("shine", 4.5, 2.4, "infinite linear")}/></g>
  </g>
  <text x="36" y="218" class="inter a" font-size="22" font-weight="600" fill="{INK}" {anim("rise", .8, 1.4)}>{esc(CFG["name"])}</text>
  <text x="36" y="242" class="inter a" font-size="14" fill="{MUTED}" {anim("rise", .8, 1.55)}>{esc(CFG["subtitle"])}</text>
  <g class="a" {anim("fade", .8, 1.7)}>
    <circle class="a" cx="41" cy="261" r="4" fill="{CYAN}" {anim("pulse", 2, 2.4, "infinite")}/>
    <text x="52" y="265" class="inter" font-size="13" fill="{MUTED}">{esc(CFG["location"])}</text>
  </g>
  <rect x="{px - 10}" y="30" width="{box_w + 20}" height="{box_h}" rx="6" fill="#0d131b" class="a" {anim("fade", .6, .8)}/>
  {ascii_rows}
  <rect class="a" x="0" y="-134" width="{w}" height="150" fill="#000" {anim("curtain-top", 1, .1)}/>
  <rect class="a" x="0" y="{h - 16}" width="{w}" height="150" fill="#000" {anim("curtain-bottom", 1, .1)}/>
</g>"""
    svg("hero.svg", w, h, f"{CFG['name']}: three sides, one person", ["bebas", "inter", "inter6", "mono"], body)


def graph(days: list[dict], s: dict) -> None:
    w, h = 840, 176
    first = days[0]["d"]
    offset = (first.weekday() + 1) % 7  # GitHub weeks start on Sunday
    cell, gap = 11, 3
    cols = (len(days) + offset + 6) // 7
    gx = (w - (cols * (cell + gap) - gap)) / 2
    gy = 62
    squares, labels, seen = [], [], set()
    for i, d in enumerate(days):
        col, row = divmod(i + offset, 7)
        x, y = gx + col * (cell + gap), gy + row * (cell + gap)
        squares.append(
            f'<rect class="q a c{col}" x="{x:.0f}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{GRAPH[min(d["level"], 4)]}"/>'
        )
        key = (d["d"].year, d["d"].month)
        if d["d"].day <= 7 and key not in seen and col < cols - 2:
            seen.add(key)
            labels.append(f'<text x="{x:.0f}" y="{gy - 10}" class="mono" font-size="10" fill="{MUTED}">{d["d"].strftime("%b")}</text>')
    css = "" if STATIC else "".join(
        f".c{c}{{animation:pop .35s {1.6 + c * 0.022:.3f}s both cubic-bezier(.3,1.6,.5,1)}}" for c in range(cols)
    )
    body = f"""
<rect width="{w}" height="{h}" rx="12" fill="{PANEL}" stroke="{LINE}"/>
<text x="24" y="30" class="inter" font-size="13" fill="{MUTED}">Contributions in the last year</text>
<text x="{w - 24}" y="30" text-anchor="end" class="mono" font-size="13" fill="{INK}">{s["total"]:,} total</text>
{"".join(labels)}
{"".join(squares)}"""
    svg("graph.svg", w, h, f"{s['total']} contributions in the last year", ["inter", "mono"], body, css)


def months(s: dict) -> None:
    w, h = 840, 296
    data = s["months"]
    peak = max(c for _, c in data) or 1
    best = max(range(len(data)), key=lambda i: data[i][1])
    left, right, base, top = 24, 24, 176, 56
    slot = (w - left - right) / len(data)
    bar_w = slot - 14
    bars = []
    for i, (label, count) in enumerate(data):
        bh = max(3, (base - top) * count / peak)
        x = left + i * slot + 7
        color = CYAN if i == best else "#2a3644"
        bars.append(
            f'<rect class="a" x="{x:.1f}" y="{base - bh:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="3" fill="{color}" '
            f'style="transform-origin:bottom;{"" if STATIC else f"animation:grow .7s {2.4 + i * 0.06:.2f}s both cubic-bezier(.2,.8,.2,1)"}"/>'
            f'<text x="{x + bar_w / 2:.1f}" y="{base + 18}" text-anchor="middle" class="mono" font-size="11" fill="{MUTED}">{label}</text>'
        )
        if i == best:
            bars.append(
                f'<text class="mono a" x="{x + bar_w / 2:.1f}" y="{base - bh - 8:.1f}" text-anchor="middle" '
                f'font-size="13" fill="{CYAN}" {anim("pop", .4, 3.4)}>{count}</text>'
            )
    b = s["busiest"]
    tiles = [
        ("Longest streak", f'{s["longest"]} days'),
        ("Active days", f'{s["active"]} of {s["days"]}'),
        ("Busiest day", f'{b["d"].strftime("%d %b")} · {b["count"]}'),
    ]
    stat_w = (w - 48 - 24) / 3
    stat_svg = "".join(
        f'<g class="a" {anim("rise", .6, 3.0 + i * 0.12)}>'
        f'<rect x="{24 + i * (stat_w + 12):.1f}" y="212" width="{stat_w:.1f}" height="62" rx="8" fill="#111821"/>'
        f'<text x="{38 + i * (stat_w + 12):.1f}" y="234" class="inter" font-size="12" fill="{MUTED}">{esc(k)}</text>'
        f'<text x="{38 + i * (stat_w + 12):.1f}" y="262" class="bebas" font-size="26" fill="{INK}">{esc(v)}</text></g>'
        for i, (k, v) in enumerate(tiles)
    )
    body = f"""
<rect width="{w}" height="{h}" rx="12" fill="{PANEL}" stroke="{LINE}"/>
<text x="24" y="30" class="inter" font-size="13" fill="{MUTED}">Per month · best month in cyan</text>
<text x="{w - 24}" y="30" text-anchor="end" class="mono" font-size="13" fill="{INK}">current streak {s["current"]}d</text>
{"".join(bars)}
{stat_svg}"""
    svg("months.svg", w, h, "Contributions per month with streak stats", ["bebas", "inter", "mono"], body)


def tile(t: dict, index: int) -> None:
    w, h = 272, 210
    delay = 3.6 + index * 0.18
    lines = wrap(t["text"], 31, 3)
    text = "".join(
        f'<text x="18" y="{112 + i * 19}" class="inter" font-size="13" fill="{t["muted"]}">{esc(line)}</text>'
        for i, line in enumerate(lines)
    )
    body = f"""
<defs>
  <clipPath id="card"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="10"/></clipPath>
  <linearGradient id="gl" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".12"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>
<g class="a" style="transform-origin:50% 100%;{"" if STATIC else f"animation:swing .9s {delay:.2f}s both cubic-bezier(.3,1.3,.5,1)"}">
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="10" fill="{t["bg"]}" stroke="{t["border"]}"/>
  <g clip-path="url(#card)">
    <g transform="rotate(18)"><rect class="a" x="0" y="-60" width="90" height="320" fill="url(#gl)" opacity="0" {anim("shine", 5, delay + 1.4, "infinite linear")}/></g>
  </g>
  <circle class="a" cx="{w - 28}" cy="28" r="10" fill="none" stroke="{t["color"]}" stroke-width="1.5" style="transform-origin:center;{"" if STATIC else f"animation:ring 2.4s {delay + 1:.2f}s infinite both ease-out"}"/>
  <circle cx="{w - 28}" cy="28" r="4" fill="{t["color"]}"/>
  <text x="18" y="34" class="mono" font-size="11" letter-spacing="2" fill="{t["color"]}">{esc(t["label"])}</text>
  <text x="18" y="84" class="bebas" font-size="44" fill="{INK}">{esc(t["title"])}</text>
  {text}
  <text x="18" y="188" class="inter" font-size="13" fill="{t["color"]}">{esc(t["cta"])} <tspan class="a" {anim("nudge", 1.4, delay + 1, "infinite ease-in-out")}>→</tspan></text>
</g>"""
    svg(f'tile-{t["id"]}.svg', w, h, f'{t["title"].title()}: {t["text"]}', ["bebas", "inter", "mono"], body)


LANG_COLORS = {"Python": "#3572A5", "Markdown": "#8fa0b2", "ABAP": "#E8274B", "JavaScript": "#f1e05a"}


def repo(r: dict, index: int) -> None:
    w, h = 414, 112
    lines = wrap(r["desc"], 52, 2)
    desc = "".join(
        f'<text x="18" y="{66 + i * 19}" class="inter" font-size="13" fill="#b6c4d2">{esc(line)}</text>'
        for i, line in enumerate(lines)
    )
    body = f"""
<g class="a" {anim("rise", .7, 4.5 + index * 0.12)}>
  <rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="{PANEL}" stroke="{LINE}"/>
  <text x="18" y="34" class="mono" font-size="15" fill="{CYAN}">{esc(r["name"])}</text>
  <circle cx="{w - 18 - len(r["lang"]) * 7.2 - 12}" cy="30" r="5" fill="{LANG_COLORS.get(r["lang"], MUTED)}"/>
  <text x="{w - 18}" y="34" text-anchor="end" class="inter" font-size="12" fill="{MUTED}">{esc(r["lang"])}</text>
  {desc}
</g>"""
    svg(f'repo-{index + 1}.svg', w, h, f'{r["name"]}: {r["desc"]}', ["inter", "mono"], body)


def heading(name: str, text: str, delay: float) -> None:
    w, h = 840, 40
    body = f"""
<text class="mono a" x="2" y="26" font-size="12" letter-spacing="3" fill="{MUTED}" {anim("fade", .6, delay)}>{esc(text)}</text>
<rect class="a" x="2" y="34" width="36" height="2" fill="{CYAN}" {anim("fade", .6, delay + .2)}/>"""
    svg(name, w, h, text.title(), ["mono"], body)


def main() -> None:
    CARDS.mkdir(exist_ok=True)
    days = load_days()
    s = stats(days)
    hero(s)
    graph(days, s)
    months(s)
    for i, t in enumerate(CFG["tiles"]):
        tile(t, i)
    heading("heading-repos.svg", "CURRENTLY BUILDING", 4.3)
    for i, r in enumerate(CFG["repos"]):
        repo(r, i)
    print(f"Rendered cards: {s['total']} contributions, longest streak {s['longest']} days.")


if __name__ == "__main__":
    main()
