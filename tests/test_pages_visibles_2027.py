"""Page où une citation de PDF se voit (aucun appel). Les tests qui lisent un PDF demandent pdfplumber, facultatif."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import base_2027 as B
import pages_visibles_2027 as PV
from test_base_2027 import data, prop

LIEN = "https://x.fr/budget.pdf"


def vue(texte):
    t = PV.serrer(texte)
    return t, b"\x01" * len(t)


def feuille(visible, cache=""):
    """Page dont la fin du texte ne se voit pas."""
    (a, va), (b, _) = vue(visible), vue(cache)
    return a + b, va + b"\x00" * len(b)


def source(citation, page, contenu="c1", lien=LIEN):
    return {"quote": citation, "page": page, "content_hash": contenu, "source_url": f"{lien}#page={page}", "source_title": "Budget",
            "source_date": "2026-10-01", "source_method": "local"}


def mesure(*sources, proposition=()):
    return {"uid": "m-x-0001", "candidate_id": "x", "statut": "active", "versions": [{"title": "T", "sources": list(sources)}],
            "proposition": {"source_evidence": list(proposition)}}


def pdf(*pages):
    """Petit PDF ; chaque page est une liste de (x, y, texte, masque) : `masque` coupe le texte sans le deplacer."""
    objets = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    enfants = []
    for lignes in pages:
        flux = "".join(("q 0 0 1 1 re W n " if masque else "q ") + f"BT /F1 12 Tf {x} {y} Td ({texte}) Tj ET Q\n"
                       for x, y, texte, masque in lignes)
        objets.append(f"<< /Length {len(flux)} >>\nstream\n{flux}endstream")
        objets.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Contents {len(objets)} 0 R"
                      " /Resources << /Font << /F1 3 0 R >> >> >>")
        enfants.append(f"{len(objets)} 0 R")
    objets[1] = f"<< /Type /Pages /Kids [{' '.join(enfants)}] /Count {len(enfants)} >>"
    sortie, places = "%PDF-1.4\n", []
    for n, corps in enumerate(objets, 1):
        places.append(len(sortie))
        sortie += f"{n} 0 obj\n{corps}\nendobj\n"
    table = "".join(f"{p:010d} 00000 n \n" for p in places)
    return (sortie + f"xref\n0 {len(objets) + 1}\n0000000000 65535 f \n{table}trailer\n<< /Size {len(objets) + 1} /Root 1 0 R >>\n"
            f"startxref\n{len(sortie)}\n%%EOF\n").encode("latin-1")


class Situer(unittest.TestCase):
    def test_a_sa_page(self):
        pages = [vue("Avant. Supprimer la taxe. Après."), vue("Supprimer la taxe")]
        self.assertEqual(PV.situer(pages, 1, "Supprimer  la\ntaxe"), {"etat": PV.ICI})
        # une copie cachee sur la meme page ne compte pas contre la copie visible
        self.assertEqual(PV.situer([feuille("Supprimer la taxe", "Supprimer la taxe")], 1, "Supprimer la taxe")["etat"], PV.ICI)

    def test_sur_une_autre_page(self):
        pages = [feuille("Sommaire", "Titre B. Supprimer la taxe. Suite B"), vue("Rien"), vue("Titre B. Supprimer la taxe. Suite B")]
        self.assertEqual(PV.situer(pages, 1, "Supprimer la taxe"), {"etat": PV.AILLEURS, "visible": 3, "commun": 14, "aussi": []})

    def test_plusieurs_pages(self):
        """Le meme passage d'abord, meme plus loin ; a egalite, la page la plus proche."""
        pages = [vue("Résumé : Supprimer la taxe !"), feuille("Page", "Annexe. Supprimer la taxe. 1,2"), vue("Vide"),
                 vue("Annexe. Supprimer la taxe. 1,2")]
        x = PV.situer(pages, 2, "Supprimer la taxe")
        self.assertEqual((x["visible"], x["aussi"]), (4, [1]))
        pages = [vue("a Supprimer la taxe b"), vue("Vide"), vue("Vide"), feuille("Page", "x Supprimer la taxe y"), vue("a Supprimer la taxe b")]
        x = PV.situer(pages, 4, "Supprimer la taxe")
        self.assertEqual((x["visible"], x["aussi"], x["commun"]), (5, [1], 0))

    def test_nulle_part(self):
        pages = [feuille("Page", "en finir réellemment avec la réforme"), vue("Il faut en finir réellement avec la réforme.")]
        x = PV.situer(pages, 1, "en finir réellemment avec la réforme")
        self.assertEqual((x["etat"], x["proche"]["page"]), (PV.NULLE_PART, 2))    # signale, jamais applique
        self.assertIsNone(PV.situer([feuille("Page", "Supprimer la taxe")], 1, "Supprimer la taxe")["proche"])
        croisee = ("Supprimerlataxe", b"\x01" * 13 + b"\x00" * 2)     # des lettres cachees croisent un autre dessin
        self.assertEqual(PV.situer([croisee], 1, "Supprimer la taxe"), {"etat": PV.NULLE_PART, "proche": None})

    def test_indetermine(self):
        self.assertEqual(PV.situer([vue("Autre texte")], 1, "Supprimer la taxe"), {"etat": PV.INDETERMINE})
        self.assertEqual(PV.situer([vue("Autre texte")], 7, "Autre texte"), {"etat": PV.INDETERMINE})

    def test_signature(self):
        self.assertEqual(PV.signature("l’inﬁrmier  de\u00a0ville"), PV.signature("l'infirmier de ville"))
        self.assertNotEqual(PV.signature("Taxe de 1 000 €"), PV.signature("Taxe de 2 000 €"))


class Export(unittest.TestCase):
    PAGES = {("c1", 11, PV.signature("Supprimer la taxe")): 12}

    def corriger(self, m, **row):
        row = {"quote": "Supprimer la taxe", "url": LIEN + "#page=11", "page": 11, "src": "Budget", **row}
        PV.corriger(row, m, self.PAGES)
        return row["page"], row["url"]

    def test_page_et_lien(self):
        m = mesure(source("Supprimer la taxe", 11), source("Supprimer la taxe", 13))
        self.assertEqual(self.corriger(m), (12, LIEN + "#page=12"))
        self.assertEqual(self.corriger(m, page=12, url=LIEN + "#page=12"), (12, LIEN + "#page=12"))      # deja corrigee
        self.assertEqual(self.corriger(m, page=13, url=LIEN + "#page=13"), (13, LIEN + "#page=13"))      # autre source
        self.assertEqual(self.corriger(m, quote="Autre citation"), (11, LIEN + "#page=11"))
        self.assertEqual(self.corriger(m, page=None, url=LIEN), (None, LIEN))
        self.assertEqual(self.corriger(mesure(source("Supprimer la taxe", 11, contenu="c2"))), (11, LIEN + "#page=11"))   # PDF modifie

    def test_source_de_la_proposition(self):
        m = mesure(source("Autre", 4), proposition=[source("Supprimer la taxe", 11)])
        self.assertEqual(self.corriger(m), (12, LIEN + "#page=12"))

    def test_sans_lien_public(self):
        m = mesure(source("Supprimer la taxe", 11, lien="file:///d.pdf"))
        self.assertEqual(self.corriger(m, url=None), (12, None))

    def test_citation_nettoyee_a_l_affichage(self):
        """La ligne montre un texte nettoye ; la source garde le texte collecte (`original`)."""
        s = source("Supprimer la taxe des inﬁrmiers", 11)
        row = {"quote": "Supprimer la taxe des infirmiers", "original": {"quote": s["quote"]}, "url": LIEN + "#page=11", "page": 11}
        PV.corriger(row, mesure(s), {("c1", 11, PV.signature(s["quote"])): 12})
        self.assertEqual(row["page"], 12)

    def test_export_complet(self):
        """Seuls la page et le lien changent, et un second export par-dessus le premier ne change plus rien."""
        ligne = lambda i, citation: {**prop(i), "source_url": LIEN + "#page=11", "source_title": "Budget", "source_page": 11,
                                     "source_evidence": [source(citation, 11)]}
        base, _ = B.migrer(data(ligne(1, "Supprimer la taxe"), ligne(2, "Garder la taxe")))
        vues = B.calculer(base, [])
        B.construire_file(base, vues, {})
        avant = B.exporter(base, vues, {})["proposals"]
        apres = B.exporter(base, vues, {r["id"]: r for r in avant}, pages=self.PAGES)["proposals"]
        self.assertEqual([r["page"] for r in apres], [12, 11])
        self.assertEqual([{**r, "page": 0, "url": 0} for r in avant], [{**r, "page": 0, "url": 0} for r in apres])
        base["mesures"][0]["file"] = [{"motif": "mesure_modifiee"}]   # ligne gardee telle quelle, en attente de validation
        encore = B.exporter(base, vues, {r["id"]: r for r in apres}, pages=self.PAGES)["proposals"]
        self.assertEqual([(r["page"], r["url"]) for r in encore], [(12, LIEN + "#page=12"), (11, LIEN + "#page=11")])
        self.assertEqual(base["mesures"][0]["versions"][-1]["sources"][0]["page"], 11)      # la base garde la page collectee


class Fichier(unittest.TestCase):
    def test_absent_ou_inconnu(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(PV.charger(Path(d)), {})
            (Path(d) / PV.FICHIER).write_text('{"format": 9}', encoding="utf-8")
            with self.assertRaises(ValueError):
                PV.charger(Path(d))

    def test_choix_d_une_personne(self):
        """Une citation visible nulle part prend la page choisie, et une nouvelle comparaison ne l'efface pas."""
        q = "en finir réellemment avec la réforme"
        choix = [{"contenu": "c1", "page": 2, "texte": q, "visible": 4, "motif": "Orthographe corrigée p. 4.", "date": "2026-12-23"}]
        cle = ("c1", 2, PV.signature(q))
        resultat = lambda: {"outil": "x", "absents": [], "vus": {cle: {"etat": PV.NULLE_PART, "proche": {"page": 4, "part": .97}}},
                            "documents": {"c1": {"lues": "l", "corrections": [{"page": 2, "citation": "a", "visible": 3}]}}}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / PV.FICHIER).write_text(json.dumps({"format": 1, "choix": choix, "documents": {}}), encoding="utf-8")
            PV.enregistrer(Path(d), resultat())
            self.assertEqual(PV.lire(Path(d))["choix"], choix)
            self.assertEqual(PV.charger(Path(d)), {cle: 4, ("c1", 2, "a"): 3})
        r, base = resultat(), {"mesures": [mesure(source(q, 2))]}
        self.assertEqual(PV.appliquer_choix(r, choix + [{**choix[0], "contenu": "ancien"}]), 1)     # PDF modifie : signale
        montrees = PV.fiches(r, base, [{"id": "m-x-0001", "quote": q, "url": LIEN + "#page=2", "page": 2, "src": "Budget"}])
        self.assertEqual([(c["etat"], c["visible"]) for c in montrees], [(PV.CHOISIE, 4)])
        texte = PV.rapport(r, montrees, PV.cachees_ailleurs(r, base, montrees))
        self.assertIn(f"| m-x-0001 | p. 2 | p. 4 (texte proche p. 4, 97 %) | {q} |", texte)

    def test_pdf_a_comparer(self):
        """Un PDF nouveau, ou dont les citations ont change, est annonce par « plan »."""
        base = {"mesures": [mesure(source("Supprimer la taxe", 11), {**source("Lue par OCR", 2, contenu="c9"), "source_method": "openrouter:x"})]}
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(PV.a_controler(base, Path(d)), 1)
            lues = PV._empreinte_lues(PV._par_document(base)["c1"])
            (Path(d) / PV.FICHIER).write_text(json.dumps({"format": 1, "documents": {"c1": {"lues": lues}}}), encoding="utf-8")
            self.assertEqual(PV.a_controler(base, Path(d)), 0)
            base["mesures"].append(mesure(source("Nouvelle citation", 3)))
            self.assertEqual(PV.a_controler(base, Path(d)), 1)

    def test_fichier_versionne(self):
        fichier = Path(PV.__file__).parent / "donnees" / PV.FICHIER
        brut = json.loads(fichier.read_text(encoding="utf-8"))
        self.assertTrue(all(x["contenu"] in brut["documents"] and x["motif"] and x["date"] for x in brut["choix"]))
        for d in brut["documents"].values():
            self.assertTrue(d.get("url", "https://").startswith("http"))
            self.assertFalse(any(x["visible"] == x["page"] or x["page"] in x.get("aussi", []) for x in d.get("corrections") or []))


@unittest.skipUnless(importlib.util.find_spec("pdfplumber"), "pdfplumber absent")
class LecturePdf(unittest.TestCase):
    def test_hors_cadre_et_masque(self):
        document = pdf([(20, 150, "Couverture", False), (20, -300, "Supprimer la taxe", False), (20, 60, "Baisser les prix", True)],
                       [(20, 150, "Supprimer la taxe", False), (20, 100, "Baisser les prix", False)])
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "documents").mkdir()
            (Path(d) / "documents" / "c1.bin").write_bytes(document)
            pages = PV.lire_pages(str(Path(d) / "documents" / "c1.bin"))
            self.assertEqual([t for t, _ in pages], ["CouvertureSupprimerlataxeBaisserlesprix", "SupprimerlataxeBaisserlesprix"])
            self.assertEqual([sum(v) for _, v in pages], [10, 29])
            base = {"mesures": [mesure(source("Supprimer la taxe", 1), source("Baisser les prix", 1), source("Couverture", 1)),
                                {**mesure(source("Absente", 4, contenu="c2")), "uid": "m-x-0002"}]}
            r = PV.controler(base, Path(d), processus=1)
        self.assertEqual(r["absents"], ["c2"])
        self.assertEqual({x["citation"]: (x["page"], x["visible"]) for x in r["documents"]["c1"]["corrections"]},
                         {PV.signature("Supprimer la taxe"): (1, 2), PV.signature("Baisser les prix"): (1, 2)})
        lignes = [{"id": u, "quote": q, "url": f"{LIEN}#page={p}", "page": p, "src": "Budget"}
                  for u, q, p in (("m-x-0001", "Supprimer la taxe", 1), ("m-x-0002", "Absente", 4))]
        montrees = PV.fiches(r, base, lignes)
        self.assertEqual([c["etat"] for c in montrees], [PV.AILLEURS, PV.INDETERMINE])
        texte = PV.rapport(r, montrees, PV.cachees_ailleurs(r, base, montrees))
        self.assertIn("| m-x-0001 | p. 1 | p. 2 | Supprimer la taxe |", texte)
        self.assertIn("PDF absents du corpus : c2", texte)


if __name__ == "__main__":
    unittest.main()
