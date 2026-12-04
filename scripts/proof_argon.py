"""Proofreading of the Kraken OCR against the page scan with Gemini 4 Argon on OpenRouter, one call per page.

Argon does not rewrite the page. It gets the scan image and the OCR lines with numbers, and returns only a list of
corrections (line, OCR text, corrected line, confidence) and the footnotes as printed. `apply` writes the corrected
page and a diff for a human check. Old spelling and the print's own misprints must stay: the prompt says so, and the
test on Book 1 (score_proof.py, against the pages proofread by hand) measures how often Argon breaks that rule.

  py -3.13 scripts/proof_argon.py prep  7        -> data/proof/prompt_p007.txt + image_p007.jpg (no API call)
  py -3.13 scripts/proof_argon.py run   7 22     -> data/proof/argon/pNNN.json, one call per page (skips pages done)
  py -3.13 scripts/proof_argon.py apply 7 22     -> data/proof/pNNN.txt (+ .notes.txt) and data/proof/pNNN.diff.txt

Options: --workers=4 (parallel calls), --width=2000 (image width in pixels sent to the model).
Pages are printed page numbers; the image is the IA scan (config.PAGES_DIR, PDF page = 479 - printed page).
Key: OPENROUTER_KEY_FILE, default ..\\..\\openseforim-key.txt. Expected cost about $0.03 per page."""
import base64
import io
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "yi_raw"
OUT = ROOT / "data" / "proof"
KEY_FILE = Path(os.environ.get("OPENROUTER_KEY_FILE", ROOT.parent / "openseforim-key.txt"))
MODEL, EFFORT = "google/gemini-4-argon", "low"
SUP = str.maketrans("¹²³⁴⁵⁶⁷⁸⁹⁰", "1234567890")

PROMPT = """You proofread OCR of a printed page against the image of that page.

The book: the memoirs (Zikhroynes) of Glikl of Hameln, Western Yiddish of the 1690s in Hebrew letters, printed by
David Kaufmann, Frankfurt am Main 1896. The language has German-like spelling (ווישין = wissen, אונ' = und,
גיוועזין = gewesen) and many Hebrew and Aramaic words and abbreviations (ח"ו, הש"י, בעו"ה). At the foot of the page
are Kaufmann's footnotes: short German glosses in Latin letters, each "N) text"; in the Yiddish, a footnote call is
the number with a bracket right after the word, written here as "N)" (e.g. גילינט4)).

Below are the OCR lines of the main text, numbered as they stand on the page. The OCR has some wrong letters (often
ג/נ, ד/ר, ה/ח, ו/ז, ו/י, ס/ם, כ/ב), lost or extra letters, lost footnote numbers, and sometimes a lost line.

YOUR TASK: compare every OCR line with the image, letter by letter, and report where the OCR differs from the PRINT.

Rules - read them carefully:
- Transcribe what is PRINTED, not what is correct. The spelling of the 1690s is not modern Yiddish or German: never
  modernise it, never make it consistent. If the print itself has a misprint (a wrong letter, a doubled word), KEEP
  it. Only fix letters that the OCR read differently from the print.
- Keep the print's punctuation (commas, periods, colons, the quote mark in abbreviations as " and the apostrophe as ').
  Ignore the difference between curly and straight quote marks.
- Do not report a line that is already right. Do not guess where the image is unclear or hidden: then leave the line
  as it is, or give conf "low".
- If a line of the print is missing in the OCR, report it in "missing_lines" with the number of the line it follows
  (0 = before line 1). Do not count the page number or the running head as a line.
- Footnotes: give the footnotes at the foot of the page as printed, one per item, "N) text" (German in Latin letters;
  Hebrew letters where the footnote has them). If the page has none, give [].

Return ONLY a JSON object:
{{"corrections": [{{"line": 12, "ocr": "the OCR line as given", "fixed": "the whole line as printed",
   "conf": "high|medium|low", "why": "a few words: which letters"}}, ...],
 "missing_lines": [{{"after": 0, "text": "the line as printed", "conf": "high|medium|low"}}, ...],
 "footnotes": ["1) ...", ...]}}

The OCR lines of printed page {page}:
{lines}"""


def ocr_lines(page):
    return [ln.strip().translate(SUP) for ln in (RAW / f"p{page:03d}.txt").read_text(encoding="utf-8").splitlines()
            if ln.strip()]


def image_b64(page, width):
    from PIL import Image
    src = config.PAGES_DIR / f"p{config.pdf_page(f'p{page:03d}'):03d}.png"
    im = Image.open(src).convert("L")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return buf.getvalue()


def prompt_for(page):
    lines = ocr_lines(page)
    return PROMPT.format(page=page, lines="\n".join(f"{i}: {ln}" for i, ln in enumerate(lines, 1)))


def prep(page, width):
    OUT.mkdir(parents=True, exist_ok=True)
    p = prompt_for(page)
    (OUT / f"prompt_p{page:03d}.txt").write_text(p, encoding="utf-8")
    img = image_b64(page, width)
    (OUT / f"image_p{page:03d}.jpg").write_bytes(img)
    print(f"p{page}: {len(ocr_lines(page))} lines, prompt {len(p)} chars, image {len(img) // 1024} KB "
          f"-> {OUT / f'prompt_p{page:03d}.txt'}")


def parse(text):
    cands = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)[::-1] + re.findall(r"\{.*\}", text, re.S)
    # a Hebrew abbreviation mark (ב"ה) left unescaped inside a JSON string breaks the JSON: escape it and try again
    for c in cands + [re.sub(r'(?<=[א-ת])"(?=[א-ת])', r'\\"', c) for c in cands]:
        try:
            d = json.loads(c)
            if isinstance(d, dict) and "corrections" in d:
                return d
        except Exception:
            continue
    return {}


def reparse(pages):
    """Read again the saved answers that had no JSON (no new call)."""
    for page in pages:
        f = OUT / "argon" / f"p{page:03d}.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("raw_answer"):
            ans = parse(d["raw_answer"])
            if ans:
                d.update(ans, raw_answer="")
                f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"p{page}: {'read' if ans else 'STILL NO JSON'}")


def call(page, width, key):
    import requests
    out = OUT / "argon" / f"p{page:03d}.json"
    if out.exists():
        return page, "done before", 0.0
    img = base64.b64encode(image_b64(page, width)).decode()
    content = [{"type": "text", "text": prompt_for(page)},
               {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + img}}]
    body = {"model": MODEL, "max_tokens": 16000, "messages": [{"role": "user", "content": content}],
            "reasoning": {"effort": EFFORT}, "usage": {"include": True}}
    t = time.time()
    for attempt in range(3):
        try:
            r = requests.post("https://openrouter.ai/api/v1/chat/completions",
                              headers={"Authorization": "Bearer " + key}, json=body, timeout=900)
            d = r.json()
            if r.ok and "error" not in d:
                break
            err = f"HTTP {r.status_code}: {str(d.get('error', d))[:300]}"
        except Exception as e:  # network or JSON error
            err = repr(e)[:300]
        print(f"p{page}: attempt {attempt + 1} failed: {err}", flush=True)
        time.sleep(10 * (attempt + 1))
    else:
        return page, "FAILED", 0.0
    text = d["choices"][0]["message"]["content"] or ""
    u = d.get("usage") or {}
    ans = parse(text)
    out.write_text(json.dumps({"model": MODEL, "effort": EFFORT, "page": page, "width": width,
                               "seconds": round(time.time() - t, 1), "cost": u.get("cost"), "usage": u, **ans,
                               "raw_answer": "" if ans else text}, ensure_ascii=False, indent=1), encoding="utf-8")
    state = (f"{len(ans.get('corrections', []))} corrections, {len(ans.get('missing_lines', []))} missing lines, "
             f"{len(ans.get('footnotes', []))} footnotes") if ans else "NO JSON (see raw_answer)"
    return page, state, u.get("cost") or 0.0


def run(pages, width, workers):
    key = KEY_FILE.read_text(encoding="utf-8").strip()
    (OUT / "argon").mkdir(parents=True, exist_ok=True)
    total, n = 0.0, 0
    print(f"{len(pages)} pages, {workers} workers, model {MODEL}", flush=True)
    with ThreadPoolExecutor(workers) as ex:
        for f in as_completed([ex.submit(call, p, width, key) for p in pages]):
            page, state, cost = f.result()
            n += 1
            total += cost
            print(f"{n}/{len(pages)} p{page}: {state}; ${cost:.4f} (total ${total:.4f})", flush=True)
    failed = [p for p in pages if not (OUT / "argon" / f"p{p:03d}.json").exists()]
    print(f"done {len(pages) - len(failed)}/{len(pages)}; cost ${total:.4f}" +
          (f"; NOT DONE: {failed} (run again to retry)" if failed else ""))


def corrected(page):
    """The OCR lines with Argon's corrections and missing lines applied; returns (lines, footnotes, log)."""
    d = json.loads((OUT / "argon" / f"p{page:03d}.json").read_text(encoding="utf-8"))
    lines = ocr_lines(page)
    fixed, log = list(lines), []
    for c in d.get("corrections", []):
        i = int(c.get("line", 0)) - 1
        if not 0 <= i < len(lines):
            log.append(f"  ? line {c.get('line')} out of range: {c.get('fixed')}")
            continue
        fixed[i] = c["fixed"].strip()
        log.append(f"  {i + 1:>2} [{c.get('conf', '?')}] {c.get('why', '')}\n     OCR:   {lines[i]}\n     Argon: {fixed[i]}")
    ov = OUT / "overrides.json"         # lines checked by eye: they win over Argon
    over = json.loads(ov.read_text(encoding="utf-8")).get(str(page), {}) if ov.exists() else {}
    if "notes" in over:
        d["footnotes"] = over["notes"]
        log.append("  footnotes [checked by eye]")
    for ln, text in over.items():
        if ln == "notes":
            continue
        fixed[int(ln) - 1] = text
        log.append(f"  {ln:>2} [checked by eye] {text}")
    out = [[ln] for ln in fixed]
    head = []
    for m in d.get("missing_lines", []):
        a = int(m.get("after", 0))
        (head if a == 0 else out[min(a, len(out)) - 1]).append(m["text"].strip())
        log.append(f"  +{a:>2} [{m.get('conf', '?')}] added line: {m['text'].strip()}")
    # an emptied line is a footnote line that the OCR put in the body: drop it
    return [x for x in head + [x for grp in out for x in grp] if x], d.get("footnotes", []), log


def apply(pages):
    for page in pages:
        if not (OUT / "argon" / f"p{page:03d}.json").exists():
            print(f"p{page}: no Argon answer yet")
            continue
        lines, notes, log = corrected(page)
        (OUT / f"p{page:03d}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (OUT / f"p{page:03d}.notes.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
        (OUT / f"p{page:03d}.diff.txt").write_text(f"p. {page}\n" + "\n".join(log) + "\n", encoding="utf-8")
        print(f"p{page}: {len(log)} changes -> {OUT / f'p{page:03d}.txt'}")


def page_args(args):
    nums = [int(a) for a in args if a.isdigit()]
    return list(range(nums[0], (nums[1] if len(nums) > 1 else nums[0]) + 1)) if nums else []


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = dict(x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)
    width, workers = int(opt.get("width", 2000)), int(opt.get("workers", 4))
    pages = page_args([x for x in a[1:] if not x.startswith("--")])
    if not a or a[0] not in ("prep", "run", "apply", "reparse") or not pages:
        sys.exit(__doc__)
    if a[0] == "prep":
        for p in pages:
            prep(p, width)
    elif a[0] == "run":
        run(pages, width, workers)
    elif a[0] == "reparse":
        reparse(pages)
    else:
        apply(pages)
