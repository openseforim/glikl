"""Sort Argon's corrections (proof_argon.py) by kind, to decide which need a look at the scan.

  py -3.13 scripts/triage_proof.py 23 74   -> data/proof/triage.tsv + counts on screen

Kinds, by the word-level difference between the OCR line and Argon's line:
  call      only a footnote number changed or added (e.g. ') -> 4))
  letter    one letter changed in one word, a pair the type confuses (ג/נ, ד/ר, ה/ח, ו/ז, ו/י, ס/ם, כ/ב, ב/כ ...)
  punct     only punctuation, quote marks or spaces
  emptied   the line was emptied (a footnote line in the body)
  other     anything else: more letters, other words, added or dropped words -> look at the scan
Each row: page, line, kind, confidence, OCR word(s) -> Argon word(s), Argon's reason."""
import difflib
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from proof_argon import ocr_lines  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / "data" / "proof"
PAIRS = {frozenset(p) for p in ["גנ", "דר", "הח", "וז", "וי", "סם", "כב", "טמ", "ןו", "ךר", "תח", "עצ", "שש", "ףן",
                                 "יז", "פכ"]}
Q = str.maketrans({"“": '"', "”": '"', "„": '"', "״": '"', "’": "'", "‘": "'", "׳": "'"})


def kind(o, a):
    if not a.strip():
        return "emptied", "", ""
    o2, a2 = o.translate(Q), a.translate(Q)
    if re.sub(r"[\W\d_]", "", o2) == re.sub(r"[\W\d_]", "", a2):
        if re.sub(r"[^\d]", "", o2) != re.sub(r"[^\d]", "", a2):
            return "call", o, a
        return "punct", o, a
    ow, aw = o2.split(), a2.split()
    sm = difflib.SequenceMatcher(None, ow, aw, autojunk=False)
    ch = [op for op in sm.get_opcodes() if op[0] != "equal"]
    olds = " ".join(" ".join(ow[i1:i2]) for _, i1, i2, _, _ in ch)
    news = " ".join(" ".join(aw[j1:j2]) for _, _, _, j1, j2 in ch)
    if all(t == "replace" and i2 - i1 == j2 - j1 for t, i1, i2, j1, j2 in ch):
        diffs = []
        for (t, i1, i2, j1, j2) in ch:
            for x, y in zip(ow[i1:i2], aw[j1:j2]):
                xs, ys = re.sub(r"[\W\d_]", "", x), re.sub(r"[\W\d_]", "", y)
                if len(xs) != len(ys):
                    return "other", olds, news
                diffs += [frozenset((p, q)) for p, q in zip(xs, ys) if p != q]
        if 0 < len(diffs) <= len(ch) and all(d in PAIRS for d in diffs):
            return "letter", olds, news
    return "other", olds, news


def main():
    nums = [int(a) for a in sys.argv[1:] if a.isdigit()]
    rows, counts = [], {}
    for page in range(nums[0], nums[1] + 1):
        f = PROOF / "argon" / f"p{page:03d}.json"
        if not f.exists():
            print(f"p{page}: no Argon answer")
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        ocr = ocr_lines(page)
        for c in d.get("corrections", []):
            i = int(c.get("line", 0)) - 1
            if not 0 <= i < len(ocr):
                continue
            k, o, a = kind(ocr[i], c.get("fixed", ""))
            counts[k] = counts.get(k, 0) + 1
            rows.append(f"{page}\t{i + 1}\t{k}\t{c.get('conf', '?')}\t{o} -> {a}\t{c.get('why', '')}")
        for m in d.get("missing_lines", []):
            counts["added line"] = counts.get("added line", 0) + 1
            rows.append(f"{page}\t+{m.get('after')}\tadded line\t{m.get('conf', '?')}\t{m.get('text', '')}\t")
    (PROOF / "triage.tsv").write_text("page\tline\tkind\tconf\tchange\twhy\n" + "\n".join(rows) + "\n",
                                       encoding="utf-8-sig")
    print(counts, f"-> {PROOF / 'triage.tsv'}")


if __name__ == "__main__":
    main()
