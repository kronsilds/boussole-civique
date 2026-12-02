"""Etalons des questions v8 en brouillon (donnees/etalons_q2_v8_2027.json) et fiches de leur relecture a l'aveugle."""
import json
import sys
import unittest
from pathlib import Path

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
                self.assertTrue(v and all(x in q["options"] for x in v), (uid, k, v))
                # une question sous une condition attendue fausse ne peut pas avoir de reponse
                if q.get("condition"):
                    self.assertIsNot(e["attendu"].get(q["condition"]), False, (uid, k))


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
