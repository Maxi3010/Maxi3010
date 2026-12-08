"""Turn a photo into the ASCII portrait for the hero card.

python scripts/make_ascii_portrait.py path/to/photo.jpg

Writes data/portrait.txt. The hero card picks it up on the next render;
without it, the card shows an MK monogram. Needs Pillow (pip install pillow).
A tightly cropped, evenly lit head-and-shoulders photo works best.
"""

import pathlib
import sys

from PIL import Image, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAMP = " .:-=+*#%@"  # light to dark: dark pixels get dense characters
COLS, ROWS = 44, 30  # fits the 212 x 240 portrait box


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: make_ascii_portrait.py <photo>")
    img = Image.open(sys.argv[1]).convert("L")
    img = ImageOps.autocontrast(ImageOps.fit(img, (COLS, ROWS * 2)), cutoff=2)
    img = img.resize((COLS, ROWS))
    rows = []
    for y in range(ROWS):
        row = ""
        for x in range(COLS):
            v = img.getpixel((x, y))
            row += RAMP[(255 - v) * (len(RAMP) - 1) // 255]
        rows.append(row.rstrip())
    out = ROOT / "data" / "portrait.txt"
    out.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)} ({ROWS} rows)")


if __name__ == "__main__":
    main()
