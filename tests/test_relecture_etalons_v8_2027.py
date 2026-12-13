"""Etalons des questions v8 en brouillon (donnees/etalons_q2_v8_2027.json) et fiches de leur relecture a l'aveugle."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

import relecture_q2_2027 as R  # noqa: E402


class FichierEtalonsV8(unittest.TestCase):
    """Le fichier est ecrit a la main : chaque reponse attendue doit exister dans sa question."""

    @classmethod
    def setUpClass(cls):
        cls.f = json.loads((RACINE / "donnees" / R.ETALONS_V8).read_text(encoding="utf-8"))
        cls.defs = R.definitions_v8(RACINE / "donnees")

    def test_questions_connues(self):
        self.assertLessEqual(set(R.ORDRE_V8), set(self.defs))

    def test_reponses_attendues_valides(self):
        qs = self.defs
        for uid, e in self.f["etalons"].items():
            for k, v in e["attendu"].items():
                q = qs[k]
                if q["type"] == "condition":
                    self.assertIsInstance(v, bool, (uid, k))
                    continue
                # null : « ne s'applique pas », accepte en plus d'une vraie reponse, sous une condition seulement
                self.assertTrue(any(x is not None for x in v), (uid, k, v))
                self.assertTrue(all(x in q["options"] or (x is None and q.get("condition")) for x in v), (uid, k, v))
                # une question sous une condition attendue fausse ne peut pas avoir de reponse
                if q.get("condition"):
                    self.assertIsNot(e["attendu"].get(q["condition"]), False, (uid, k))


    def test_chaque_question_nouvelle_a_des_etalons(self):
        posees = {k for e in self.f["etalons"].values() for k in e["attendu"]}
        self.assertEqual(set(self.defs) - posees, set())
        self.assertEqual(set(R.ORDRE_V8), posees)

    def test_domaines_couverts(self):
        for k in ("ecolo_voie", "soc_domaine", "sov_objet"):
            vus = {x for e in self.f["etalons"].values() for x in e["attendu"].get(k, [])}
            self.assertEqual(vus, set(self.defs[k]["options"]), k)


class FichesDejaPreparees(unittest.TestCase):
    def test_textes_et_rangs_gardes(self):
        etalons = {"etalons": {f"m-x-{i:04d}": {"titre": "T", "attendu": {"a_soc": True}} for i in range(4)}}
        ancien = {"fiches": [{"id": "etalon-v8:m-x-0002"}, {"id": "etalon-v8:m-x-0000"}],
                  "mesures": {"m-x-0002": {"titre": "texte relu"}, "m-x-0000": {"titre": "texte relu"}, "m-x-9999": {"titre": "retire"}}}
        base = {"mesures": [{"uid": u} for u in etalons["etalons"]], "candidates": [], "themes": []}
        with tempfile.TemporaryDirectory() as tmp:
            racine = Path(tmp)
            (racine / "donnees").mkdir()
            (racine / R.DOSSIER_V8).mkdir(parents=True)
            (racine / "donnees" / R.ETALONS_V8).write_text(json.dumps(etalons), encoding="utf-8")
            (racine / R.DOSSIER_V8 / "donnees.json").write_text(json.dumps(ancien), encoding="utf-8")
            (racine / "donnees" / "questions_q2_v8_2027.json").write_text(
                (RACINE / "donnees" / "questions_q2_v8_2027.json").read_text(encoding="utf-8"), encoding="utf-8")
            with mock.patch.object(R.BO, "charger_base", return_value=base), \
                    mock.patch.object(R.CX, "masqueur", return_value=lambda t: t), \
                    mock.patch.object(R.CX, "item", side_effect=lambda m, *a: {"title": "texte neuf"}):
                d = R.preparer_etalons_v8(racine)
        self.assertEqual([f["uid"] for f in d["fiches"]][:2], ["m-x-0002", "m-x-0000"])
        self.assertEqual({u: m["titre"] for u, m in d["mesures"].items()},
                         {"m-x-0000": "texte relu", "m-x-0001": "texte neuf", "m-x-0002": "texte relu", "m-x-0003": "texte neuf"})


class FichesV8(unittest.TestCase):
    def test_condition_au_format_de_la_page(self):
        q = R.question_brouillon("a_particuliers", {"type": "condition", "question": "Q ?", "oui": "A", "non": "B"})
        self.assertTrue(q["condition"])
        self.assertEqual(q["options"], [["oui", "Oui. A"], ["non", "Non. B"]])
        self.assertEqual(q["libelle"], "Condition : particuliers")

    def test_echelle_au_format_de_la_page(self):
        q = R.question_brouillon("taille_particuliers", {"libelle": "Particuliers touchés", "type": "echelle",
                                                         "condition": "a_particuliers", "question": "Combien ?",
                                                         "options": {"petit_groupe": "P", "large": "L"}})
        self.assertFalse(q["condition"])
        self.assertEqual(q["si"], "a_particuliers")
        self.assertEqual(q["options"], [["petit_groupe", "P"], ["large", "L"]])
        self.assertNotIn("sans_objet", q)

    def test_question_sans_condition_sans_reponse_ne_s_applique_pas(self):
        q = R.question_brouillon("etendue_geo", {"libelle": "Étendue", "type": "choix", "question": "Où ?",
                                                 "options": {"locale": "L", "nationale": "N"}})
        self.assertIsNone(q["si"])
        self.assertIs(q["sans_objet"], False)

    def test_attendu(self):
        self.assertEqual(R.attendu_page(True), ["oui"])
        self.assertEqual(R.attendu_page(False), ["non"])
        self.assertEqual(R.attendu_page(["groupe", "large"]), ["groupe", "large"])
        self.assertEqual(R.attendu_page([None]), [R.SANS_OBJET])


if __name__ == "__main__":
    unittest.main()
