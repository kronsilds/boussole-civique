import json
import unittest

import essai_destination_2027 as ED
import questionnaire_q2_2027 as Q2


class RegleDestination(unittest.TestCase):
    base = {"eco_depense": "augmente", "eco_marche": "inchange", "eco_transfert": "neutre"}

    def test_a_neutralise_entreprises_et_regalien(self):
        for d in (ED.ENTREPRISES, ED.REGALIEN):
            for sens in ("augmente", "reduit"):
                r = ED.regle({**self.base, "eco_depense": sens}, d)
                self.assertEqual(Q2.sens("eco_depense", r["eco_depense"]), 0)

    def test_b_inverse_les_entreprises_seulement(self):
        self.assertEqual(ED.regle(self.base, ED.ENTREPRISES, inverser=True)["eco_depense"], "reduit")
        self.assertEqual(ED.regle(self.base, ED.REGALIEN, inverser=True)["eco_depense"], "inchange")

    def test_autres_destinations_et_non_lue_inchangees(self):
        for d in ("services_personnes", "prelevement", "autre", None):
            self.assertEqual(ED.regle(self.base, d, inverser=True), self.base)

    def test_question_et_etalons_coherents(self):
        f = json.loads(ED.QUESTION.read_text(encoding="utf-8"))
        options = set(f["questions"][ED.K]["options"])
        self.assertTrue(all(set(e["attendu"][ED.K]) <= options for e in f["etalons"].values()))

    def test_reponse_hors_options_rejetee(self):
        lire = ED.methode_lecteur(ED.question()).lire
        with self.assertRaises(ValueError):
            lire({"answers": {ED.K: {"type": "choice", "choice": "inconnue", "confidence": .9}}})


if __name__ == "__main__":
    unittest.main()
