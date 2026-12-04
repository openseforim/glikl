"""Cut out of the IA scan the lines that Argon changed (proof_argon.py), for a human check.

  py -3.13 scripts/review_crops.py 23 74   -> data/proof/review/pNNN.png (one image per page) + review.txt

Lines are found by the ink of each pixel row (no stored line positions): bands of dark rows, small bands (dots,
accents) joined to the nearest line; the page number (a narrow band at the top) is dropped. If the number of bands
does not match the number of OCR lines, the page is reported and its whole body is shown in strips instead.
For each changed line the image holds the line in two halves (right half above left half), at full scan resolution,
one changed line after another in the order of review.txt."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageOps

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from proof_argon import ocr_lines  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / "data" / "proof"
OUT = PROOF / "review"


def bands(im):
    """Line bands (top, bottom, left, right) of a grayscale page."""
    w, h = im.size
    px = im.load()
    rows = []
    x0, x1 = int(w * 0.04), int(w * 0.96)      # the middle only: scan edges and margin marks have ink in every row
    for y in range(h):
        n = sum(1 for x in range(x0, x1, 2) if px[x, y] < 128)
        rows.append(n)
    found, y = [], 0
    thr = max(3, (x1 - x0) // 2 // 150)
    while y < h:
        if rows[y] > thr:
            t = y
            while y < h and rows[y] > thr:
                y += 1
            found.append([t, y])
        y += 1
    if not found:
        return []
    hs = sorted(b - t for t, b in found)
    med = hs[len(hs) // 2]
    split = []
    for t, b in found:          # lines that touch (descenders on ascenders) make one tall band: cut it evenly
        k = round((b - t) / med) if b - t > med * 1.5 else 1
        split += [[t + (b - t) * j // k, t + (b - t) * (j + 1) // k] for j in range(k)]
    out = []
    for t, b in split:          # join small bands (dots, accents, dashes of letters) to the line nearest them
        if b - t < med * 0.45 and out and t - out[-1][1] < med * 0.6:
            out[-1][1] = b
        elif b - t < med * 0.45:
            out.append([t, b, "small"])
        else:
            out.append([t, b])
    res = []
    for band in out:
        t, b = band[0], band[1]
        cols = [x for x in range(0, w, 4) if any(px[x, yy] < 128 for yy in range(t, b, 3))]
        res.append((t, b, cols[0] if cols else 0, cols[-1] if cols else w, len(band) == 3))
    return res


def body_lines(page):
    src = config.PAGES_DIR / f"p{config.pdf_page(f'p{page:03d}'):03d}.png"
    im = ImageOps.grayscale(Image.open(src))
    box = ImageOps.invert(im).point(lambda v: 255 if v > 60 else 0).getbbox()
    im = im.crop(box)
    bs = [b for b in bands(im) if not b[4]]
    full = max(b[3] - b[2] for b in bs)
    if bs and bs[0][3] - bs[0][2] < 0.25 * full:     # page number
        bs = bs[1:]
    return im, bs


def crop_line(im, band, pad):
    t, b = band[0], band[1]
    h = b - t
    line = im.crop((0, max(0, t - int(h * pad)), im.width, min(im.height, b + int(h * pad))))
    half = line.width // 2
    right, left = line.crop((half - 40, 0, line.width, line.height)), line.crop((0, 0, half + 40, line.height))
    return [right, left]


def main():
    nums = [int(a) for a in sys.argv[1:] if a.isdigit()]
    only = {x for a in sys.argv[1:] if a.startswith("--lines=") for x in a[8:].split(",")}
    pages = range(nums[0], (nums[1] if len(nums) > 1 else nums[0]) + 1)
    OUT.mkdir(parents=True, exist_ok=True)
    report = []
    for page in pages:
        f = PROOF / "argon" / f"p{page:03d}.json"
        if not f.exists():
            report.append(f"p{page}: no Argon answer")
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        ocr = ocr_lines(page)
        changed = sorted({int(c["line"]) for c in d.get("corrections", []) if 0 < int(c.get("line", 0)) <= len(ocr)})
        if only:        # --lines=51:1,54:1 limits the crops to those lines
            changed = [ln for ln in changed if f"{page}:{ln}" in only]
        added = d.get("missing_lines", [])
        if not changed and not added:
            report.append(f"p{page}: no changes")
            continue
        im, bs = body_lines(page)
        n_body = len(ocr)
        note = ""
        if len(bs) < n_body:
            note = f" (found {len(bs)} line bands for {n_body} OCR lines: positions may be off)"
        pieces = []
        targets = changed + [min(int(m.get("after", 0)) + 1, n_body) for m in added]
        for ln in targets:
            i = min(ln - 1, len(bs) - 1)
            pieces += crop_line(im, (bs[max(i - 1, 0)][0], bs[min(i + 1, len(bs) - 1)][1]), 0.1)
        wd = max(p.width for p in pieces)
        sheet = Image.new("L", (wd, sum(p.height + 12 for p in pieces)), 255)
        y = 0
        for k, p in enumerate(pieces):
            sheet.paste(p, (wd - p.width if k % 2 == 0 else 0, y))
            y += p.height + 12
            if k % 2 == 1:
                for x in range(0, wd, 6):
                    sheet.putpixel((x, y - 6), 0)
        sheet.save(OUT / f"p{page:03d}.png")
        report.append(f"p{page}: lines {targets}{note} -> {OUT / f'p{page:03d}.png'}")
    (OUT / "review.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    main()
