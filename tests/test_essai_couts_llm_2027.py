import json
import tempfile
import unittest
from pathlib import Path

import essai_couts_llm_2027 as EC

COUT = [["gain_faible", "g"], ["sans_impact_notable", "s"], ["cout_faible", "cf"], ["cout_important", "ci"]]
FIN = [["non_finance", "n"], ["evoque", "e"], ["designe", "d"], ["__sans_objet__", "so"]]


def racine_factice(tmp: str) -> Path:
    racine = Path(tmp)
    (racine / EC.DOSSIER).mkdir(parents=True)
    (racine / ".env").write_text("", encoding="utf-8")
    d = {"effectifs": {"cout_plus_d_un_milliard": 30, "sans_impact": 70},
         "questions": {"cout": {"libelle": "C", "question": "Q", "options": COUT},
                       "financement": {"libelle": "F", "question": "Q", "options": FIN}},
         "mesures": {f"u{i}": {"titre": f"T{i}", "description": "d", "citation": "c", "passage": "p"} for i in range(8)},
         "fiches": [{"id": f"cout:u{i}", "uid": f"u{i}", "strate": "cout_plus_d_un_milliard" if i % 2 else "sans_impact",
                     "questions": [{"k": "cout", "attendu": ["cout_important" if i % 2 else "sans_impact_notable"]},
                                   {"k": "financement", "attendu": ["non_finance" if i % 2 else "__sans_objet__"]}]} for i in range(8)]}
    (racine / EC.DOSSIER / "donnees.json").write_text(json.dumps(d), encoding="utf-8")
    return racine


def appel_factice(req, delai, journal=None, stage=None, proposal_ids=None):
    contenu = json.loads(req.data.decode("utf-8"))["messages"][0]["content"].split("\n", 1)[1]
    lot = json.loads(contenu)["fiches"]
    reviews = [{"id": x["id"], "cout": "cout_important" if int(x["id"][-1]) % 2 else "sans_impact_notable",
                "financement": "non_finance", "raison": "r"} for x in lot]
    return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"reviews": reviews})}}]}


class EssaiCoutsLlmTests(unittest.TestCase):
    def test_plan_sans_plafond_ne_lit_rien(self):
        with tempfile.TemporaryDirectory() as tmp:
            racine = racine_factice(tmp)
            bilan = EC.executer(racine, [("openai/gpt-6.2-sol", "low")], 0.0)
            self.assertEqual(bilan["openai/gpt-6.2-sol"]["a_lire"], 8)
            self.assertFalse((racine / EC.DOSSIER / "llm" / "cache.json").exists())

    def test_lecture_par_lots_puis_cache_et_analyse(self):
        with tempfile.TemporaryDirectory() as tmp:
            racine = racine_factice(tmp)
            confs = [("openai/gpt-6.2-sol", "low")]
            EC.executer(racine, confs, 1.0, 0.01, appel=appel_factice)
            cache = json.loads((racine / EC.DOSSIER / "llm" / "cache.json").read_text(encoding="utf-8"))
            self.assertEqual(len(cache), 8)
            bilan = EC.executer(racine, confs, 1.0, 0.01, appel=appel_factice)   # rien à relire
            self.assertEqual(bilan["openai/gpt-6.2-sol"]["a_lire"], 0)
            md = EC.analyse(racine, confs)
            self.assertIn("| Sol | 8/8 | 8/8 | 8/8 | 4/8 | 0 |", md)

    def test_plafond_arrete_la_lecture(self):
        with tempfile.TemporaryDirectory() as tmp:
            racine = racine_factice(tmp)
            EC.executer(racine, [("openai/gpt-6.2-sol", "low")], 0.07, 0.01, appel=appel_factice)   # un lot de 6 = 0,06 $
            cache = json.loads((racine / EC.DOSSIER / "llm" / "cache.json").read_text(encoding="utf-8"))
            self.assertEqual(len(cache), 6)

    def test_reponse_hors_options_rejetee(self):
        _, qs, _ = EC.charger(racine_factice(tempfile.mkdtemp()))
        lire = EC.lire_de(qs)
        mauvais = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(
            {"reviews": [{"id": "x", "cout": "inconnu", "financement": "non_finance", "raison": ""}]})}}]}
        with self.assertRaises(ValueError):
            lire(mauvais, [{"id": "x"}])


if __name__ == "__main__":
    unittest.main()
