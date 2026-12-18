"""Build the Glikl of Hameln, Zikhroynes (Memoirs) reader: docs/part-NN.html for each translated part, docs/index.html, docs/background.html
(if BACKGROUND.md is there), docs/work.json. The builder is the standard one of the build kit (openseforim/kit,
module oskit.prose: its first lines describe the files and the marks); the settings are in scripts/config.py.

  py -3.13 -I scripts/build_site.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import config as C  # noqa: E402
from oskit import prose  # noqa: E402

class Builder(prose.Builder):
    def toc_html(self):
        """The contents, by book (scripts/books.py), in the shared layout (oskit.toc)."""
        from html import escape
        from oskit import toc
        from books import BOOKS
        book_of = {1: 1, 2: 1}
        for b, spec in BOOKS.items():
            for i in range(len(spec["pieces"])):
                book_of[spec["first_part"] + i] = b
        names = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven"}
        sections = []
        for k in sorted(self.PARTS):
            b = book_of.get(k, 0)
            if not sections or sections[-1]["book"] != b:
                sections.append({"book": b, "label": f"Book {names.get(b, b)}", "items": []})
            sections[-1]["items"].append({"href": f"part-{k:02d}.html", "n": k, "title": escape(self.PARTS[k][0])})
        for s in sections:
            s.pop("book")
        return toc.render([{"title": None, "sections": sections}],
                          note=f"{C.REST}: not yet translated." if C.REST else None)



B = Builder(ROOT, C)
# for the other scripts of this reader
PARTS, CALLS, parse_pages, read_blocks, split_spec = B.PARTS, B.CALLS, B.parse_pages, B.read_blocks, B.split_spec

if __name__ == "__main__":
    B.run()
