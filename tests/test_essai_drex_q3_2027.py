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


class Tirage(unittest.TestCase):
    def test_test_des_signes(self):
        self.assertEqual(D.signes(5, 5), 1.0)
        self.assertAlmostEqual(D.signes(0, 6), 2 / 64)
        self.assertEqual(D.signes(0, 0), 1.0)

    def test_bilan(self):
        cas = {"axe": "eco", "pplx+jev": 0, "drex+pplx": 1, "drex+jev": 0}
        cle = {"contradictions": 8, "cas": [cas] * 8}
        b = D.bilan(cle, "Contrôle trios : " + " ".join(f"{i}:+" for i in range(1, 9)) + "\nCommentaires\nCas 1 : 1:-", 220)
        self.assertEqual((b["decision"], b["justes"]), ("drex+pplx", {"pplx+jev": 0, "drex+pplx": 8, "drex+jev": 0}))
        b = D.bilan(cle, "1:+ 2:0 3:- 4:? 5:+ 6:0 7:0 8:?", 220)
        self.assertEqual((b["justes"], b["incertains"], b["decision"]), ({"pplx+jev": 3, "drex+pplx": 2, "drex+jev": 3}, 2, "pplx+jev reste"))
        self.assertEqual(D.bilan(cle, "1:+", 220)["manque"], [2, 3, 4, 5, 6, 7, 8])

    def test_position_societe_ouverte_par_un_seul_lecteur(self):
        r = {"soc_autorite": "renforce", "soc_libertes": "restreint", "degre": "notable"}
        self.assertEqual((D.positions(r, [])["soc"], D.positions(r, ["soc"])["soc"], D.positions(None, [])["soc"]), (1, 0, 0))


if __name__ == "__main__":
    unittest.main()
