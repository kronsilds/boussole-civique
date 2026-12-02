"""Relecture d'essai par des modeles forts (relecture_llm_q2_2027) : requete, lecture des reponses, plafond, analyse.
Aucun appel reseau : l'appel HTTP est simule."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import relecture_aleatoire_q2_2027 as RA
import relecture_llm_q2_2027 as RL
from test_relecture_aleatoire_2027 import ECO, base_factice, reponses_q2

QUESTIONS = RA.questions_page()


def sortie(blocs=("a_menages", "a_eco"), **r):
    """Reponse complete d'un modele (toutes les questions, sans objet pour celles qui ne se posent pas)."""
    x = {k: RA.SANS_OBJET for k in QUESTIONS if k not in ("blocs", "revenus")}
    x.update(fidelite="fidele", a_dispositif="oui", blocs=list(blocs), degre="notable", portee="large",
             eco_depense="augmente", eco_marche="inchange", eco_transfert="vers_modestes_ou_salaries",
             revenus={"rev_modestes": "gagne", "rev_moyennes": "gagne", "rev_cadres": "non_concernee",
                      "rev_aises": "non_concernee", "rev_tres_aises": "non_concernee"}, commentaire="Hausse du SMIC.")
    x.update(r)
    return x


def chat(contenu, fin="stop"):
    return {"choices": [{"finish_reason": fin, "message": {"content": json.dumps(contenu)}}],
            "usage": {"cost": 0.01, "prompt_tokens": 9000, "completion_tokens": 2000}}


class FormatTests(unittest.TestCase):
    def test_schema_sans_null_et_options(self):
        s = RL.schema(QUESTIONS)
        self.assertNotIn("null", json.dumps(s))                       # aucun type nullable (strict partout)
        self.assertEqual(set(s["required"]), set(s["properties"]))
        self.assertNotIn(RA.SANS_OBJET, s["properties"]["fidelite"]["enum"])
        self.assertIn(RA.SANS_OBJET, s["properties"]["degre"]["enum"])
        self.assertIn("a_defense", s["properties"]["blocs"]["items"]["enum"])
        req = RL.requete("anthropic/claude-opus-5.5", [{"id": "aleatoire:m-x", "titre": "T", "citation": "C"}], "medium", QUESTIONS)
        texte = req["messages"][0]["content"]
        self.assertIn('"titre": "T"', texte)
        self.assertNotIn("aleatoire:m-x", texte)                      # l'identifiant (candidat) n'est pas montre

    def test_en_saisie_garde_les_questions_ouvertes(self):
        rep = RL.en_saisie(sortie(), QUESTIONS)
        self.assertEqual(rep["blocs"], ["a_menages", "a_eco"])
        self.assertEqual(rep["rev_modestes"], "gagne")
        self.assertEqual(rep["eco_depense"], "augmente")
        self.assertNotIn("soc_autorite", rep)                          # bloc non coche : question ignoree
        rep = RL.en_saisie(sortie(blocs=[]), QUESTIONS)
        self.assertEqual(set(rep), {"fidelite", "a_dispositif", "blocs", "degre"})
        with self.assertRaises(ValueError):
            RL.en_saisie(sortie(eco_depense="beaucoup"), QUESTIONS)   # hors options
        with self.assertRaises(ValueError):
            RL.en_saisie(sortie(fidelite=RA.SANS_OBJET), QUESTIONS)   # « sans objet » refuse pour la fidelite

    def test_lire(self):
        lot = [{"id": "aleatoire:m-a"}]
        out = RL.lire(chat(sortie()), lot, QUESTIONS)
        self.assertEqual(out["aleatoire:m-a"]["commentaires"]["fiche"], "Hausse du SMIC.")
        with self.assertRaises(ValueError):
            RL.lire(chat(sortie(), fin="length"), lot, QUESTIONS)

    def test_choisir(self):
        donnees = {"fiches": [{"id": f"f{i}", "uid": f"u{i}"} for i in range(30)]}
        humaines = {"f7": {"reponses": {"fidelite": "fidele"}}, "f20": {"reponses": {}}}
        ch = RL.choisir(donnees, humaines, 10)
        self.assertEqual(ch[0]["id"], "f7")                              # relue d'abord (f20 : saisie vide)
        self.assertEqual(len(ch), 10)
        self.assertEqual(len({f["id"] for f in ch}), 10)


class AnalyseTests(unittest.TestCase):
    def test_consensus_et_ecarts(self):
        fiches = [{"id": "aleatoire:u0", "uid": "u0"}, {"id": "aleatoire:u1", "uid": "u1"}]
        donnees = {"mesures": {"u0": {"titre": "A"}, "u1": {"titre": "B"}}}
        pub = reponses_q2(**ECO)
        refs = {u: {"publiee": pub, "lecteur1": pub, "lecteur2": reponses_q2(**{**ECO, "eco_marche": "dereglemente"})}
                for u in ("u0", "u1")}
        tires = {"u0": {"arbitree": True}, "u1": {"arbitree": False}}
        s = RL.en_saisie(sortie(), QUESTIONS)
        autre = RL.en_saisie(sortie(degre="rupture"), QUESTIONS)
        lectures = {"M1": {"aleatoire:u0": {"reponses": autre}, "aleatoire:u1": {"reponses": s}},
                    "M2": {"aleatoire:u0": {"reponses": autre}, "aleatoire:u1": {"reponses": s}}}
        humaines = {"aleatoire:u0": {"reponses": s}}
        a = RL.analyser(donnees, refs, tires, fiches, lectures, humaines)
        self.assertEqual(a["lues"], {"M1": 2, "M2": 2, "humain": 1, "consensus": 2})
        self.assertEqual([(e["uid"], e["question"], e["consensus"], e["publiee"]) for e in a["ecarts_consensus"]],
                         [("u0", "degre", "rupture", "notable")])
        self.assertTrue(a["ecarts_consensus"][0]["arbitree"])
        self.assertEqual(a["accords"]["M1 / M2"]["tout"]["taux"], 1.0)
        self.assertLess(a["accords"]["M1 / humain"]["degre"]["taux"], 1.0)
        self.assertEqual(a["justesse"]["humain"]["degre"]["publiee"]["taux"], 1.0)
        md = RL.markdown(a, {"M1": {"cout": 0.5}})
        self.assertIn("Où tous les modèles contredisent la réponse publiée", md)
        self.assertIn("M1 0.500 $", md)


class ExecuterTests(unittest.TestCase):
    def preparer(self, d):
        racine = Path(d)
        (racine / "donnees").mkdir()
        (racine / "donnees" / "base_2027.json").write_text(json.dumps(base_factice()), encoding="utf-8")
        refs = lambda _r, uids: {u: {"publiee": reponses_q2(**ECO), "lecteur1": reponses_q2(**ECO),  # noqa: E731
                                     "lecteur2": reponses_q2(**ECO), "arbitrage": []} for u in uids}
        RA.preparer(racine, 12, 3, refs=refs)
        return racine, refs

    def test_plan_sans_appel_puis_run_plafonne(self):
        with tempfile.TemporaryDirectory() as d:
            racine, refs = self.preparer(d)
            appels = []

            def appel(req, *_a, journal=None, **_k):
                appels.append(json.loads(req.data))
                rep = chat(sortie())
                journal.write("response", response=rep)                                    # cout reel : 0,01 $
                return rep
            confs = [("anthropic/claude-opus-5.5", "medium"), ("openai/gpt-6.2-sol", "medium")]
            a = RL.executer(racine, 4, confs, 0.0, refs_fn=refs, appel=appel)             # plan
            self.assertEqual(appels, [])
            self.assertEqual(a["lues"]["Claude Opus 5.5"], 0)
            with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "cle-factice"}):
                a = RL.executer(racine, 4, confs, 0.3, refs_fn=refs, appel=appel)
            # Opus : 2 fiches tiennent sous l'estimation prudente (0,14 $) ; Sol lit ensuite dans le reste reel (0,28 $)
            modeles = [x["model"] for x in appels]
            self.assertEqual(modeles[:2], ["anthropic/claude-opus-5.5"] * 2)
            self.assertIn(modeles[2:], (["openai/gpt-6.2-sol"] * 3, ["openai/gpt-6.2-sol"] * 4))
            appels.clear()
            self.assertEqual(a["lues"]["Claude Opus 5.5"], 2)
            self.assertLessEqual(sum(c["cout"] for c in a["couts"].values()), 0.3)
            texte = json.dumps(appels, ensure_ascii=False)
            for nom in ("Roussel", "RN", "insoumis", "publiee", "lecteur1"):
                self.assertNotIn(nom, texte)                                               # a l'aveugle
            with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "cle-factice"}):
                a = RL.executer(racine, 4, confs, 5, refs_fn=refs, appel=appel)            # reprend : cache garde
            self.assertEqual(len(appels) + len(modeles), 8)
            self.assertEqual(a["lues"]["consensus"], 4)
            sortie_ = racine / RL.DOSSIER
            self.assertTrue((sortie_ / "analyse.md").exists())
            couts = json.loads((sortie_ / "couts.json").read_text(encoding="utf-8"))
            self.assertEqual(couts["Claude Opus 5.5"]["lues"], 4)                         # cumul des deux runs


if __name__ == "__main__":
    unittest.main()
