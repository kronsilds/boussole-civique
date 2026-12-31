"""Renotation q2 par la vraie commande (`boussole_2027.py annoter --q2 --simuler`), sur une petite base inventée et un fournisseur inventé.

Chaque arrêt brutal est un vrai programme tué (`os._exit`) ; la reprise est la commande relancée, et le résultat doit être celui d'un passage
sans incident. Aucune connexion : la commande tourne sous garde_2027."""
import json
import os
import re
import shutil
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import appels_2027 as AP
import application_q2_2027 as APP
import base_2027 as B
import lecture_q2_2027 as L
import questionnaire_q2_2027 as Q2
import simulation_q2_2027 as SIM
from test_base_2027 import data, prop

RACINE = Path(__file__).resolve().parents[1]
ANCIENNE = {"version": "q2", "methode": "essai-q2-v7", "modele": "a + b", "lecteurs": ["x/a", "x/b"], "date": "2026-11-16T00:00:00+00:00", "version_mesure": 1,
            "reponses": {**dict.fromkeys(Q2.QUESTIONS), "chiffree": "non", "degre": "notable", "eco_depense": "augmente"}, "confiances": {"degre": .9}, "arbitrage": ["degre"],
            "divergences": [], "arbitrages": {"degre": {"choix": "lecteur1", "confiance": .8, "raison": "Ancienne raison."}}, "note": "Ancienne raison."}
cli, comparable = SIM.lancer, SIM.comparable
FINI = ["--max-cost", "50", "--plafond-total", "80", "--simultanes", "1"]


def lire(copie, nom):
    return json.loads((copie / "donnees" / nom).read_text(encoding="utf-8"))


def fabriquer(dossier, n=6):
    """Copie marquée simulation : n mesures notées par un ancien système, dont une en révision, une corrigée, une en attente."""
    dossier.mkdir()
    f = dossier / "in.json"
    ps = [prop(i, title=f"Mesure {i} sur l'hôpital") for i in range(1, n + 1)]
    f.write_text(json.dumps(data(*ps)), encoding="utf-8")
    assert cli(dossier, "migrer", "--input", str(f))[0] == 0
    base = lire(dossier, "base_2027.json")
    for m in base["mesures"]:
        m["annotation"] = json.loads(json.dumps(ANCIENNE))
    base["meta"]["questionnaire"] = "q2"
    (dossier / "donnees" / "base_2027.json").write_text(json.dumps(base), encoding="utf-8")
    (dossier / SIM.TEMOIN).write_text("{}", encoding="utf-8")
    assert cli(dossier, "mise-a-jour")[0] == 0
    base = lire(dossier, "base_2027.json")
    m = base["mesures"][1]   # texte changé depuis la publication : la ligne publiée reste l'ancienne
    m["versions"].append({**m["versions"][-1], "title": "Mesure 2 réécrite", "empreinte": B.empreinte("Mesure 2 réécrite", m["versions"][-1]["description"]), "nature": "modifiee", "date": "2026-12-20T00:00:00+00:00"})
    m["proposition"]["title"], m["a_annoter"] = "Mesure 2 réécrite", True   # comme après une vraie intégration : la mesure porte le texte de sa dernière version
    base["mesures"][2]["rapprochement"] = {"etat": "incertain"}
    (dossier / "donnees" / "base_2027.json").write_text(json.dumps(base), encoding="utf-8")
    export = lire(dossier, "donnees_interface_2027.json")   # doublon possible, jamais publié
    export["proposals"] = [x for x in export["proposals"] if x["id"] != base["mesures"][2]["uid"]]
    (dossier / "donnees" / "donnees_interface_2027.json").write_text(json.dumps(export), encoding="utf-8")
    decisions = []
    B.nouvelle_decision(decisions, base, base["mesures"][3]["uid"], "correction", champ="eco_depense", valeur="reduit")
    B.nouvelle_decision(decisions, base, base["mesures"][4]["uid"], "validation")
    (dossier / "donnees" / "decisions_2027.json").write_text(json.dumps(decisions), encoding="utf-8")
    for _ in range(2):
        code, s = cli(dossier, "mise-a-jour")
        assert code == 0, s


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        fabriquer(cls.dir / "depart")
        cls.reference = cls.copie("reference")
        code, cls.sortie = cli(cls.reference, "annoter", "--q2", "--simuler", *FINI)
        assert code == 0, cls.sortie
        cls.attendu, cls.controle = comparable(cls.reference), SIM.controler(cls.reference)

    @classmethod
    def tearDownClass(cls):
        def ecrire(f, chemin, exc):   # instantanés en lecture seule
            os.chmod(chemin, 0o600)
            f(chemin)
        shutil.rmtree(cls.dir / "x", ignore_errors=True)
        for d in cls.dir.iterdir():
            shutil.rmtree(d, onexc=ecrire)
        cls.tmp.cleanup()

    @classmethod
    def copie(cls, nom):
        d = cls.dir / nom
        shutil.copytree(cls.dir / "depart", d)
        return d

    def finir(self, d):
        """Relance jusqu'au bout, comme une personne : un appel sans réponse est d'abord examiné, puis redemandé. Rend le nombre d'appels perdus."""
        perdus, verrou = 0, (d / ".boussole.lock").exists()
        if verrou:   # un programme tué laisse son verrou : c'est à une personne de dire qu'il ne tourne plus
            self.assertIn("Un run semble en cours", cli(d, "annoter", "--q2", "--simuler", *FINI)[1])
        for i in range(8):
            code, s = cli(d, *(["--force-verrou"] if verrou and not i else []), "annoter", "--q2", "--simuler", *FINI)
            if code == 0:
                return perdus
            for x in json.loads(cli(d, "appels", "etat")[1])["a_trancher"]:
                if x["etat"] == "incertain":
                    self.assertEqual(cli(d, "appels", "redemander", "--id", str(x["id"]), "--preuve", "réponse perdue (test)")[0], 0)
                    perdus += 1
        self.fail(s)

    def conforme(self, d):
        self.assertEqual(comparable(d), self.attendu)
        c = SIM.controler(d)
        self.assertTrue(all(c["controles"].values()), c)
        return c


class PassageTests(Base):
    def test_reference(self):
        """Sans incident : tout est lu et appliqué, rien d'autre ne bouge."""
        self.assertTrue(all(self.controle["controles"].values()), self.controle)
        avant, apres = lire(self.dir / "depart", "base_2027.json"), lire(self.reference, "base_2027.json")
        self.assertEqual(apres["meta"]["questionnaire"], "q2")
        for x, y in zip(avant["mesures"], apres["mesures"], strict=True):
            self.assertTrue(L.meme_systeme(y["annotation"]))
            self.assertEqual(y["historique"]["annotations_precedentes"][-1], x["annotation"])   # entière, arbitrages compris
        self.assertTrue(any(m["annotation"].get("destination") for m in apres["mesures"]))
        self.assertTrue(any(m["annotation"]["arbitrage"] for m in apres["mesures"]))            # la simulation passe bien par l'arbitre
        lignes = {r["id"]: r for r in lire(self.reference, "donnees_interface_2027.json")["proposals"]}
        avant = {r["id"]: r for r in lire(self.dir / "depart", "donnees_interface_2027.json")["proposals"]}["m-roussel-0002"]
        self.assertEqual((avant["badge"], avant["title"]), ("en_revision", "Mesure 2 sur l'hôpital"))
        r = lignes["m-roussel-0002"]                                                             # relue : son texte courant, toujours à valider
        self.assertEqual((r["title"], r["revision"], "val" in r["lec"]), ("Mesure 2 réécrite", True, False))
        self.assertIn("mesure_modifiee", {f["motif"] for f in apres["mesures"][1]["file"]})
        self.assertNotIn("m-roussel-0003", lignes)                                             # en attente de rapprochement

    def test_plan_ne_cree_rien(self):
        d = self.copie("plan")
        avant = {f: f.stat().st_mtime_ns for f in d.rglob("*") if f.is_file()}
        code, s = cli(d, "annoter", "--q2", "--simuler")
        self.assertEqual(code, 0, s)
        self.assertIn("Aucun appel lancé", s)
        self.assertEqual({f: f.stat().st_mtime_ns for f in d.rglob("*") if f.is_file()}, avant)

    def test_renotation_refusee_sans_plafond_total(self):
        d = self.copie("sans_total")
        code, s = cli(d, "annoter", "--q2", "--simuler", "--max-cost", "5")
        self.assertEqual(code, 3)
        self.assertIn("--plafond-total", s)
        self.assertFalse((d / SIM.RELEVE).exists())

    def test_des_contrats_non_etablis_arretent_avant_tout_envoi(self):
        """Sans --simuler, contrats de production vidés de leur vérification (le vrai fichier est rempli pendant une campagne : ce test a
        alors payé 48 appels, 0,0034 $, le 28 décembre 2026). `SIM.lancer` donne aussi des clés inventées. Le refus vient avant la lecture d'une clé et avant toute connexion."""
        d = self.copie("reel")
        code, s = cli(d, "annoter", "--q2", *FINI)
        self.assertNotEqual(code, 0)
        self.assertIn("Copie de simulation", s)   # une copie marquée ne sert jamais à payer
        (d / SIM.TEMOIN).unlink()
        contrats = json.loads((RACINE / "donnees" / "contrats_appels_2027.json").read_text(encoding="utf-8"))
        for c in contrats["modeles"].values():
            c["verifie_par"] = c["valable_jusqu_au"] = None
        (d / "donnees" / "contrats_appels_2027.json").write_text(json.dumps(contrats), encoding="utf-8")
        code, s = cli(d, "annoter", "--q2", *FINI)
        self.assertEqual(code, 2, s)
        self.assertIn("coût maximal non prouvé", s)
        self.assertEqual(comparable(d), comparable(self.dir / "depart"))
        r = SIM.AP.Registre(d / "donnees" / "appels_2027.sqlite", simulation=False)
        self.assertEqual((r.campagne_ouverte(), r.compte()), (None, 0))   # remplir les contrats ensuite ne heurte aucune campagne figée
        r.fermer()

    def test_simuler_refuse_la_vraie_base(self):
        d = self.copie("vraie")
        (d / SIM.TEMOIN).unlink()
        code, s = cli(d, "annoter", "--q2", "--simuler", *FINI)
        self.assertNotEqual(code, 0)
        self.assertIn("pas une copie", s)

    def test_incomplet_rien_n_est_applique(self):
        d = self.copie("partiel")
        avant = comparable(d)
        code, s = cli(d, "annoter", "--q2", "--simuler", "--limit", "3", *FINI)
        self.assertEqual(code, 3, s)
        self.assertEqual(comparable(d), avant)
        code, s = cli(d, "annoter", "--q2", "--simuler", *FINI)   # autre sélection : la campagne figée ne correspond plus
        self.assertEqual(code, 2)
        self.assertIn("en plus", s)
        code, s = cli(d, "annoter", "--q2", "--simuler", "--nouvelle-campagne", *FINI)
        self.assertEqual(code, 0, s)
        self.assertEqual(self.conforme(d)["appels_recus_par_le_fournisseur"] >= self.controle["appels_recus_par_le_fournisseur"], True)

    def test_plafond_trop_bas_puis_reprise(self):
        d = self.copie("plafond")
        for x in ("0.0004", "0.002"):
            code, s = cli(d, "annoter", "--q2", "--simuler", "--max-cost", x, "--plafond-total", "80")
            self.assertEqual(code, 2, s)
            self.assertIn("Plafond du passage", s)
            self.assertIn("Rien n'est appliqué", s)
        self.assertEqual(self.finir(d), 0)
        self.assertEqual(self.conforme(d)["appels_recus_par_le_fournisseur"], self.controle["appels_recus_par_le_fournisseur"])

    def test_relance_apres_la_fin(self):
        d = self.copie("relance")
        cli(d, "annoter", "--q2", "--simuler", *FINI)
        code, s = cli(d, "annoter", "--q2", "--simuler", *FINI)
        self.assertEqual((code, "rien à lire" in s), (0, True), s)
        self.assertEqual(self.conforme(d)["appels_recus_par_le_fournisseur"], self.controle["appels_recus_par_le_fournisseur"])

    def test_appels_simultanes_meme_resultat(self):
        d = self.copie("simultanes")
        code, s = cli(d, "annoter", "--q2", "--simuler", "--max-cost", "50", "--plafond-total", "80", "--simultanes", "8")
        self.assertEqual(code, 0, s)
        self.assertEqual(self.conforme(d)["appels_recus_par_le_fournisseur"], self.controle["appels_recus_par_le_fournisseur"])

    def test_retour_arriere_a_l_octet_pres(self):
        d = self.copie("retour")
        avant = {x: (d / "donnees" / x).read_bytes() for x in ("base_2027.json", "donnees_interface_2027.json", "decisions_2027.json")}
        self.assertEqual(cli(d, "annoter", "--q2", "--simuler", *FINI)[0], 0)
        self.assertNotEqual((d / "donnees" / "base_2027.json").read_bytes(), avant["base_2027.json"])
        code, s = cli(d, "annoter", "--q2", "--retour-arriere")
        self.assertEqual(code, 0, s)
        self.assertEqual({x: (d / "donnees" / x).read_bytes() for x in avant}, avant)
        code, s = cli(d, "annoter", "--q2", "--simuler", *FINI)   # et de nouveau en avant : rien n'est repayé
        self.assertEqual(code, 0, s)
        self.assertEqual(self.conforme(d)["appels_recus_par_le_fournisseur"], self.controle["appels_recus_par_le_fournisseur"])

    def test_arbitre_en_batch(self):
        d = self.copie("batch")
        code, s = cli(d, "annoter", "--q2", "--simuler", "--lecteurs-seuls", *FINI)
        self.assertEqual(code, 3, s)
        code, s = cli(d, "annoter", "--q2", "--simuler", "--batch-submit", *FINI)
        self.assertIn("Batch déposé", s)
        code, s = cli(d, "annoter", "--q2", "--simuler", *FINI)      # rien ne part deux fois pendant que le batch court
        self.assertIn("batch en cours", s)
        code, s = cli(d, "annoter", "--q2", "--simuler", "--batch-collect")
        self.assertEqual(code, 3, s)                                    # la destination reste à lire
        code, s = cli(d, "annoter", "--q2", "--simuler", *FINI)
        self.assertEqual(code, 0, s)
        self.assertEqual(comparable(d), self.attendu)


class ArretsBrutauxTests(Base):
    """Le programme est tué à chaque transition, puis relancé."""

    def verifier(self, scenarios):
        def un(x):
            nom, scenario, perdus = x
            d = self.copie(re.sub(r"\W+", "_", nom))
            code, s = cli(d, "annoter", "--q2", "--simuler", "@", *FINI, scenario=scenario)
            return nom, d, code, s, perdus
        with ThreadPoolExecutor(6) as pool:
            faits = list(pool.map(un, scenarios))
        for nom, d, code, s, perdus in faits:
            with self.subTest(nom):
                self.assertEqual(code, SIM.CODE_TUE, s)
                n = self.finir(d)
                self.assertEqual(n, perdus)
                c = self.conforme(d)
                recus = c["appels_recus_par_le_fournisseur"] - self.controle["appels_recus_par_le_fournisseur"]
                # seul un appel perdu est repayé, après décision ; la mesure qu'il bloquait peut aussi partir dans un lot d'arbitre à part (un par passe)
                self.assertLessEqual(recus, 3 * perdus)

    def test_pendant_les_appels(self):
        n = self.controle["appels_recus_par_le_fournisseur"]
        etapes = {k: v for k, v in (("lecteur 1", 4), ("lecteur 2", 25), ("dernier appel", n))}
        self.verifier([(f"tué pendant un appel, {k}", {"appels": {str(v): "tuer"}}, 1) for k, v in etapes.items()]
                      + [("avant la réservation", {"registre": {"reserver": [6, "tuer_avant"]}}, 0), ("réservé, pas parti", {"registre": {"reserver": [6, "tuer_apres"]}}, 1), ("vérifié, pas parti", {"registre": {"verifier": [6, "tuer_apres"]}}, 1),
                         ("réponse reçue, pas rangée", {"registre": {"conclure": [6, "tuer_avant"]}}, 1), ("réponse rangée", {"registre": {"conclure": [6, "tuer_apres"]}}, 0)])

    def test_pendant_l_arbitre_et_l_application(self):
        n = self.controle["appels_recus_par_le_fournisseur"]
        self.verifier([("réponse de l'arbitre pas rangée", {"registre": {"conclure": [37, "tuer_avant"]}}, 1), ("fin de passage", {"registre": {"fermer_passage": [1, "tuer_avant"]}}, 0),
                       ("avant l'export", {"ecritures": {"donnees_interface_2027.json": "tuer_avant"}}, 0), ("entre l'export et la base", {"ecritures": {"donnees_interface_2027.json": "tuer_apres"}}, 0),
                       ("juste avant la base", {"ecritures": {"base_2027.json": "tuer_avant"}}, 0), ("base écrite", {"ecritures": {"base_2027.json": "tuer_apres"}}, 0),
                       ("avant de clore", {"registre": {"clore_campagne": [1, "tuer_avant"]}}, 0)])
        self.assertGreater(n, 37)


class PannesTests(Base):
    """Le fournisseur ou le disque échoue ; le programme s'arrête proprement, la reprise aboutit."""

    def test_pannes_du_fournisseur(self):
        def un(x):
            nom, mot = x
            d = self.copie(f"panne_{nom}")
            return nom, mot, d, *cli(d, "annoter", "--q2", "--simuler", "@", *FINI, scenario={"appels": {"7": nom}})
        with ThreadPoolExecutor(6) as pool:
            faits = list(pool.map(un, [("cher", "pour un maximum de"), ("sans_facture", "coût absent"), ("negatif", "montant impossible"), ("nan", "montant impossible"),
                                       ("nul", "coût nul"), ("pas_json", "sans facture lisible"), ("402", "refus permanent"), ("non_parti", "Connexion impossible")]))
        for nom, mot, d, code, s in faits:
            with self.subTest(nom):
                self.assertEqual(code, 2, s)
                self.assertIn(mot, s)
                self.assertEqual(comparable(d), comparable(self.dir / "depart"))   # rien d'appliqué
                n = len((d / SIM.RELEVE).read_text(encoding="utf-8").splitlines())
                self.assertEqual(n, 6 if nom == "non_parti" else 7)                  # plus rien n'est parti après
                for x in json.loads(cli(d, "appels", "etat")[1])["a_trancher"]:
                    self.assertEqual(cli(d, "annoter", "--q2", "--simuler", *FINI)[0], 2)   # bloqué tant que la facture n'est pas rapprochée
                    self.assertEqual(cli(d, "appels", "rapprocher", "--id", str(x["id"]), "--cout", "0.0001", "--preuve", "relevé (test)")[0], 0)
                self.assertEqual(self.finir(d), 0)
                self.assertEqual(comparable(d), self.attendu)

    def test_facture_douteuse_vue_par_un_autre_programme(self):
        """Second contrôle de Dot, par la vraie commande : l'anomalie tombe entre la vingtième réservation et sa connexion."""
        d = self.copie("doute_ailleurs")
        code, s = cli(d, "annoter", "--q2", "--simuler", "@", *FINI, scenario={"registre": {"verifier": [20, "doute"]}})
        self.assertEqual(code, 2, s)
        self.assertIn("autre programme", s)
        self.assertEqual(comparable(d), comparable(self.dir / "depart"))
        etat = json.loads(cli(d, "appels", "etat")[1])
        n = len((d / SIM.RELEVE).read_text(encoding="utf-8").splitlines())
        self.assertGreaterEqual(etat["appels"]["annule"], 1)
        self.assertEqual(n, etat["appels"]["recu"] - 1)      # tout ce qui est parti est reçu ; le reste n'est jamais parti
        self.assertEqual(cli(d, "annoter", "--q2", "--simuler", *FINI)[0], 2)
        self.assertEqual(len((d / SIM.RELEVE).read_text(encoding="utf-8").splitlines()), n)
        (x,) = etat["a_trancher"]
        self.assertEqual(cli(d, "appels", "rapprocher", "--id", str(x["id"]), "--cout", "0.000001")[0], 2)   # sans preuve : refusé
        self.assertEqual(cli(d, "appels", "rapprocher", "--id", str(x["id"]), "--cout", "0.000001", "--preuve", "relevé (test)")[0], 0)
        self.assertEqual(self.finir(d), 0)                   # aucun appel perdu : ce qui est annulé repart sans décision
        self.conforme(d)

    def test_delai_erreur_debit_et_reponse_illisible(self):
        d = self.copie("melange")
        code, s = cli(d, "annoter", "--q2", "--simuler", "@", *FINI, scenario={"appels": {"3": "delai", "8": "500", "12": "429", "13": "429", "20": "illisible", "30": "coupe"}})
        self.assertEqual(code, 3, s)                       # pas d'arrêt : le reste est lu, rien n'est appliqué
        self.assertIn("Rien n'est appliqué", s)
        self.assertEqual(comparable(d), comparable(self.dir / "depart"))
        self.assertEqual(self.finir(d), 3)                 # délai, erreur 500, coupure : une décision chacun
        self.conforme(d)

    def test_disque_plein(self):
        for fichier in ("donnees_interface_2027.json", "base_2027.json"):
            with self.subTest(fichier):
                d = self.copie(f"plein_{fichier[:4]}")
                code, s = cli(d, "annoter", "--q2", "--simuler", "@", *FINI, scenario={"ecritures": {fichier: "disque_plein"}})
                self.assertNotEqual(code, 0)
                self.assertEqual(lire(d, "base_2027.json"), lire(self.dir / "depart", "base_2027.json"))
                self.assertEqual(self.finir(d), 0)
                self.conforme(d)


if __name__ == "__main__":
    unittest.main()
