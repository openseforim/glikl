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
# Books 3-7: the print has almost no periods, so the pieces are cut after a line that ends with a comma (a clause);
# assemble.py joins the last row of a piece and the first row of the next. Titles are set after the translation.
CUTS = {   # book: (first part, what the book is, [(first, last) of each piece])
    3: (7, "Book 3 of the memoirs",
        [((74, 20), (89, 6)), ((89, 7), (104, 2)), ((104, 3), (119, 6)), ((119, 7), (134, 17))]),
    4: (11, "Book 4 of the memoirs",
        [((134, 18), (147, 14)), ((147, 15), (164, 26)), ((164, 27), (180, 17)), ((180, 18), (194, 15))]),
    5: (15, "Book 5 of the memoirs",
        [((194, 16), (209, 13)), ((209, 14), (223, 5)), ((223, 6), (237, 12)), ((237, 13), (256, 22)),
         ((256, 23), (271, 16))]),
    6: (20, "Book 6 of the memoirs",
        [((271, 17), (284, 7)), ((284, 8), (296, 6)), ((296, 7), (309, 13))]),
    7: (23, "Book 7 of the memoirs",
        [((309, 14), (321, 5)), ((321, 6), (333, 23))]),
}
TITLES = {   # part number -> (title, summary), from the English of each part
    7: ("Book 3: The murder of Mordekhai; the hopes of 1666; the plague",
        "Her husband's young agent killed near Hildesheim, Reb Yuda Berlin joins the business, the joy at the letters "
        "of the year 1666, a child's illness and the flight from the plague"),
    8: ("Book 3: The Empress Irene; the journey with Yakob",
        "Patience in loss, the tale of the Empress Irene and Nikephoros, Green Moshe, the journey to Hanover with the "
        "scatterbrained Yakob and the postilion"),
    9: ("Book 3: The partnership with Reb Yuda",
        "The night at the inn, the contract with Reb Yuda, the quarrel over the partnership and the trial in "
        "Hildesheim"),
    10: ("Book 3 (end): The king's faithful servants",
         "The end of the quarrel with Reb Yuda, the people they helped, the loss of a child, the parable of the king "
         "and his faithful servants"),
    11: ("Book 4: Rich and poor before the heavenly court; Tzipor's wedding",
         "The two thieves, the rich and the poor judged in heaven, her daughter Tzipor's match with the son of Eliyah "
         "Cleve and the wedding in Cleves"),
    12: ("Book 4: Home by sea and land; Natan's match",
         "The wedding guests, the sea journey by Delfzijl, Emden, Wangerooge and Oldenburg to Hanover and Hamburg, "
         "her son Natan's match, the losses through Yissakhar of Stettin"),
    13: ("Book 4: Solon and Croesus",
         "Her husband's journeys, her father's death and her sister Rebecca, the tale of Solon and King Croesus, the "
         "Leipzig fair"),
    14: ("Book 4 (end): Hene's wedding; Ḥayim is taken from her",
         "A quarrel over a son's match, the wedding of her daughter Hene, a sick child, her son Mordekhai, and the year "
         "5449 (1689) when her husband Ḥayim died"),
    15: ("Book 5: The death of Ḥayim",
         "Ḥayim's last illness and his death on 24 Tevet 5449 (January 1689), her mourning and his accounts, the tale "
         "of the king's son who learned what a friend is"),
    16: ("Book 5: Widowhood; her son Leib in Berlin",
         "The auction, her daughters' matches, her stocking manufactory, her son Leib's business and debts in Berlin"),
    17: ("Book 5: Hendele's death; a murder in Hamburg",
         "Leib in Hameln, her daughter Hendele's wedding and death, her business, a Jew of Hamburg who did not come "
         "home and the search for him"),
    18: ("Book 5: The murder solved; matches in Bamberg",
         "How the murderer was found and judged, Natan's troubles, her son Zanvil in Vienna, a match for her son Moshe "
         "in Baiersdorf"),
    19: ("Book 5 (end): Freidchen's wedding; from Yesh Noḥalin",
         "Deaths and matches in the family, her daughter Freidchen's betrothal and wedding, admonitions from the book "
         "Yesh Noḥalin"),
    20: ("Book 6: The offer from Metz; the Arabian king's children",
         "Why she thought to marry again, the betrothal kept secret, the tale of the Arabian king, his son Amonish and "
         "his daughter Danila"),
    21: ("Book 6: The journey to Metz and the wedding",
         "The end of the tale of Avadon, a wedding in Baiersdorf, her journey by Bamberg and Frankfurt to Metz, her "
         "arrival and wedding in Sivan 460 (1700)"),
    22: ("Book 6 (end): The first years in Metz; Alexander and the eye",
         "Her new household, her husband's worries, the tale of Alexander of Macedon and the eye, the "
         "first troubles, and the death of her son Leib"),
    23: ("Book 7: Zanvil's death; her second husband's ruin",
         "The death of her son Zanvil, her second husband's losses, the war and the Lorraine money, his illness, her "
         "small room in Yakov Marburg's house"),
    24: ("Book 7 (end): The new rabbi; the panic in the women's synagogue",
         "The strife over the new rabbi of Metz, Rabbi Gabriel, the panic and deaths in the women's gallery on the festival, her reflections"),
}
# English at an automatic join, fixed by hand after reading the Yiddish: job -> [(old, new) at the end of the earlier
# row, (old, new) at the start of the later row]
SEAM_FIX = {
    "book3b": [("", ""), ("...and truly", "and truly")],
    "book3d": [("to write down all that went on in this", "to write down all that went on here."), ("", "")],
    "book5c": [("", ""), ("could have helped him with", "rather than help him with")],
    "book5e": [("", ""), ("not delay myself any longer than", "that he would not detain me any longer than")],
}


def _add_cut_books():
    for b, (first, what, ps) in CUTS.items():
        pieces = []
        for i, (a, z) in enumerate(ps):
            num = first + i
            title, summ = TITLES.get(num, (f"Book {b}" + (" (end)" if i == len(ps) - 1 and i else "")
                                           + f": pp. {a[0]}–{z[0]}", ""))
            pieces.append((f"book{b}{'abcde'[i]}", a, z, title, summ, i > 0, i < len(ps) - 1))
        BOOKS[b] = {"first_part": first, "what": what, "pieces": pieces}


_add_cut_books()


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
