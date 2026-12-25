"""Referentiel Q2 v8 : confrontation des deux juges, mesures et regle de decision. Reponses inventees, aucun reseau."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import essai_q2_2027 as E
import questionnaire_q2_2027 as Q2
import referentiel_confrontation_2027 as C
import referentiel_mesures_2027 as M
import referentiel_q2_2027 as R
import referentiel_retour_2027 as RR
import test_referentiel_q2_2027 as T

RACINE = Path(__file__).resolve().parent.parent


class Base(unittest.TestCase):
    def setUp(self):
        self.q = R.questionnaire()
        self.items = {f"m-inventee-{i:04d}": T.item(i) for i in range(4)}
        self.lot = R.fabriquer_lot("pilote-01", list(self.items), self.items, T.SEL, self.q["empreinte"])
        self.ids = [f["id"] for f in self.lot["fiches"]]

    def retours(self, ouvertes=("a_eco",), choix=None):
        dot = T.remplir(self.lot, self.q, ouvertes, choix or {"eco_depense": "augmente"})
        claude = copy.deepcopy(dot)
        claude["juge"] = "claude"
        return {"dot": dot, "claude": claude}

    def ouvrir(self, retours, controles=()):
        for r in retours.values():
            self.assertEqual(RR.verifier(r, self.lot, self.q), [])
        e = C.ouvrir(self.lot, self.q, retours)
        e["controles"] = e["controles_tires"] = list(controles)
        return e

    def avis(self, e, **reponses):
        """Chaque juge maintient sa reponse scellee, sauf celles donnees : juge -> {point: reponse}."""
        out = {j: {} for j in RR.JUGES}
        for x in C.a_discuter(e, self.q):
            for j in RR.JUGES:
                r = (reponses.get(j) or {}).get(x["point"]) or (x["scelles"][j] or {}).get("reponse")
                out[j][x["point"]] = {"reponse": r, "certitude": "sure", "autre_possible": None, "appui": "Nous créerons", "motif": "argument"}
        return out


class Confrontation(Base):
    def test_accord_et_controles(self):
        e = C.ouvrir(self.lot, self.q, self.retours())
        self.assertEqual(e["controles"], C.ouvrir(self.lot, self.q, self.retours())["controles"])
        points = C.a_discuter(e, self.q)
        self.assertEqual({x["nature"] for x in points}, {"contrôle d'un accord"})
        self.assertGreaterEqual(len(points), 5)
        e = C.avancer(e, self.q, self.lot, self.avis(e))
        ref = C.reference(e, self.q)
        r = ref["fiches"][self.ids[0]]["reponses"]
        self.assertEqual((r["eco_depense"]["valeur"], r["eco_depense"]["statut"]), ("augmente", C.CONSENSUS))
        self.assertEqual(r["eco_depense"]["scelles"], {"dot": "augmente", "claude": "augmente"})
        self.assertEqual((r["levier"]["valeur"], r["levier"]["statut"]), (None, C.SANS_OBJET))
        self.assertEqual(ref["controles"]["changes"], 0)

    def test_controle_qui_change_fait_relire_la_famille(self):
        e = self.ouvrir(self.retours(), [f"{self.ids[0]}|eco_depense"])
        p = f"{self.ids[0]}|eco_depense"
        e = C.avancer(e, self.q, self.lot, self.avis(e, dot={p: "inchange"}, claude={p: "inchange"}))
        self.assertEqual(C.bilan_controles(e, self.q)["familles_a_relire"], ["sens"])
        e = C.elargir(e, self.q)
        self.assertEqual({x["point"].split("|")[1] for x in C.a_discuter(e, self.q)} - set(C.FAMILLES["sens"]), set())
        self.assertGreater(len(C.a_discuter(e, self.q)), 8)
        self.assertIs(C.elargir(e, self.q), e)

    def test_desaccord_resolu_puis_statut(self):
        rs, p = self.retours(), f"{self.ids[0]}|eco_marche"
        rs["claude"]["fiches"][0]["reponses"]["eco_marche"]["reponse"] = "plus_d_etat" if "plus_d_etat" in Q2.QUESTIONS["eco_marche"]["options"] else list(Q2.QUESTIONS["eco_marche"]["options"])[0]
        e = self.ouvrir(rs)
        self.assertEqual([(x["point"], x["nature"]) for x in C.a_discuter(e, self.q)], [(p, "désaccord")])
        with self.assertRaises(ValueError):
            C.reference(e, self.q)
        dot = e["avis"]["dot"][self.ids[0]]["eco_marche"]["reponse"]
        clos = C.avancer(e, self.q, self.lot, self.avis(e, claude={p: dot}))
        x = C.reference(clos, self.q)["fiches"][self.ids[0]]["reponses"]["eco_marche"]
        self.assertEqual((x["valeur"], x["statut"], len(x["defendues"])), (dot, C.DIALOGUE, 2))
        self.assertEqual(clos["avis"], e["avis"])   # les reponses scellees ne sont jamais reecrites

    def test_jamais_de_consensus_force(self):
        rs = self.retours()
        rs["claude"]["fiches"][0]["reponses"]["eco_marche"]["reponse"] = list(Q2.QUESTIONS["eco_marche"]["options"])[0]
        e = self.ouvrir(rs)
        for _ in range(C.TOURS_MAX):
            e = C.avancer(e, self.q, self.lot, self.avis(e))
        x = C.reference(e, self.q)["fiches"][self.ids[0]]["reponses"]["eco_marche"]
        self.assertEqual((x["valeur"], x["statut"]), (None, C.INDETERMINE))

    def test_bloc_dispute_puis_rouvert(self):
        rs = self.retours()
        f = rs["claude"]["fiches"][0]   # Claude ferme l'ecologie avec un doute, Dot l'ouvre
        f["conditions"]["a_ecolo"].update(certitude="probable")
        f["si_ouvert"] = {"env_sens": {"reponse": "neutre", "certitude": "probable"}, "ecolo_voie": {"reponse": "cadre_general", "certitude": "probable"}}
        g = rs["dot"]["fiches"][0]
        g["conditions"]["a_ecolo"]["reponse"] = "oui"
        for k, v in (("env_sens", "neutre"), ("ecolo_voie", "autre" if "autre" in Q2.QUESTIONS["ecolo_voie"]["options"] else list(Q2.QUESTIONS["ecolo_voie"]["options"])[0])):
            g["reponses"][k] = {"reponse": v, "certitude": "sure", "autre_possible": None, "appui": "Nous créerons", "motif": "essai"}
        e, i = self.ouvrir(rs), self.ids[0]
        self.assertEqual([x["point"] for x in C.a_discuter(e, self.q)], [f"{i}|a_ecolo"])
        self.assertEqual(C.point(e, self.q, i, "env_sens")[0], C.ATTENTE)
        e = C.avancer(e, self.q, self.lot, self.avis(e, claude={f"{i}|a_ecolo": "oui"}))
        self.assertEqual(C.point(e, self.q, i, "env_sens"), (C.CONSENSUS, "neutre"))   # avis « si ouvert », deja scelle
        self.assertEqual([x["point"] for x in C.a_discuter(e, self.q)], [f"{i}|ecolo_voie"])

    def test_un_tour_exige_une_reponse_motivee_a_chaque_point(self):
        rs = self.retours()
        rs["claude"]["fiches"][0]["reponses"]["eco_marche"]["reponse"] = list(Q2.QUESTIONS["eco_marche"]["options"])[0]
        e = self.ouvrir(rs)
        bon = self.avis(e)
        for casse in (lambda x: x["dot"].clear(), lambda x: x["dot"][f"{self.ids[0]}|eco_marche"].update(motif=""),
                      lambda x: x["claude"][f"{self.ids[0]}|eco_marche"].update(appui="introuvable")):
            y = copy.deepcopy(bon)
            casse(y)
            with self.assertRaises(ValueError):
                C.avancer(e, self.q, self.lot, y)

    def test_fichiers_et_sceaux(self):
        with tempfile.TemporaryDirectory() as d:
            racine, partage = Path(d), Path(d) / R.PARTAGE
            R.ecrire_json(partage / "questionnaire.json", self.q)
            R.ecrire_json(partage / "lots" / "pilote-01.json", self.lot)
            chemins = {}
            for j, r in self.retours().items():
                chemins[j] = racine / f"{j}.json"
                R.ecrire_json(chemins[j], r)

            def lancer(*args):
                return subprocess.run([sys.executable, "-X", "utf8", str(RACINE / "referentiel_confrontation_2027.py"), *map(str, args), "--racine", d],
                                      capture_output=True, text=True, encoding="utf-8")
            R.ecrire_json(partage / "sceaux" / "pilote-01.dot.json", RR.sceau(chemins["dot"], self.retours()["dot"]))
            self.assertIn("deux sceaux", lancer("ouvrir", "pilote-01", chemins["dot"], chemins["claude"]).stderr)
            R.ecrire_json(partage / "sceaux" / "pilote-01.claude.json", RR.sceau(chemins["claude"], self.retours()["claude"]))
            self.assertIn("ne correspond pas", lancer("ouvrir", "pilote-01", chemins["claude"], chemins["dot"]).stderr)
            r = lancer("ouvrir", "pilote-01", chemins["dot"], chemins["claude"])
            self.assertEqual(r.returncode, 0, r.stderr)
            dossier = racine / C.DOSSIER / "pilote-01"
            self.assertEqual((dossier / "brut-dot.json").read_bytes(), chemins["dot"].read_bytes())
            self.assertTrue((dossier / "a_discuter-00.json").exists())
            self.assertIn("déjà ouverte", lancer("ouvrir", "pilote-01", chemins["dot"], chemins["claude"]).stderr)


def ref_de(reponses, conditions=()):
    """Reference d'une fiche a partir de reponses simples."""
    x = {c: {"valeur": "oui" if c in conditions else "non", "statut": C.CONSENSUS, "defendues": []} for c in Q2.CONDITIONS}
    for k in (*Q2.QUESTIONS, *Q2.COMPLEMENTS):
        v = reponses.get(k)
        x[k] = {"valeur": v, "statut": C.CONSENSUS if v else C.SANS_OBJET, "defendues": [v] if v else []}
    return x


ECO = {"eco_depense": "augmente", "eco_marche": "inchange", "eco_transfert": "inchange", "degre": "notable", "levier": None}
ECO["eco_marche"], ECO["eco_transfert"] = (next(o for o in Q2.QUESTIONS[k]["options"] if Q2.sens(k, o) == 0) for k in ("eco_marche", "eco_transfert"))


class Mesures(unittest.TestCase):
    def test_lecture_parfaite(self):
        c = M.compter(ref_de(ECO, ("a_eco",)), dict(ECO))
        self.assertEqual((c["ouverture.vp"], c["ouverture.fp"], c["ouverture.fn"], c["critiques"]), (1, 0, 0, 0))
        self.assertEqual((c["sens.justes"], c["sens.utiles"], c["sens.perdues"]), (3, 3, 0))
        self.assertEqual((c["axes.comparees"], c["axes.ecart"]), (1, 0))

    def test_bloc_ferme_perd_ses_reponses(self):
        c = M.compter(ref_de(ECO, ("a_eco",)), {"degre": "notable"})
        self.assertEqual((c["ouverture.fn"], c["sens.utiles"], c["sens.perdues"], c["sens.justes"], c["axes.manquantes"]), (1, 3, 3, 0, 1))

    def test_signe_oppose_et_axe_invente(self):
        c = M.compter(ref_de(ECO, ("a_eco",)), {**ECO, "eco_depense": "reduit"})
        self.assertEqual((c["critiques.signe_oppose"], c["critiques"]), (1, 1))
        c = M.compter(ref_de({"degre": "notable"}), dict(ECO))
        self.assertEqual((c["ouverture.fp"], c["critiques.axe_invente"], c["sens.en_trop"]), (1, 1, 3))

    def test_indetermine_jamais_compte_comme_une_erreur(self):
        ref = ref_de(ECO, ("a_eco",))
        ref["eco_depense"] = {"valeur": None, "statut": C.INDETERMINE, "defendues": ["augmente", "reduit"]}
        c = M.compter(ref, {**ECO, "eco_depense": "reduit"})
        self.assertEqual((c["indeterminees"], c["sens.utiles"], c["sens.en_trop"], c["critiques"]), (1, 2, 0, 0))
        self.assertGreaterEqual(c["axes.non_jugeables"], 1)

    def test_tolerant_consensus_et_invalide(self):
        ref = ref_de(ECO, ("a_eco",))
        ref["eco_depense"].update(statut=C.DIALOGUE, defendues=["augmente", "inchange"])
        faux = {**ECO, "eco_depense": "inchange"}
        self.assertEqual(M.compter(ref, faux)["sens.justes"], 2)
        self.assertEqual(M.compter(ref, faux, tolerant=True)["sens.justes"], 3)
        self.assertEqual(M.compter(ref, faux, statuts=(C.CONSENSUS,))["sens.utiles"], 2)
        c = M.compter(ref, None)
        self.assertEqual((c["invalides"], c["sens.perdues"]), (1, 3))

    def jeu(self, n=60):
        refs = {f"F{i:03d}": {"reponses": ref_de(ECO, ("a_eco",)), "composante": "PE"[i % 2], "pi": .01, "auteur_reconnu": False,
                              "extraction": {"dot": {"etat": "saine"}, "claude": {"etat": "saine"}}} for i in range(n)}
        faux = {**ECO, "eco_depense": "inchange"}
        return refs, {i: dict(ECO) for i in refs}, {i: dict(faux if int(i[1:]) % 4 < 2 else ECO) for i in refs}

    def test_ecart_apparie(self):
        refs, bon, moyen = self.jeu()
        a, b = M.comptes(refs, bon), M.comptes(refs, moyen)
        e = M.mesurer(a, "sens", b)
        self.assertAlmostEqual(e["valeur"], 1 / 6)
        self.assertTrue(0 < e["ic"][0] < 1 / 6 < e["ic"][1])
        self.assertEqual(e, M.mesurer(a, "sens", b))   # tirages fixes
        nul = M.mesurer(a, "sens", a)
        self.assertEqual((nul["valeur"], nul["ic"], nul["p"]), (0, [0, 0], 1.0))

    def test_decision(self):
        refs, bon, moyen = self.jeu()
        accord = {"ouverture": {"taux": .9}, "sens": {"taux": .8}}
        r = M.decider(refs, moyen, {"bon": bon}, accord)["systemes"]["bon"]
        self.assertTrue(r["remplace_le_temoin"])
        self.assertFalse(M.decider(refs, bon, {"moyen": moyen}, accord)["systemes"]["moyen"]["remplace_le_temoin"])
        self.assertFalse(M.decider(refs, bon, {"meme": bon}, accord)["systemes"]["meme"]["remplace_le_temoin"])
        juges_en_desaccord = {**accord, "sens": {"taux": .5}}
        self.assertFalse(M.decider(refs, moyen, {"bon": bon}, juges_en_desaccord)["systemes"]["bon"]["remplace_le_temoin"])
        peu = dict(list(refs.items())[:8])   # trois exemples ne prouvent rien
        self.assertFalse(M.decider(peu, moyen, {"bon": bon}, accord)["systemes"]["bon"]["remplace_le_temoin"])
        with self.assertRaises(ValueError):
            M.decider(refs, moyen, {"a": bon, "b": bon, "c": bon}, accord)

    def test_lot_difficile_a_part(self):
        """Vrais fichiers, reponses inventees : le lot sans probabilite se lit et se decrit, sans jamais entrer dans un choix."""
        lots = {"developpement": ["lot-01"], "difficulte": ["difficulte-01"], "confirmation_scellee": ["lot-11"]}
        ids = {"lot-01": [f"A{i:02d}" for i in range(40)], "difficulte-01": [f"D{i:02d}" for i in range(12)], "lot-11": [f"C{i:02d}" for i in range(40)]}
        tous = [i for v in ids.values() for i in v]
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            R.ecrire_json(racine / R.PARTAGE / "manifeste.json", {"jeux": lots})
            R.ecrire_json(racine / R.PRIVE / "correspondances.json", {"fiches": {i: f"m-{i}" for i in tous}})
            R.ecrire_json(racine / R.PRIVE / "tirage.json", {"fiches": {f"m-{i}": {"composante": "difficulte", "domaine": None, "jeu": "difficulte", "defauts": ["x"]} if i[0] == "D" else
                                                                        {"composante": "PE"[int(i[1:]) % 2], "domaine": None, "pi": .02} for i in tous}})
            with self.assertRaisesRegex(SystemExit, "pas encore close"):
                M.references(racine, "difficulte")
            accord = {"sens": {"utiles": 30, "identiques": 27}, "revenus": {"utiles": 0, "identiques": 0}}
            for n, v in ids.items():
                R.ecrire_json(racine / C.DOSSIER / n / "reference.json", {"fiches": {i: {"reponses": ref_de(ECO, ("a_eco",))} for i in v}, "accord_initial": accord})
            dur, a = M.references(racine, "difficulte")
            dev, conf = (M.references(racine, j)[0] for j in ("developpement", "confirmation_scellee"))
            self.assertEqual((len(dur), {x["pi"] for x in dur.values()}, len(dev), len(conf)), (12, {None}, 40, 40))
            self.assertEqual((a["sens"]["taux"], a["revenus"]["taux"]), (.9, None))
            R.ecrire_json(racine / R.PRIVE / "tirage.json", {"fiches": {f"m-{i}": {"composante": "P", "domaine": None} for i in tous}})
            for j in ("developpement", "difficulte"):   # une fiche du tirage sans probabilite, ou rangee au mauvais endroit, arrete tout
                with self.assertRaises(ValueError):
                    M.references(racine, j)
        faux = {**ECO, "eco_depense": "inchange"}
        x = M.decrire(dur, {"parfait": {i: dict(ECO) for i in dur}, "autre": {i: None if i == "D00" else dict(faux) for i in dur}})
        self.assertEqual((x["decisif"], x["fiches"], x["systemes"]["parfait"]["sens"]), (False, 12, {"taux": 1.0, "justes": 36, "utiles": 36}))
        self.assertEqual((x["systemes"]["autre"]["sens"]["justes"], x["systemes"]["autre"]["lectures invalides"]), (22, 1))
        self.assertFalse({"p", "ic", "erreur_type"} & {k for s in x["systemes"].values() for v in s.values() if isinstance(v, dict) for k in v})
        melange = {**dev, **dur}
        bon, moyen = ({i: dict(r) for i in melange} for r in (ECO, faux))
        for refuse in (lambda: M.par_composante(melange, M.comptes(melange, bon), "sens"), lambda: M.suffisance(melange, {}),
                       lambda: M.decider(melange, moyen, {"bon": bon}, {}), lambda: M.choisir({"a": M.comptes(melange, bon)}, "sens", ["a"]), lambda: M.decrire(melange, {"bon": bon})):
            with self.assertRaises(ValueError):
                refuse()
        self.assertEqual(M.choisir({"a": M.comptes(dev, bon)}, "sens", ["a"])["choix"], "a")

    def test_contre_un_juge(self):
        """Une reponse donnee « si ouvert » dans un bloc que ce juge fermait ne compte pas contre lui."""
        ref = ref_de(ECO, ("a_eco",))
        for k, x in ref.items():
            x["scelles"] = {"dot": x["valeur"], "claude": "non" if k == "a_eco" else x["valeur"]}
        refs = {"F1": {"reponses": ref}}
        dot, claude = (M.compter(M.contre_un_juge(refs, j)["F1"]["reponses"], dict(ECO)) for j in ("dot", "claude"))
        self.assertEqual((dot["sens.justes"], dot["ouverture.fp"]), (3, 0))
        self.assertEqual((claude["sens.utiles"], claude["ouverture.fp"]), (0, 1))

    def test_choix_le_plus_simple_a_egalite(self):
        refs, bon, moyen = self.jeu()
        a, b = M.comptes(refs, bon), M.comptes(refs, moyen)
        self.assertEqual(M.choisir({"simple": a, "complexe": a}, "sens", ["simple", "complexe"])["choix"], "simple")
        r = M.choisir({"simple": b, "complexe": a}, "sens", ["simple", "complexe"])
        self.assertEqual((r["choix"], r["hors_echantillon"]["valeur"]), ("complexe", 1.0))

    def test_routage(self):
        """Un lecteur ouvre le bloc, l'autre repond, meme s'il l'avait ferme : ses reponses brutes sont gardees."""
        def lecture(p_eco, depense):
            brut = {}
            for k, q in E.questions_decision().items():
                if q["type"] == "noul":
                    brut[k] = {"type": "noul", "noul": p_eco if k == "a_eco" else .1}
                elif q["type"] == "score":
                    n = list(Q2.QUESTIONS[k]["options"]).index(depense) if k == "eco_depense" else 1
                    brut[k] = {"type": "score", "score": n, "confidence": .9, "probabilities": {str(j): .9 if j == n else .02 for j in range(len(q["criteria"]))}}
                else:
                    v = next(iter(q["criteria"]))
                    brut[k] = {"type": "choice", "choice": v, "confidence": .9, "probabilities": {v: .9}}
            return E.lire_decision({"answers": brut})
        a, b = lecture(.9, "inchange"), lecture(.2, "augmente")
        self.assertIsNone(E.reponses(b)["eco_depense"])
        plan = {f: ("a",) for f in C.FAMILLES}
        self.assertEqual(M.router({"a": a, "b": b}, plan), E.reponses(a))
        self.assertEqual(M.router({"a": a, "b": b}, {**plan, "sens": ("b",)})["eco_depense"], "augmente")
        self.assertIsNone(M.router({"a": a, "b": b}, {**plan, "ouverture": ("b",)})["eco_depense"])
        self.assertIsNotNone(M.router({"a": a, "b": b}, {**plan, "ouverture": ("a", "b")})["eco_depense"])   # moyenne 0,55

    def test_familles_completes(self):
        self.assertEqual(set(C.FAMILLE_DE), {*Q2.CONDITIONS, *Q2.QUESTIONS, *Q2.COMPLEMENTS})
        self.assertEqual(sum(len(v) for v in C.FAMILLES.values()), 49)


if __name__ == "__main__":
    unittest.main()
