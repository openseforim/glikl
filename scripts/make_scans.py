"""Page images for the scan panel: docs/scans/<stem>.jpg (900 px wide, greyscale). A stem is the printed page
(p001 = p. 1); the archive.org scan runs backwards, so the source is PDF page 479 - N, read from the page images
that were made for the Kaggle OCR run (config.PAGES_DIR).
    py -3.13 -I scripts/make_scans.py p001 p002 ...   (existing files are kept)"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import config  # noqa: E402

OUT = ROOT / "docs" / "scans"
OUT.mkdir(parents=True, exist_ok=True)
for stem in sys.argv[1:]:
    out = OUT / f"{stem}.jpg"
    if out.exists():
        continue
    src = config.PAGES_DIR / f"p{config.pdf_page(stem):03d}.png"
    im = Image.open(src).convert("L")
    if im.width > 900:
        im = im.resize((900, round(im.height * 900 / im.width)), Image.LANCZOS)
    im.save(out, quality=70, optimize=True, progressive=True)
    print(out.name, "<-", src.name, im.size, f"{out.stat().st_size // 1024} KB")
