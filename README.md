# Glikl of Hameln, *Zikhroynes*: Yiddish and English

Glikl bas Leyb (1646–1724), a merchant woman of Hamburg and later of Metz, began after her husband's death in 1689 to
write a book for her children in seven parts: a moral introduction, then the story of her family, her marriage, her
business and her widowhood, with the tales and parables she knew. It is the earliest known memoir by a Jewish woman.
This repository holds the Western Yiddish original as printed by David Kaufmann (1896), checked against the scan, an
English translation, and the scripts that build the reader.

<!-- top block: made by openseforim-kit/scripts/readme_top_block.py; edit work.json, not these lines -->
**[Read it at openseforim.org/glikl](https://openseforim.org/glikl/)**

- **Status:** Complete · 7 books, 24 parts
- **Cite:** Glikl of Hameln, *Zikhroynes*, Yiddish text with English translation, ed. Ezra Brand. Open Seforim, <https://openseforim.org/glikl/>.
- **Found a mistake?** [Open an issue](https://github.com/openseforim/glikl/issues) on this repository.
<!-- end of top block -->

## Status

| Part | Pages | Status |
|---|---|---|
| 1. Book 1: Why I write | 1–6 (to "ווארנין,", line 6 of p. 6) | 04-Dec-2026. Yiddish checked against the scan line by line; 15 rows and Kaufmann's 16 glosses translated. |
| 2– | Book 1 from p. 6 (ends p. 23), Books 2–7 (to p. 400) | OCR only (`data/yi_raw/`), not checked or translated |

## Sources

- **Base text:** *Die Memoiren der Glückel von Hameln*, ed. David Kaufmann (Frankfurt am Main 1896), the only
  public-domain edition of the original. Scan: Internet Archive
  [zikhronotmaratg00kaufgoog](https://archive.org/details/zikhronotmaratg00kaufgoog) (Google scan, 486 pages).
  Google scanned the book from the back: printed page N is PDF page 479 − N. Page files `pNNN` here are printed
  pages.
- **Translations that exist:** German by Bertha Pappenheim (1910) and Alfred Feilchenfeld (1913, abridged); English
  by Marvin Lowenthal (1932) and Beth-Zion Abrahams (1962); Chava Turniansky's critical edition with Hebrew
  translation (2006) and its English version (2019). None of them was used for this text or translation.

## Method

- **OCR:** [Kraken](https://kraken.re/) with the PP-OCRv6 medium model, line by line, on Kaggle GPUs (04-Dec-2026),
  pages at half size. On about 80 pages the line finder joined the page number and the first text line into one
  image, which read as empty; those lines were cut again and read with the local Kraken. Raw output of the whole
  text: `data/yi_raw/` (not checked; Kaufmann's German glosses in `pNNN.notes.txt`, with the word order reversed).
- **Checking:** every line compared with the scan by eye; spelling, abbreviations and misprints as printed.
- **Rows:** the print has almost no paragraph breaks; one row is one sense unit chosen by the translator, so a row
  can begin in the middle of a printed line.
- **English:** close to the Yiddish; biblical and rabbinic quotations marked in [gray brackets], checked against the
  Sefaria texts. The translation is by Claude (Anthropic), directed and reviewed by Ezra Brand.

## Files

- `data/he/pNNN.txt`: checked Yiddish, one file per printed page (`@ N` printed page; blank line = row break;
  `---` then Kaufmann's glosses, `N) ...`).
- `data/en/part-NN.en.txt`, `part-NN.fn.en.txt`, `part-NN.notes.json`: English rows, glosses, uncertain renderings.
- `scripts/config.py`: the work's settings; `scripts/build_site.py` builds `docs/`; `scripts/make_scans.py` makes the
  page images for the scan panel (from the OCR page images in the sibling `openseforim-scans` folder);
  `scripts/serve_preview.py` serves `docs/` locally with the site's assets.

## Licence

Text and translation: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The Yiddish original and
Kaufmann's edition are in the public domain.

## For developers

The pages are built by GitHub Actions on every push and once a day (`.github/workflows/build.yml`, with the shared
build kit [openseforim/kit](https://github.com/openseforim/kit)); `docs/*.html` and `docs/work.json` are not
committed. To preview locally: `py -3.13 scripts/build_site.py` (needs the kit:
`py -3.13 -m pip install -e ../openseforim-kit`).
