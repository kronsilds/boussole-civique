import unittest

from pagination_2027 import DOUBLES, construire, signature, TAILLE
from texte_lecture_2027 import nettoyer, lecture, presenter


class TestPagination(unittest.TestCase):
    def test_numero_confirme(self):
        phrase = "points d’eau accessibles et des aménagements permettant de faire face aux épisodes de fortes chaleurs."
        brut = "30 " + phrase
        self.assertEqual(nettoyer(brut), phrase)
        self.assertEqual(nettoyer("30 points d’eau accessibles dans chacune des 20 communes."),
                         "30 points d’eau accessibles dans chacune des 20 communes.")
        r = {"quote": brut}
        presenter(r)
        self.assertEqual(r["original"]["quote"], brut)
        self.assertEqual(r["quote"], phrase)

    def test_raccord_et_masquage(self):
        brut = f"un moyen de trans-\n{DOUBLES[0]} 8 ~ {DOUBLES[0]} port correspondant à ses besoins."
        source = {"id": "30", "passage": brut}
        self.assertEqual(lecture(source)["passage"], "un moyen de transport correspondant à ses besoins.")
        self.assertEqual(source["passage"], brut)
        self.assertEqual(lecture(source)["id"], "30")

    def test_chiffres_et_titres(self):
        for texte in ("Article 12\n30 % de réduction en 2027 pour les moins de 25 ans.",
                      "4 milliards d’euros en 2027, contre 2 en 2025.",
                      "Chapitre 3\n3. Produire plus de logements accessibles en 2027",
                      "Voir page 30 du rapport. En 2027, créer 30 points d’eau.",
                      "Les orientations de ce projet sont liées au rétablissement de la souveraineté de la France.",
                      "NOS PROPOSITIONS POUR LA FRANCE", "30", "Le logement est un droit. 12"):
            self.assertEqual(nettoyer(texte), texte)

    def test_bords_recurrents_par_document(self):
        pages = [{"page": n, "text": f"{n} Le gouvernement engage un programme sur 5 ans et investit 10 millions."}
                 for n in range(1, 6)]
        cle = signature(pages[1]["text"][:TAILLE])
        self.assertEqual(construire([pages])["debut"][cle], "2 ")
        self.assertEqual(construire([pages[:2], pages[2:]])["debut"], {})
