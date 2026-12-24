import unittest

import essai_a14_2027 as EA
import questionnaire_q2_2027 as Q2

ETALONS = {"questions": {k: {"question": "q " + k, "options": [[o, "t " + o] for o in Q2.QUESTIONS[k]["options"]]} for k in EA.CLES},
           "etalons": {"u": {"titre": "Fiche", "attendu": {"eco_depense": ["inchange"], "cout": ["sans_impact_notable"]}}}}


def lect(dep, cout):
    return {"eco_depense": {"value": dep, "confidence": .9}, "cout": {"value": cout, "confidence": .9}}


class Analyse(unittest.TestCase):
    def test_justes_accord_et_changements(self):
        lectures = {"v8": {"u": {"a": lect("reduit", "gain_important"), "b": lect("reduit", "sans_impact_notable")}},
                    "a14": {"u": {"a": lect("inchange", "sans_impact_notable"), "b": lect("reduit", "sans_impact_notable")}}}
        res = EA.analyser(ETALONS, lectures)
        self.assertEqual(res["justes"][("v8", "a", "eco_depense")], [0, 1])
        self.assertEqual(res["justes"][("a14", "a", "eco_depense")], [1, 1])
        self.assertEqual(res["accord"][("v8", "cout")], [0, 1])
        self.assertEqual(res["accord"][("a14", "cout")], [1, 1])
        self.assertEqual([(x["lecteur"], x["question"]) for x in res["changent"]], [("a", "eco_depense"), ("a", "cout")])
        self.assertIn("Fiche", EA.rapport(ETALONS, res))

    def test_variantes_ne_different_que_par_la_redaction(self):
        v8, a14 = EA.questions_variante("v8", ETALONS), EA.questions_variante("a14", ETALONS)
        self.assertEqual(list(v8["eco_depense"]["options"]), list(a14["eco_depense"]["options"]))
        self.assertEqual(v8["cout"]["question"], Q2.QUESTIONS["cout"]["question"])


if __name__ == "__main__":
    unittest.main()
