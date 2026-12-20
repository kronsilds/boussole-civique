import unittest

import essai_financement_2027 as EF


class EssaiFinancementTests(unittest.TestCase):
    def test_etalons_et_options_coherents(self):
        q, etalons = EF.charger()
        self.assertEqual(list(q["options"]), ["non_finance", "evoque", "designe"])   # clés intactes
        self.assertEqual(len(etalons), 30)
        for u, e in etalons.items():
            self.assertTrue(e["attendu"] and set(e["attendu"]) <= set(q["options"]), u)

    def test_lecture_hors_options_rejetee(self):
        q, _ = EF.charger()
        lecteur = EF.methode_lecteur(q)
        with self.assertRaises(ValueError):
            lecteur.lire({"answers": {EF.K: {"type": "choice", "choice": "autre", "confidence": .9}}})

    def test_rapport_compte_les_reponses_retrouvees(self):
        etalons = {"a": {"titre": "A", "attendu": ["evoque"]}, "b": {"titre": "B", "attendu": ["non_finance", "evoque"]}}
        md = EF.rapport(etalons, {"a": {"x": "evoque"}, "b": {"x": "designe"}}, {"a": "non_finance", "b": "evoque"})
        self.assertIn("| x (nouvelle rédaction) | 1/2 |", md)
        self.assertIn("| réponse publiée (ancienne rédaction) | 1/2 |", md)


if __name__ == "__main__":
    unittest.main()
