"""Relectures humaines (tirage au hasard, tirage par axe) passees aux questions v8 : questions de la page, passage sans
toucher aux fiches, questions v7 gardees pour les lectures des modeles forts, bilan limite aux questions comparables."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

import relecture_aleatoire_q2_2027 as RA  # noqa: E402
import relecture_llm_q2_2027 as RL  # noqa: E402


class QuestionsPageV8(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v8 = RA.definitions_v8(RACINE)
        cls.q = RA.questions_page_v8(cls.v8)
        cls.ordre = list(cls.q)

    def test_portee_retiree(self):
        self.assertNotIn("portee", self.q)
        self.assertIn("portee", RA.questions_page())

    def test_questions_nouvelles_presentes(self):
        for k in ("a_particuliers", "taille_particuliers", "age_vise", "a_professionnels", "taille_professionnels",
                  "etendue_geo", "inst_domaine", "soc_domaine", "sov_objet", "statut_menages"):
            self.assertIn(k, self.q, k)

    def test_ouvertures(self):
        self.assertEqual(self.q["taille_particuliers"]["si_oui"], "a_particuliers")
        self.assertEqual(self.q["age_vise"]["si_oui"], "a_particuliers")
        self.assertEqual(self.q["taille_professionnels"]["si_oui"], "a_professionnels")
        self.assertEqual(self.q["soc_domaine"]["si"], ["a_soc"])
        self.assertEqual(self.q["sov_objet"]["si"], ["a_sov"])
        self.assertEqual(self.q["inst_domaine"]["si"], ["a_institutions"])
        self.assertEqual(self.q["statut_menages"]["si"], ["a_menages"])
        for k in ("a_particuliers", "a_professionnels", "etendue_geo"):
            self.assertIs(self.q[k]["sans_objet"], False, k)
            self.assertNotIn("si", self.q[k])

    def test_ordre(self):
        i = self.ordre.index
        self.assertLess(i("degre"), i("a_particuliers"))
        self.assertLess(i("a_professionnels"), i("etendue_geo"))
        self.assertLess(i("etendue_geo"), i("eco_depense"))
        self.assertEqual(self.ordre[i("revenus") + 1], "statut_menages")
        for b, dk in (("a_soc", "soc_domaine"), ("a_sov", "sov_objet"), ("a_institutions", "inst_domaine")):
            self.assertEqual(self.ordre[i(RA.SENS_DU_BLOC[b][-1]) + 1], dk)

    def test_textes_reecrits(self):
        soc = next(b for b in self.q["blocs"]["blocs"] if b["k"] == "a_soc")
        self.assertEqual(soc["oui"], self.v8["conditions"]["a_soc"]["oui"])
        self.assertIn("juge de l'application des peines", soc["oui"])
        ic = self.q["inst_controle"]
        self.assertNotIn("cours européennes,", ic["question"])
        self.assertEqual([o[0] for o in ic["options"]], [o[0] for o in RA.questions_page()["inst_controle"]["options"]])
        self.assertIn("relève du partage entre la France et l'Europe", dict(ic["options"])["inchange"])

    def test_options_valides(self):
        for k, q in self.q.items():
            if k in ("blocs",):
                continue
            self.assertTrue(q["options"], k)
            self.assertEqual(len({o[0] for o in q["options"]}), len(q["options"]), k)


class PasserV8(unittest.TestCase):
    def test_fiches_inchangees_et_v7_gardee(self):
        with tempfile.TemporaryDirectory() as tmp:
            racine = Path(tmp)
            (racine / "donnees").mkdir()
            (racine / RA.QUESTIONS_V8).write_text((RACINE / RA.QUESTIONS_V8).read_text(encoding="utf-8"), encoding="utf-8")
            dossier = racine / RA.DOSSIER   # la page est refaite avec le gabarit du depot (lu a cote du module)
            dossier.mkdir(parents=True)
            v7 = RA.questions_page()
            fiches = [{"id": "aleatoire:m-x-0001", "uid": "m-x-0001"}]
            (dossier / "donnees.json").write_text(json.dumps({"version": 1, "sorte": "aleatoire", "questions": v7,
                                                              "mesures": {"m-x-0001": {"titre": "T"}}, "fiches": fiches}),
                                                  encoding="utf-8")
            d = RA.passer_v8(racine)
            self.assertEqual(d["fiches"], fiches)
            self.assertEqual(d["questions_v7"], v7)
            self.assertEqual(d["questionnaire"], "v8")
            self.assertNotIn("portee", d["questions"])
            d2 = RA.passer_v8(racine)   # une seconde fois : les questions v7 d'origine restent
            self.assertEqual(d2["questions_v7"], v7)
            self.assertTrue((dossier / "relecture.html").exists())


class BilanComparable(unittest.TestCase):
    def test_questions_nouvelles_ignorees_par_le_bilan(self):
        saisie = {"fidelite": "fidele", "a_dispositif": "oui", "blocs": ["a_eco"], "degre": "notable",
                  "a_particuliers": "oui", "taille_particuliers": "large", "age_vise": "tous_ages",
                  "a_professionnels": "non", "etendue_geo": "nationale", "eco_depense": "augmente",
                  "eco_marche": "inchange", "eco_transfert": "inchange"}
        h = RA.humain(saisie)
        for k in ("a_particuliers", "taille_particuliers", "age_vise", "a_professionnels", "etendue_geo", "portee"):
            self.assertNotIn(k, h)
        self.assertEqual(h["degre"], "notable")
        self.assertTrue(h["a_eco"])


class LecturesDesModeles(unittest.TestCase):
    def test_cle_du_cache_sur_les_questions_v7(self):
        v7 = RA.questions_page()
        v8 = RA.questions_page_v8(RA.definitions_v8(RACINE))
        it = {"id": "x", "title": "t"}
        self.assertNotEqual(RL.cle("m", it, "medium", v7), RL.cle("m", it, "medium", v8))
        d = {"questions": v8, "questions_v7": v7}
        self.assertIs(d.get("questions_v7") or d["questions"], v7)


if __name__ == "__main__":
    unittest.main()
