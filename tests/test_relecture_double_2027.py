"""Double lecture humaine (relecture_double_q2_2027, --tirage double). Aucun appel reseau."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import relecture_aleatoire_q2_2027 as RA
import relecture_double_q2_2027 as RD
from test_relecture_aleatoire_2027 import ECO, base_factice, reponses_q2

RACINE = Path(__file__).resolve().parents[1]


def lecture(uid, relecteur="u_premier", **extra):
    r = {"fiche": f"aleatoire:{uid}", "uid": uid, "date": "2026-12-01T00:00:00Z", "commentaires": {"fiche": "note_secrete"},
         "reponses": {"fidelite": "deformation", "blocs": ["a_eco"]}, **extra}
    return {**r, "relecteur": relecteur} if relecteur else r


class VivierTests(unittest.TestCase):
    def test_seul_le_premier_relecteur(self):
        rs = [lecture(f"m-a-{i:04d}") for i in range(5)] + [
            lecture("m-b-0001", "u_second"), lecture("m-b-0002", "u_second", complete_par="u_premier"),
            lecture("m-b-0003", None, complete_par="u_premier"), lecture("m-a-0009", complete_par="u_premier"),
            lecture("m-a-0010", complete_par="u_second"), lecture("m-roussel-0639")]
        uids, ecarts = RD.vivier({r["fiche"]: r for r in rs})
        self.assertEqual(uids, [f"m-a-{i:04d}" for i in (0, 1, 2, 3, 4, 9)])
        self.assertEqual(ecarts, {"a_reprendre": 1, "autre_relecteur": 3, "sans_relecteur": 1})
        self.assertEqual(RD.vivier({"x": lecture("m-a-0001", None)})[0], [])

    def test_tirage_reproductible(self):
        uids = [f"m-a-{i:04d}" for i in range(40)]
        a = RD.tirer(uids)
        self.assertEqual((len(a), len(set(a))), (30, 30))
        self.assertEqual(a, RD.tirer(list(reversed(uids))))
        self.assertEqual(len(RD.tirer(uids[:4])), 4)


class PreparerDoubleTests(unittest.TestCase):
    def test_page_a_l_aveugle_et_a_part(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            (racine / "donnees").mkdir()
            (racine / "donnees" / "base_2027.json").write_text(json.dumps(base_factice()), encoding="utf-8")
            shutil.copy(RACINE / RA.QUESTIONS_V8, racine / RA.QUESTIONS_V8)
            refs = lambda _r, uids: {u: {"publiee": reponses_q2(**ECO), "lecteur1": None, "lecteur2": None,  # noqa: E731
                                         "arbitrage": []} for u in uids}
            RA.preparer(racine, 12, 3, refs=refs)
            with self.assertRaises(ValueError):   # page encore en v7
                RD.preparer(racine)
            RA.passer_v8(racine)
            with self.assertRaises(ValueError):   # aucune reponse recopiee
                RD.preparer(racine)
            source = json.loads((racine / RA.DOSSIER / "donnees.json").read_text(encoding="utf-8"))
            rep = {f["id"]: lecture(f["uid"]) for f in source["fiches"][:8]}
            (racine / RA.DOSSIER / "reponses.json").write_text(json.dumps(rep), encoding="utf-8")
            avant = {p.name: p.read_bytes() for p in (racine / RA.DOSSIER).iterdir()}
            j = RD.preparer(racine, n=5)
            self.assertEqual((j["taille"], j["vivier"], j["relues"]), (5, 8, 8))
            self.assertEqual(avant, {p.name: p.read_bytes() for p in (racine / RA.DOSSIER).iterdir()})
            dossier = racine / RA.DOSSIER_DOUBLE
            x = json.loads((dossier / "donnees.json").read_text(encoding="utf-8"))
            self.assertEqual(x["questions"], source["questions"])
            self.assertEqual(x["mesures"], {f["uid"]: source["mesures"][f["uid"]] for f in x["fiches"]})
            self.assertTrue(all(f["id"] == f"double:{f['uid']}" for f in x["fiches"]))
            for nom in ("donnees.json", "relecture.html", "relecture_artifact.html"):   # rien de la premiere lecture
                texte = (dossier / nom).read_text(encoding="utf-8")
                self.assertNotIn("note_secrete", texte)
                self.assertNotIn("u_premier", texte)
            self.assertIn("<title>Relecture, seconde lecture</title>", (dossier / "relecture.html").read_text(encoding="utf-8"))
            html = (dossier / "relecture.html").read_text(encoding="utf-8")   # reponses separees par personne
            self.assertIn('SEPARE = D.sorte === "double"', html)
            self.assertIn("COLL = `lectures/${MOI}/fiches`", html)
            figees = json.loads((dossier / "premieres_lectures.json").read_text(encoding="utf-8"))
            self.assertEqual(set(figees), set(x["mesures"]))


if __name__ == "__main__":
    unittest.main()
