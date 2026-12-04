"""Assemble one book (Book 2 on; books.py gives its pieces) for the reader from Argon's pieces (mt_argon.py) and the
proofread pages (data/proof, made by proof_argon.py apply).

  py -3.13 scripts/assemble.py 2      -> data/he/p023b.txt ... p074.txt, data/en/part-03..06.*, a report
  py -3.13 scripts/place_calls.py run 2   -> data/mt/book2_calls.argon.json; then assemble.py 2 again

- The pieces were cut at page ends, mid-sentence: the last row of a piece and the first row of the next are joined
  (SEAMS gives the English at each join).
- Reader parts: part 3 = piece a, part 4 = b, part 5 = c, part 6 = d; a part ends after the joined row, so the page
  where the next part begins is split: pNNN (end of one part) and pNNNb (start of the next).
- Row starts are found in the pages as in place_rows.py.
- Footnote calls in the English ({n}, numbered through the part) are placed after the English word that the gloss
  explains; where none is found, at the same relative place as in the Yiddish (listed in the report for a check).
- ⚠ marks are renumbered through each part; the notes go to part-NN.notes.json."""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
PROOF, MT, HE, EN = ROOT / "data" / "proof", ROOT / "data" / "mt", ROOT / "data" / "he", ROOT / "data" / "en"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from books import BOOKS, SEAM_FIX  # noqa: E402

if len(sys.argv) != 2 or not sys.argv[1].isdigit() or int(sys.argv[1]) not in BOOKS:
    sys.exit(__doc__)
BOOK = int(sys.argv[1])
SPEC = BOOKS[BOOK]
JOBS = [p[0] for p in SPEC["pieces"]]
FIRST_PART = SPEC["first_part"]
START, END = SPEC["pieces"][0][1], SPEC["pieces"][-1][2]
CALL = re.compile(r"(?<=[א-ת׳״'\")\].])\s?(\d{1,2})\)")

# English at each join: (text cut from the end of the earlier row, text it becomes), (prefix cut from the later row)
SEAMS = SPEC.get("seams", {})
SEAM_LOG = []
EXTRA_GLOSSES = SPEC.get("extra_glosses", {})


def load():
    rows, glosses, notes_by_row = [], {}, []
    for job in JOBS:
        d = json.loads((MT / f"{job}.argon.json").read_text(encoding="utf-8"))
        glosses.update(d.get("glosses", {}))
        jr = [dict(r, job=job) for r in d["rows"]]
        jnotes = d.get("notes", {})
        for r in jr:   # keep each ⚠ note with its row, renumbered later
            r["warn"] = {k: jnotes.get(k, "") for k in re.findall(r"⚠(\d+)", r["en"])}
        mid_start = next(p[5] for p in SPEC["pieces"] if p[0] == job)
        if mid_start and job not in SEAMS and rows and jr:
            # automatic seam (Book 3 on): the piece before ended after a comma, this one goes on with the clause
            prev, first = rows[-1], jr.pop(0)
            first["en"] = re.sub(r"⚠(\d+)", lambda m: f"⚠{int(m.group(1)) + 1000}", first["en"])
            first["warn"] = {str(int(k) + 1000): v for k, v in first["warn"].items()}
            tail, head = prev["en"].rstrip(), first["en"].lstrip()
            (t_old, t_new), (h_old, h_new) = SEAM_FIX.get(job, [("", ""), ("", "")])
            if t_old:
                if not tail.endswith(t_old):
                    sys.exit(f"{job}: seam fix not at the end of the row: {tail[-80:]}")
                tail = tail[:-len(t_old)] + t_new
            if h_old:
                if not head.startswith(h_old):
                    sys.exit(f"{job}: seam fix not at the start of the row: {head[:80]}")
                head = h_new + head[len(h_old):]
            if tail.endswith(",") and head[:1].isupper() and not re.match(r"(I\b|God|[A-Z][a-z]+ [A-Z])", head):
                head = head[0].lower() + head[1:]
            prev["en"] = tail + " " + head
            prev["warn"].update(first["warn"])
            prev["joined"] = True
            SEAM_LOG.append(f"{job}: ...{tail[-70:]} | {head[:70]}...")
        if job in SEAMS:
            (old_end, new_end), cut = SEAMS[job]
            prev = rows[-1]
            if not prev["en"].rstrip().endswith(old_end):
                sys.exit(f"{job}: seam text not at the end of the previous row: {prev['en'][-80:]}")
            first = jr.pop(0)
            if cut and not first["en"].startswith(cut):
                sys.exit(f"{job}: seam text not at the start of the row: {first['en'][:80]}")
            prev["en"] = prev["en"].rstrip()[:-len(old_end)] + new_end + " " + first["en"][len(cut):]
            prev["warn"].update(first["warn"])     # ⚠ numbers can clash only across pieces: renumbered below
            prev["joined"] = True
        rows += jr
    for old, new in SPEC.get("rename_glosses", {}).items():
        if old in glosses and new not in glosses:
            glosses[new] = glosses.pop(old)
    glosses.update(EXTRA_GLOSSES)
    return rows, glosses


def norm(w):
    return re.sub(r"[^\w'\"׳״]", "", re.sub(r"\d+\)", "", w))


def page_lines():
    pages = {}
    for n in range(START[0], END[0] + 1):
        lines = [l.strip() for l in (PROOF / f"p{n:03d}.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
        a = START[1] - 1 if n == START[0] else 0
        b = END[1] if n == END[0] else len(lines)
        pages[n] = [l.split() for l in lines[a:b]]
    return pages


def main():
    rows, glosses = load()
    pages = page_lines()
    tokens = [(n, li, wi, norm(w)) for n in pages for li, ws in enumerate(pages[n]) for wi, w in enumerate(ws) if norm(w)]
    seq = [t[3] for t in tokens]
    pos, bad, at = -1, [], []
    for i, r in enumerate(rows):
        want = [norm(w) for w in r["start"].split() if norm(w)]
        hit = -1
        for k in (4, 3, 2):
            for j in range(pos + 1, len(seq) - k + 1):
                if seq[j:j + k] == want[:k]:
                    hit = j
                    break
            if hit >= 0:
                break
        if hit < 0:
            bad.append((i + 1, r["start"]))
        else:
            pos = hit
        at.append(tokens[hit][:3] if hit >= 0 else None)
    if bad:
        sys.exit(f"row starts not found: {bad}")
    at[0] = (START[0], 0, 0)
    # the Yiddish of each row (for the relative place of the calls) and the part of each row
    part_of, n_part = [], FIRST_PART - 1
    for r in rows:
        if r["job"] != (rows[len(part_of) - 1]["job"] if part_of else None):
            n_part += 1
        part_of.append(n_part)
    flat = [(n, li, wi) for n in pages for li, ws in enumerate(pages[n]) for wi in range(len(ws))]
    index = {x: k for k, x in enumerate(flat)}
    bounds = [index[a] for a in at] + [len(flat)]
    row_words = [[pages[n][li][wi] for (n, li, wi) in flat[bounds[i]:bounds[i + 1]]] for i in range(len(rows))]
    # page files: the page where a part begins is split if the part before also has words on it
    split = {}
    for p in set(part_of):
        i0 = part_of.index(p)
        n0, li0, wi0 = flat[bounds[i0]]
        if p > FIRST_PART and (li0, wi0) != (0, 0):
            split[p] = n0
    stems_of_part, files = {}, {}
    for i in range(len(rows)):
        p = part_of[i]
        for k in range(bounds[i], bounds[i + 1]):
            n, li, wi = flat[k]
            stem = f"p{n:03d}" + ("b" if n == START[0] or split.get(p) == n else "")
            f = files.setdefault(stem, {"page": n, "words": []})
            f["words"].append((li, pages[n][li][wi], k == bounds[i] and i > 0))
            stems_of_part.setdefault(p, [])
            if stem not in stems_of_part[p]:
                stems_of_part[p].append(stem)
    report = []
    for stem, f in files.items():
        n = f["page"]
        out, line, cur_li = [f"@ {n}"], [], None
        for li, w, row_start in f["words"]:
            if li != cur_li and line:
                out.append(" ".join(line))
                line = []
            if row_start:       # also at the top of a page: build_site.py runs a unit on across pages
                if line:
                    out.append(" ".join(line))
                    line = []
                out.append("")
            line.append(w)
            cur_li = li
        if line:
            out.append(" ".join(line))
        body = "\n".join(out[1:])
        calls = set(CALL.findall(body))
        nf = PROOF / f"p{n:03d}.notes.txt"
        notes = [l.strip() for l in nf.read_text(encoding="utf-8").splitlines() if l.strip()] if nf.exists() else []
        mine = [x for x in notes if re.match(r"(\d+)\)", x) and re.match(r"(\d+)\)", x).group(1) in calls]
        while out[-1] == "":
            out.pop()
        if mine:
            out += ["---"] + mine
        (HE / f"{stem}.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    # English per part
    dump = {}
    pf = MT / f"book{BOOK}_calls.argon.json"     # from place_calls.py: {part: {row: English with {n}}}
    placed = json.loads(pf.read_text(encoding="utf-8")).get("placed", {}) if pf.exists() else {}
    for p in sorted(stems_of_part):
        idx = [i for i in range(len(rows)) if part_of[i] == p]
        en_blocks, fn_blocks, warn, seqn, wseq, seen = [], [], {}, 0, 0, {}
        for i in idx:
            r, yid = rows[i], " ".join(row_words[i])
            text = r["en"]
            # ⚠ renumbered through the part
            def wren(m):
                nonlocal wseq
                wseq += 1
                warn[str(wseq)] = {"he": "", "note": r["warn"].get(m.group(1), "")}
                return f"⚠{wseq}"
            text = re.sub(r"⚠(\d+)", wren, text)
            # each call of this row with its number in the part (a second call to the same footnote keeps it)
            calls, yid_marked = [], []
            for k in range(bounds[i], bounds[i + 1]):
                n, li, wi = flat[k]
                def mk(m):
                    nonlocal seqn
                    key = (n, m.group(1))
                    if key not in seen:
                        seqn += 1
                        seen[key] = seqn
                        g = glosses.get(f"{n}.{m.group(1)}")
                        if g is None:
                            report.append(f"part {p}: gloss {n}.{m.group(1)} has no English")
                            g = "?"
                        fn_blocks.append(f"{seqn}) {fmt_gloss(g)}")
                    calls.append((seen[key], glosses.get(f"{n}.{m.group(1)}", "?"), n, m.group(1), k - bounds[i]))
                    return f"⟦{seen[key]}⟧"
                yid_marked.append(CALL.sub(mk, pages[n][li][wi]))
            want = sorted(c[0] for c in calls)
            dump.setdefault(str(p), []).append({"row": idx.index(i) + 1, "yid": " ".join(yid_marked), "en": text,
                                                "calls": want})
            ok = placed.get(str(p), {}).get(str(idx.index(i) + 1))
            if ok and strip_calls(ok) == text and sorted(map(int, re.findall(r"\{(\d+)\}", ok))) == want:
                en_blocks.append(ok)
                continue
            if calls and str(p) in placed:
                report.append(f"part {p} row {idx.index(i) + 1}: Argon's placement not usable, heuristic used")
            placed_at = 0
            for num_in_part, g, n, num, wpos in calls:
                text, placed_at, how = place_call(text, num_in_part, g, wpos / max(1, len(row_words[i])), placed_at)
                if how != "word":
                    report.append(f"part {p} row {idx.index(i) + 1}: call {{{num_in_part}}} ({n}.{num}: {g[:50]}) placed by "
                                  f"position: ...{text[max(0, placed_at - 60):placed_at + 5]}...")
            en_blocks.append(text)
        for k, v in warn.items():   # the Yiddish words of the note: the part of the note before ':'
            note = v["note"]
            if ":" in note[:80]:
                v["he"], v["note"] = note.split(":", 1)[0].strip(), note.split(":", 1)[1].strip()
        (EN / f"part-{p:02d}.en.txt").write_text("\n\n".join(en_blocks) + "\n", encoding="utf-8")
        (EN / f"part-{p:02d}.fn.en.txt").write_text("\n\n".join(fn_blocks) + "\n", encoding="utf-8")
        (EN / f"part-{p:02d}.notes.json").write_text(json.dumps(warn, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"part {p}: {len(idx)} rows, {seqn} footnotes, {len(warn)} notes; stems {stems_of_part[p][0]}..."
              f"{stems_of_part[p][-1]} ({len(stems_of_part[p])})")
    (MT / f"book{BOOK}_parts.json").write_text(json.dumps(stems_of_part, indent=1), encoding="utf-8")
    (MT / f"book{BOOK}_rows.json").write_text(json.dumps(dump, ensure_ascii=False, indent=1), encoding="utf-8")
    # the book heading (Book 2 only): a heading row of its own in the Yiddish and in the English
    if "heading" in SPEC:
        head_he, head_en = SPEC["heading"]
        f0 = HE / f"p{START[0]:03d}b.txt"
        t = f0.read_text(encoding="utf-8")
        if f"\n{head_he}\n" in t:
            f0.write_text(t.replace(f"\n{head_he}\n", f"\n# {head_he}\n\n", 1), encoding="utf-8")
            f3 = EN / f"part-{FIRST_PART:02d}.en.txt"
            e3 = f3.read_text(encoding="utf-8")
            if not e3.startswith(head_en + " "):
                sys.exit(f"part {FIRST_PART}: the English does not begin with the book heading")
            f3.write_text(head_en + "\n\n" + e3[len(head_en) + 1:], encoding="utf-8")
    print("\n".join(report) or "all calls placed after their word")
    print(f"{len([x for x in report if 'position' in x])} calls placed by position")
    if SEAM_LOG:
        print("joined rows (check the English at the join):\n  " + "\n  ".join(SEAM_LOG))


def strip_calls(s):
    return re.sub(r"\s*\{\d+\}", "", s)


def fmt_gloss(g):
    g = g.strip()
    m = re.match(r"^(.*?)\s*\(([^()]+)\)\.?$", g)
    if m and m.group(1):
        return f"{m.group(1)}: {m.group(2)}."
    return g


STOP = {"the", "and", "that", "with", "from", "this", "have", "were", "they", "which", "here", "into", "also", "for",
        "are", "was", "not", "see"}


def place_call(text, n, gloss, frac, after):
    """Put {n} after the English word the gloss explains (after position `after`), else at the same relative place."""
    mean = re.findall(r"\(([^()]+)\)", gloss) or [gloss.split(":", 1)[-1]]
    words = [w.lower() for w in re.findall(r"[A-Za-z]{4,}", " ".join(mean)) if w.lower() not in STOP]
    for w in words:
        stem = w[:5]
        for m in re.finditer(r"[A-Za-z]+", text):
            if m.start() >= after and m.group(0).lower().startswith(stem):
                end = m.end()
                while end < len(text) and text[end] in ",.;:!?\"'’”)":
                    end += 1
                return text[:end] + f"{{{n}}}" + text[end:], end + len(str(n)) + 2, "word"
    target = max(after, int(frac * len(text)))
    m = re.search(r"[,.;:!?]\s|\s", text[target:])
    end = target + (m.start() + 1 if m and text[target + m.start()] in ",.;:!?" else (m.start() if m else len(text) - target))
    return text[:end] + f"{{{n}}}" + text[end:], end + len(str(n)) + 2, "position"


if __name__ == "__main__":
    main()
