"""Turn a photo into the ASCII portrait for the hero card.

python scripts/make_ascii_portrait.py path/to/photo.png

Writes data/portrait.txt. The hero card picks it up on the next render;
without it, the card shows an MK monogram. Needs Pillow (pip install pillow).

The card is dark, so bright pixels get dense characters. Works best with a
head-and-shoulders crop whose background is transparent (cut it out first,
e.g. with rembg); transparent pixels become blank.
"""

import pathlib
import sys

from PIL import Image, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAMP = " .:-=+*#%@"  # dark to bright
COLS, ROWS = 60, 42  # fits the 212 x 240 portrait box


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: make_ascii_portrait.py <photo>")
    src = Image.open(sys.argv[1]).convert("RGBA")
    src = ImageOps.fit(src, (COLS * 4, ROWS * 8))  # one char is about twice as tall as wide
    alpha = src.getchannel("A")
    mask = alpha.point(lambda a: 255 if a > 128 else 0)
    gray = ImageOps.equalize(src.convert("L"), mask=mask)  # spreads the face's tones over the whole ramp
    gray, alpha = gray.resize((COLS, ROWS)), alpha.resize((COLS, ROWS))
    rows = []
    for y in range(ROWS):
        row = ""
        for x in range(COLS):
            if alpha.getpixel((x, y)) < 100:
                row += " "
            else:
                v = gray.getpixel((x, y))
                row += RAMP[max(1, v * (len(RAMP) - 1) // 255)]
        rows.append(row.rstrip())
    out = ROOT / "data" / "portrait.txt"
    out.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)} ({ROWS} rows)")


if __name__ == "__main__":
    main()
