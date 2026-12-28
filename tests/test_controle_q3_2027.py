"""Contrôle du premier lot q3 : tirage, choix des questions, règle d'arrêt. Aucun appel."""
import tempfile
import unittest
from collections import Counter
from unittest import mock

import controle_q3_2027 as C
import questionnaire_q2_2027 as Q2


def mesures(n=900):
    return [{"uid": f"m-c{i % 7}-{i:04d}", "candidate_id": f"c{i % 7}", "theme_id": f"t{i % 11}", "statut": "active" if i % 50 else "non_reprise"} for i in range(n)]


def lecture(i):
    """Une proposition sur trois est arbitrée sur sa question ; les autres axes sont hors sujet."""
    k = list(Q2.QUESTIONS_SENS)[i % len(Q2.QUESTIONS_SENS)]
    rep = {**dict.fromkeys(Q2.QUESTIONS), k: next(iter(Q2.QUESTIONS[k]["options"]))}
    return {"reponses": rep, "arbitrage": ["sens"] if i % 3 == 0 else [], "arbitrages": {k: {"choix": "lecteur1"}} if i % 3 == 0 else {}}


class ModelesTests(unittest.TestCase):
    def test_les_modeles_du_env_sont_lus(self):
        """Le bilan et la page retrouvent les lectures par le nom des modèles : ceux du .env, pas ceux du code."""
        noms = {"lecteur1": "ci/un", "lecteur2": "ci/deux", "arbitre": "x/trois", "effort_arbitre": "low"}
        with tempfile.TemporaryDirectory() as t, mock.patch.object(C.L, "LECTEURS", ()), mock.patch.object(C.L, "ARBITRE", ""), mock.patch.object(C.L, "EFFORT_ARBITRE", ""), \
                mock.patch("modeles_2027.charger_env") as env, mock.patch("modeles_2027.modele", side_effect=noms.get):
            with self.assertRaises(FileNotFoundError):   # dossier vide : aucun lot, on s'arrête après le choix des modèles
                C.main(["page", "--racine", t])
            env.assert_called_once()
            self.assertEqual((C.L.LECTEURS, C.L.ARBITRE, C.L.EFFORT_ARBITRE), (("ci/un", "ci/deux"), "x/trois", "low"))


class TirageTests(unittest.TestCase):
    def test_tirage(self):
        pop, exclus = mesures(), {"m-c1-0001", "m-c2-0002"}
        a = C.tirer(pop, exclus)
        self.assertEqual((len(a), len(set(a)), a), (200, 200, C.tirer(list(reversed(pop)), exclus)))   # l'ordre de la base ne change rien
        self.assertFalse(set(a) & exclus)
        self.assertFalse({m["uid"] for m in pop if m["statut"] != "active"} & set(a))
        self.assertTrue(all(24 <= n <= 33 for n in Counter(u.split("-")[1] for u in a).values()))   # 200 / 7 par candidat
        self.assertEqual(len(C.tirer(pop[:30], set())), 29)

    def test_les_etalons_ne_sont_pas_tires(self):
        self.assertGreaterEqual(len(C.etalons()), 180)

    def test_quarante_questions(self):
        lot = C.choisir({f"u{i}": lecture(i) for i in range(200)})
        self.assertEqual(Counter(x["strate"] for x in lot), C.PLAN)
        self.assertEqual(len({x["uid"] for x in lot}), 40)   # une question par proposition
        self.assertEqual({x["question"] for x in lot if x["strate"] == "accord"} | {x["question"] for x in lot if x["strate"] == "arbitree"}, set(Q2.QUESTIONS_SENS))
        self.assertTrue(all(x["retenue"] == "non" for x in lot if x["strate"] == "hors_sujet"))

    def test_axes_complets(self):
        self.assertEqual(set(C.AXES), {Q2.QUESTIONS[k]["condition"] for k in Q2.QUESTIONS_SENS})

    def test_arbitre_qui_ferme_la_question(self):
        r = {"reponses": dict.fromkeys(Q2.QUESTIONS), "arbitrage": ["sens"], "arbitrages": {"eco_marche": {}}}
        x = next(x for x in C.choisir({"u": r}) if x["uid"] == "u")
        self.assertNotEqual(x["question"], "a_eco")   # l'axe économie a été discuté : pas « hors sujet »
        f = C.fiche({"uid": "u", "question": "eco_marche", "strate": "arbitree", "retenue": "hors"}, {"title": "T"}, 1)
        self.assertIn("hors", [o[0] for o in f["options"]])

    def test_la_page_ne_dit_pas_la_strate_ni_l_identifiant(self):
        f = C.fiche({"uid": "m-c1-0001", "question": "a_eco", "strate": "accord", "retenue": "non"}, {"title": "T"}, 3)
        self.assertEqual((f["id"], "strate" in f, "m-c1" in str(f)), ("q03", False, False))


class RegleTests(unittest.TestCase):
    T = [{"uid": f"u{i}", "question": "eco_marche", "strate": "accord" if i < 20 else "arbitree" if i < 32 else "hors_sujet", "retenue": "encadre"} for i in range(40)]

    def verdict(self, fautes, juge="erreur"):
        return C.bilan(self.T, [{"id": f"q{i + 1:02d}", "choix": "inchange", "juge": juge} if i in fautes else {"id": f"q{i + 1:02d}", "choix": "encadre"} for i in range(40)])["verdict"]

    def test_seuils(self):
        self.assertEqual([self.verdict(x) for x in ((), (0, 1, 25), (0, 1, 2), (0, 25, 26, 27))], ["continuer", "continuer", "s'arrêter et comprendre", "s'arrêter et comprendre"])
        self.assertEqual(self.verdict(range(12), "defendable"), "continuer")
        self.assertEqual(self.verdict(range(12), "moi"), "continuer")

    def test_incomplet(self):
        self.assertEqual(C.bilan(self.T, [])["verdict"], "incomplet")
        self.assertEqual(self.verdict((3,), None), "incomplet")   # différence pas encore jugée

    def test_je_ne_sais_pas_ne_compte_pas(self):
        x = C.bilan(self.T, [{"id": f"q{i + 1:02d}", "choix": "?" if i == 0 else "encadre"} for i in range(40)])
        self.assertEqual((x["sans_avis"], x["par_strate"]["accord"], x["verdict"]), (["q01"], [0, 19], "continuer"))

    def test_reponse_changee_apres_coup_est_dite(self):
        premieres = {0: "inchange", 1: "?", 2: "encadre"}
        x = C.bilan(self.T, [{"id": f"q{i + 1:02d}", "choix": "encadre", **({"premiere": premieres[i]} if i in premieres else {})} for i in range(40)])
        self.assertEqual((x["alignees"], x["verdict"]), (["q01"], "continuer"))

    def test_chances_annoncees(self):
        self.assertEqual([round(C.chances(t), 2) for t in (.03, .10, .15)], [.97, .42, .13])


if __name__ == "__main__":
    unittest.main()
