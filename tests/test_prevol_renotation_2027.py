"""Prévol de la renotation : garde, réserve avant l'appel, reprise, invariants. Racine jouet, réponses inventées, aucun appel."""
import copy
import http.client
import json
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

import base_2027 as B
import decisions_2027 as DX
import essai_q2_2027 as E
import prevol_renotation_2027 as P
from test_base_2027 import data, prop

SCELLE = "système scellé pplx+jev@muse"
TEMOIN = "témoin, configuration en service, arbitre direct"


class Bac(unittest.TestCase):
    """Un dossier de sortie permis, et une racine jouet hors de ce dossier : elle doit rester telle quelle."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.racine, self.sortie = Path(tmp.name) / "racine", Path(tmp.name) / "sortie"
        (self.racine / "donnees").mkdir(parents=True)
        self.sortie.mkdir()

    def base(self, n=6):
        base, _ = B.migrer(data(*(prop(i, cand="roussel" if i % 2 else "le-pen", title=f"Mesure numéro {i}") for i in range(1, n + 1))))
        for m in base["mesures"]:
            m["annotation"] = {"version": "q2", "methode": "essai-q2-v7", "modele": "x", "lecteurs": ["a", "b"], "date": "2026-11-16", "version_mesure": 1,
                               "reponses": {"degre": "notable"}, "confiances": {"degre": .7}, "arbitrage": ["degre"], "divergences": [],
                               "arbitrages": {"degre": {"choix": "lecteur1"}}, "note": "ancienne"}
            m["a_annoter"] = False
        chemin = self.racine / "donnees" / "base_2027.json"
        chemin.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
        return base

    def contenu(self):
        return {str(p.relative_to(self.racine)): P.sha(p.read_bytes()) for p in sorted(self.racine.rglob("*")) if p.is_file()}


class GardeTests(Bac):
    def interdit(self, f):
        with P.Garde(self.sortie) as g:
            with self.assertRaises(P.Interdit):
                f()
        self.assertEqual(len(g.refus), 1)

    def test_aucune_connexion(self):
        self.interdit(lambda: socket.create_connection(("127.0.0.1", 9), timeout=1))
        self.interdit(lambda: urllib.request.urlopen("http://127.0.0.1:9/", timeout=1))
        self.interdit(lambda: http.client.HTTPConnection("127.0.0.1", 9, timeout=1).connect())

    def test_l_envoi_de_production_est_arrete(self):
        """Le vrai chemin d'un appel payant, avec une fausse clé : la garde l'arrête avant toute connexion."""
        corps = E.methode_decision().requetes("nace-ai/drex-max", {"title": "x"})[0]
        for url in ("https://openrouter.ai/api/alpha/decisions", "https://127.0.0.1:9/v1/decisions"):
            req = urllib.request.Request(url, data=json.dumps(corps).encode(), headers={"Authorization": "Bearer fausse"})
            self.interdit(lambda: urllib.request.urlopen(req, timeout=1))

    def test_aucun_sous_processus(self):
        self.interdit(lambda: subprocess.run([sys.executable, "-c", "pass"]))

    def test_ecritures_dans_la_sortie_seulement(self):
        cible = self.racine / "donnees" / "base_2027.json"
        cible.write_text("intact", encoding="utf-8")
        self.interdit(lambda: cible.write_text("non", encoding="utf-8"))
        self.interdit(lambda: cible.open("a"))
        self.interdit(lambda: cible.unlink())
        self.interdit(lambda: cible.rename(self.sortie / "volee.json"))
        self.interdit(lambda: (self.racine / "neuf").mkdir())
        self.interdit(lambda: (self.sortie.parent / "sortie-voisine.txt").write_text("non", encoding="utf-8"))
        with P.Garde(self.sortie):
            (self.sortie / "oui.txt").write_text("oui", encoding="utf-8")
            self.assertEqual(cible.read_text(encoding="utf-8"), "intact")   # lire reste permis

    def test_env_jamais_ouvert(self):
        for nom in (".env", ".env.recherche"):
            (self.racine / nom).write_text("CLE=x", encoding="utf-8")
            self.interdit(lambda: (self.racine / nom).read_text(encoding="utf-8"))

    def test_garde_levee_en_sortant(self):
        with P.Garde(self.sortie):
            pass
        (self.racine / "apres.txt").write_text("permis", encoding="utf-8")
        self.assertIsNone(P.Garde.active)

    def test_moteur_refuse_hors_de_la_garde(self):
        with self.assertRaises(P.Interdit):
            P.Moteur(self.sortie, 1, P.FauxFournisseur())
        self.assertEqual(list(self.sortie.iterdir()), [])

    def test_le_module_ne_contient_aucun_envoi(self):
        code = Path(P.__file__).read_text(encoding="utf-8")
        for mot in ("urlopen", "import requests", "http.client", "load_env", "charger_env", "API_KEY"):
            self.assertNotIn(mot, code)


class DevisTests(unittest.TestCase):
    def test_les_octets_comptes_sont_ceux_de_la_requete(self):
        """Constante + texte de la mesure = corps exact, pour les deux formats et les trois appels."""
        it = {"title": "Créer 10 000 places « d’accueil »", "description": "Ligne 1\nligne 2 \"citée\"", "quote": "é", "passage": "x" * 300}
        fixe, etat = P.fixes(), E.etat(it)
        tailles = {"openrouter": P.octets(etat), "ci": P.octets(json.dumps(etat, ensure_ascii=False))}
        for fmt, modele in (("openrouter", "nace-ai/drex-max"), ("ci", "ci/drex-max-v2")):
            vrais = [P.octets(DX.corps_fournisseur(c)[1]) for c in E.methode_decision().requetes(modele, it)]
            self.assertEqual(vrais, [f + tailles[fmt] for f in fixe[fmt][:-1]])

    def test_scenarios_ordonnes_et_preuve_partout(self):
        etats = [{"openrouter": 1500, "ci": 1600}] * 100
        for nom, cas in P.devis(etats, P.fixes()).items():
            self.assertLess(cas["bas"]["total"], cas["central"]["total"], nom)
            self.assertLess(cas["central"]["total"], cas["haut"]["total"], nom)
        for t in P.TARIFS.values():
            self.assertIn(t["preuve"], ("facture", "catalogue"))
            self.assertRegex(t["date"], r"^2026-\d\d-\d\d$")
            self.assertLessEqual(t["vu"][0], t["plein"][0])

    def test_familles_couvrent_toutes_les_questions(self):
        poids = P.poids_familles()
        self.assertAlmostEqual(sum(poids.values()), 1, places=2)
        self.assertTrue(all(poids.values()))

    def test_lots_complets_sans_doublon_et_stables(self):
        etats = [{"uid": f"m-x-{i:04d}"} for i in range(4500)]
        lots = P.lots(etats)
        self.assertEqual([len(x) for x in lots], [200, 2000, 2000, 300])
        self.assertEqual(sorted(u for x in lots for u in x), sorted(e["uid"] for e in etats))
        self.assertEqual(lots, P.lots(etats[::-1]))


class MoteurTests(Bac):
    def envoi(self, texte="Texte.", modele="ci/jev-1.16.0"):
        return DX.corps_fournisseur(E.methode_decision().requetes(modele, {"title": texte})[0])

    def test_reserve_avant_l_appel(self):
        url, corps = self.envoi()
        borne, faux = P.maximum("ci/jev-1.16.0", corps), P.FauxFournisseur()
        with P.Garde(self.sortie), P.Moteur(self.sortie, borne * .99, faux) as m:
            with self.assertRaises(P.PlafondAtteint):
                m.demander("ci/jev-1.16.0", url, corps, ["u"])
        self.assertEqual((faux.n, (self.sortie / "depenses.jsonl").read_text()), (0, ""))   # rien n'est parti, rien n'est compté

    def test_plafond_tenu_par_des_appels_paralleles(self):
        faux, envois = P.FauxFournisseur(), [self.envoi(f"Texte {i}") for i in range(40)]
        borne = max(P.maximum("ci/jev-1.16.0", c) for _, c in envois)
        verrou, barriere, refus = threading.Lock(), threading.Barrier(8), []
        with P.Garde(self.sortie), P.Moteur(self.sortie, borne * 10, lambda *a: faux(*a)) as m:
            def travail(lot):
                barriere.wait()
                for i, (url, corps) in lot:
                    try:
                        m.demander("ci/jev-1.16.0", url, corps, [str(i)])
                    except P.PlafondAtteint:
                        with verrou:
                            refus.append(i)
            fils = [threading.Thread(target=travail, args=(list(enumerate(envois))[k::8],)) for k in range(8)]
            for f in fils:
                f.start()
            for f in fils:
                f.join()
            self.assertTrue(refus)
            self.assertLessEqual(m.comptes.total(), m.plafond)
        self.assertLessEqual(faux.facture, borne * 10)
        self.assertEqual(len(P.lignes(self.sortie / "appels.jsonl")), 40 - len(refus))

    def test_reponse_gardee_jamais_redemandee(self):
        faux, (url, corps) = P.FauxFournisseur(), self.envoi()
        with P.Garde(self.sortie):
            with P.Moteur(self.sortie, 1, faux) as m:
                a = m.demander("ci/jev-1.16.0", url, corps, ["u"])
            with P.Moteur(self.sortie, 0, faux) as m:   # même sans budget : la réponse est déjà là
                self.assertEqual(m.demander("ci/jev-1.16.0", url, corps, ["u"]), a)
        self.assertEqual(faux.n, 1)

    def test_delai_compte_pour_son_maximum_et_se_reprend(self):
        faux, (url, corps) = P.FauxFournisseur(delai=(1,)), self.envoi()
        borne = P.maximum("ci/jev-1.16.0", corps)
        with P.Garde(self.sortie):
            with P.Moteur(self.sortie, 1, faux) as m:
                self.assertIsNone(m.demander("ci/jev-1.16.0", url, corps, ["u"]))
            with P.Moteur(self.sortie, 1, faux) as m:
                self.assertAlmostEqual(m.comptes.total(), borne)      # l'appel invisible reste compté après la reprise
                self.assertIsNotNone(m.demander("ci/jev-1.16.0", url, corps, ["u"]))
                self.assertGreaterEqual(m.comptes.total(), faux.facture)

    def test_arret_avant_l_ecriture_de_la_reponse(self):
        faux, (url, corps) = P.FauxFournisseur(couper=(1,)), self.envoi()
        with P.Garde(self.sortie):
            with self.assertRaises(P.Coupure), P.Moteur(self.sortie, 1, faux) as m:
                m.demander("ci/jev-1.16.0", url, corps, ["u"])
            with P.Moteur(self.sortie, 1, faux) as m:
                self.assertAlmostEqual(m.comptes.total(), P.maximum("ci/jev-1.16.0", corps))

    def test_ligne_coupee_net(self):
        """Un arrêt au milieu d'une écriture : la ligne coupée est ignorée, la suivante reste lisible."""
        faux, envois = P.FauxFournisseur(), [self.envoi("un"), self.envoi("deux")]
        with P.Garde(self.sortie):
            with P.Moteur(self.sortie, 1, faux) as m:
                m.demander("ci/jev-1.16.0", *envois[0], ["1"])
            for nom in ("appels.jsonl", "depenses.jsonl"):
                with (self.sortie / nom).open("a", encoding="utf-8") as f:
                    f.write('{"cle": "abc", "id": "r99')
            with P.Moteur(self.sortie, 1, faux) as m:
                m.demander("ci/jev-1.16.0", *envois[1], ["2"])
            with P.Moteur(self.sortie, 1, faux) as m:
                self.assertEqual(len(m.recus), 2)
                self.assertAlmostEqual(m.comptes.total(), faux.facture)

    def test_la_cle_change_avec_tout_ce_qui_part(self):
        url, corps = self.envoi()
        autre = copy.deepcopy(corps)
        autre["questions"] = list(reversed(autre["questions"])) if isinstance(autre["questions"], list) else dict(reversed(autre["questions"].items()))
        cles = {P.cle_envoi(url, corps), P.cle_envoi("https://autre", corps), P.cle_envoi(url, autre), P.cle_envoi(url, corps, 2),
                P.cle_envoi(url, {**corps, "model": "autre"}), P.cle_envoi(url, {**corps, "temperature": 0}), P.cle_envoi(*self.envoi("Autre."))}
        self.assertEqual(len(cles), 7)


class RepetitionTests(Bac):
    def test_lancement_complet_avec_incidents(self):
        self.base()
        avant = self.contenu()
        for nom in (SCELLE, TEMOIN):
            with P.Garde(self.sortie) as g:
                r = P.repeter(P.Donnees(self.racine), 6, self.sortie, nom)
            self.assertTrue(r["reussie"], r)
            self.assertEqual(g.refus, [])
            self.assertIn("plafond atteint", [p["fin"] for p in r["passages"]])
            self.assertGreaterEqual(len(r["passages"]), 4)
        self.assertEqual(self.contenu(), avant)

    def test_inventaire_ne_touche_pas_la_racine(self):
        self.base()
        avant = self.contenu()
        with P.Garde(self.sortie):
            r = P.inventaire(self.racine, self.sortie)
        self.assertEqual((r["a_lire"]["total"], r["a_lire"]["usage"]), (6, {"en attente, non publiée": 6}))   # pas d'export : rien de publié
        self.assertEqual(sum(r["lots"]), 6)
        self.assertEqual(len((self.sortie / "manifeste.csv").read_text(encoding="utf-8").splitlines()), 7)
        self.assertEqual(self.contenu(), avant)


class ApplicationTests(Bac):
    def applique(self, base, uids=None):
        lue = {k: {"value": None, "confidence": None} for k in __import__("questionnaire_q2_2027").QUESTIONS}
        import lecture_q2_2027 as L
        res = {m["uid"]: L.combiner(l := {"conditions": {}, "assessments": lue, "note": ""}, l) for m in base["mesures"] if uids is None or m["uid"] in uids}
        return P.appliquer_copie(base, res, P.SYSTEMES[SCELLE], "2027-01-01T00:00:00+00:00"), set(res)

    def test_annotation_precedente_gardee_entiere(self):
        base = self.base()
        source = copy.deepcopy(base)
        apres, lues = self.applique(base)
        self.assertEqual(base, source)                      # la base reçue n'est pas modifiée
        self.assertEqual(P.invariants(base, apres, lues), [])
        m = apres["mesures"][0]
        self.assertEqual(m["historique"]["annotations_precedentes"][-1], source["mesures"][0]["annotation"])
        self.assertEqual(m["annotation"]["lecteurs"], list(P.SYSTEMES[SCELLE][:2]))   # provenance : le système joué, pas celui du .env

    def test_l_application_du_code_actuel_est_signalee(self):
        import lecture_q2_2027 as L
        base = self.base()
        apres = copy.deepcopy(base)
        for m in apres["mesures"]:
            L.appliquer(m, {"reponses": {}, "confiances": {}, "arbitrage": [], "divergences": []}, "2027-01-01")
        self.assertTrue(any("annotation précédente incomplète" in x for x in P.invariants(base, apres, {m["uid"] for m in base["mesures"]})))

    def test_chaque_perte_est_vue(self):
        base = self.base()
        apres, lues = self.applique(base, {base["mesures"][0]["uid"]})
        self.assertEqual(P.invariants(base, apres, lues), [])
        def change(f):
            x = copy.deepcopy(apres)
            f(x)
            return P.invariants(base, x, lues)
        for f in (lambda x: x["mesures"].pop(), lambda x: x["mesures"][1].update(statut="rejetee"), lambda x: x["mesures"][1]["versions"].append({}),
                  lambda x: x["mesures"][1].update(remplacee_par="m-x"), lambda x: x["mesures"][1].update(champ_nouveau=1),
                  lambda x: x["mesures"][1]["historique"].pop("corpus_id"), lambda x: x["mesures"][1]["annotation"].update(note="changée"),
                  lambda x: x["mesures"][0]["historique"].pop("annotations_precedentes"), lambda x: x["mesures"][0]["annotation"].update(version_mesure=9),
                  lambda x: x["compteurs"].update(roussel=0), lambda x: x["meta"].update(documents_integres=["autre"])):
            self.assertTrue(change(f))

    def test_les_absences_de_direction_ne_se_confondent_pas(self):
        import questionnaire_q2_2027 as Q2
        self.assertEqual(set(P.QUESTIONS_AXE), set(Q2.AXES))
        vide = {**dict.fromkeys(Q2.QUESTIONS), "degre": "notable", "levier": "depense_ou_service"}
        milieu = {"eco_depense": "inchange", "eco_marche": "inchange", "eco_transfert": "neutre", "sov_niveau": "equilibre"}
        mesures = [{"annotation": None}, *({"annotation": {"reponses": r}} for r in (vide, {**vide, **milieu}, {**vide, **milieu, "eco_depense": "augmente"}))]
        etats = P.etats_reponses(mesures)
        self.assertEqual(etats["eco"], {"non lue": 1, "hors sujet": 1, "sans note": 1, "orientée": 1})
        self.assertEqual(etats["sov"], {"non lue": 1, "hors sujet": 1, "neutre": 2})


class ComparaisonTests(unittest.TestCase):
    def export(self, a, b, badge="q2"):
        return {"meta": {}, "proposals": [{"id": f"{c}{i}", "c": c, "badge": badge, "v": {"eco": v, "importance": 50}} for c, v in (("a", a), ("b", b)) for i in range(10)]
                + [{"id": "r", "c": "a", "ro": "reprise", "badge": badge, "v": {"eco": -100, "importance": 50}}]}

    def test_ecarts_inversions_et_lignes_figees(self):
        r = P.comparer(self.export(-40, 10), self.export(20, 10, "en_revision"))
        self.assertEqual((r["axes"]["eco"]["ecart_max"], r["axes"]["eco"]["inversions"], r["axes"]["eco"]["candidats"]), (60, 1, 2))   # la reprise ne pèse pas
        self.assertEqual(r["gardees_avec_leur_ancienne_note"], 21)
        self.assertEqual((r["propositions"]["perdues"], r["axes"]["soc"]["candidats"]), (0, 0))


class ConstatsTests(Bac):
    def test_constats_executables(self):
        """Chaque constat rend un état et un lieu ; ceux que le code tient aujourd'hui ne doivent pas régresser."""
        with P.Garde(self.sortie), mock.patch("sys.stdout"):
            rs = P.constats(self.sortie)
        self.assertEqual(len({r["propriete"] for r in rs}), len(rs))
        tenus = {r["propriete"] for r in rs if r["tenu"]}
        self.assertLessEqual({"La clé distingue modèle, fournisseur, texte et contexte", "Les réponses précédentes restent dans l'historique"}, tenus)
        for r in rs:
            self.assertRegex(r["ou"], r"_2027\.")


if __name__ == "__main__":
    unittest.main()
