"""Tirage complementaire par axe (relecture_aleatoire_q2_2027.tirer_axes, --tirage axes) et son analyse par axe
(relecture_llm_q2_2027.analyser_axes). Aucun appel reseau."""
import json
import os
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

import questionnaire_q2_2027 as Q2
import relecture_aleatoire_q2_2027 as RA
import relecture_llm_q2_2027 as RL
from test_relecture_aleatoire_2027 import ECO, base_factice, reponses_q2
from test_relecture_llm_2027 import chat, sortie

QUESTIONS = RA.questions_page()


def option(k):
    o = Q2.QUESTIONS[k]["options"]
    return next(iter(o)) if isinstance(o, dict) else o[0]


SOV = dict(sov_niveau="vers_national")
DEF = dict(def_effort=option("def_effort"))


def base_axes():
    """Base factice : 1 mesure sur 10 ouvre la souverainete, 1 sur 20 la defense (rares), le reste l'economie."""
    base = base_factice()
    for i, m in enumerate(base["mesures"]):
        if i % 20 == 0:
            m["annotation"]["reponses"] = reponses_q2(**DEF)
        elif i % 10 == 0:
            m["annotation"]["reponses"] = reponses_q2(**SOV)
    return base


class TirageAxesTests(unittest.TestCase):
    def setUp(self):
        base = base_axes()
        self.pop = RA.population(base, None)
        pub = {m["uid"]: (m.get("annotation") or {}).get("reponses") or {} for m in base["mesures"]}
        self.ouverts = {x["uid"]: {b for b in RA.BLOCS if RA.bloc_ouvert(pub[x["uid"]], b)} for x in self.pop}

    def test_strates_exclusion_et_reproductible(self):
        exclus = {x["uid"] for x in self.pop[:5]}
        tires, journal = RA.tirer_axes(self.pop, self.ouverts, exclus, 3, 11, ("a_sov", "a_defense"))
        self.assertEqual(Counter(x["axe"] for x in tires), {"a_sov": 3, "a_defense": 3})
        self.assertEqual(len({x["uid"] for x in tires}), 6)                          # une fiche n'est tiree qu'une fois
        self.assertFalse(exclus & {x["uid"] for x in tires})                          # hors tirage au hasard
        for x in tires:
            self.assertIn(x["axe"], self.ouverts[x["uid"]])                           # la reponse publiee ouvre le bloc
        self.assertEqual(list(journal["strates"]), ["a_defense", "a_sov"])           # l'axe le plus rare tire d'abord
        b, _ = RA.tirer_axes(list(reversed(self.pop)), self.ouverts, exclus, 3, 11, ("a_sov", "a_defense"))
        self.assertEqual([x["uid"] for x in tires], [x["uid"] for x in b])

    def test_vivier_trop_petit(self):
        tires, journal = RA.tirer_axes(self.pop, self.ouverts, set(), 50, 11, ("a_defense", "a_immigration"))
        self.assertEqual(journal["strates"]["a_immigration"]["fiches"], 0)
        self.assertEqual(len(tires), journal["strates"]["a_defense"]["vivier"])


class PreparerAxesTests(unittest.TestCase):
    def test_dossier_a_part_et_page_neutre(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            (racine / "donnees").mkdir()
            (racine / "donnees" / "base_2027.json").write_text(json.dumps(base_axes()), encoding="utf-8")
            refs = lambda _r, uids: {u: {"publiee": reponses_q2(**ECO), "lecteur1": None, "lecteur2": None,  # noqa: E731
                                         "arbitrage": []} for u in uids}
            RA.preparer(racine, 12, 3, refs=refs)
            avant = {p.name: p.read_bytes() for p in (racine / RA.DOSSIER).iterdir()}
            journal = RA.preparer(racine, refs=refs, tirage="axes", par_axe=2)
            self.assertEqual(avant, {p.name: p.read_bytes() for p in (racine / RA.DOSSIER).iterdir()})  # 120 intacts
            dossier = racine / RA.DOSSIER_AXES
            donnees = json.loads((dossier / "donnees.json").read_text(encoding="utf-8"))
            aleatoire = {x["uid"] for x in json.loads((racine / RA.DOSSIER / "tirage.json").read_text(encoding="utf-8"))["fiches"]}
            self.assertEqual(journal["graine"], RA.GRAINE_AXES)
            self.assertTrue(all(f["id"] == f"axes:{f['uid']}" for f in donnees["fiches"]))
            self.assertFalse(aleatoire & {f["uid"] for f in donnees["fiches"]})
            self.assertEqual(donnees["sorte"], "axes")
            texte = json.dumps({"fiches": donnees["fiches"], "mesures": donnees["mesures"]})
            for cle in ('"axe"', '"strate"', '"autres_axes"', '"poids"'):
                self.assertNotIn(cle, texte)                                             # l'axe tire n'est pas montre
            html = (dossier / "relecture.html").read_text(encoding="utf-8")
            self.assertIn("<title>Relecture complémentaire</title>", html)
            self.assertTrue((dossier / "relecture_artifact.html").exists())


class AnalyseAxesTests(unittest.TestCase):
    def test_par_axe(self):
        fiches = [{"id": "axes:u0", "uid": "u0"}, {"id": "axes:u1", "uid": "u1"}]
        tires = {"u0": {"axe": "a_sov"}, "u1": {"axe": "a_sov"}}
        refs = {u: {"publiee": reponses_q2(**SOV), "lecteur1": None, "lecteur2": None} for u in ("u0", "u1")}
        oui = RL.en_saisie(sortie(blocs=["a_sov"], sov_niveau="vers_national"), QUESTIONS)
        non = RL.en_saisie(sortie(blocs=[]), QUESTIONS)
        juges = {"M1": {"axes:u0": RA.humain(oui), "axes:u1": RA.humain(non)},
                 "M2": {"axes:u0": RA.humain(oui), "axes:u1": RA.humain(oui)}}
        a = RL.analyser_axes(refs, tires, fiches, juges, ["M1", "M2"])
        self.assertEqual(a["a_sov"]["fiches"], 2)
        self.assertEqual((a["a_sov"]["M1"]["bloc"]["justes"], a["a_sov"]["M1"]["bloc"]["lues"]), (1, 2))
        self.assertEqual(a["a_sov"]["M2"]["sens"]["taux"], 1.0)
        self.assertEqual(a["a_sov"]["accord_modeles_sens"]["lues"], 1)
        self.assertEqual(RL.analyser_axes(refs, {}, fiches, juges, ["M1", "M2"]), {})   # tirage au hasard : rien

    def test_executer_sur_le_tirage_axes(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            (racine / "donnees").mkdir()
            (racine / "donnees" / "base_2027.json").write_text(json.dumps(base_axes()), encoding="utf-8")
            refs = lambda _r, uids: {u: {"publiee": reponses_q2(**SOV), "lecteur1": reponses_q2(**SOV),  # noqa: E731
                                         "lecteur2": reponses_q2(**SOV), "arbitrage": []} for u in uids}
            RA.preparer(racine, 12, 3, refs=refs)
            RA.preparer(racine, refs=refs, tirage="axes", par_axe=2)

            def appel(req, *_a, journal=None, **_k):
                rep = chat(sortie(blocs=["a_sov"], sov_niveau="vers_national"))
                journal.write("response", response=rep)
                return rep
            confs = [("openai/gpt-6.2-sol", "medium")]
            with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "cle-factice"}):
                a = RL.executer(racine, None, confs, 1, refs_fn=refs, appel=appel, tirage="axes")
            n = len(json.loads((racine / RA.DOSSIER_AXES / "donnees.json").read_text(encoding="utf-8"))["fiches"])
            self.assertEqual(a["lues"]["GPT-6.2 Sol"], n)
            self.assertIn("par_axe", a)
            self.assertTrue((racine / RA.DOSSIER_AXES / "llm" / "analyse.md").exists())
            self.assertFalse((racine / RL.DOSSIER).exists())                           # rien dans le dossier des 120
            self.assertIn("Par axe (tirage complémentaire)",
                          (racine / RA.DOSSIER_AXES / "llm" / "analyse.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
