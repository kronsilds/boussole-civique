"""Tableaux dans la fiche d'une proposition, dans un vrai navigateur, avec un export miniature et sans aucun appel réseau.

Ce que ces tests protègent : le tableau garde ses colonnes et son unité, il n'apparaît qu'une fois, la citation de prose reste
le seul texte surligné, une valeur cachée par le bord se dit et s'atteint au clavier, et rien du document n'est lu comme du HTML."""
import copy
import unittest
from unittest import mock

import test_fiche_interface_2027 as FI

ANS = ["2027–28", "2028–29", "2029–30", "2030–31", "2031–32"]
LIGNES = [("L1", "Recettes totales", ["20", "32", "40", "40", "40"], {"k": "somme"}), ("L2", "Grande fraude", ["10", "14", "20", "20", "20"], {"k": "somme"}),
          ("L3", "Escroqueries à la TVA", ["5", "7", "10", "10", "10"], {"n": 1}), ("L4", "Fraude <b>fiscale</b> d’Ada Alpha", ["5", "7", "10", "", "10"], {"n": 1})]
TABLEAUX = {
    "h-t1": {"p": 5, "h": ["En milliards d’euros", *ANS], "u": "En milliards d’euros", "titre": "40 milliards de recettes", "image": 1,
             "r": [{"i": i, "l": lib, "c": c, **x} for i, lib, c, x in LIGNES]},
    "h-large": {"p": 9, "h": ["Mesure", *(f"Colonne numéro {k}" for k in range(12))], "r": [{"i": "L1", "l": "Fret", "c": [f"{k} 000,50" for k in range(12)]}]}}
EXPORT = copy.deepcopy(FI.EXPORT)
EXPORT["tableaux"] = TABLEAUX
EXPORT["proposals"] += [
    FI.proposition("prose", "a", "Lutter contre la fraude", quote="récupérer 20 milliards d’euros par an", ctx=["Avant. \ufffc Les recettes proviennent de :", "à terme."],
                   tb=[{"t": "h-t1", "r": "avant"}]),
    FI.proposition("ligne", "a", "Escroqueries", quote="Escroqueries à la TVA 5 7 10 10 10", tb=[{"t": "h-t1", "r": "citation", "l": ["L3"]}]),
    FI.proposition("large", "a", "Fret", quote="Fret 0 000,50", tb=[{"t": "h-large", "r": "citation", "l": ["L1"]}]),
    FI.proposition("bord", "a", "À cheval", quote="10 Les recettes", tb=[{"t": "h-t1", "r": "page", "l": ["L4"]}]),
    FI.proposition("incertain", "a", "Incertain", quote="Fret 10 14 20", tbv=1)]


class TableauxFicheTests(unittest.TestCase):
    textes, tearDown = FI.FicheTests.textes, FI.FicheTests.tearDown

    def fiche(self, uid):
        f = FI.FicheTests.fiche(self, uid)
        f.locator(".fiche-citation summary").click()
        return f

    @classmethod
    def setUpClass(cls):
        export = mock.patch.object(FI, "EXPORT", EXPORT)
        export.start()
        cls.addClassCleanup(export.stop)
        FI.FicheTests.setUpClass.__func__(cls)

    def cases(self, f, lignes="tbody tr"):
        return f.locator(f".tab {lignes}").evaluate_all("es => es.map(tr => [...tr.children].map(c => c.lastChild ? c.lastChild.textContent : ''))")

    def test_citation_de_prose_et_tableau_du_passage(self):
        f = self.fiche("prose")
        bouton = f.locator(".contexte")
        self.assertEqual(bouton.inner_text(), "Lire le passage complet et son tableau")
        self.assertFalse(f.locator(".tab").is_visible())
        self.assertEqual(self.textes(f, "blockquote.extrait .cit"), ["récupérer 20 milliards d’euros par an"])
        bouton.focus()
        self.page.keyboard.press("Enter")   # au clavier aussi
        self.assertEqual(f.locator(".tab").count(), 1)
        self.assertEqual(self.textes(f, ".tab thead th"), ["En milliards d’euros", *ANS])
        self.assertEqual(self.cases(f)[2], ["Escroqueries à la TVA", "5", "7", "10", "10", "10"])
        self.assertEqual(self.cases(f)[3][4], "")   # une case vide reste vide
        self.assertEqual(f.locator('.tab tbody th[scope="row"]').count(), 4)
        self.assertIn("titre lu sur l’image de la page", f.locator(".tab figcaption").inner_text())
        self.assertEqual(self.textes(f, "blockquote.extrait .cit"), ["récupérer 20 milliards d’euros par an"])
        self.assertNotIn("\ufffc", f.inner_text())
        # dans l'ordre du document : ce qui precede, le tableau, la suite, la citation
        self.assertEqual(f.locator("blockquote.extrait > *").evaluate_all("es => es.map(e => e.tagName + (e.classList.contains('cit') ? '!' : ''))"),
                         ["SPAN", "FIGURE", "SPAN", "SPAN!", "SPAN"])

    def test_rien_du_document_n_est_lu_comme_du_html(self):
        f = self.fiche("prose")
        f.locator(".contexte").click()
        self.assertEqual(f.locator(".tab tbody b").count(), 0)
        self.assertIn("Fraude <b>fiscale</b> d’Ada Alpha", f.locator(".tab").inner_text())

    def test_citation_prise_dans_le_tableau(self):
        f = self.fiche("ligne")
        self.assertEqual([r for r in f.locator(".tab tbody tr").evaluate_all("es => es.filter(e => e.offsetHeight).map(e => e.className)")], ["citee"])
        self.assertIn("1 ligne sur 4", f.locator(".tab").inner_text())
        self.assertNotIn("Texte brut du document", f.inner_text())
        self.assertEqual(f.locator(".contexte").inner_text(), "Lire le tableau complet")
        f.locator(".contexte").click()
        self.assertEqual(f.locator(".tab tbody tr:visible").count(), 4)
        self.assertEqual(self.textes(f, ".tab-brut q"), ["Escroqueries à la TVA 5 7 10 10 10"])   # la citation brute reste lisible
        self.assertIn("Ligne citée", f.locator(".tab .citee .sr").first.text_content() + f.locator(".tab .citee .sr").last.text_content())

    def test_tableau_a_cheval_dans_un_bloc_a_part(self):
        f = self.fiche("bord")
        self.assertEqual(self.textes(f, "blockquote.extrait .cit"), ["10 Les recettes"])
        f.locator(".contexte").click()
        self.assertIn("Tableau de la même page", f.locator(".fiche-tab").inner_text())
        self.assertEqual(f.locator("blockquote.extrait .tab").count(), 0)

    def test_tableau_incertain_le_dit(self):
        f = self.fiche("incertain")
        self.assertEqual(f.locator(".tab").count(), 0)
        self.assertIn("n’a pas pu relire les colonnes", f.inner_text())

    def test_largeurs(self):
        self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
        for largeur in (1440, 1280, 1024, 768, 390, 320):   # a 1024 px, la colonne de droite est plus etroite qu'un telephone
            self.page.set_viewport_size({"width": largeur, "height": 800})
            with self.subTest(largeur):
                f = self.fiche("prose")
                f.locator(".contexte").click()
                cadre = f.locator(".tab-cadre")
                self.assertTrue(cadre.evaluate("e => e.scrollWidth <= e.clientWidth + 1"))   # les cinq annees tiennent
                self.assertIsNone(cadre.get_attribute("tabindex"))
                f = self.fiche("large")
                cadre = f.locator(".tab-cadre")
                self.page.wait_for_function("document.querySelector('#detail .tab-cadre').tabIndex === 0")
                self.assertTrue(f.locator(".tab-suite").is_visible())
                cadre.focus()
                self.page.keyboard.press("ArrowRight")
                self.page.wait_for_function("document.querySelector('#detail .tab-cadre').scrollLeft > 0")
                self.assertEqual(self.page.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)   # la page ne deborde pas

    def test_noms_masques(self):
        self.page.goto("about:blank")
        self.page.goto("http://atlas.test/#carte?affichage=sujet&sujet=mineurs&noms=masques")
        self.page.locator(".sj-question").first.wait_for()
        texte = self.page.evaluate("ref => tableauEl(ref).textContent", {"t": "h-t1", "r": "avant"})
        self.assertNotIn("Alpha", texte)
        self.assertIn("Escroqueries", texte)

    def test_un_export_sans_tableau_ne_change_pas(self):
        f = self.fiche("passage")
        self.assertEqual((f.locator(".contexte").inner_text(), f.locator(".tab").count()), ("Lire le passage complet", 0))


if __name__ == "__main__":
    unittest.main()
