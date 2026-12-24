"""Date affichée des documents (aucun appel)."""
import unittest

import base_2027 as B
import dates_2027 as DA
import pages_candidats_2027 as PC

PROG = {"title": "Le programme", "main_url": "https://x.fr/programme.pdf", "published_date": "2024-06-25"}


class Dates(unittest.TestCase):
    def test_corriger(self):
        c = lambda titre, url="https://x.fr/a.pdf", date="2024-06-25": DA.corriger(date, titre, url, PROG)
        self.assertEqual(c("Contre-budget (dossier, octobre 2026)"), "2026-10")
        self.assertEqual(c("Lettre ouverte (7 septembre 2026)"), "2026-09-07")
        self.assertEqual(c("Note du 1er août 2026"), "2026-08-01")
        self.assertEqual(c("Cahier", "https://x.fr/2026/09/c.pdf"), "2026-09")
        self.assertEqual(c("Projet (européennes 2024)"), "2024-06")                        # jour recopie : non garde
        self.assertEqual(c("Dossier (octobre 2026)", date="2026-10-14"), "2026-10-14")     # jour propre : garde
        self.assertIsNone(c("Cahier"))                                                     # recopiee, sans preuve
        self.assertEqual(c("Le programme", "https://x.fr/programme/chapitre2"), "2024-06-25")      # page du programme
        self.assertEqual(c("Autre titre", "https://x.fr/programme.pdf/chapitre2"), "2024-06-25")
        self.assertEqual(c("Cahier", "https://assets.nationbuilder.com/p/pages/1/attachments/original/1766073372/c.pdf"), "2025-12")
        self.assertEqual(c("Fête (mai 2026)", "https://x.fr/programme.pdf#page=3"), "2024-06-25")  # programme principal
        self.assertEqual(c("Cahier", "https://x.fr/2026/09/c.pdf", "2026-08-30"), "2026-08-30")    # date propre au document
        self.assertIsNone(c("Dossier (octobre 2026)", date=None))
        self.assertEqual(c("Contre-budget (dossier, octobre 2026)", date="2026-10"), "2026-10")    # deja corrigee

    def test_export(self):
        export = {"proposals": [{"c": "x", "url": "https://x.fr/a.pdf#page=2", "src": "Un titre coupé", "date": "2024-06-25"}],
                  "sources": [{"c": "x", "url": "https://x.fr/a.pdf", "titre": "Dossier (octobre 2026)", "date": "2024-06-25"}]}
        DA.corriger_export(export, {"candidates": [{"id": "x", "program": PROG}]}, {"https://x.fr/a.pdf": "Dossier (octobre 2026)"})
        self.assertEqual([export["proposals"][0]["date"], export["sources"][0]["date"]], ["2026-10", "2026-10"])

    def test_lien_de_la_citation(self):
        s = lambda quote, url, page=None: {"quote": quote, "source_url": url, "page": page, "source_title": "T " + url, "source_date": "2026-01-02"}
        a, b12, b11 = s("Citation A", "https://x.fr/a"), s("Citation  B", "https://x.fr/b.pdf#page=12", 12), s("Autre", "https://x.fr/b.pdf#page=11", 11)
        m = {"versions": [{"sources": [a]}, {"sources": [b11, b12, s("Locale", "file:///d.pdf")]}]}
        def voir(quote, url, page=None):
            row = {"quote": quote, "url": url, "page": page, "src": "avant", "date": "avant"}
            B.aligner_source(row, m)
            return row["url"], row["page"], row["src"], row["date"]
        juste = ("https://x.fr/b.pdf#page=12", 12, "T https://x.fr/b.pdf#page=12", "2026-01-02")
        self.assertEqual(voir("Citation B", "https://x.fr/b.pdf#page=11", 11), juste)          # autre page
        self.assertEqual(voir("Citation B", "https://x.fr/a"), juste)                          # autre document
        for q, u, p in (("Citation B", "https://x.fr/b.pdf#page=12", "12"), ("Citation A", "https://x.fr/a", None),   # juste ; version d'avant
                        ("Inconnue", "https://x.fr/a", None), ("Locale", "https://x.fr/a", None), ("Citation B", None, None)):
            self.assertEqual(voir(q, u, p), (u, p, "avant", "avant"))

    def test_affichage(self):
        self.assertEqual([PC.date_fr(d) for d in ("2026-10-01", "2026-10", "2026", None, "2026-13", "x")],
                         ["1er octobre 2026", "octobre 2026", "2026", "", "", ""])


if __name__ == "__main__":
    unittest.main()
