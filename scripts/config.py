"""Settings of the Glikl reader, used by build_site.py and make_scans.py."""
from pathlib import Path

SHORT = "Glikl, Zikhroynes"
TITLE_HE = "זכרונות מרת גליקל האמיל"
TITLE_HTML = "Glikl of Hameln, <i>Zikhroynes</i> (Memoirs)"
SUBTITLE = "The memoirs of a Jewish merchant woman of Hamburg (1691–1719), Western Yiddish with an English translation"
EDITION = "ed. David Kaufmann, Frankfurt am Main 1896"
SCAN_NAME = "the archive.org scan"
NOTES_HEAD = "Kaufmann's glosses"
REST = "Books 3–7"

# A page file is a printed page (p001 = p. 1). Google scanned the book from the back, so printed page N is
# PDF page 479 - N; the page images are those made for the Kaggle OCR run (batch 4).
PAGES_DIR = Path(__file__).resolve().parents[2] / "openseforim-scans" / "kaggle" / "batch4" / "pages" / "glikl"
IA_ID = "zikhronotmaratg00kaufgoog"


def pdf_page(stem):
    return 479 - int(stem[1:4])


def scan_url(stem):
    return f"https://archive.org/details/{IA_ID}/page/n{pdf_page(stem) - 1}/mode/1up"


PARTS = {
    1: ("Book 1: Why I write",
        "The world built on kindness, the just and the wicked, the parable of the ship and the ropes",
        ["p001", "p002", "p003", "p004", "p005", "p006"]),
    2: ("Book 1 (end): The physician's seven herbs",
        "Repentance and God's mercy, the physician in prison, the bird and its fledglings, Alexander and the sages",
        ["p006b"] + [f"p{n:03d}" for n in range(7, 24)]),
    3: ("Book 2: Childhood in Hamburg and Altona",
        "Her birth, the Jews of Altona and Hamburg, the Swedish war, her grandparents, her parents' marriage",
        ["p023b"] + [f"p{n:03d}" for n in range(24, 37)]),
    4: ("Book 2: Her grandmother; the tale of the pious man",
        "Her grandmother's last years, and the story of the pious man who lost his wife and children",
        ["p036b"] + [f"p{n:03d}" for n in range(37, 50)]),
    5: ("Book 2: The riddle; her betrothal and wedding",
        "The end of the tale, her father's years as warden, her marriage to Ḥayim in Hameln",
        ["p049b"] + [f"p{n:03d}" for n in range(50, 63)]),
    6: ("Book 2 (end): Her husband's family; the first years of marriage",
        "Her father-in-law's children, the move from Hameln to Hamburg, Ḥayim, her first children",
        ["p062b"] + [f"p{n:03d}" for n in range(63, 75)]),
}

ABOUT = """Glikl bas Leyb (1646–1724), known as Glikl of Hameln, was a merchant woman of Hamburg and, from 1700, of
Metz. After the death of her husband Ḥayim in 1689 she began to write, for her children, a book in seven parts:
a moral introduction, then the story of her family, her marriage, her business and her widowhood, with the tales and
parables she knew. It is the first known autobiography by a Jewish woman, and one of the main sources for the life of
the German Jews around 1700. The Yiddish original was printed only in 1896, by David Kaufmann."""

INDEX_BODY = """<h2>The Yiddish text</h2>
<ul>
<li><b>Base text:</b> <i>Die Memoiren der Glückel von Hameln</i>, ed. David Kaufmann (Frankfurt am Main 1896), the
first and only full edition of the original. Scan: Internet Archive,
<a href="https://archive.org/details/zikhronotmaratg00kaufgoog">zikhronotmaratg00kaufgoog</a> (Google scan of a
public-domain copy). On pp. 18, 20 and 22 a fold in that copy hides part of the text; there the text is read from
the Munich copy of the same edition (Bayerische Staatsbibliothek,
<a href="https://www.digitale-sammlungen.de/en/view/bsb11798381">bsb11798381</a>).</li>
<li><b>OCR:</b> Kraken with the PP-OCRv6 model, line by line, then checked against the scan by eye. Spelling,
abbreviations and Hebrew words are as printed, misprints included. From Book 2 on, the OCR was first proofread
against the page image by Gemini 4 Argon, and each of its changes of a whole word was checked by eye. In this type ג
and נ differ only by a small foot, which is often worn; where the two cannot be told apart, the text has the letter
that the word needs.</li>
<li><b>Kaufmann's glosses:</b> his short German footnotes on rare Yiddish words follow the text of each part, with an
English rendering.</li>
</ul>

<h2>Method</h2>
<ul>
<li><b>Rows.</b> The print runs on with very few paragraph breaks; one row here is one sense unit chosen by the
translator, so a row can begin in the middle of a printed line.</li>
<li><b>English.</b> Close to the Yiddish; biblical and rabbinic quotations are marked with the translator's references
in gray brackets.</li>
<li><b>Uncertain renderings</b> have the mark ⚠ and a note at the end of the page.</li>
<li><b>Translator.</b> The translation is by Claude (Anthropic), directed and reviewed by Ezra Brand.</li>
</ul>

<h2>Translations that exist</h2>
<ul>
<li>German: Alfred Feilchenfeld (1913, abridged); Bertha Pappenheim (1910, complete).</li>
<li>English: Marvin Lowenthal (1932, from Feilchenfeld's German); Beth-Zion Abrahams (1962, from the Yiddish,
abridged).</li>
<li>Modern editions: Chava Turniansky, Hebrew translation with the Yiddish text (2006), and its English version
(2019).</li>
</ul>"""

WORK = {"schema": 1, "slug": "glikl", "order": 40, "kind": "translation",
        "title": "Glikl of Hameln, *Zikhroynes*", "short_title": "*Zikhroynes*", "title_he": TITLE_HE,
        "author": "Glikl bas Leyb of Hameln (1646–1724)",
        "status_label": "In progress · Books 1–2 (pp. 1–74)",
        "start": "part-01.html", "start_label": "Book 1: Why I write",
        "summary": "The memoirs of a Jewish merchant woman of Hamburg and Metz, the Yiddish original with an English translation.",
        "base_edition": {"label": "ed. Kaufmann, Frankfurt 1896; archive.org scan",
                         "scan_url": "https://archive.org/details/zikhronotmaratg00kaufgoog"},
        "method": "Sense units of the Western Yiddish beside the English; Yiddish from Kraken OCR checked against the scan.",
        "cite": "Glikl of Hameln, *Zikhroynes*, Yiddish text with English translation, ed. Ezra Brand. Open Seforim",
        "url": "https://openseforim.org/glikl/", "repo": "https://github.com/openseforim/glikl",
        "licence": {"name": "CC BY-SA 4.0", "url": "https://creativecommons.org/licenses/by-sa/4.0/"}}
