"""Essai des modeles de decision sur les fiches relues (aucun appel)."""

import unittest

import essai_q2_relecture_2027 as R
import questionnaire_q2_2027 as Q2


def lecture(valeurs: dict, conditions: dict) -> dict:
    return {"conditions": {c: conditions.get(c, 0.0) for c in Q2.CONDITIONS},
            "assessments": {k: {"value": valeurs.get(k), "confidence": 1.0} for k in Q2.QUESTIONS}}


class EssaiRelectureTest(unittest.TestCase):
    saisie = {"a_dispositif": "oui", "degre": "notable", "blocs": ["a_eco"], "a_particuliers": "oui",
              "taille_particuliers": "large", "a_professionnels": "non", "etendue_geo": "nationale",
              "eco_depense": "augmente", "fidelite": "fidele"}

    def test_humain_garde_les_questions_v8_ouvertes(self):
        h = R.humain({**self.saisie, "soc_autorite": "renforce", "taille_professionnels": "filiere"})
        self.assertEqual(h["a_particuliers"], True)
        self.assertEqual(h["taille_particuliers"], "large")
        self.assertEqual(h["etendue_geo"], "nationale")
        self.assertNotIn("soc_autorite", h)            # bloc societe non coche
        self.assertNotIn("taille_professionnels", h)   # condition « professionnels » repondue non
        self.assertNotIn("fidelite", h)

    def test_bilan_compte_les_erreurs_communes_et_les_accords_humains(self):
        h = R.humain(self.saisie)
        juste = lecture({"a_dispositif": None, "degre": "notable", "eco_depense": "augmente"}, {"a_dispositif": 1.0})
        fiches = [{"id": "aleatoire:m-x", "uid": "m-x"}]
        autres = {"m-x": [R.humain({**self.saisie, "degre": "ajustement"})]}
        b = R.bilan(fiches, {"aleatoire:m-x": h}, autres,
                    {"a": {"aleatoire:m-x": juste}, "b": {"aleatoire:m-x": juste}})
        self.assertEqual(b["justes"]["premier relecteur"]["degré"]["a"], {"n": 1, "justes": 1})
        self.assertNotIn("degré", b["justes"]["humains d'accord"])
        c = b["erreurs_communes"]["a / b"]
        self.assertEqual(c["deux"], c["a"])
        self.assertIn("Essai q2 v8", R.markdown(b, ["a", "b"], {}))


if __name__ == "__main__":
    unittest.main()
