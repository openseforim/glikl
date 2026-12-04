"""Write the checked pages of a part into data/he, with a blank line at each row start of the machine translation.

  py -3.13 scripts/place_rows.py data/mt/book1b.argon.json data/he_draft 6 23 [--first-stem p006b] [--start 29="..."]

The drafts (data/he_draft/pNNN.txt, .notes.txt) are the proofread pages; the row starts are the first words of each
row as the model copied them from the raw OCR. Each start is found (first 4, 3 or 2 words, gloss calls and punctuation
ignored) after the previous one, and the line is split there. Prints every row start with its place, so a miss shows."""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
mt, drafts, first, last = Path(args[0]), Path(args[1]), int(args[2]), int(args[3])
first_stem, override = None, {}
for a in args[4:]:
    if a.startswith("--first-stem="):
        first_stem = a.split("=", 1)[1]
    elif a.startswith("--start"):
        k, v = a[len("--start"):].lstrip("=").split("=", 1)
        override[int(k)] = v
d = json.loads((ROOT / mt).read_text(encoding="utf-8") if not mt.is_absolute() else mt.read_text(encoding="utf-8"))
starts = [r["start"] for r in d["rows"]]
for k, v in override.items():
    starts[k - 1] = v


def norm(w):
    w = re.sub(r"\d+\)", "", w)
    return re.sub(r"[^\w'\"׳״]", "", w)


pages = {}
tokens = []  # (page, line index, word index, normalized word)
for n in range(first, last + 1):
    lines = (ROOT / drafts / f"p{n:03d}.txt").read_text(encoding="utf-8").splitlines()
    lines = [l.strip() for l in lines if l.strip()]
    pages[n] = [l.split() for l in lines]
    for li, words in enumerate(pages[n]):
        for wi, w in enumerate(words):
            if norm(w):
                tokens.append((n, li, wi, norm(w)))
seq = [t[3] for t in tokens]
breaks, pos, bad = set(), -1, []
for i, s in enumerate(starts, 1):
    want = [norm(w) for w in s.split() if norm(w)]
    hit = -1
    for k in (4, 3, 2):
        for j in range(pos + 1, len(seq) - k + 1):
            if seq[j:j + k] == want[:k]:
                hit = j
                break
        if hit >= 0:
            break
    if hit < 0:
        bad.append((i, s))
        continue
    pos = hit
    n, li, wi, _ = tokens[hit]
    print(f"row {i:2d}: p. {n} line {li + 1} word {wi + 1}: {' '.join(pages[n][li][wi:wi + 5])}")
    if i > 1:
        breaks.add((n, li, wi))
if bad:
    sys.exit(f"starts not found: {bad}")
if tokens[0][:3] != (lambda t: (t[0], t[1], t[2]))(tokens[[k for k in range(len(tokens))][0]]):
    pass
for n in range(first, last + 1):
    out = [f"@ {n}"]
    for li, words in enumerate(pages[n]):
        cut = [wi for (pn, l, wi) in sorted(breaks) if pn == n and l == li]
        prev = 0
        for wi in cut:
            if wi > prev:
                out.append(" ".join(words[prev:wi]))
            out.append("")
            prev = wi
        out.append(" ".join(words[prev:]))
    while out and out[-1] == "":
        out.pop()
    nf = ROOT / drafts / f"p{n:03d}.notes.txt"
    if nf.exists():
        out += ["---"] + [l.strip() for l in nf.read_text(encoding="utf-8").splitlines() if l.strip()]
    stem = first_stem if (n == first and first_stem) else f"p{n:03d}"
    (ROOT / "data" / "he" / f"{stem}.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"{len(starts)} rows placed on pp. {first}-{last}")
