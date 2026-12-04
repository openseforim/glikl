"""The books of Glikl's Zikhroynes from Book 2 on: where each book begins and ends, and its pieces.

One piece = one Argon translation job (mt_argon.py) = one reader part (assemble.py, build_site.py). Positions are
(printed page, line), lines counted as the non-empty lines of data/proof/pNNN.txt; END = the last line of the page.
A piece that begins in the middle of a sentence (mid_start) is joined to the piece before it: SEAMS gives the English
at the join. From Book 3 on, the pieces are cut at the end of a sentence, so they need no seams."""
END = 999

# piece: (job name, first (page, line), last (page, line), part title, part summary, mid_start, mid_end)
BOOKS = {
    2: {"first_part": 3,
        "what": "Book 2 (her family, her childhood and marriage)",
        "heading": ('ספר שני בס"ד.', "Book Two, with the help of Heaven."),
        "pieces": [
            ("book2a", (23, 11), (35, END), "Book 2: Childhood in Hamburg and Altona",
             "Her birth, the Jews of Altona and Hamburg, the Swedish war, her grandparents, her parents' marriage",
             False, True),
            ("book2b", (36, 1), (48, END), "Book 2: Her grandmother; the tale of the pious man",
             "Her grandmother's last years, and the story of the pious man who lost his wife and children", True, True),
            ("book2c", (49, 1), (61, END), "Book 2: The riddle; her betrothal and wedding",
             "The end of the tale, her father's years as warden, her marriage to Ḥayim in Hameln", True, True),
            ("book2d", (62, 1), (74, 19), "Book 2 (end): Her husband's family; the first years of marriage",
             "Her father-in-law's children, the move from Hameln to Hamburg, Ḥayim, her first children", True, False),
        ],
        "seams": {
            "book2b": (("the maid came into the", "the maid came into the"), "came into the "),
            "book2c": (("but the shipmaster begged", "but the shipmaster begged that"), ""),
            "book2d": (("and beat all three within an inch of their lives",
                        "and wounded all three within an inch of their lives"), "wounded. "),
        },
        "extra_glosses": {   # glosses added after the run (footnotes read again from the scan, or renumbered)
            "64.1": "zu Kohle und Nichte: to coal and nothing (i.e. his wealth came to nothing).",
            "64.2": "Phöbus b. Senior; according to the memorial book of Minden he died in 1682; see Löwenstein in "
                    "Zeitschrift für die Geschichte der Juden in Deutschland I, 195.",
            "64.3": "On the 'Spinnholz', the Friday evening before the wedding, see Zunz, Gottesdienstliche Vorträge, "
                    "2nd ed., 457 n.; Berliner, Aus dem innern Leben der deutschen Juden, p. 26 n. 127; Isidor Loeb in "
                    "Annuaire de la Société des études juives I, 89 n. 1 = Güdemann, op. cit., 119 n. 8.",
            "64.4": "On this setting-out (of the vessels on the table), see Schudt IV, 3, 84.",
        },
        "rename_glosses": {"47.3": "47.4"}},
}
# Books 3-7 are added below when the proofread pages give the cut lines (see PIECES_3_7).


def pieces_of(book):
    return BOOKS[book]["pieces"]


def all_jobs():
    """job name -> (first, last, source, what, mid_start, mid_end) for mt_argon.py."""
    jobs = {}
    for b, spec in BOOKS.items():
        ps = spec["pieces"]
        for i, (job, a, z, title, summ, ms, me) in enumerate(ps):
            what = f"{spec['what']}, pages {a[0]}-{z[0]}"
            if i == 0:
                what = f"the beginning of {what}"
            elif i == len(ps) - 1:
                what = f"the end of {what}"
            jobs[job] = (a, z, "proof", what, ms, me)
    return jobs


def parts():
    """part number -> (title, summary, book, job)."""
    out = {}
    for b, spec in BOOKS.items():
        for i, (job, a, z, title, summ, ms, me) in enumerate(spec["pieces"]):
            out[spec["first_part"] + i] = (title, summ, b, job)
    return out
