"""Undo Argon's one-letter "corrections" of the print's own spelling (proof_argon.py), word by word.

  py -3.13 scripts/guard_proof.py 75 333   -> adds lines to data/proof/overrides.json, lists each decision

The check of Books 2-7 against the scan (04-Dec-2026) showed that where Argon adds, drops or swaps ONE letter in a word
that the OCR read cleanly, and the swap is not a pair this type confuses, Argon is nearly always wrong: it makes the
1690s spelling "correct" (החתנה -> החתונה, אלז -> אלזו, ווייס -> ווייש, גיבליבן -> גיבליבין); 2 right of about 25.
So for such a word the OCR word is kept. Argon's other changes stay: quote marks (זציל -> זצ"ל), footnote calls,
look-alike letters, and lines the OCR garbled (several letters wrong in a word)."""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from proof_argon import ocr_lines  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / "data" / "proof"
PAIRS = {frozenset(p) for p in ["גנ", "דר", "הח", "וז", "וי", "סם", "כב", "כמ", "ןז", "ךד", "ןו", "ןי", "ךר", "טמ",
                                "חת", "צע", "מם", "נן", "כך", "פף", "צץ"]}
HEB = re.compile(r"[א-ת]")
# lines where Argon's word stays after all (checked on the scan, or the OCR word is no word; brackets the OCR breaks)
FORCE_OCR = {"263:4": ("בפנקסי", "בפנסקי"), "265:2": ('בעו"ה', 'בעה"ב'), "317:18": ("תשובה", "השובה")}
ARGON_OK = {"217:11", "292:20", "179:22", "224:18", "247:2", "249:23", "267:8", "279:11", "281:11", "323:1"}
RAW = ROOT / "data" / "yi_raw"
FREQ = {}


def core(w):
    """The word's letters only (no calls, quote marks, punctuation or points)."""
    return "".join(HEB.findall(w))


def freq():
    if not FREQ:
        for f in RAW.glob("p[0-3][0-9][0-9].txt"):
            for w in f.read_text(encoding="utf-8").split():
                c = core(w)
                FREQ[c] = FREQ.get(c, 0) + 1
    return FREQ


def suspicious(o, a):
    """True if Argon's word a differs from the OCR word o by one letter added, dropped or swapped (not look-alike),
    the OCR word is a spelling found elsewhere in the book, and the OCR word is not a broken abbreviation."""
    co, ca = core(o), core(a)
    if co == ca or not co or not ca:
        return False
    if '"' in a and ('"' not in o or o.endswith('"') or '""' in o):    # זציל -> זצ"ל, ב" -> ב"י
        return False
    if re.search(r"\d\)", a) and not re.search(r"\d\)", o):            # a footnote call read as a letter: לוזי) -> לוז5)
        return False
    if "'" in a and "'" not in o:                                     # אוני -> אונ'
        return False
    one = False
    if abs(len(co) - len(ca)) == 1:
        s, l = (co, ca) if len(co) < len(ca) else (ca, co)
        one = any(l[:i] + l[i + 1:] == s for i in range(len(l)))
    elif len(co) == len(ca):
        diff = [(x, y) for x, y in zip(co, ca) if x != y]
        one = len(diff) == 1 and frozenset(diff[0]) not in PAIRS
    if not one:
        return False
    f = freq()
    return f.get(co, 0) >= 2 or f.get(ca, 0) < 3     # the OCR spelling occurs elsewhere, or Argon's word is rare too


def main():
    a, b = (int(x) for x in sys.argv[1:3])
    ov_file = PROOF / "overrides.json"
    ov = json.loads(ov_file.read_text(encoding="utf-8"))
    n_kept = 0
    for page in range(a, b + 1):
        d = json.loads((PROOF / "argon" / f"p{page:03d}.json").read_text(encoding="utf-8"))
        ocr = ocr_lines(page)
        for c in d.get("corrections", []):
            ln = int(c.get("line", 0))
            if not 0 < ln <= len(ocr) or str(ln) in ov.get(str(page), {}) or f"{page}:{ln}" in ARGON_OK:
                continue
            ow, aw = ocr[ln - 1].split(), (c.get("fixed") or "").split()
            if f"{page}:{ln}" in FORCE_OCR:     # seen on the scan: the print has the OCR's word
                argon_w, print_w = FORCE_OCR[f"{page}:{ln}"]
                ov.setdefault(str(page), {})[str(ln)] = " ".join(print_w if w == argon_w else w for w in aw)
                n_kept += 1
                print(f"{page}:{ln}  kept the OCR word (seen on the scan): {argon_w} -> {print_w}")
                continue
            if len(ow) != len(aw):
                continue
            if sum(core(o) != core(x) for o, x in zip(ow, aw)) > max(2, len(ow) // 3):
                continue        # a line the OCR garbled: Argon read it from the image
            out, kept = [], []
            for o, x in zip(ow, aw):
                if suspicious(o, x):
                    out.append(o)
                    kept.append(f"{x} -> {o}")
                else:
                    out.append(x)
            if kept:
                ov.setdefault(str(page), {})[str(ln)] = " ".join(out)
                n_kept += len(kept)
                print(f"{page}:{ln}  kept the OCR word: {'; '.join(kept)}")
    ov_file.write_text(json.dumps(ov, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{n_kept} words kept as the OCR read them -> {ov_file}")


if __name__ == "__main__":
    main()
