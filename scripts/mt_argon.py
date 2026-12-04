"""Machine translation of the rest of Glikl's Book 1 (p. 6 line 7 to p. 23 line 10) with Gemini 4 Argon on OpenRouter,
from the raw OCR, with Kaufmann's German glosses in the prompt. Chosen after the model test of 04-Dec-2026
(..\\glikl-mt-test): OCR errors cost almost nothing; the glosses prevent misreadings of rare words.

  py -3.13 scripts/mt_argon.py prep    -> data/mt/book1b.input.json + book1b.prompt.txt (no API call)
  py -3.13 scripts/mt_argon.py run     -> data/mt/book1b.argon.json (one synchronous call; skipped if it exists)
  py -3.13 scripts/mt_argon.py check   -> are all rows found in the Yiddish, in order? glosses and notes complete?

The model divides the text into sense units (rows) and gives the first words of each row as they stand in the input,
so the rows can be placed in the checked pages later. Key: OPENROUTER_KEY_FILE, default ..\\..\\openseforim-key.txt.
Expected cost about $0.20."""
import json
import os
import re
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "yi_raw"
MT = ROOT / "data" / "mt"
KEY_FILE = Path(os.environ.get("OPENROUTER_KEY_FILE", ROOT.parent / "openseforim-key.txt"))
MODEL, EFFORT = "google/gemini-4-argon", "low"
START, END = (6, 7), (23, 10)        # (printed page, first / last line, 1-based)
NAME = "book1b"
SUP = str.maketrans("¹²³⁴⁵⁶⁷⁸⁹⁰", "1234567890")
CALL = re.compile(r"(?<=[א-ת'\"׳״])\s?['’]?([0-9¹²³⁴⁵⁶⁷⁸⁹]{1,2})\)")

PROMPT = """You translate early modern Western Yiddish into English for Open Seforim, a reading edition of Jewish texts
that shows the original beside the English, row by row.

The text: the memoirs (Zikhroynes) of Glikl of Hameln (1646-1724), a Jewish merchant woman of Hamburg, begun in
[5]451 = 1690/91 after her husband's death, written for her children. Edition: David Kaufmann, Frankfurt 1896 (public
domain). This is Book 1 (her moral introduction), from page 6 to its end on page 23; the English of pages 1-6 is
already done. The language is Western Yiddish of the 1690s in Hebrew letters, with German-like spelling (e.g. ווישין =
wissen, ביגרייפין = begreifen, אונ' = und) and many Hebrew and Aramaic words, phrases and abbreviations.

The Yiddish comes from OCR that has not been proofread: expect some wrong letters (ג/נ, ד/ר, ה/ח, ו/ז, ס/ם) and read
through them from the context. "[p. N]" marks where printed page N begins. A mark like ⟨7.1⟩ after a word is a call
to Kaufmann's footnote 1 on page 7; his footnotes are short German glosses on rare Yiddish words, listed below. USE
them: they give the meaning of the word they are attached to.

Rules:
- Divide the text into rows: sense units of about 40-150 words, each ending at the end of a sentence or clause. A
  story, a parable or a prayer may be one row; do not split a sentence between rows.
- Translate faithfully and closely, in plain modern English; keep her voice (direct, pious, addressed to her
  children). Do not summarise, do not add or leave out content. Do not translate the [p. N] and ⟨..⟩ marks.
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

Kaufmann's glosses (German; mark: text):
{glosses}

The Yiddish text:
{text}"""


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


def pages():
    for n in range(START[0], END[0] + 1):
        lines = [ln.strip() for ln in (RAW / f"p{n:03d}.txt").read_text(encoding="utf-8").splitlines() if ln.strip()]
        a = START[1] - 1 if n == START[0] else 0
        b = END[1] if n == END[0] else len(lines)
        yield n, lines[a:b]


def prep():
    text, glosses, calls = [], [], 0
    for n, lines in pages():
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
        nf = RAW / f"p{n:03d}.notes.txt"
        if nf.exists():
            for gl in nf.read_text(encoding="utf-8").splitlines():
                if gl.strip():
                    g = gloss_line_fix(gl)
                    if not re.match(r"\d{1,2}\)", g) and glosses and glosses[-1].startswith(f"p. {n}: "):
                        glosses[-1] += " " + g          # continuation of the previous gloss line
                    else:
                        glosses.append(f"p. {n}: {g}")
    MT.mkdir(parents=True, exist_ok=True)
    inp = {"model": MODEL, "start": START, "end": END, "text": "\n".join(text), "glosses": glosses}
    (MT / f"{NAME}.input.json").write_text(json.dumps(inp, ensure_ascii=False, indent=1), encoding="utf-8")
    prompt = PROMPT.format(glosses="\n".join(glosses), text=inp["text"])
    (MT / f"{NAME}.prompt.txt").write_text(prompt, encoding="utf-8")
    print(f"{len(text)} pages, {len(inp['text'])} chars of Yiddish, {calls} gloss calls, {len(glosses)} gloss lines; "
          f"prompt {len(prompt)} chars -> {MT / (NAME + '.prompt.txt')}")
    return prompt


def run():
    import requests
    out = MT / f"{NAME}.argon.json"
    if out.exists():
        sys.exit(f"{out} exists; delete it to run again")
    prompt = prep()
    key = KEY_FILE.read_text(encoding="utf-8").strip()
    body = {"model": MODEL, "max_tokens": 32000, "messages": [{"role": "user", "content": prompt}],
            "reasoning": {"effort": EFFORT}, "usage": {"include": True}}
    t = time.time()
    print(f"calling {MODEL} ...", flush=True)
    r = requests.post("https://openrouter.ai/api/v1/chat/completions", headers={"Authorization": "Bearer " + key},
                      json=body, timeout=1800)
    d = r.json()
    if not r.ok or "error" in d:
        sys.exit(f"HTTP {r.status_code}: {str(d.get('error', d))[:400]}")
    text = d["choices"][0]["message"]["content"] or ""
    u = d.get("usage") or {}
    ans = parse(text)
    out.write_text(json.dumps({"model": MODEL, "effort": EFFORT, "seconds": round(time.time() - t, 1),
                               "cost": u.get("cost"), "usage": u, **ans, "raw_answer": "" if ans else text},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(ans.get('rows', []))} rows, {len(ans.get('glosses', {}))} glosses, {len(ans.get('notes', {}))} notes; "
          f"{time.time() - t:.0f} s, ${u.get('cost') or 0:.4f} -> {out}")
    check()


def parse(text):
    for c in re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)[::-1] + re.findall(r"\{.*\}", text, re.S):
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


def check():
    inp = json.loads((MT / f"{NAME}.input.json").read_text(encoding="utf-8"))
    d = json.loads((MT / f"{NAME}.argon.json").read_text(encoding="utf-8"))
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
    print(f"rows: {len(d.get('rows', []))}; starts not found in order: {bad or 'none'}")
    print(f"gloss calls {len(calls)}, without English: {missing_gl or 'none'}; ⚠ marks {len(marks)}, "
          f"without a note: {missing_notes or 'none'}; cost ${d.get('cost') or 0:.4f}")


if __name__ == "__main__":
    {"prep": prep, "run": run, "check": check}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__))()
