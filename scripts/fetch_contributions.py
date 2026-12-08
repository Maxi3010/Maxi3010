"""Scrape the public contribution calendar into data/contributions.json.

Runs in the daily GitHub Action. No token needed: it reads the same
HTML that the profile page loads for the contribution graph.
"""

import datetime as dt
import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "data" / "cards.json").read_text(encoding="utf-8"))
OUT = ROOT / "data" / "contributions.json"

TD_RE = re.compile(r"<td\b[^>]*\bdata-date=[^>]*>", re.S)
ATTR_RE = re.compile(r'([\w-]+)="([^"]*)"')
TIP_RE = re.compile(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>(.*?)</tool-tip>', re.S)


def fetch(user: str) -> str:
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": "readme-cards", "Accept": "text/html"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def parse(html: str) -> list[dict]:
    tips = {}
    for cell_id, text in TIP_RE.findall(html):
        text = re.sub(r"<[^>]+>", "", text).strip()
        m = re.match(r"([\d,]+)\s+contribution", text)
        tips[cell_id] = int(m.group(1).replace(",", "")) if m else 0

    days = []
    for tag in TD_RE.findall(html):
        attrs = dict(ATTR_RE.findall(tag))
        date = attrs.get("data-date")
        if not date:
            continue
        days.append(
            {
                "date": date,
                "level": int(attrs.get("data-level", "0")),
                "count": tips.get(attrs.get("id", ""), 0),
            }
        )
    days.sort(key=lambda d: d["date"])
    return days


def main() -> int:
    days = parse(fetch(CONFIG["user"]))
    if len(days) < 300:
        print(f"Only {len(days)} days parsed, keeping the old file.", file=sys.stderr)
        return 1
    OUT.write_text(
        json.dumps(
            {
                "user": CONFIG["user"],
                "fetched": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "days": days,
            },
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Saved {len(days)} days, {sum(d['count'] for d in days)} contributions.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
