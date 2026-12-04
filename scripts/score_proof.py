"""Score Argon's proofreading (proof_argon.py) against the pages proofread by hand (data/he_draft), Book 1.

  py -3.13 scripts/score_proof.py 7 22   -> report on screen and in data/proof/score.txt

Pages 7-22 have the same number of lines in the OCR and in the hand-proofread text, so lines are compared one to one.
(p. 6 and p. 23 are only partly in he_draft.) On pp. 18, 20 and 22 a fold hides text in the IA scan that Argon sees;
the hand text there comes from the Munich copy, so those pages are reported apart.

Measures, by character edit distance after unifying quote marks and superscript digits:
- errors left: the distance OCR -> hand text, and Argon's text -> hand text, summed over all lines;
- each correction: GOOD (closer to the hand text), BAD (further: a new error, e.g. a modernised spelling or a misprint
  "fixed"), NEUTRAL (no change in distance);
- MISSED: lines where the OCR was wrong and Argon gave no correction;
- footnotes: how many of Argon's footnotes match the hand text exactly."""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
RAW, GOLD, PROOF = ROOT / "data" / "yi_raw", ROOT / "data" / "he_draft", ROOT / "data" / "proof"
FOLD = {18, 20, 22}
Q = str.maketrans({"“": '"', "”": '"', "„": '"', "″": '"', "״": '"', "’": "'", "‘": "'", "`": "'", "׳": "'",
                   "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9", "⁰": "0"})


def norm(s):
    return re.sub(r"\s+", " ", s.translate(Q)).strip()


def dist(a, b):
    a, b = norm(a), norm(b)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def lines(path):
    return [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()] if path.exists() else []


def score(page, out):
    ocr, gold = lines(RAW / f"p{page:03d}.txt"), lines(GOLD / f"p{page:03d}.txt")
    f = PROOF / "argon" / f"p{page:03d}.json"
    if not f.exists():
        out.append(f"p{page}: no Argon answer")
        return None
    d = json.loads(f.read_text(encoding="utf-8"))
    s = {"before": 0, "after": 0, "good": 0, "bad": 0, "neutral": 0, "missed": 0, "added": 0,
         "fn_ok": 0, "fn_gold": 0, "cost": d.get("cost") or 0.0}
    corr = {int(c.get("line", 0)) - 1: c for c in d.get("corrections", [])}
    # footnote lines that the OCR put in the body (Latin letters or a reversed "(N" at the end) are not in the hand
    # text; Argon should empty them
    stray = [i for i, o in enumerate(ocr) if re.search(r"[A-Za-z]|\(\d{1,2}$", o)] if len(ocr) > len(gold) else []
    for i in stray:
        ok = i in corr and not corr[i]["fixed"].strip()
        s["good" if ok else "missed"] += 1
        out.append(f"  p{page}:{i + 1} footnote line in the body: {'emptied by Argon (GOOD)' if ok else 'KEPT'}")
    keep = [i for i in range(len(ocr)) if i not in stray]
    ocr = [ocr[i] for i in keep]
    if len(ocr) != len(gold):
        out.append(f"p{page}: OCR has {len(ocr)} lines, hand text {len(gold)}: not scored")
        return None
    fixed = {k: corr[i] for k, i in enumerate(keep) if i in corr}
    for i, (o, g) in enumerate(zip(ocr, gold)):
        before = dist(o, g)
        s["before"] += before
        if i in fixed:
            a = fixed[i]["fixed"]
            after = dist(a, g)
            kind = "good" if after < before else "bad" if after > before else "neutral"
            s[kind] += 1
            if kind != "good" or after:
                out.append(f"  p{page}:{i + 1} {kind.upper()} [{fixed[i].get('conf', '?')}] {before}->{after} "
                           f"({fixed[i].get('why', '')})\n     OCR:   {o}\n     Argon: {a}\n     hand:  {g}")
        else:
            after = before
            if before:
                s["missed"] += 1
                out.append(f"  p{page}:{i + 1} MISSED ({before})\n     OCR:   {o}\n     hand:  {g}")
        s["after"] += after
    for m in d.get("missing_lines", []):
        s["added"] += 1
        out.append(f"  p{page}: ADDED after line {m.get('after')} [{m.get('conf', '?')}]: {m.get('text')} "
                   f"(the hand text has no missing line here)")
    gfn = {norm(x) for x in lines(GOLD / f"p{page:03d}.notes.txt")}
    s["fn_gold"] = len(gfn)
    s["fn_ok"] = sum(norm(x) in gfn for x in d.get("footnotes", []))
    out.insert(len(out), f"p{page}{' (fold)' if page in FOLD else ''}: errors {s['before']} -> {s['after']}; "
                         f"corrections good {s['good']}, bad {s['bad']}, neutral {s['neutral']}; missed lines "
                         f"{s['missed']}; added lines {s['added']}; footnotes {s['fn_ok']}/{s['fn_gold']}; "
                         f"${s['cost']:.4f}")
    return s


def main():
    nums = [int(a) for a in sys.argv[1:] if a.isdigit()]
    pages = list(range(nums[0], nums[1] + 1)) if len(nums) == 2 else [7] + list(range(8, 23))
    out, groups = [], {"clear pages": {}, "fold pages (18, 20, 22)": {}}
    for p in pages:
        s = score(p, out)
        if s:
            g = groups["fold pages (18, 20, 22)" if p in FOLD else "clear pages"]
            for k, v in s.items():
                g[k] = g.get(k, 0) + v
            g["pages"] = g.get("pages", 0) + 1
    summary = ["", "SUMMARY (character errors against the hand-proofread text)"]
    for name, g in groups.items():
        if g:
            cut = 100 * (1 - g["after"] / g["before"]) if g["before"] else 0
            summary.append(f"{name}: {g['pages']} pages; errors {g['before']} -> {g['after']} ({abs(cut):.0f}% {'fewer' if cut >= 0 else 'MORE'}); "
                           f"corrections good {g['good']}, bad {g['bad']}, neutral {g['neutral']}; lines missed "
                           f"{g['missed']}; lines added {g['added']}; footnotes exact {g['fn_ok']}/{g['fn_gold']}; "
                           f"cost ${g['cost']:.4f}")
    text = "\n".join(out + summary)
    PROOF.mkdir(parents=True, exist_ok=True)
    (PROOF / "score.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    print(f"-> {PROOF / 'score.txt'}")


if __name__ == "__main__":
    main()
