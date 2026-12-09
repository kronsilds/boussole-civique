import json
import tempfile
import unittest
from pathlib import Path

import point_programme_2027 as PP

POINT5 = ("5. Rendre obligatoire au sein des fonctions publiques et dans toutes les entreprises de plus de 50 salariés "
          "la formation à la non-discrimination et à la déconstruction des préjugés. Appliquer des sanctions "
          "appropriées et dissuasives en cas de non-respect de cette obligation. ")
CITATION = "Étendre l’obligation de formation des dirigeants d’agences immobilières à l’ensemble des professionnels de l’immobilier."
TEXTE = ("4. Contraindre les plateformes à modérer les contenus racistes. Durcir les amendes. " + POINT5 + CITATION +
         " 43. Combattre le racisme, l'islamophobie, l'antisémitisme. 6. Adopter un plan national.")


class PointProgramme(unittest.TestCase):
    def test_phrase_finale_d_un_point_numerote(self):
        p = PP.point(TEXTE, CITATION)
        self.assertTrue(p["repere"])
        self.assertTrue(p["avant"].startswith("5. Rendre obligatoire"))
        self.assertIn("non-discrimination", p["avant"])
        self.assertNotIn("plateformes", p["avant"])      # le point précédent n'en fait pas partie
        self.assertEqual(p["apres"], "")                  # le point suivant (43.) commence après la citation

    def test_phrase_du_milieu_garde_ce_qui_suit_dans_le_point(self):
        t = "1. Premier point. 2. Rendre obligatoire la formation de tous les agents publics. Sanctionner les manquements graves. Publier un bilan. 3. Autre point."
        p = PP.point(t, "Sanctionner les manquements graves.")
        self.assertEqual(p["avant"], "2. Rendre obligatoire la formation de tous les agents publics.")
        self.assertEqual(p["apres"], "Publier un bilan.")

    def test_citation_qui_ouvre_le_point_sans_suite(self):
        self.assertIsNone(PP.point("1. Premier. 2. Supprimer le ZAN et rendre aux communes leur foncier. 3. Autre.",
                                   "Supprimer le ZAN et rendre aux communes leur foncier."))

    def test_annee_et_decimale_ne_sont_pas_des_numeros(self):
        t = "Depuis 1973. La part est de 2.7 fois plus élevée. Il faut donc élargir l'accès aux musées dans les écoles."
        p = PP.point(t, "Il faut donc élargir l'accès aux musées dans les écoles.")
        self.assertFalse(p["repere"])                      # aucun numéro : seulement des phrases voisines
        self.assertIn("2.7 fois", p["avant"])

    def test_fragment_de_phrase_garde_le_debut_de_la_phrase(self):
        t = "Autre sujet traité plus haut. Nous agirons en révisant les critères d'accès au crédit, en rendant obligatoire la portabilité des crédits antérieurs, et en augmentant la durée."
        p = PP.point(t, "en rendant obligatoire la portabilité des crédits antérieurs")
        self.assertTrue(p["repere"])
        self.assertTrue(p["avant"].startswith("Nous agirons"))

    def test_citation_absente(self):
        self.assertIsNone(PP.point(TEXTE, "Phrase qui n'existe pas dans ce texte du tout."))

    def test_point_tres_long_coupe_au_debut_d_une_phrase(self):
        t = "7. " + "Une phrase de remplissage sans intérêt. " * 40 + CITATION
        p = PP.point(t, CITATION, avant_max=200)
        self.assertTrue(p["avant"].startswith("… Une phrase"))
        self.assertLessEqual(len(p["avant"]), 205)

    def test_mesure_de_la_base(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "h1.json").write_text(json.dumps({"segments": [{"id": "s1", "text": TEXTE}]}), encoding="utf-8")
            m = {"versions": [{"sources": [{"content_hash": "h1", "segment_id": "s1", "quote": CITATION, "start": TEXTE.index(CITATION)}]}]}
            p = PP.point_de_mesure(m, Path(d))
            self.assertTrue(p["avant"].startswith("5. Rendre obligatoire"))
            self.assertIsNone(PP.point_de_mesure({"versions": [{"sources": [{"content_hash": "absent", "quote": CITATION}]}]}, Path(d)))


if __name__ == "__main__":
    unittest.main()
