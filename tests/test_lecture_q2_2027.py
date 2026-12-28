import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import arbitrage_q2_2027 as ARB
import base_2027 as B
import boussole_2027 as BO
import essai_q2_2027 as E
from commun_2027 import masquer_alias
import lecture_q2_2027 as L
import questionnaire_2027 as Q1
import questionnaire_q2_2027 as Q2
import simulation_q2_2027 as SIM
from test_base_2027 import data, prop
from test_q2_2027 import api

ECO = {"levier": "depense_ou_service", "instrument": "loi_ordinaire", "cout": "cout_modere", "financement": "evoque",
       "taille_particuliers": "large", "eco_depense": "augmente", "eco_marche": "inchange", "eco_transfert": "neutre"}


def lecture(conf=.8, **r):
    """Lecture q2 telle que le cache la garde : toutes les questions, null si absente."""
    rep = {**{k: None for k in Q2.QUESTIONS}, "chiffree": "non", "degre": "notable", **ECO, **r}
    return {"conditions": {}, "assessments": {k: {"value": v, "confidence": conf} for k, v in rep.items()}, "note": ""}


def arbitrage(lits, conf=.8, **valeurs):
    """Arbitrage simule : `valeurs` par question (absente : la reponse de la lecture A)."""
    return {"methode": ARB.METHODE, "litiges": {
        x["litige"]: {"reponses": {k: valeurs[k] if k in valeurs else (None if x["A"][k]["reponse"] == ARB.SANS_OBJET
                                                                       else x["A"][k]["reponse"]) for k in x["questions"]},
                      "confiance": conf, "raison": "Parce que."} for x in lits}}


def chat(contenu, fin="stop"):
    return {"choices": [{"finish_reason": fin, "message": {"content": json.dumps(contenu)}}]}


class CombinaisonTests(unittest.TestCase):
    def test_sans_motif_la_lecture_1(self):
        r = L.combiner(lecture(.9), lecture(.6))
        self.assertEqual((r["arbitrage"], r["divergences"]), ([], []))
        self.assertEqual(r["reponses"]["eco_depense"], "augmente")
        self.assertEqual(r["confiances"]["eco_depense"], .9)
        self.assertEqual(L.combiner(lecture(.4), lecture(.7))["confiances"]["eco_depense"], .7)   # accord : la plus haute

    def test_l_arbitre_choisit_et_s_explique(self):
        l1, l2 = lecture(eco_depense="augmente", levier="incitation"), lecture(eco_depense="reduit")
        self.assertIsNone(L.combiner(l1, l2))                          # arbitre pas encore lu
        lits = ARB.litiges(l1, l2, "x")
        self.assertEqual([x["litige"] for x in lits], ["eco_depense"])  # le levier n'est pas un motif d'arbitrage
        r = L.combiner(l1, l2, lits, arbitrage(lits, eco_depense="reduit"))
        self.assertEqual(r["reponses"]["eco_depense"], "reduit")
        self.assertEqual(r["reponses"]["levier"], "incitation")         # hors litige : la lecture 1
        self.assertEqual((r["arbitrage"], r["divergences"]), (["sens"], []))
        self.assertEqual(r["arbitrages"]["eco_depense"], {"choix": "lecteur2", "confiance": .8, "raison": "Parce que."})
        self.assertIn("Parce que.", r["note"])
        r = L.combiner(l1, l2, lits, arbitrage(lits, eco_depense="inchange"))   # ni l'une ni l'autre : signalee
        self.assertEqual((r["reponses"]["eco_depense"], r["divergences"]), ("inchange", ["eco_depense"]))
        r = L.combiner(l1, l2, lits, arbitrage(lits, conf=.3, eco_depense="augmente"))   # peu sur : signalee
        self.assertEqual((r["reponses"]["eco_depense"], r["confiances"]["eco_depense"], r["divergences"]),
                         ("augmente", .3, ["eco_depense"]))

    @mock.patch.object(Q2, "REVENUS_RETENUS", True)   # comportement d'avant q3, garde pour la suite
    def test_revenus_d_un_bloc_et_coherence(self):
        stages = dict(levier="controle_prix_ou_revenus", eco_transfert="vers_modestes_ou_salaries")
        gagne = {k: "gagne" for k in Q1.CLASSES_REVENU}
        lits = ARB.litiges(lecture(**stages), lecture(**stages), "x")
        self.assertEqual([(x["litige"], "doute" in x) for x in lits], [("revenus", True)])
        self.assertEqual(lits[0]["A"]["rev_modestes"]["reponse"], ARB.SANS_OBJET)
        r = L.combiner(lecture(**stages), lecture(**stages), lits, arbitrage(lits, **gagne))
        self.assertEqual(r["arbitrage"], ["revenus_coherence"])
        self.assertEqual(r["reponses"]["rev_modestes"], "gagne")       # erreur commune corrigee par l'arbitre
        self.assertEqual(r["divergences"], ["revenus"])                 # ... a verifier a la main
        r = L.combiner(lecture(**stages), lecture(**stages), lits, arbitrage(lits))   # confirmee
        self.assertEqual((r["reponses"]["rev_modestes"], r["divergences"]), (None, []))
        perd = {k: "perd" for k in Q1.CLASSES_REVENU}
        lits = ARB.litiges(lecture(**gagne), lecture(**perd), "x")
        r = L.combiner(lecture(**gagne), lecture(**perd), lits, arbitrage(lits, **perd))
        self.assertEqual((r["reponses"]["rev_aises"], r["divergences"]), ("perd", []))

    def test_file_de_validation(self):
        base, _ = B.migrer(data(prop(1)))
        m = base["mesures"][0]
        l1, l2 = lecture(eco_depense="augmente"), lecture(eco_depense="reduit")
        lits = ARB.litiges(l1, l2, "x")
        L.appliquer(m, L.combiner(l1, l2, lits, arbitrage(lits, eco_depense="inchange")), "2026-11-12T00:00:00+00:00")
        self.assertEqual(m["annotation"]["arbitrages"]["eco_depense"]["choix"], "autre")
        vues = B.calculer(base, [])
        B.construire_file(base, vues, {})
        self.assertIn("divergence_lectures", {f["motif"] for f in m["file"]})
        dec = []
        B.nouvelle_decision(dec, base, m["uid"], "correction", champ="eco_depense", valeur="reduit")
        vues = B.calculer(base, dec)
        B.construire_file(base, vues, {})
        self.assertNotIn("divergence_lectures", {f["motif"] for f in m["file"]})

    @mock.patch.object(Q2, "REVENUS_RETENUS", True)   # comportement d'avant q3, garde pour la suite
    def test_aide_sans_effet_va_en_validation_humaine(self):
        def motifs(decisions):
            B.construire_file(base, B.calculer(base, decisions), {})
            return {f["motif"] for f in m["file"]}
        base, _ = B.migrer(data(prop(1)))
        m = base["mesures"][0]
        m["versions"][-1]["title"] = "Supprimer l’AME"
        lu = lecture(droits_statut="reserve_nationaux", eco_depense=None, eco_marche=None, eco_transfert=None)
        L.appliquer(m, L.combiner(lu, lu), "2026-12-13T00:00:00+00:00")
        self.assertEqual(m["annotation"]["arbitrage"], [])          # les lecteurs s'accordent : pas d'arbitre
        self.assertIn("aide_sans_effet", motifs([]))
        dec = []
        B.nouvelle_decision(dec, base, m["uid"], "correction", champ="rev_modestes", valeur="perd_fortement")
        self.assertNotIn("aide_sans_effet", motifs(dec))            # corrigee
        dec = []
        B.nouvelle_decision(dec, base, m["uid"], "validation")
        self.assertNotIn("aide_sans_effet", motifs(dec))            # confirmee


class ArbitrageTests(unittest.TestCase):
    def test_litiges_anonymes_ordre_tire_et_probabilites(self):
        l1 = E.lire_decision(api(ouvertes=("a_dispositif", "a_eco"), valeurs={**ECO, "degre": "notable"}))
        l2 = E.lire_decision(api(ouvertes=("a_dispositif", "a_eco"), valeurs={**ECO, "degre": "rupture"}))
        ordres = set()
        for uid in ("a", "b", "c", "d", "e", "f"):
            (x,) = ARB.litiges(l1, l2, uid)
            self.assertEqual((x["litige"], x["questions"]), ("degre", ["degre"]))
            self.assertEqual(x["A"]["degre"]["probabilites"], {x["A"]["degre"]["reponse"]: .8})
            ordres.add(x["A"]["degre"]["reponse"])
            self.assertEqual(ARB.litiges(l1, l2, uid), [x])             # meme mesure, meme ordre
        self.assertEqual(ordres, {"notable", "rupture"})                # l'ordre change d'une mesure a l'autre
        self.assertNotIn("drex", json.dumps(ARB.litiges(l1, l2, "a")))   # pas de nom de modele

    def test_lecture_de_la_reponse(self):
        l1, l2 = lecture(degre="notable"), lecture(degre="rupture", taille_particuliers=None)
        it = ARB.item({"id": "m1", "title": "T"}, ARB.litiges(l1, l2, "m1"))
        self.assertEqual([x["litige"] for x in it["litiges"]], ["portee", "degre"])
        req = ARB.requete(L.ARBITRE, [it], "low")
        self.assertIn(ARB.SANS_OBJET, json.loads(req["messages"][0]["content"].split("\n", 4)[-1])["questions"]["taille_particuliers"]["options"])
        bon = {"arbitrages": [{"id": "m1", "litiges": [
            {"litige": "portee", "reponses": [{"question": k, "reponse": "sans_objet"} for k in Q2.TAILLES], "confiance": .7, "raison": "R1"},
            {"litige": "degre", "reponses": [{"question": "degre", "reponse": "rupture"}], "confiance": .9, "raison": "R2"}]}]}
        out = ARB.lire(chat(bon), [it])
        self.assertEqual(out["m1"]["litiges"]["portee"], {"reponses": dict.fromkeys(Q2.TAILLES), "confiance": .7, "raison": "R1"})
        mauvais = json.loads(json.dumps(bon))
        mauvais["arbitrages"][0]["litiges"][1]["reponses"][0]["reponse"] = "enorme"
        with self.assertRaises(ValueError):                               # hors options : mesure ecartee
            ARB.lire(chat(mauvais), [it])
        with self.assertRaises(ValueError):
            ARB.lire(chat(bon, fin="length"), [it])
        self.assertNotEqual(ARB.cle(L.ARBITRE, it, "low"), ARB.cle(L.ARBITRE, {**it, "litiges": []}, "low"))


class MasquageTests(unittest.TestCase):
    def test_masquage_complementaire(self):
        self.assertEqual(masquer_alias({"id": "RN", "passage": "le PS, LR et l'EELV ; Les écologistes ; LE PEUPLE ; "
                                                                "Front National"}),
                         {"id": "RN", "passage": "le [parti], [parti] et l'[parti] ; Les [parti] ; LE PEUPLE ; [parti]"})
        self.assertEqual(masquer_alias("transition écologiste, PSG, RN-12"), "transition écologiste, PSG, RN-12")


class ChaineTests(unittest.TestCase):
    """annoter --q2 de bout en bout, API simulee : plan gratuit, lecteurs, arbitre, base passee en q2."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        f = self.dir / "in.json"
        f.write_text(json.dumps(data(prop(1), prop(2))), encoding="utf-8")
        self.run_cli("migrer", "--input", str(f))
        self.appels = []

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        with mock.patch.object(sys, "argv", ["x", "--racine", str(self.dir), *args]), mock.patch("builtins.print") as p:
            code = BO.main()
        self.sortie = "\n".join(" ".join(map(str, c.args)) for c in p.call_args_list)
        return code

    def envoyer(self, adresse, brut, cle, delai=0):
        """A la place de la seule connexion : tout le reste est le chemin de production, registre vide sur le disque compris."""
        corps = json.loads(brut)
        self.assertEqual(cle, "test")
        self.appels.append(corps["model"])
        if "messages" in corps:
            contenu = json.loads(corps["messages"][0]["content"].split("\n", 4)[-1])
            self.recu = contenu["mesures"]
            rendu = {"arbitrages": [{"id": x["id"], "litiges": [{"litige": y["litige"], "confiance": .9, "raison": "R", "reponses": [{"question": k, "reponse": "rupture"} for k in y["questions"]]}
                                                                for y in x["litiges"]]} for x in contenu["mesures"]]}
            return 200, json.dumps({**chat(rendu), "usage": {"cost": .000001}}).encode()
        if "eco_destination" in corps["questions"]:
            return 200, json.dumps({"answers": {"eco_destination": {"type": "choice", "choice": "regalien", "confidence": .9}}, "usage": {"cost": .000001}}).encode()
        # Mesure 1 : memes lectures. Mesure 2 : degre different -> arbitre.
        degre = "rupture" if corps["state"]["title"] == "Mesure 2" and corps["model"] == L.LECTEUR2 else "notable"
        return 200, json.dumps({**api(ouvertes=("a_dispositif", "a_eco", "a_menages"), valeurs={**ECO, "degre": degre}), "usage": {"cost": .000001}}).encode()

    def test_plan_puis_lecture(self):
        self.assertEqual(self.run_cli("annoter", "--q2"), 0)
        self.assertIn("Aucun appel lancé", self.sortie)
        self.assertEqual(self.appels, [])
        self.assertFalse((self.dir / "donnees" / "appels_2027.sqlite").exists())   # un plan ne cree rien
        with mock.patch("appels_2027.envoyer_http", side_effect=self.envoyer), mock.patch("modeles_2027.charger_env"), mock.patch("time.sleep"), \
                mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": "test", "CHEAPER_API_KEY": "test"}):
            self.assertEqual(self.run_cli("annoter", "--q2", "--max-cost", "1"), 2)   # aucun contrat : refus avant tout envoi
            self.assertIn("coût maximal non prouvé", self.sortie)
            self.assertEqual(self.appels, [])
            (self.dir / "donnees" / "contrats_appels_2027.json").write_text(json.dumps({"modeles": SIM.contrats()}).replace("Simul\\u00e9", "x").replace('"hebergeurs_rendus": ["x"], ', ""), encoding="utf-8")
            self.assertEqual(self.run_cli("annoter", "--q2", "--max-cost", "1"), 0, self.sortie)
            self.assertEqual([[y["litige"] for y in x["litiges"]] for x in self.recu], [["degre"]])   # seule la mesure 2 va a l'arbitre
            self.assertEqual(len(self.appels), 2 * 2 * 3 + 1 + 2 * 2)                                    # lecteurs, arbitre, destination des deux mesures
            base = json.loads((self.dir / "donnees" / "base_2027.json").read_text(encoding="utf-8"))
            self.assertEqual(base["meta"]["questionnaire"], "q2")
            a1, a2 = (m["annotation"] for m in base["mesures"])
            self.assertEqual((a1["version"], a1["arbitrage"], a1["lecteurs"]), ("q2", [], [L.LECTEUR1, L.LECTEUR2]))
            self.assertEqual((a2["arbitrage"], a2["reponses"]["degre"]), (["degre"], "rupture"))
            self.assertEqual(a2["arbitrages"]["degre"]["choix"], "lecteur2")
            self.assertEqual((a1["reponses"]["eco_destination"], a1["destination"]["arbitre"]), ("regalien", False))
            export = json.loads((self.dir / "donnees" / "donnees_interface_2027.json").read_text(encoding="utf-8"))
            self.assertEqual(export["meta"]["questionnaires"], {"q2": 2})
            for f in (self.dir / "donnees" / "appels_2027.sqlite", *(self.dir / "logs").glob("*.jsonl")):
                self.assertNotIn(b"Bearer", f.read_bytes())
            # deuxieme run : tout est lu, rien n'est relu ; les lectures q1 sont refusees
            n = len(self.appels)
            self.assertEqual(self.run_cli("annoter", "--q2", "--max-cost", "1"), 0)
            self.assertEqual(len(self.appels), n)
        self.assertEqual(self.run_cli("annoter", "--contexte", "--tous", "--max-cost", "1"), 0)
        self.assertIn("Base passee au questionnaire q2", self.sortie)


if __name__ == "__main__":
    unittest.main()
