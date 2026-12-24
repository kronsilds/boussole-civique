import json
import unittest
from pathlib import Path

import base_2027 as B
import destination_q2_2027 as DE
import essai_destination_2027 as ED
import lecture_q2_2027 as L
import questionnaire_q2_2027 as Q2
from test_base_2027 import annoter, annoter_q2, data, prop

RACINE = Path(__file__).resolve().parents[1]
LECTEURS, ARBITRE, EFFORT = ("x/lecteur-1", "x/lecteur-2"), "x/arbitre", "low"
BASE_ECO = {"eco_depense": "augmente", "eco_marche": "inchange", "eco_transfert": "neutre", "levier": "depense_ou_service"}


class RegleTests(unittest.TestCase):
    def test_entreprises_et_regalien_ne_comptent_pas_dans_le_budget(self):
        for d in Q2.DESTINATIONS_SANS_SENS:
            for sens in ("augmente", "reduit"):
                v, expl = Q2.calculer({**BASE_ECO, "degre": "notable", "eco_depense": sens, "eco_destination": d})
                self.assertIsNone(v["eco"], (d, sens))
        self.assertIsNotNone(Q2.calculer({**BASE_ECO, "degre": "notable"})[0]["eco"])

    def test_le_sens_vient_des_autres_questions(self):
        r = {**BASE_ECO, "degre": "notable", "eco_transfert": "vers_aises_ou_entreprises"}
        sans, avec = Q2.calculer(r)[0]["eco"], Q2.calculer({**r, "eco_destination": "entreprises_filieres"})[0]["eco"]
        self.assertLess(sans, avec)   # subvention aux entreprises : la depense ne tire plus a gauche (spec : +0,25 -> +0,75)
        self.assertIn("ne compte pas dans le budget public", Q2.calculer({**r, "eco_destination": "entreprises_filieres"})[1]["eco"])
        self.assertNotIn("ne compte pas", Q2.calculer(r)[1]["eco"])

    def test_autres_destinations_ou_non_lue_ne_changent_rien(self):
        base = {**BASE_ECO, "degre": "notable"}
        attendu = Q2.calculer(base)
        for d in ("services_personnes", "prelevement", "autre", None):
            self.assertEqual(Q2.calculer({**base, "eco_destination": d}), attendu, d)

    def test_aucun_effet_si_le_budget_public_n_augmente_ni_ne_reduit(self):
        r = {**BASE_ECO, "degre": "notable", "eco_depense": "inchange", "eco_transfert": "vers_modestes_ou_salaries"}
        self.assertEqual(Q2.calculer({**r, "eco_destination": "entreprises_filieres"}), Q2.calculer(r))

    def test_les_reponses_de_l_appelant_ne_sont_pas_modifiees(self):
        r = {**BASE_ECO, "degre": "notable", "eco_destination": "regalien"}
        Q2.calculer(r)
        self.assertEqual(r["eco_depense"], "augmente")


class TexteTests(unittest.TestCase):
    def test_le_code_porte_la_question_validee(self):
        f = json.loads((RACINE / "donnees" / "etalons_q2_a12_2027.json").read_text(encoding="utf-8"))
        self.assertEqual(DE.question(), f["questions"]["eco_destination"])   # cle de l'arbitre : meme dictionnaire
        c = Q2.COMPLEMENTS["eco_destination"]
        self.assertEqual((c["question"], list(c["options"].items()), c["condition"]),
                         (DE.question()["question"], list(DE.question()["options"].items()), "a_eco"))

    def test_hors_des_quarante_huit_questions(self):
        self.assertNotIn("eco_destination", Q2.QUESTIONS)
        self.assertEqual(len(Q2.CONDITIONS) + len(Q2.QUESTIONS), 48)

    def test_methode_commune_avec_l_essai(self):
        self.assertEqual((DE.METHODE, Q2.METHODE_DESTINATION), (ED.METHODE, ED.METHODE))
        self.assertTrue(set(Q2.DESTINATIONS_SANS_SENS) <= set(Q2.COMPLEMENTS["eco_destination"]["options"]))


def base_de_test(**par_mesure):
    base, _ = B.migrer(data(prop(1), prop(2), prop(3), prop(4)))
    annoter(base, 1)
    for n, r in par_mesure.items():
        annoter_q2(base, int(n[1:]), **{"levier": "depense_ou_service", "eco_marche": "inchange", "eco_transfert": "neutre", **r})
    return base


class SelectionTests(unittest.TestCase):
    def test_seules_les_mesures_dont_le_budget_augmente_ou_reduit(self):
        base = base_de_test(m1={"eco_depense": "augmente"}, m2={"eco_depense": "reduit"}, m3={"eco_depense": "inchange"},
                            m4={"eco_depense": None})
        self.assertEqual([m["uid"] for m in DE.a_lire(base, [])], [base["mesures"][0]["uid"], base["mesures"][1]["uid"]])

    def test_une_destination_faite_n_est_pas_relue_sauf_texte_ou_methode_change(self):
        base = base_de_test(m1={"eco_depense": "augmente"}, m2={"eco_depense": "augmente"}, m3={"eco_depense": "augmente"})
        for m in base["mesures"][:3]:
            DE.appliquer(m, {"valeur": "autre", "confiance": .8, "arbitre": False}, LECTEURS, ARBITRE, "2026-12-24")
        self.assertEqual(DE.a_lire(base, []), [])
        self.assertEqual(len(DE.a_lire(base, [], toutes=True)), 3)
        base["mesures"][1]["annotation"]["destination"]["version_mesure"] = 0      # texte modifie depuis
        base["mesures"][2]["annotation"]["destination"]["methode"] = "autre-methode"
        self.assertEqual([m["uid"] for m in DE.a_lire(base, [])], [base["mesures"][1]["uid"], base["mesures"][2]["uid"]])

    def test_une_mesure_non_active_ou_hors_q2_est_ignoree(self):
        base = base_de_test(m1={"eco_depense": "augmente"}, m2={"eco_depense": "augmente"})
        base["mesures"][1]["statut"] = "rejetee"
        self.assertEqual([m["uid"] for m in DE.a_lire(base, [])], [base["mesures"][0]["uid"]])   # la 3e est en q1

    def test_correction_humaine_du_budget_public(self):
        base = base_de_test(m1={"eco_depense": "augmente"})
        uid = base["mesures"][0]["uid"]
        decision = {"type": "correction", "uid": uid, "version": 1, "champ": "eco_depense", "valeur": "inchange",
                    "date": "2026-12-24T00:00:00+00:00"}
        self.assertEqual(DE.a_lire(base, [decision]), [])
        self.assertEqual(DE.a_lire(base, [{**decision, "valeur": "reduit"}]), [base["mesures"][0]])

    def test_resume(self):
        base = base_de_test(m1={"eco_depense": "augmente"}, m2={"eco_depense": "reduit"}, m3={"eco_depense": "inchange"})
        DE.appliquer(base["mesures"][0], {"valeur": "regalien", "confiance": .9, "arbitre": False}, LECTEURS, ARBITRE, "d")
        self.assertEqual(DE.resume(base), {"concernees": 2, "destination_lue": 1, "neutralisees": 1})


def lecture(valeur, conf=.9):
    return {"value": valeur, "confidence": conf}


class LectureTests(unittest.TestCase):
    its = [{"id": "a1", "title": "Aide aux filières", "description": "Subvention.", "quote": "Nous aiderons les filières."},
           {"id": "b2", "title": "Hôpital", "description": "Recruter.", "quote": "Nous recruterons."}]

    def test_accord_litige_et_arbitre_dans_le_cache(self):
        lecteur, juge = ED.methode_lecteur(DE.question()), ED.methode_arbitre(DE.question())
        cache = {lecteur.cle(LECTEURS[0], self.its[0]): lecture("entreprises_filieres"),
                 lecteur.cle(LECTEURS[1], self.its[0]): lecture("services_personnes", .6),
                 lecteur.cle(LECTEURS[0], self.its[1]): lecture("services_personnes", .8),
                 lecteur.cle(LECTEURS[1], self.its[1]): lecture("services_personnes", .6)}
        et = DE.etat(self.its, [cache], LECTEURS, ARBITRE, EFFORT)
        self.assertEqual(et["finales"], {"b2": {"valeur": "services_personnes", "confiance": .7, "arbitre": False}})
        self.assertEqual([x["id"] for x in et["file"]], ["a1"])
        litige = et["file"][0]
        self.assertEqual({litige["A"], litige["B"]}, {"entreprises_filieres", "services_personnes"})
        cache[juge.cle(ARBITRE, litige, EFFORT)] = {"value": "entreprises_filieres", "confidence": .85}
        et = DE.etat(self.its, [cache], LECTEURS, ARBITRE, EFFORT)
        self.assertEqual(et["finales"]["a1"], {"valeur": "entreprises_filieres", "confiance": .85, "arbitre": True})
        self.assertEqual(et["file"], [])

    def test_lectures_de_plusieurs_caches(self):
        lecteur = ED.methode_lecteur(DE.question())
        essai = {lecteur.cle(m, self.its[1]): lecture("regalien") for m in LECTEURS}
        et = DE.etat(self.its, [{}, essai], LECTEURS, ARBITRE, EFFORT)
        self.assertEqual(et["finales"]["b2"]["valeur"], "regalien")
        plan = DE.plan(self.its, et, LECTEURS, ARBITRE)
        self.assertEqual((plan["mesures"], plan["reponses_deja_la"], plan["a_lire"][LECTEURS[0]]), (2, 1, 1))

    def test_lire_avec_une_api_simulee(self):
        reponses = {"a1": (lecture("entreprises_filieres"), lecture("services_personnes")), "b2": (lecture("regalien"), lecture("regalien"))}
        appels = []

        def appel(req, delai, journal=None, stage=None, proposal_ids=None):
            corps = json.loads(req.data.decode("utf-8"))
            appels.append((stage, corps["model"], tuple(proposal_ids)))
            if stage == "essai_destination_arbitre":
                mesure = json.loads(corps["messages"][0]["content"].split("\n", 1)[1])["mesures"][0]
                return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(
                    {"reviews": [{"id": proposal_ids[0], "value": "entreprises_filieres", "confidence": .8}]})}}]}
            i = LECTEURS.index(corps["model"])
            v = reponses[proposal_ids[0]][i]
            return {"answers": {DE.K: {"type": "choice", "choice": v["value"], "confidence": v["confidence"]}}}

        cache: dict = {}
        stats = DE.lire(self.its, [cache], lambda d: cache.update(d), lambda m: "cle", None, 5.0, LECTEURS, ARBITRE, EFFORT, appel=appel)
        self.assertEqual({k: v.get("lues", v.get("relues")) for k, v in stats.items()}, {LECTEURS[0]: 2, LECTEURS[1]: 2, ARBITRE: 1})
        et = DE.etat(self.its, [cache], LECTEURS, ARBITRE, EFFORT)
        self.assertEqual({k: v["valeur"] for k, v in et["finales"].items()}, {"a1": "entreprises_filieres", "b2": "regalien"})
        self.assertEqual(sum(s == "essai_destination_arbitre" for s, *_ in appels), 1)
        n = len(appels)
        DE.lire(self.its, [cache], lambda d: cache.update(d), lambda m: "cle", None, 5.0, LECTEURS, ARBITRE, EFFORT, appel=appel)
        self.assertEqual(len(appels), n)   # tout est en cache : aucun appel de plus


class ApplicationTests(unittest.TestCase):
    def test_la_destination_change_la_note_economique_exportee(self):
        base = base_de_test(m1={"eco_depense": "augmente", "eco_transfert": "vers_aises_ou_entreprises"})
        avant = B.vue(base["mesures"][0], [])[0]["axes"]["eco"]
        DE.appliquer(base["mesures"][0], {"valeur": "entreprises_filieres", "confiance": .8, "arbitre": True}, LECTEURS, ARBITRE, "d")
        apres = B.vue(base["mesures"][0], [])[0]["axes"]["eco"]
        a = base["mesures"][0]["annotation"]
        self.assertLess(avant, apres)
        self.assertEqual((a["reponses"]["eco_destination"], a["confiances"]["eco_destination"], a["destination"]["arbitre"],
                          a["destination"]["lecteurs"]), ("entreprises_filieres", .8, True, [*LECTEURS, ARBITRE]))
        vues = B.calculer(base, [])
        B.construire_file(base, vues, {})
        B.exporter(base, vues, {})   # l'export lit une reponse hors des 48 questions sans erreur

    def test_une_relecture_complete_garde_la_destination_d_un_texte_inchange(self):
        base = base_de_test(m1={"eco_depense": "augmente"})
        m = base["mesures"][0]
        DE.appliquer(m, {"valeur": "regalien", "confiance": .7, "arbitre": False}, LECTEURS, ARBITRE, "d")
        nouveau = {"reponses": {**{k: None for k in Q2.QUESTIONS}, "degre": "notable", "eco_depense": "reduit"},
                   "confiances": {"degre": .9}, "arbitrage": [], "divergences": []}
        L.appliquer(m, nouveau, "2026-12-25")
        self.assertEqual((m["annotation"]["reponses"]["eco_destination"], m["annotation"]["confiances"]["eco_destination"]),
                         ("regalien", .7))
        self.assertEqual(m["annotation"]["destination"]["methode"], DE.METHODE)
        self.assertNotIn("eco_destination", nouveau["reponses"])   # le resultat de la lecture n'est pas modifie

    def test_une_relecture_complete_perd_la_destination_si_le_texte_change(self):
        base = base_de_test(m1={"eco_depense": "augmente"})
        m = base["mesures"][0]
        DE.appliquer(m, {"valeur": "regalien", "confiance": .7, "arbitre": False}, LECTEURS, ARBITRE, "d")
        m["versions"].append(m["versions"][-1])
        nouveau = {"reponses": {**{k: None for k in Q2.QUESTIONS}, "degre": "notable", "eco_depense": "augmente"},
                   "confiances": {}, "arbitrage": [], "divergences": []}
        L.appliquer(m, nouveau, "2026-12-25")
        self.assertNotIn("eco_destination", m["annotation"]["reponses"])
        self.assertNotIn("destination", m["annotation"])


if __name__ == "__main__":
    unittest.main()
