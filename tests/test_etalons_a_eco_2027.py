"""A15 : la proposition est coherente, et elle n'est lue nulle part en production."""
import json
import re
import unittest
from pathlib import Path

import essai_q2_2027 as E
import etalons_a_eco_2027 as A
import questionnaire_q2_2027 as Q2
import referentiel_retour_2027 as RR

ICI = Path(__file__).resolve().parent.parent
NOTES = ICI / "docs/notes/referentiel_q2_v8_2027"


class Proposition(unittest.TestCase):
    def setUp(self):
        self.x = A.lire()

    def test_etalons_coherents_avec_ceux_deja_valides(self):
        valides = A.deja_valides()
        self.assertEqual(A.erreurs(self.x, valides), [])
        self.assertGreaterEqual(sum(e["source"] in valides for e in self.x["etalons"]), 8)

    def test_une_erreur_est_vue(self):
        e = next(e for e in self.x["etalons"] if e["source"] == "m-le-pen-0014")
        e["attendu"].update(a_eco="oui", eco_depense="augmente", eco_marche="inchange", eco_transfert="neutre", eco_destination="regalien")
        self.assertTrue(any("contredit un étalon validé" in m for m in A.erreurs(self.x, A.deja_valides())))
        self.assertTrue(A.erreurs(self.x, {}, {"m-le-pen-0014"}))

    def test_effets(self):
        effets = {e["id"]: A.effet(e["attendu"]) for e in self.x["etalons"]}
        self.assertEqual({effets[k] for k in ("B1", "B2", "B3", "B5", "R1", "G5")}, {"aucune note"})
        self.assertEqual((effets["G1"], effets["G3"], effets["O1"]), ("gauche (−0,50)", "droite (+0,50)", "droite (+0,50)"))

    def test_tableau_de_la_note_a_jour(self):
        note = (NOTES / "a15/amendement.md").read_text(encoding="utf-8")
        self.assertEqual(re.search(r"<!-- tableau -->\n(.*?)\n<!-- /tableau -->", note, re.S)[1], A.tableau(self.x))
        for texte in (self.x["textes"]["a_eco"]["oui"], self.x["textes"]["a_eco"]["non"]):
            self.assertIn(texte, note)

    def test_le_code_est_le_texte_valide(self):
        """Le questionnaire porte les textes de A15 ; depuis la v8 d'origine, seuls A15 et q3 (`degre`, `eco_marche`) ont change."""
        t, g = self.x["textes"], E.gel_v8()
        self.assertEqual(Q2.CONDITIONS["a_eco"], {k: t["a_eco"][k] for k in ("question", "oui", "non")})
        self.assertEqual(Q2.QUESTIONS["eco_depense"]["options"]["inchange"], t["eco_depense"]["options"]["inchange"])
        self.assertIn("a_eco", E.SANS_RAPPEL)
        avant, apres = g["questions_decision"], json.loads(json.dumps(E.questions_decision()))
        self.assertEqual([k for k in avant if avant[k] != apres[k]], ["a_eco", "degre", "eco_depense", "eco_marche"])
        self.assertEqual((list(avant), g["regles"], g["lots"]), (list(apres), E.REGLES, [list(x) for x in E.LOTS]))

    def test_la_version_d_origine_reste_connue(self):
        gele = json.loads((NOTES / "manifeste.json").read_text(encoding="utf-8"))["questions_v8"]
        self.assertEqual(RR.empreinte(E.gel_v8()["questions_decision"]), gele)


if __name__ == "__main__":
    unittest.main()
