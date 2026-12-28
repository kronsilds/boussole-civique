"""Banc principal Q2 v8 (A15) et cloture du referentiel. Fiches, reponses et references inventees ; faux fournisseurs, aucun reseau."""
import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import arbitrage_q2_2027 as ARB
import decisions_2027 as DX
import destination_q2_2027 as DE
import essai_modeles_q2_v8_2027 as EM
import essai_q2_2027 as E
import lecture_q2_2027 as L
import questionnaire_q2_2027 as Q2
import referentiel_banc_2027 as B
import referentiel_cloture_2027 as CL
import referentiel_confrontation_2027 as CF
import referentiel_mesures_2027 as M
import referentiel_prix_2027 as PX
import referentiel_q2_2027 as R
import referentiel_retour_2027 as RR
import referentiel_simulation_2027 as S
import test_referentiel_confrontation_2027 as TC
import test_referentiel_q2_2027 as T

# Changes apres le sceau du banc : la grille q3, et la renotation fiabilisee (contexte, destination).
GRILLE_Q3 = {"questionnaire_q2_2027.py", "essai_q2_2027.py", "lecture_q2_2027.py", "arbitrage_q2_2027.py", "contexte_2027.py", "destination_q2_2027.py",
             "essai_destination_2027.py"}


def fiches(n=12, jeu="developpement", debut=0):
    return [{"id": f"F{i:05d}", "uid": f"m-inventee-{i:04d}", "item": T.item(i), "jeu": jeu} for i in range(debut, debut + n)]


def tirage(fs):
    return {f["uid"]: {"composante": M.HORS_TIRAGE if f["jeu"] == M.HORS_TIRAGE else "PE"[n % 2], "pi": None if f["jeu"] == M.HORS_TIRAGE else .01} for n, f in enumerate(fs)}


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)
        silence = contextlib.redirect_stdout(io.StringIO())
        self.sortie = silence.__enter__()
        self.addCleanup(silence.__exit__, None, None, None)

    def banc(self, reseau=None, phase="lecteurs", plafond=.50, jeu="developpement"):
        return B.Banc(self.d / jeu, S.contexte(self.d, phase, plafond, reseau) if reseau else None)


class Requetes(Base):
    def test_trois_appels_de_production_puis_la_destination(self):
        f = fiches(1)[0]
        envois = B.requetes("drex", f)
        self.assertEqual([x for _, x in envois[:3]], [DX.corps_fournisseur(c)[1] for c in L.decision().requetes("ci/drex-max-v2", f["item"])])
        self.assertEqual([len(x["questions"]) for _, x in envois], [16, 16, 16, 1])
        self.assertEqual(envois[3][1]["questions"][0]["name"], "eco_destination")
        for _, x in envois:
            self.assertNotIn(f["uid"], json.dumps(x))
            self.assertNotIn(f["item"]["id"], json.dumps(x))

    def test_le_temoin_est_la_production(self):
        self.assertEqual(B.TEMOIN, "drex+pplx@terra")
        self.assertEqual([B.LECTEURS["drex"], B.LECTEURS["pplx"], f"{B.ARBITRES['terra']}:{B.EFFORT}"], [R.PRODUCTION[k] for k in ("lecteur1", "lecteur2", "arbitre")])

    def test_reserve_au_dessus_de_tout_ce_qui_a_ete_facture(self):
        """Pire facture vue de Solon : 1,58 octet par jeton sur une requete de 62 900 octets. Autres lecteurs : 3,83 au moins."""
        envoi = {"x": "a" * 62890}
        o = EM.octets(envoi)
        self.assertGreater(B.maximum_lecteur("solon", envoi), o / 1.58 * .021 / 1e6)
        for n, p in B.PRIX.items():
            self.assertGreater(B.maximum_lecteur(n, envoi), o / 3.83 * p["plein"] / 1e6)
            self.assertLess(B.cout_lecteur(n, envoi, "attendu"), B.cout_lecteur(n, envoi, "haut"))
            self.assertLess(B.cout_lecteur(n, envoi, "haut"), B.maximum_lecteur(n, envoi))

    def test_source(self):
        self.assertEqual(B.source("drex+pplx@terra"), (("drex", "pplx"), "terra"))
        for faux in ("pplx+drex", "drex@terra", "drex+opus", "drex+pplx@opus"):
            with self.assertRaises(ValueError):
                B.source(faux)
        self.assertEqual((len(B.SANS_ARBITRE), B.SANS_ARBITRE[:2]), (10, ("pplx", "jev")))


class Prix(Base):
    def catalogue(self, **change):
        def lire(url):
            if "cheaper" in url:
                n = next(k for k, m in B.LECTEURS.items() if url.endswith(m[3:]))
                return {"model": {"reference_input_per_million": str(change.get(n, B.PRIX[n]["plein"])), "reference_output_per_million": "0"}}
            t = PX.TARIFS[next(m for m in B.ARBITRES.values() if m in url)]
            return {"data": {"endpoints": [{"tag": t["fournisseur"], "pricing": {"prompt": change.get("entree", t["prix"][0]) / 1e6, "completion": t["prix"][1] / 1e6, "input_cache_write": t["entree_max"] / 1e6}}]}}
        return lire

    def test_prix_du_jour(self):
        self.assertEqual(B.prix_du_jour(self.catalogue()), [])
        self.assertEqual(B.prix_du_jour(self.catalogue(jev=.05)), ["jev : tarif changé"])
        self.assertEqual(len(B.prix_du_jour(self.catalogue(entree=3.0))), 2)
        self.assertEqual(B.prix_du_jour(self.catalogue(entree=3.0), arbitres=False), [])

        def panne(url):
            raise OSError
        self.assertEqual(len(B.prix_du_jour(panne)), 6)

    def test_tous_les_refus_avant_le_premier_appel(self):
        for plafond in (0, -1, .51, 5):
            with self.assertRaisesRegex(SystemExit, "max-cost"):
                B.ouvrir_payant(self.d, "lecteurs", plafond, "developpement")
        with mock.patch.object(B.CL, "exiger", side_effect=SystemExit("changé")), self.assertRaisesRegex(SystemExit, "changé"):
            B.ouvrir_payant(self.d, "lecteurs", .5, "developpement")
        with mock.patch.object(B.CL, "exiger"), self.assertRaisesRegex(SystemExit, "prix à revoir"):
            B.ouvrir_payant(self.d, "lecteurs", .5, "developpement", self.catalogue(drex=.08))
        with mock.patch.object(B.CL, "exiger"), mock.patch.dict("os.environ", {"CHEAPER_API_KEY": ""}), self.assertRaisesRegex(SystemExit, "CHEAPER_API_KEY manque"):
            B.ouvrir_payant(self.d, "lecteurs", .5, "developpement", self.catalogue())
        self.assertFalse((self.d / B.SORTIE).exists())

    def test_un_seul_lancement_a_la_fois(self):
        f = B.seul_a_lancer(self.d / "x")
        with self.assertRaisesRegex(SystemExit, "en cours"):
            B.seul_a_lancer(self.d / "x")
        f.close()
        B.seul_a_lancer(self.d / "x").close()


class Appels(Base):
    def test_reprise_sans_repayer(self):
        fs, r = fiches(6), S.Reseau()
        entier = B.lire_tout(self.banc(r), ("drex",), fs)
        self.assertEqual(sum(r.envois.values()), 24)
        self.assertEqual(B.lire_tout(self.banc(r), ("drex",), fs), entier)   # tout vient du cache
        self.assertEqual((sum(r.envois.values()), max(r.envois.values())), (24, 1))
        self.assertAlmostEqual(EM.Depenses(self.d / "depenses.jsonl").total("lecteurs"), sum(x["cout"] for x in self.banc().appels.values()), 6)

    def test_panne_puis_reprise(self):
        fs, r = fiches(5), S.Reseau(panne=(7, 13))
        b = self.banc(r)
        lus = B.lire_tout(b, ("jev",), fs)["jev"]
        self.assertEqual(b.neufs, 18)
        self.assertIn(sum(x is None for x in lus.values()), (1, 2))   # appels paralleles : les deux pannes peuvent toucher la meme fiche
        d = EM.Depenses(self.d / "depenses.jsonl")
        inconnus = [x for x in d.lignes.values() if x.get("reel") is None]
        self.assertEqual(len(inconnus), 2)   # facture inconnue : la reserve reste comptee
        lus = B.lire_tout(self.banc(r), ("jev",), fs)["jev"]
        self.assertTrue(all(x["lecture"] for x in lus.values()))
        self.assertEqual((sum(r.envois.values()), max(r.envois.values())), (20, 1))

    def test_plafond_jamais_depasse(self):
        fs, r = fiches(8), S.Reseau()
        b = self.banc(r, plafond=.002)
        lus = B.lire_tout(b, tuple(B.LECTEURS), fs)
        self.assertTrue(b.arret.is_set())
        self.assertLessEqual(EM.Depenses(self.d / "depenses.jsonl").total("lecteurs"), .002)
        self.assertTrue(any(x is None for t in lus.values() for x in t.values()))
        with self.assertRaisesRegex(SystemExit, "incomplète"):
            B.developper(self.banc(), fs, {})

    def test_facture_au_dela_de_la_reserve(self):
        r = S.Reseau()
        vrai = S.reponse_lecteur
        with mock.patch.object(S, "reponse_lecteur", lambda c: {**vrai(c), "billing": {"billed_cost_usd": "0.01"}}):
            b = self.banc(r)
            B.lire_tout(b, ("drex",), fiches(4))
        self.assertTrue(b.arret.is_set())
        self.assertEqual((b.neufs, sum(r.envois.values())), (1, 1))   # la reponse payee est gardee, rien d'autre ne part
        self.assertEqual(B.anomalies_lecteur(None, 1.0)[0][:4], "coût")

    def test_premiere_fiche_illisible(self):
        vrai, r = S.reponse_lecteur, S.Reseau()
        with mock.patch.object(S, "reponse_lecteur", lambda c: {**vrai(c), "answers": vrai(c)["answers"][1:]}):
            lus = B.lire_tout(self.banc(r), ("solon",), fiches(5))
        self.assertEqual((len(lus["solon"]), sum(r.envois.values())), (1, 4))

    def test_arbitrage_redemande_une_fois(self):
        fs, r, vrai = fiches(12), S.Reseau(), S.reponse_arbitre
        lus = B.lire_tout(self.banc(r), ("drex", "pplx"), fs)
        items = B.items_en_litige("drex+pplx", fs, lus)
        vide = {"n": 0}

        def coupe(c):
            vide["n"] += 1
            x = vrai(c)
            return {**x, "choices": [{**x["choices"][0], "finish_reason": "length"}]} if vide["n"] == 1 else x
        with mock.patch.object(S, "reponse_arbitre", coupe):
            x = B.arbitrer(self.banc(r, "arbitres", 1.3), "drex+pplx@terra", fs, lus)
        self.assertFalse(x["incomplet"])
        self.assertTrue(items and all(x["reponses"].values()))
        relu = B.arbitrer(self.banc(), "drex+pplx@terra", fs, lus)   # lecture seule : meme resultat, rien ne manque
        self.assertEqual(relu["reponses"], x["reponses"])


class Commande(Prix):
    """La vraie commande payante, jusqu'a la porte du reseau : seul `urlopen` est remplace."""

    def lancer(self, *arguments):
        envois, catalogue = [], self.catalogue()

        def ouvrir(req, timeout=None):
            if req.data is None:
                corps = catalogue(req.full_url)
            else:
                envois.append((req.full_url, dict(req.header_items()), bytes(req.data)))
                corps = S.reponse_lecteur(json.loads(req.data))
            f = io.BytesIO(json.dumps(corps).encode("utf-8"))
            f.status, f.headers = 200, {}
            return f
        cles = {"CHEAPER_API_KEY": "cle-inventee-ci", "OPENROUTER_API_KEY": "cle-inventee-or"}
        with mock.patch("urllib.request.urlopen", ouvrir), mock.patch.dict("os.environ", cles), mock.patch.object(B.CL, "exiger"), \
                mock.patch.object(B, "fiches_de", lambda racine, jeu: fiches(3)), mock.patch.object(E, "PAUSE", {}):
            code = B.main([*arguments, "--racine", str(self.d)])
        return code, envois

    def test_lecteurs_jusqu_au_reseau(self):
        code, envois = self.lancer("lecteurs", "--max-cost", "0.5")
        self.assertEqual((code, len(envois), len({c for *_, c in envois})), (0, 48, 48))
        self.assertEqual({u for u, *_ in envois}, {DX.URL_CI})
        self.assertEqual({h["Authorization"] for _, h, _ in envois}, {"Bearer cle-inventee-ci"})
        self.assertEqual(self.lancer("lecteurs", "--max-cost", "0.5"), (0, []))   # relancer ne repaie rien
        ecrits = [f for f in (self.d / B.SORTIE).rglob("*") if f.is_file() and f.name != "lancement.lock"]
        self.assertTrue({"appels.jsonl", "depenses.jsonl", "lancements.jsonl"} <= {f.name for f in ecrits})
        for f in ecrits:
            self.assertNotIn("cle-inventee", f.read_text(encoding="utf-8"), f.name)
        self.assertEqual([x.name for x in self.d.iterdir()], ["runs"])   # rien hors du dossier du banc
        self.assertEqual([x.name for x in (self.d / "runs").iterdir()], [B.SORTIE.name])

    def test_sans_plafond_ou_sans_verrou_rien_ne_part(self):
        for arguments in (("lecteurs",), ("arbitres",), ("confirmer", "--max-cost", "0.5"), ("decider",)):
            with mock.patch.object(B.M, "references", return_value=({}, {})), self.assertRaises(SystemExit):
                self.lancer(*arguments)
        self.assertFalse((self.d / B.SORTIE).exists())


class Systemes(Base):
    def setUp(self):
        super().setUp()
        self.fs, self.r = fiches(14), S.Reseau()
        self.lus = B.lire_tout(self.banc(self.r), tuple(B.LECTEURS), self.fs)
        self.b = self.banc(self.r, "arbitres", 1.3)
        self.arb = {n: B.arbitrer(self.b, n, self.fs, self.lus) for n in (B.TEMOIN, "drex+jev@muse")}
        self.s = B.Systemes(self.fs, self.lus, self.arb)

    def test_temoin_identique_a_la_chaine_de_production(self):
        """Memes requetes d'arbitrage qu'en production, au fournisseur et a l'identifiant pres, et meme combinaison."""
        items = B.items_en_litige("drex+pplx", self.fs, self.lus)
        self.assertTrue(items)
        attendu = ARB.requete(B.ARBITRES["terra"], items[:10], "low")
        envoye = next(json.loads(c) for c in self.r.envois if b"arbitrage_q2" in c and b"terra" in c)
        self.assertEqual({k: v for k, v in envoye.items() if k != "provider"}, attendu)
        for f in self.fs:
            l1, l2 = (self.lus[n][f["id"]]["lecture"] for n in ("drex", "pplx"))
            r = self.s.table(B.TEMOIN)[f["id"]]
            if not ARB.litiges(l1, l2, f["uid"]):
                self.assertEqual({k: v for k, v in r.items() if k != DE.K}, L.combiner(l1, l2)["reponses"])
            self.assertEqual(DE.K in r, r["eco_depense"] in DE.CONCERNEES)

    def test_un_lecteur_seul_est_sa_lecture(self):
        for f in self.fs:
            r = self.s.table("solon")[f["id"]]
            self.assertEqual({k: v for k, v in r.items() if k != DE.K}, E.reponses(self.lus["solon"][f["id"]]["lecture"]))

    def test_plan_uniforme_et_plan_compose(self):
        tout = dict.fromkeys(CF.FAMILLES, "drex")
        self.assertIs(self.s.composer(tout), self.s.table("drex"))
        x = self.s.composer({**tout, "sens": "drex+jev@muse"})
        for f in self.fs:
            i, base, autre = f["id"], self.s.table("drex")[f["id"]], self.s.table("drex+jev@muse")[f["id"]]
            for k, q in Q2.QUESTIONS.items():
                if CF.FAMILLE_DE[k] != "sens":
                    self.assertEqual(x[i][k], base[k])
                elif not Q2.ouverte(q, lambda c: self.lus["drex"][i]["lecture"]["conditions"][c] >= E.SEUIL):
                    self.assertIsNone(x[i][k])   # l'ouverture decide seule
                else:
                    self.assertIsNotNone(x[i][k])   # bloc ferme par la source du sens : la moyenne de ses lecteurs repond
                    self.assertIn(x[i][k], {autre[k], B.moyenne_question([self.lus["drex"][i], self.lus["jev"][i]], k)})

    def test_lecture_invalide(self):
        self.lus["jev"][self.fs[0]["id"]]["lecture"] = None
        s = B.Systemes(self.fs, self.lus, self.arb)
        self.assertIsNone(s.table("drex+jev")[self.fs[0]["id"]])
        self.assertIsNone(s.composer({**dict.fromkeys(CF.FAMILLES, "drex"), "sens": "jev"})[self.fs[0]["id"]])

    def test_besoins(self):
        plan = {**dict.fromkeys(CF.FAMILLES, "solon"), "sens": "drex+jev@muse"}
        self.assertEqual(B.besoins([plan]), (("drex", "pplx", "jev", "solon"), ("drex+jev@muse", B.TEMOIN)))
        self.assertEqual(B.besoins([]), (("drex", "pplx"), (B.TEMOIN,)))


class Choix(Base):
    def setUp(self):
        super().setUp()
        for cible, valeur in (("TIRAGES", 60),):
            p = mock.patch.object(M, cible, valeur)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(M.mesurer, "__defaults__", (None, None, None, 60, R.GRAINE))
        p.start()
        self.addCleanup(p.stop)

    def test_banc_entier_du_premier_appel_a_la_decision(self):
        dev, conf, r = [*fiches(20), *fiches(3, M.HORS_TIRAGE, 100)], fiches(12, "confirmation", 200), S.Reseau()
        x = S.derouler({"developpement": dev, "confirmation": conf}, tirage([*dev, *conf]), self.d, r)
        self.assertEqual(max(r.envois.values()), 1)
        self.assertEqual(x["phases"]["lecteurs"]["appels"], 23 * 16)
        self.assertEqual(x["bilan"]["lot_difficile"]["fiches"], 3)
        self.assertFalse(x["bilan"]["lot_difficile"]["decisif"])
        self.assertEqual(len(x["bilan"]["arbitrees"]), 6)
        self.assertLessEqual(len(x["bilan"]["proposes"]), 2)
        for p in x["bilan"]["proposes"].values():   # famille descriptive : elle suit l'ouverture, elle ne choisit rien
            self.assertEqual(p["plan"]["revenus"], p["plan"]["ouverture"])
        self.assertNotIn("revenus", x["bilan"]["choix"])
        self.assertTrue(all(x["phases"][p]["dollars"] <= B.PLAFONDS[p] for p in B.PLAFONDS))
        temoin, (refs, _) = x["bilan"]["temoin"], S.references(dev, tirage(dev))   # A0 de l'essai du dialogue : relu depuis un fichier, memes comptes
        self.assertEqual(M.comptes(refs, json.loads(json.dumps(temoin))), M.comptes(refs, temoin))

    def test_paires_choisies_sans_lot_difficile(self):
        fs = [*fiches(16), *fiches(2, M.HORS_TIRAGE, 100)]
        lus = B.lire_tout(self.banc(S.Reseau()), tuple(B.LECTEURS), fs)
        s, (refs, accord) = B.Systemes(fs, lus, {}), S.references(fs, tirage(fs))
        dev = {i: x for i, x in refs.items() if x["pi"]}
        paires = B.paires_a_arbitrer(dev, s)
        self.assertEqual((len(paires), len(set(paires)), paires[0]), (3, 3, "drex+pplx"))
        self.assertEqual(paires, B.paires_a_arbitrer(dev, s))
        with self.assertRaisesRegex(ValueError, "hors du tirage"):
            B.choisir(refs, accord, s, list(B.SANS_ARBITRE))
        d = B.devis_arbitres(fs, dev, lus)
        self.assertEqual(len(d), 6)
        self.assertTrue(all(x["attendu"] < x["haut"] < x["reserves"] for x in d.values()))

    def test_verrou(self):
        plan = dict.fromkeys(CF.FAMILLES, "drex")
        proposes = {"uniforme": {"plan": plan}, "routé": {"plan": plan}}
        self.assertEqual(set(B.verrou(proposes, ["routé"], {})["systemes"]), {"routé"})
        self.assertEqual(B.verrou(proposes, [], {})["systemes"], {})
        for faux in (["opus"], ["uniforme", "routé", "x"]):
            with self.assertRaises(SystemExit):
                B.verrou(proposes, faux, {})
        with self.assertRaisesRegex(SystemExit, "aucun verrou"):
            B.verifier_verrou(self.d)
        e = {"cloture": "a", "questionnaire": "b", "code": {"x.py": "c"}}
        R.ecrire_json(self.d / B.SORTIE / "verrou.json", {"systemes": {}, "empreintes": e})
        with mock.patch.object(B, "empreintes", return_value=copy.deepcopy(e)):
            self.assertEqual(B.verifier_verrou(self.d)["systemes"], {})
        with mock.patch.object(B, "empreintes", return_value={**e, "code": {"x.py": "autre"}}), self.assertRaisesRegex(SystemExit, "x.py"):
            B.verifier_verrou(self.d)

    def test_decision_sans_candidat(self):
        self.assertIn("témoin reste", B.decision({}, {}, {}, {})["regle"])


class Cloture(TC.Base):
    def setUp(self):
        super().setUp()
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.racine, self.nom = Path(d.name), self.lot["lot"]
        partage = self.racine / R.PARTAGE
        R.ecrire_json(partage / "questionnaire.json", self.q)
        R.ecrire_json(partage / "lots" / f"{self.nom}.json", self.lot)
        R.ecrire_json(partage / "manifeste.json", {"lots": {self.nom: {"empreinte": self.lot["empreinte"]}}})
        retours = self.retours()
        for f in retours["claude"]["fiches"][:1]:   # un desaccord : deux tours
            f["reponses"]["eco_depense"]["reponse"] = "reduit"
        fichiers = {}
        for j, r in retours.items():
            fichiers[j] = self.racine / f"{j}.json"
            R.ecrire_json(fichiers[j], r)
            R.ecrire_json(partage / "sceaux" / f"{self.nom}.{j}.json", {"sha256": R.sha(fichiers[j])})
        CF.ouvrir_lot(self.racine, self.nom, fichiers)
        self.dossier, n = self.racine / CF.DOSSIER / self.nom, 0
        while CF.a_discuter(e := CF.dernier_etat(self.dossier), self.q):
            n += 1
            avis = self.avis(e)
            for j in RR.JUGES:
                R.ecrire_json(self.dossier / f"avis-{j}-{n:02d}.json", avis[j])
            CF.avancer_lot(self.racine, self.nom, {j: self.dossier / f"avis-{j}-{n:02d}.json" for j in RR.JUGES})

    def test_la_reference_se_refait(self):
        self.assertTrue((self.dossier / "reference.json").exists())
        self.assertEqual(CL.rejouer(self.racine, self.nom), [])

    def test_toute_retouche_se_voit(self):
        def modifier(nom, change):
            p = self.dossier / nom
            x = R.lire_json(p)
            change(x)
            R.ecrire_json(p, x)
        i = self.ids[0]
        originaux = {p.name: p.read_bytes() for p in self.dossier.glob("*.json")}
        for nom, change, attendu in (("reference.json", lambda x: x["fiches"][i]["reponses"]["degre"].update(valeur="rupture"), "la référence ne se refait pas"),
                                     ("etat-01.json", lambda x: x["controles"].append("x"), "l'état 1 ne se refait pas"),
                                     ("brut-dot.json", lambda x: x.update(modele="autre"), "retour de dot différent de son sceau")):
            modifier(nom, change)
            self.assertEqual(CL.rejouer(self.racine, self.nom), [attendu])
            (self.dossier / nom).write_bytes(originaux[nom])
        self.assertEqual(CL.rejouer(self.racine, self.nom), [])

    def test_exiger(self):
        x = {"references": {self.nom: R.sha(self.dossier / "reference.json")}, "code": {}, "questionnaire": self.q["empreinte"], "manifeste": R.sha(self.racine / R.PARTAGE / "manifeste.json")}
        self.assertEqual(CL.exiger(self.racine, x), x)
        for faux, motif in (({**x, "references": {self.nom: "0"}}, "référence modifiée"), ({**x, "code": {"essai_q2_2027.py": "0"}}, "code gelé"), ({**x, "questionnaire": "0"}, "questionnaire")):
            with self.assertRaisesRegex(SystemExit, motif):
                CL.exiger(self.racine, faux)

    def test_le_manifeste_versionne_ne_dit_aucune_reponse(self):
        x = R.lire_json(CL.CLOTURE)
        self.assertEqual({j: y["fiches"] for j, y in x["bilan"].items()}, CL.ATTENDUS)
        self.assertEqual(len(x["references"]), 16)
        self.assertTrue(x["confirmation_ouverte_apres_cloture"])
        for f in x["bilan"]["confirmation_scellee"]["familles"].values():
            self.assertEqual(set(f), {"accord_initial", "indeterminees", "peut_decider"})
        self.assertEqual(x["code"], R.lire_json(CL.CLOTURE.with_name("manifeste.json"))["code"])
        # Le banc est scelle sur la grille A15 : avec la grille q3, ces fichiers-la, et eux seuls, ne sont plus ceux du sceau. Son
        # verrou refuse donc de partir d'ici : la confirmation se lance depuis la branche referentiel-q2-v8.
        differents = {f for f, s in x["code"].items() if R.sha(R.ICI / f) != s}
        self.assertLessEqual(differents, GRILLE_Q3, "un fichier du banc a change")
        self.assertIn("questionnaire_q2_2027.py", differents)


if __name__ == "__main__":
    unittest.main()
