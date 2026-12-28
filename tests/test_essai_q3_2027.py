"""Essai de la grille q3 sur les etalons : plafond, comptes, et rien hors de son dossier. Aucun reseau."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import essai_q3_2027 as X
import questionnaire_q2_2027 as Q2


class EssaiTests(unittest.TestCase):
    def test_plafond_refuse_avant_tout(self):
        with mock.patch.object(X.B, "prix_du_jour", side_effect=AssertionError("aucune lecture de prix avant le refus")):
            for x in (0, -1, .31):
                with self.assertRaises(SystemExit):
                    X.contexte(Path("."), x)

    def test_etalons_des_deux_lots_sans_doublon(self):
        e = X.etalons()
        self.assertEqual({k: sum(v["lot"] == k for v in e.values()) for k in ("q2", "q3")}, {"q2": 171, "q3": 13})
        for v in e.values():
            self.assertLessEqual(set(v["attendu"]), {*Q2.CONDITIONS, *Q2.QUESTIONS})

    def test_ecarts_et_revenus_a_part(self):
        attendu = {"a_eco": True, "a_sov": False, "degre": ["ajustement"], "eco_marche": ["encadre"], "rev_modestes": ["gagne"], "a_menages": True}
        juste = {"eco_marche": "encadre", "eco_depense": "inchange", "degre": "ajustement"}
        self.assertEqual(X.ecarts(juste, attendu), [])
        self.assertEqual([k for k, *_ in X.ecarts({**juste, "degre": "rupture", "sov_niveau": "vers_national"}, attendu)], ["a_sov", "degre"])
        voulus = {"u": {"titre": "t", "lot": "q3", "attendu": attendu}}
        self.assertEqual(X.bilan({"u": juste}, voulus)["comptes"], {"axes": [2, 2], "q3 | degre": [1, 1], "q3 | eco_marche": [1, 1]})
        self.assertEqual(X.bilan({"u": None}, voulus)["comptes"]["q3 | degre"], [0, 1])   # illisible : jamais comptee juste


if __name__ == "__main__":
    unittest.main()
