import unittest

import essai_arbitre_2027 as EA


def lecture(**r):
    return {"assessments": {k: {"value": v, "confidence": .9} for k, v in r.items()}, "conditions": {}, "brut": {}}


class Comparer(unittest.TestCase):
    def test_justes_par_famille_et_choix(self):
        items = {"a:u": {"id": "a:u", "litiges": [{"litige": "eco_marche", "questions": ["eco_marche"]}]}}
        lectures = {m: {"a:u": lecture(eco_marche=v)} for m, v in zip(EA.LECTEURS, ("encadre", "libere"))}
        arb = {"terra": {"a:u": {"litiges": {"eco_marche": {"reponses": {"eco_marche": "encadre"}}}}},
               "hydro": {"a:u": {"litiges": {"eco_marche": {"reponses": {"eco_marche": "libere"}}}}}}
        res = EA.comparer(items, lectures, arb, {"a:u": {"eco_marche": "encadre"}}, {})
        d = res["justes"]["premier relecteur"]["tout"]
        self.assertEqual({s: (c["justes"], c["n"]) for s, c in d.items()},
                         {"lecteur 1": (1, 1), "lecteur 2": (0, 1), "terra": (1, 1), "hydro": (0, 1)})
        self.assertEqual(res["choix"]["terra"]["lecteur1"], 1)
        self.assertEqual(res["choix"]["hydro"]["lecteur2"], 1)
        self.assertIn("terra", EA.markdown(res, ["terra", "hydro"], {}, 1, 1))


if __name__ == "__main__":
    unittest.main()
