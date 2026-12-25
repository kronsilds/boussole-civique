"""Referentiel Q2 v8 : tirage, lots aveugles, retour des juges. Donnees inventees, aucun reseau."""
import copy
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import essai_q2_2027 as E
import questionnaire_q2_2027 as Q2
import referentiel_q2_2027 as R
import referentiel_retour_2027 as RR

SEL = "00" * 16


def sondage_invente(n=1500):
    domaines, lignes = [*R.DOMAINES, None, None], {}
    for i in range(n):
        u = f"m-inventee-{i:04d}"
        lignes[u] = {"candidat": f"c{i % 7}", "theme": f"t{i % 5}", "domaine": domaines[i % len(domaines)], "texte": str(i), "defauts": [],
                     "lieu": [f"doc{i // 40}", "s1", 700 * (i % 40)], "exclue": None, "grappe": u}
        if i % 50 == 0:
            lignes[u].update(exclue="defaut_de_texte", defauts=[("tableau_aplati", "citation_coupee")[i % 100 == 0]])
        elif i % 50 == 1:
            lignes[u]["exclue"] = "deja_vue"
    return {"graine": R.GRAINE, "lignes": lignes, "vues": 30}


def item(i):
    return {"id": f"abcd{i:04d}", "theme": "logement", "title": f"Titre {i}", "description": f"Créer {i} logements dans l’année.",
            "quote": f"Nous créerons {i} logements\n dans l'année", "passage": f"Avant. Nous créerons {i} logements\n dans l'année. Après."}


class Tirage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sondage = sondage_invente()
        cls.tirage = R.tirer(cls.sondage)

    def test_reproductible_depuis_le_fichier(self):
        self.assertEqual(R.tirer(json.loads(json.dumps(self.sondage))), json.loads(json.dumps(self.tirage)))

    def test_effectifs_et_jeux_disjoints(self):
        c = Counter((x["composante"], x["jeu"]) for x in self.tirage["fiches"].values())
        self.assertEqual((c["P", "developpement"], c["P", "confirmation"]), (72, 36))
        self.assertEqual((c["E", "developpement"], c["E", "confirmation"]), (48, 24))
        self.assertEqual((c["P", "pilote"] + c["E", "pilote"], c["difficulte", "difficulte"]), (12, 12))
        par_domaine = Counter((x["domaine"], x["jeu"]) for x in self.tirage["fiches"].values() if x["composante"] == "E" and x["jeu"] != "pilote")
        self.assertEqual({par_domaine[d, "confirmation"] for d in R.DOMAINES}, {2})

    def test_aucune_exclue_ni_meme_passage(self):
        us, lignes = list(self.tirage["fiches"]), self.sondage["lignes"]
        for u in us:
            attendu = "defaut_de_texte" if self.tirage["fiches"][u]["jeu"] == "difficulte" else None
            self.assertEqual(lignes[u]["exclue"], attendu)
        self.assertFalse([(a, b) for i, a in enumerate(us) for b in us[i + 1:] if R.meme_passage(lignes[a]["lieu"], lignes[b]["lieu"])])

    def test_probabilites(self):
        """La somme des poids redonne la population, a l'erreur de tirage pres ; P est autopondere."""
        xs = [x for x in self.tirage["fiches"].values() if x["jeu"] in ("developpement", "confirmation")]
        self.assertEqual(len({x["pi_P"] for x in xs}), 1)
        self.assertAlmostEqual(sum(1 / x["pi"] for x in xs) / self.tirage["unites"], 1, delta=.12)

    def test_lots(self):
        lots = R.repartir(self.tirage)
        self.assertEqual({len(x) for x in lots.values()}, {12})
        self.assertEqual(len(lots), 17)
        jeux = {n: {self.tirage["fiches"][u]["jeu"] for u in us} for n, us in lots.items()}
        self.assertTrue(all(len(x) == 1 for x in jeux.values()))
        self.assertEqual(jeux["lot-10"], {"developpement"})
        self.assertEqual(jeux["lot-11"], {"confirmation"})


class Textes(unittest.TestCase):
    def test_domaine_du_plus_rare_au_plus_courant(self):
        t = lambda d: {"title": "", "description": d, "quote": ""}   # noqa: E731
        self.assertEqual(R.domaine(t("Quitter l'OTAN et augmenter le budget des armées")), "alliances")
        self.assertEqual(R.domaine(t("Soutenir les librairies")), "vague")
        self.assertIsNone(R.domaine(t("Installer des bancs dans les gares")))
        self.assertEqual(R.domaine(t("Créer un office, supprimer une agence et fusionner deux corps")), "composee")

    def test_defauts(self):
        ok = {"title": "Aide", "description": "Augmenter MaPrimeRénov.", "quote": "augmenter MaPrimeRénov", "passage": "Il faut augmenter MaPrimeRénov demain."}
        self.assertEqual(R.defauts(ok, 23, False, False), [])
        self.assertIn("tableau_aplati", R.defauts({**ok, "quote": "Plan 0,2 0,2 0,2 0,2", "passage": "Plan 0,2 0,2 0,2 0,2"}, 20, False, False))
        self.assertIn("citation_absente_du_passage", R.defauts({**ok, "passage": "Autre texte"}, 23, False, False))
        self.assertIn("mots_colles", R.defauts({**ok, "description": "Aider les entreprisesNouvelles"}, 23, False, False))

    def test_grappes(self):
        g = R.grappes(["a", "b", "c", "d"], [("b", "c"), ("a", "b"), ("d", "x")])
        self.assertEqual((g["a"], g["b"], g["c"], g["d"]), ("a", "a", "a", "d"))


class Lots(unittest.TestCase):
    def setUp(self):
        self.q = R.questionnaire()
        self.items = {f"m-inventee-{i:04d}": item(i) for i in range(12)}
        self.lot = R.fabriquer_lot("pilote-01", list(self.items), self.items, SEL, self.q["empreinte"])

    def test_questionnaire_identique_a_celui_des_lecteurs(self):
        api = E.questions_decision()
        for c, x in self.q["conditions"].items():
            self.assertEqual((x["question"], {"true": x["oui"], "false": x["non"]}), (api[c]["instructions"], api[c]["criteria"]))
        for k in Q2.QUESTIONS:
            self.assertEqual(self.q["questions"][k]["question"], api[k]["instructions"])
            textes = api[k]["criteria"]
            self.assertEqual(list(self.q["questions"][k]["options"].values()),
                             textes if isinstance(textes, list) else [textes["true"], textes["false"]] if api[k]["type"] == "noul" else list(textes.values()))
            self.assertLessEqual(set(self.q["questions"][k]["par_defaut"]), set(self.q["questions"][k]["options"]))
        self.assertEqual((len(self.q["conditions"]), len(self.q["questions"])), (13, 36))
        self.assertEqual(json.loads(json.dumps(self.q)), self.q)

    def test_meme_texte_que_le_lecteur(self):
        corps = E.methode_decision().requetes("ci/x", self.items["m-inventee-0003"])[0]["state"]
        fiche = next(f for f in self.lot["fiches"] if f["id"] == R.identifiant(SEL, "m-inventee-0003"))
        self.assertEqual({"lecture": self.q["regles"], **fiche["texte"]}, corps)

    def test_aucune_fuite(self):
        self.assertEqual(R.fuites(self.lot, {"Dupont"})["bloquantes"], [])
        texte = json.dumps(self.lot, ensure_ascii=False)
        self.assertNotIn("inventee", texte)
        self.assertNotIn("abcd0003", texte)
        mauvais = copy.deepcopy(self.lot)
        mauvais["fiches"][0]["texte"]["quote"] += " selon Dupont"
        mauvais["fiches"][1]["texte"]["annotation"] = "x"
        mauvais["fiches"][2]["texte"]["title"] = "m-inventee-0001"
        self.assertEqual(len(R.fuites(mauvais, {"Dupont"})["bloquantes"]), 3)

    def test_nom_recolle_apres_le_masquage(self):
        """Le masquage de production passe avant le nettoyage : un nom coupe en fin de ligne redevient lisible."""
        t = R.texte_lu({**item(1), "passage": "Le Rassem-\nblement National propose"})
        self.assertTrue(R.motif_noms({"Rassemblement National"}).search(t["passage"]))

    def test_identifiants_sales(self):
        self.assertNotEqual(R.identifiant(SEL, "m-inventee-0001"), R.identifiant("11" * 16, "m-inventee-0001"))


class Refaire(unittest.TestCase):
    """Version amendee : memes fiches que la v8 d'origine, autre questionnaire, sans le pilote."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.racine = Path(self.tmp.name)
        for f in R.DONNEES:
            (self.racine / "donnees").mkdir(exist_ok=True)
            (self.racine / "donnees" / f).write_text("{}", encoding="utf-8")
        sondage = sondage_invente()
        tirage = json.loads(json.dumps(R.tirer(sondage)))
        items = {u: item(int(u[-4:])) for u in tirage["fiches"]}
        lots = {n: R.fabriquer_lot(n, us, items, SEL, "ancienne") for n, us in R.repartir(tirage).items()}
        self.prive = self.racine / R.ORIGINE / "prive_ne_pas_ouvrir"
        cles = {"sel": SEL, "lots": R.repartir(tirage), "fiches": {R.identifiant(SEL, u): u for u in tirage["fiches"]}, "noms": ["Dupont"]}
        for nom, x in (("base_de_sondage", sondage), ("tirage", tirage), ("items", items), ("couverture", {}), ("correspondances", cles),
                       ("gel_v8", {**R.geler(self.racine), "questions": "ancienne"}), *((f"lots/{n}", x) for n, x in lots.items())):
            R.ecrire_json(self.prive / f"{nom}.json", x)
        engage = {str(p.relative_to(self.prive)).replace("\\", "/"): R.sha(p) for p in self.prive.rglob("*.json")}
        R.ecrire_json(self.racine / R.ORIGINE / "partage/manifeste.json", {"fichiers_prives": engage})

    def test_memes_fiches_autre_questionnaire(self):
        avant = {p: R.sha(p) for p in (self.racine / R.ORIGINE).rglob("*") if p.is_file()}
        x = R.refaire(self.racine)
        self.assertEqual((x["lots"], x["fiches"]), (16, 192))
        for p in (self.racine / R.PRIVE / "lots").glob("*.json"):
            neuf, vieux = R.lire_json(p), R.lire_json(self.prive / "lots" / p.name)
            self.assertEqual(neuf["fiches"], vieux["fiches"])
            self.assertNotEqual((neuf["questionnaire"], neuf["empreinte"]), (vieux["questionnaire"], vieux["empreinte"]))
        r = R.controler(self.racine, complet=False)
        self.assertEqual((len(r["lots"]), r["publies"], "pilote-01" in r["lots"]), (16, [], False))
        self.assertEqual(avant, {p: R.sha(p) for p in (self.racine / R.ORIGINE).rglob("*") if p.is_file()})
        for action in (R.refaire, R.preparer):   # ni second passage, ni nouveau tirage
            with self.assertRaises(SystemExit):
                action(self.racine)

    def test_refuse_une_version_d_origine_modifiee(self):
        (self.prive / "items.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "modifiee"):
            R.refaire(self.racine)
        self.assertFalse((self.racine / R.PRIVE).exists())


def remplir(lot, q, ouvertes=(), choix=None, certitude="sure"):
    """Retour complet : blocs `ouvertes` a oui, option par defaut (sinon la premiere) partout."""
    r = RR.gabarit(lot, q)
    r.update(juge="dot", modele="essai")
    for f, src in zip(r["fiches"], lot["fiches"]):
        appui = src["texte"]["quote"].split("\n")[0]
        plein = {"certitude": certitude, "autre_possible": None, "appui": appui, "motif": "essai"}
        for c in q["conditions"]:
            f["conditions"][c] = {**plein, "reponse": "oui" if c in ouvertes else "non", "certitude": "sure"}
        f["reponses"] = {}
        for k in q["questions"]:   # dans l'ordre : le complement vient apres la question dont il depend
            if k in RR.a_repondre(f, q):
                x = q["questions"][k]
                f["reponses"][k] = {**plein, "reponse": (choix or {}).get(k) or (x["par_defaut"] or list(x["options"]))[0]}
        f.update(extraction={"etat": "saine", "motif": None}, texte_suffisant={"reponse": "oui", "manque": None}, auteur_reconnu=False)
    return r


class Retours(unittest.TestCase):
    def setUp(self):
        self.q = R.questionnaire()
        self.items = {f"m-inventee-{i:04d}": item(i) for i in range(3)}
        self.lot = R.fabriquer_lot("pilote-01", list(self.items), self.items, SEL, self.q["empreinte"])

    def erreurs(self, r):
        return RR.verifier(r, self.lot, self.q)

    def test_gabarit_vide_refuse(self):
        g = RR.gabarit(self.lot, self.q)
        self.assertFalse(any(x["reponse"] for f in g["fiches"] for b in ("conditions", "reponses") for x in f[b].values()))
        self.assertGreater(len(self.erreurs(g)), 30)

    def test_retour_complet(self):
        self.assertEqual(self.erreurs(remplir(self.lot, self.q, ("a_eco", "a_dispositif"))), [])

    def test_complement_seulement_si_le_budget_bouge(self):
        r = remplir(self.lot, self.q, ("a_eco",), {"eco_depense": "augmente"})
        self.assertIn("eco_destination", r["fiches"][0]["reponses"])
        self.assertEqual(self.erreurs(r), [])
        r["fiches"][0]["reponses"]["eco_depense"]["reponse"] = "inchange"
        self.assertTrue(any("eco_destination" in e and "ne se pose pas" in e for e in self.erreurs(r)))

    def test_bloc_ferme_avec_doute(self):
        r = remplir(self.lot, self.q)
        r["fiches"][0]["conditions"]["a_ecolo"]["certitude"] = "probable"
        self.assertEqual(sum("si_ouvert" in e for e in self.erreurs(r)), 2)
        r["fiches"][0]["si_ouvert"] = {"env_sens": {"reponse": "neutre", "certitude": "probable"}, "ecolo_voie": {"reponse": "cadre_general", "certitude": "probable"}}
        self.assertEqual(self.erreurs(r), [])

    def test_appui_exact_et_options(self):
        r = remplir(self.lot, self.q, ("a_eco",), {"eco_depense": "augmente"})
        x = r["fiches"][0]["reponses"]["eco_depense"]
        x["appui"] = "Nous créerons […] dans l’année"          # coupe, fin de ligne et apostrophe typographique acceptees
        self.assertEqual(self.erreurs(r), [])
        for cle, v, mot in (("appui", "Nous supprimerons", "introuvable"), ("appui", None, "appui manquant"), ("reponse", "beaucoup", "hors options"),
                            ("motif", None, "motif manquant"), ("certitude", "forte", "certitude inconnue")):
            y = copy.deepcopy(r)
            y["fiches"][0]["reponses"]["eco_depense"][cle] = v
            self.assertTrue(any(mot in e for e in self.erreurs(y)), mot)
        y = copy.deepcopy(r)
        y["fiches"][0]["reponses"]["eco_depense"]["certitude"] = "incertaine"
        self.assertTrue(any("autre_possible" in e for e in self.erreurs(y)))

    def test_abstention_et_fiches_manquantes(self):
        r = remplir(self.lot, self.q)
        r["fiches"][0]["reponses"]["degre"] = {"reponse": "indetermine", "certitude": "sure", "autre_possible": None, "appui": None, "motif": "Deux mesures contraires."}
        self.assertEqual(self.erreurs(r), [])
        r["fiches"].pop()
        self.assertTrue(any(e.startswith("fiches") for e in self.erreurs(r)))

    def test_lot_modifie_refuse(self):
        self.lot["fiches"][0]["texte"]["title"] = "Autre"
        self.assertEqual(len(self.erreurs(remplir(self.lot, self.q))), 1)

    def test_sceau(self):
        with tempfile.TemporaryDirectory() as d:
            p, r = Path(d) / "r.json", remplir(self.lot, self.q)
            p.write_text(json.dumps(r), encoding="utf-8")
            s = RR.sceau(p, r)
            self.assertTrue(RR.conforme(p, s))
            self.assertNotIn("reponses", json.dumps(s))
            r["fiches"][0]["conditions"]["a_eco"]["reponse"] = "oui"
            p.write_text(json.dumps(r), encoding="utf-8")
            self.assertFalse(RR.conforme(p, s))

    def test_cle_repetee_refusee(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "r.json"
            p.write_text('{"lot": 1, "lot": 2}', encoding="utf-8")
            with self.assertRaises(ValueError):
                RR.lire(p)


if __name__ == "__main__":
    unittest.main()
