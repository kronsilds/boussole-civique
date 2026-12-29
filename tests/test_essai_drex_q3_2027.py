import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import essai_drex_q3_2027 as D  # noqa: E402


class Juger(unittest.TestCase):
    def test_ouverture_sens_et_oppose(self):
        c = D.juger({"soc_autorite": "renforce", "ouv_sens": "fermeture"}, {"a_soc": True, "a_immigration": False, "a_eco": True, "a_ecolo": False, "soc_autorite": ["allege"]})
        self.assertEqual({k: v for k, v in c.items() if v}, {"vp": 1, "fp": 1, "fn": 1, "vn": 1, "sens": 1, "opposes": 1})
        self.assertAlmostEqual(D.note(c)["ouverture"], 1 / 3)

    def test_fiche_illisible_fausse_partout(self):
        c = D.juger(None, {"a_soc": True, "soc_autorite": ["allege"]})
        self.assertEqual((c["fn"], c["sens"], c["sens_justes"]), (1, 1, 0))

    def test_ecart_nul_entre_systemes_identiques(self):
        x = Counter(vp=1, fp=1, sens=1, sens_justes=1)
        self.assertEqual(D.ecart([(x, x)] * 5, 50), {"ecart": 0.0, "intervalle": [0.0, 0.0]})


if __name__ == "__main__":
    unittest.main()
