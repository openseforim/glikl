"""Machine translation of Glikl's Zikhroynes with Gemini 4 Argon on OpenRouter, piece by piece (JOBS), with Kaufmann's
German glosses in the prompt. Chosen after the model test of 04-Dec-2026 (..\\glikl-mt-test): OCR errors cost almost
nothing; the glosses prevent misreadings of rare words.

  py -3.13 scripts/mt_argon.py prep  book2a ...   -> data/mt/NAME.input.json + NAME.prompt.txt (no API call)
  py -3.13 scripts/mt_argon.py run   book2a ...   -> data/mt/NAME.argon.json (one call per piece, in parallel; a piece
                                                     that exists is skipped)
  py -3.13 scripts/mt_argon.py check book2a ...   -> are all rows found in the Yiddish, in order? glosses, notes?

Sources: "raw" = data/yi_raw (Kraken OCR, book1b); "proof" = data/proof (OCR corrected by proof_argon.py and checked).
The model divides the text into sense units (rows) and gives the first words of each row as they stand in the input,
so the rows can be placed in the pages later (place_rows.py). Key: OPENROUTER_KEY_FILE, default
..\\..\\openseforim-key.txt. Cost about $0.012 per page."""
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
SRC = {"raw": ROOT / "data" / "yi_raw", "proof": ROOT / "data" / "proof"}
MT = ROOT / "data" / "mt"
KEY_FILE = Path(os.environ.get("OPENROUTER_KEY_FILE", ROOT.parent / "openseforim-key.txt"))
MODEL, EFFORT = "google/gemini-4-argon", "low"
SUP = str.maketrans("¹²³⁴⁵⁶⁷⁸⁹⁰", "1234567890")
CALL = re.compile(r"(?<=[א-ת'\"׳״\].])\s?['’]?([0-9¹²³⁴⁵⁶⁷⁸⁹]{1,2})\)")
END = 999   # last line of the page
WORKERS = next((int(a[10:]) for a in sys.argv if a.startswith("--workers=")), 3)

# name: (first (page, line), last (page, line), source, what the piece is, does it begin / end mid-text?)
JOBS = {
    "book1b": ((6, 7), (23, 10), "raw",
               "Book 1 (her moral introduction), from page 6 to its end on page 23; the English of pages 1-6 is "
               "already done", False, False),
    "book2a": ((23, 11), (35, END), "proof",
               "the beginning of Book 2 (her family and her childhood in Hamburg), pages 23-35", False, True),
    "book2b": ((36, 1), (48, END), "proof", "Book 2 (her family, her childhood and marriage), pages 36-48", True, True),
    "book2c": ((49, 1), (61, END), "proof", "Book 2 (her family, her childhood and marriage), pages 49-61", True, True),
    "book2d": ((62, 1), (74, 19), "proof", "the end of Book 2, pages 62-74", True, False),
}
sys.path.insert(0, str(Path(__file__).resolve().parent))
from books import all_jobs  # noqa: E402
JOBS.update({k: v for k, v in all_jobs().items() if k not in JOBS})   # Book 3 on: from books.py

PROMPT = """You translate early modern Western Yiddish into English for Open Seforim, a reading edition of Jewish texts
that shows the original beside the English, row by row.

The text: the memoirs (Zikhroynes) of Glikl of Hameln (1646-1724), a Jewish merchant woman of Hamburg, begun in
[5]451 = 1690/91 after her husband's death, written for her children. Edition: David Kaufmann, Frankfurt 1896 (public
domain). This piece is {what}. The language is Western Yiddish of the 1690s in Hebrew letters, with German-like
spelling (e.g. ווישין = wissen, ביגרייפין = begreifen, אונ' = und) and many Hebrew and Aramaic words, phrases and
abbreviations.

{source}"[p. N]" marks where printed page N begins. A mark like ⟨7.1⟩ after a word is a call to Kaufmann's footnote 1
on page 7; his footnotes are mostly short German glosses on rare Yiddish words, listed below. USE them: they give the
meaning of the word they are attached to. A footnote that begins "F:" or "F.:" gives the reading of another
manuscript, not a gloss: translate it as such ("F reads: ...").
{edges}
Rules:
- Divide the text into rows: sense units of about 40-150 words, each ending at the end of a sentence or clause. A
  story, a parable or a prayer may be one row; do not split a sentence between rows.
- Translate faithfully and closely, in plain modern English; keep her voice (direct, pious, addressed to her
  children). Do not summarise, do not add or leave out content. Do not translate the [p. N] and ⟨..⟩ marks.
- Names of people and places: keep her forms in a plain transliteration (Ḥayim, Hameln, Altona); give a town its usual
  English name when it is clear which town it is.
- Hebrew and Aramaic words and quotations: translate them. After a biblical or rabbinic quotation add its reference
  in square brackets, e.g. "Love your neighbour as yourself" [Lev 19:18], ONLY when her words are that verse or
  passage; never "cf.", never a guess. Leave the reference out when unsure.
- Where she gets a source wrong, or a word or reading is uncertain, put ⚠ followed by a number (⚠1, ⚠2, ...) after the
  English and explain it in "notes". Say only what the text and the glosses show; do not claim anything about
  Kaufmann or about other editions.
- Translate every gloss into English (the German word and its meaning), keyed by its mark.

Return ONLY a JSON object:
{{"rows": [{{"start": "the first 5 words of the row, copied exactly as they stand in the input (without [p. N] and
⟨..⟩ marks)", "en": "the English of the row"}}, ...],
 "glosses": {{"7.1": "English of the gloss", ...}},
 "notes": {{"1": "the Yiddish word or phrase, then the note", ...}}}}

Kaufmann's footnotes (mark: text):
{glosses}

The Yiddish text:
{text}"""

SOURCE = {"raw": "The Yiddish comes from OCR that has not been proofread: expect some wrong letters (ג/נ, ד/ר, ה/ח, "
                 "ו/ז, ס/ם) and read through them from the context. ",
          "proof": "The Yiddish was proofread against the scan; misprints of the 1896 print are kept as printed. "}


def edges(job):
    _, _, _, _, mid_start, mid_end = JOBS[job]
    s = []
    if mid_start:
        s.append("The piece begins where the previous piece ended, possibly in the middle of a sentence: start the "
                 "first row with the first word of the input and translate the fragment as it stands.")
    if mid_end:
        s.append("The piece may end in the middle of a sentence: end the last row with the last word of the input.")
    return ("\n" + " ".join(s) + "\n") if s else ""


def gloss_line_fix(s):
    """The OCR read the LTR gloss lines in RTL order: '(1' at the end belongs at the start, a leading '.' at the end."""
    s = s.translate(SUP).strip()
    end = ""
    if s.startswith("."):
        s, end = s[1:].strip(), "."
    m = re.search(r"\(\s*(\d{1,2})\s*$", s)
    if m:
        s = f"{m.group(1)}) " + s[:m.start()].strip()
    return s + end


def pages(job):
    start, end, src = JOBS[job][:3]
    for n in range(start[0], end[0] + 1):
        lines = [ln.strip() for ln in (SRC[src] / f"p{n:03d}.txt").read_text(encoding="utf-8").splitlines()
                 if ln.strip()]
        a = start[1] - 1 if n == start[0] else 0
        b = end[1] if n == end[0] else len(lines)
        yield n, lines[a:b]


def prep(job):
    start, end, src, what = JOBS[job][:4]
    text, glosses, calls = [], [], 0
    for n, lines in pages(job):
        body = []
        for ln in lines:
            def mark(m):
                nonlocal calls
                calls += 1
                return f"⟨{n}.{m.group(1).translate(SUP)}⟩"
            body.append(CALL.sub(mark, ln))
        joined = ""
        for ln in body:
            joined = joined[:-1] + ln if joined.endswith("-") else (joined + " " + ln if joined else ln)
        text.append(f"[p. {n}] {joined}")
        nf = SRC[src] / f"p{n:03d}.notes.txt"
        if nf.exists():
            for gl in nf.read_text(encoding="utf-8").splitlines():
                if gl.strip():
                    g = gloss_line_fix(gl)
                    if not re.match(r"\d{1,2}\)", g) and glosses and glosses[-1].startswith(f"p. {n}: "):
                        glosses[-1] += " " + g          # continuation of the previous gloss line
                    else:
                        glosses.append(f"p. {n}: {g}")
    MT.mkdir(parents=True, exist_ok=True)
    inp = {"model": MODEL, "start": start, "end": end, "source": src, "text": "\n".join(text), "glosses": glosses}
    (MT / f"{job}.input.json").write_text(json.dumps(inp, ensure_ascii=False, indent=1), encoding="utf-8")
    prompt = PROMPT.format(what=what, source=SOURCE[src], edges=edges(job), glosses="\n".join(glosses),
                           text=inp["text"])
    (MT / f"{job}.prompt.txt").write_text(prompt, encoding="utf-8")
    print(f"{job}: {len(text)} pages, {len(inp['text'])} chars of Yiddish, {calls} gloss calls, {len(glosses)} gloss "
          f"lines; prompt {len(prompt)} chars -> {MT / (job + '.prompt.txt')}", flush=True)
    return prompt


def run_one(job, key):
    import requests
    out = MT / f"{job}.argon.json"
    if out.exists():
        print(f"{job}: {out} exists; delete it to run again", flush=True)
        return
    prompt = prep(job)
    body = {"model": MODEL, "max_tokens": 48000, "messages": [{"role": "user", "content": prompt}],
            "reasoning": {"effort": EFFORT}, "usage": {"include": True}}
    t = time.time()
    print(f"{job}: calling {MODEL} ...", flush=True)
    for attempt in range(3):
        try:
            r = requests.post("https://openrouter.ai/api/v1/chat/completions",
                              headers={"Authorization": "Bearer " + key}, json=body, timeout=1800)
            d = r.json()
            if r.ok and "error" not in d:
                break
            err = f"HTTP {r.status_code}: {str(d.get('error', d))[:300]}"
        except Exception as e:  # network or JSON error
            err = repr(e)[:300]
        print(f"{job}: attempt {attempt + 1} failed: {err}", flush=True)
        time.sleep(15 * (attempt + 1))
    else:
        print(f"{job}: FAILED; run again", flush=True)
        return
    text = d["choices"][0]["message"]["content"] or ""
    u = d.get("usage") or {}
    ans = parse(text)
    out.write_text(json.dumps({"model": MODEL, "effort": EFFORT, "seconds": round(time.time() - t, 1),
                               "cost": u.get("cost"), "usage": u, **ans, "raw_answer": "" if ans else text},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{job}: {len(ans.get('rows', []))} rows, {len(ans.get('glosses', {}))} glosses, "
          f"{len(ans.get('notes', {}))} notes; {time.time() - t:.0f} s, ${u.get('cost') or 0:.4f} -> {out}"
          + ("" if ans else "  NO JSON (see raw_answer)"), flush=True)
    if ans:
        check(job)


def run(jobs):
    key = KEY_FILE.read_text(encoding="utf-8").strip()
    with ThreadPoolExecutor(min(WORKERS, len(jobs))) as ex:   # many at once can exceed the key's in-flight budget (402)
        list(ex.map(lambda j: run_one(j, key), jobs))
    done = [j for j in jobs if (MT / f"{j}.argon.json").exists()]
    cost = sum(json.loads((MT / f"{j}.argon.json").read_text(encoding="utf-8")).get("cost") or 0 for j in done)
    print(f"done {len(done)}/{len(jobs)}; cost of these pieces ${cost:.4f}")


def parse(text):
    cands = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)[::-1] + re.findall(r"\{.*\}", text, re.S)
    for c in cands + [re.sub(r'(?<=[א-ת])"(?=[א-ת])', r'\\"', c) for c in cands]:
        try:
            d = json.loads(c)
            if isinstance(d, dict) and isinstance(d.get("rows"), list):
                return d
        except Exception:
            continue
    return {}


def norm(s):
    s = re.sub(r"\[p\. \d+\]|⟨[^⟩]*⟩", " ", s)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\"'׳״ ]", " ", s)).strip()


def check(job):
    inp = json.loads((MT / f"{job}.input.json").read_text(encoding="utf-8"))
    d = json.loads((MT / f"{job}.argon.json").read_text(encoding="utf-8"))
    text = norm(inp["text"])
    pos, bad = -1, []
    for i, row in enumerate(d.get("rows", []), 1):
        w = norm(row["start"]).split()
        for k in (5, 4, 3):
            j = text.find(" ".join(w[:k]), pos + 1)
            if j >= 0:
                break
        if j < 0:
            bad.append((i, row["start"]))
        else:
            pos = j
    calls = set(re.findall(r"⟨([^⟩]*)⟩", inp["text"]))
    missing_gl = sorted(calls - set(d.get("glosses", {})))
    marks = set(re.findall(r"⚠(\d+)", " ".join(r["en"] for r in d.get("rows", []))))
    missing_notes = sorted(marks - set(d.get("notes", {})), key=int)
    print(f"{job}: rows {len(d.get('rows', []))}; starts not found in order: {bad or 'none'}")
    print(f"{job}: gloss calls {len(calls)}, without English: {missing_gl or 'none'}; ⚠ marks {len(marks)}, "
          f"without a note: {missing_notes or 'none'}; cost ${d.get('cost') or 0:.4f}")


if __name__ == "__main__":
    from books import BOOKS
    cmd, jobs = (sys.argv[1] if len(sys.argv) > 1 else ""), []
    for a in [x for x in sys.argv[2:] if not x.startswith("--")]:   # a book number stands for all its pieces
        jobs += [p[0] for p in BOOKS[int(a)]["pieces"]] if a.isdigit() and int(a) in BOOKS else [a]
    if cmd not in ("prep", "run", "check") or not jobs or any(j not in JOBS for j in jobs):
        sys.exit(__doc__ + "\nJobs: " + ", ".join(JOBS))
    if cmd == "run":
        run(jobs)
    else:
        for j in jobs:
            (prep if cmd == "prep" else check)(j)
