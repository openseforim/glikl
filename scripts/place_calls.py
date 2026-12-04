"""Place Kaufmann's footnote calls in the English of Book 2 with Gemini 4 Argon (one call per reader part, in parallel).

  py -3.13 scripts/assemble.py 3              -> data/mt/book3_rows.json (Yiddish with ⟦n⟧, English without calls)
  py -3.13 scripts/place_calls.py run 3 4 ... -> data/mt/bookN_calls.argon.json; then run assemble.py N again
  (run it again for a book that has the file: only the parts that got no answer are sent, and merged in)

The model gets each row's Yiddish, where ⟦n⟧ follows the word that footnote n explains, and the English, and returns
the English with {n} put right after the English word or phrase that renders that Yiddish word. It must not change
anything else; assemble_book2.py checks this and keeps its own placement where the check fails. Cost about $0.20."""
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
MT = ROOT / "data" / "mt"
KEY_FILE = Path(os.environ.get("OPENROUTER_KEY_FILE", ROOT.parent / "openseforim-key.txt"))
MODEL, EFFORT = "google/gemini-4-argon", "low"

PROMPT = """Below are rows of a Western Yiddish text (Glikl of Hameln's memoirs, 1690s) with their English translation.
In the Yiddish, a mark ⟦n⟧ stands right after a word that footnote n explains.

TASK: return the English of each row with the mark {{n}} inserted right after the English word or phrase that
translates the Yiddish word marked ⟦n⟧ (after any punctuation that follows that word). If the Yiddish word has no
direct equivalent in the English, put {{n}} after the English word closest in meaning or place.

Rules: change NOTHING else in the English - not a letter, not a space, not a punctuation mark; keep ⚠ marks as they
are. Every row must contain each of its marks exactly once, in increasing order.

Return ONLY a JSON object: {{"rows": {{"ROW NUMBER": "the English with the marks", ...}}}}

{rows}"""


def run_part(part, rows, key):
    import requests
    todo = [r for r in rows if r["calls"]]
    text = "\n\n".join(f"ROW {r['row']} (marks {', '.join(map(str, r['calls']))})\nYiddish: {r['yid']}\n"
                       f"English: {r['en']}" for r in todo)
    body = {"model": MODEL, "max_tokens": 40000, "reasoning": {"effort": EFFORT}, "usage": {"include": True},
            "messages": [{"role": "user", "content": PROMPT.format(rows=text)}]}
    t = time.time()
    for attempt in range(3):
        try:
            r = requests.post("https://openrouter.ai/api/v1/chat/completions",
                              headers={"Authorization": "Bearer " + key}, json=body, timeout=1200)
            d = r.json()
            if r.ok and "error" not in d:
                break
            err = f"HTTP {r.status_code}: {str(d.get('error', d))[:300]}"
        except Exception as e:  # network or JSON error
            err = repr(e)[:300]
        print(f"part {part}: attempt {attempt + 1} failed: {err}", flush=True)
        time.sleep(15 * (attempt + 1))
    else:
        return part, {}, 0.0
    out = d["choices"][0]["message"]["content"] or ""
    ans = {}
    for c in re.findall(r"\{.*\}", out, re.S):
        try:
            ans = json.loads(c).get("rows", {})
            break
        except Exception:
            continue
    cost = (d.get("usage") or {}).get("cost") or 0.0
    print(f"part {part}: {len(ans)}/{len(todo)} rows back; {time.time() - t:.0f} s, ${cost:.4f}", flush=True)
    return part, ans, cost


def main():
    books = [a for a in sys.argv[2:] if not a.startswith("--")]
    if sys.argv[1:2] != ["run"] or not books or not all(b.isdigit() for b in books):
        sys.exit(__doc__)
    key = KEY_FILE.read_text(encoding="utf-8").strip()
    todo = []    # (book, part, rows) of every part not done yet
    old = {}     # book -> calls file already there; only its parts with no answer (402 etc.) are run again
    for b in books:
        rows = json.loads((MT / f"book{b}_rows.json").read_text(encoding="utf-8"))
        f = MT / f"book{b}_calls.argon.json"
        if f.exists():
            old[b] = json.loads(f.read_text(encoding="utf-8"))
            redo = [p for p in rows if not old[b]["placed"].get(p) and any(r["calls"] for r in rows[p])]
            print(f"book {b}: book{b}_calls.argon.json exists; parts with no answer: {redo or 'none'}")
            todo += [(b, p, rows[p]) for p in redo]
            continue
        todo += [(b, p, rows[p]) for p in rows]
    if not todo:
        return
    workers = next((int(a[10:]) for a in sys.argv if a.startswith("--workers=")), 3)
    with ThreadPoolExecutor(min(workers, len(todo))) as ex:   # many at once can exceed the in-flight budget (402)
        res = list(ex.map(lambda t: (t[0],) + run_part(t[1], t[2], key), todo))
    for b in sorted({r[0] for r in res}):
        mine = [r for r in res if r[0] == b]
        placed = {p: a for _, p, a, _ in mine}
        cost = sum(c for *_, c in mine)
        if b in old:   # merge into the earlier run
            placed = {**old[b]["placed"], **{p: a for p, a in placed.items() if a}}
            cost += old[b]["cost"]
        out = MT / f"book{b}_calls.argon.json"
        out.write_text(json.dumps({"model": MODEL, "cost": cost, "placed": placed}, ensure_ascii=False, indent=1),
                       encoding="utf-8")
        print(f"book {b}: cost ${cost:.4f} -> {out}")


if __name__ == "__main__":
    main()
