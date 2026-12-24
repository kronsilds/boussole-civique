"""Mesure d'audience : liste fermee, totaux par jour sans donnee brute, conservation, et route du serveur fermee par defaut.

Ce que ces tests protegent : rien d'autre qu'un compteur de la liste fermee ne peut entrer (ni identifiant de candidat, de theme,
de sujet ou de proposition, ni texte, ni adresse) ; le fichier ecrit ne contient que des jours et des totaux ; la page et le
serveur ne comptent rien tant que --mesure n'est pas donne ; DNT et GPC ne comptent pas."""
import http.client
import json
import re
import tempfile
import threading
import time
import unittest
from datetime import date, timedelta
from pathlib import Path

import mesure_2027 as MS
import paquet_constellation_2027 as PQ
import rapport_mesure_2027 as RM
import serveur_constellation_2027 as SC

RACINE = Path(__file__).resolve().parent.parent
BON = {"v": 1, "a": "mobile", "e": {"vue.accueil": 1, "provenance.moteur": 1, "fiche.proposition": 2}}
MIDI = 1_798_113_600.0  # 2026-12-24 12:00 UTC


class Horloge:
    def __init__(self, t=MIDI):
        self.t = t

    def __call__(self):
        return self.t


class ListeFermeeTests(unittest.TestCase):
    def test_envoi_conforme_accepte(self):
        self.assertEqual(MS.valider(BON), ("mobile", {"vue.accueil": 1, "provenance.moteur": 1, "fiche.proposition": 2}))

    def test_tout_ce_qui_sort_de_la_liste_est_refuse(self):
        mauvais = [
            None, [], "texte", {}, {**BON, "url": "https://atlasdesprogrammes.fr/#carte?proposition=m-ada-0001"},
            {**BON, "v": 2}, {**BON, "a": "iphone"}, {**BON, "e": {}}, {**BON, "e": []},
            {**BON, "e": {"fiche.m-ada-0001": 1}}, {**BON, "e": {"vue./candidats/ada": 1}}, {**BON, "e": {"recherche.retraites": 1}},
            {**BON, "e": {"filtre.candidats=ada": 1}}, {**BON, "e": {"provenance.https://www.linkedin.com/feed": 1}},
            {**BON, "e": {"vue.accueil": True}}, {**BON, "e": {"vue.accueil": 0}}, {**BON, "e": {"vue.accueil": -1}},
            {**BON, "e": {"vue.accueil": 1.0}}, {**BON, "e": {"vue.accueil": "1"}}, {**BON, "e": {"vue.accueil": MS.MAX_PAR_CLE + 1}},
            {**BON, "e": {c: 20 for c in sorted(MS.CLES)[:6]}},  # 120 > MAX_PAR_ENVOI
            {**BON, "e": {c: 1 for c in sorted(MS.CLES)[:MS.MAX_CLES + 1]}},
        ]
        for corps in mauvais:
            with self.subTest(corps=corps), self.assertRaises(ValueError):
                MS.valider(corps)

    def test_valeurs_de_la_liste_sont_des_categories_sans_identifiant(self):
        for evenement, valeurs in MS.EVENEMENTS.items():
            for v in (evenement, *valeurs):
                self.assertRegex(v, r"^[a-z][a-z_]{0,20}$")
        self.assertLessEqual(len(MS.CLES) * len(MS.APPAREILS), 400)  # faible cardinalite, totaux bornes en memoire

    def test_liste_du_navigateur_identique_a_celle_du_serveur(self):
        js = (RACINE / "web/constellation/mesure.js").read_text(encoding="utf-8")
        bloc = re.search(r"const MESURE_EVENEMENTS = (\{.*?\n\});", js, re.S).group(1)
        lu = json.loads(re.sub(r"^(\s*)(\w+):", r'\1"\2":', re.sub(r",\s*\n\}", "\n}", bloc), flags=re.M))
        self.assertEqual({k: tuple(v) for k, v in lu.items()}, MS.EVENEMENTS)


class CompteurTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.h = Horloge()
        self.c = MS.Compteur(self.dir, intervalle=60, horloge=self.h)
        self.fichier = self.dir / MS.FICHIER

    def test_le_fil_ecrit_sans_nouvel_envoi(self):
        c = MS.Compteur(self.dir, intervalle=0.05)
        c.ajouter(BON)
        fil = c.demarrer()
        for _ in range(100):
            if self.fichier.exists():
                break
            time.sleep(0.02)
        c.arreter()
        fil.join(1)
        self.assertFalse(fil.is_alive())
        self.assertEqual(sum(next(iter(json.loads(self.fichier.read_text(encoding="utf-8"))["jours"].values())).values()),
                         sum(BON["e"].values()))

    def test_totaux_par_jour_ecrits_apres_l_intervalle_sans_rien_de_l_envoi(self):
        self.c.ajouter(BON)
        self.assertFalse(self.fichier.exists())  # pas encore ecrit : seulement des totaux en memoire
        self.h.t += 61
        self.c.ajouter({"v": 1, "a": "mobile", "e": {"vue.accueil": 1}})
        data = json.loads(self.fichier.read_text(encoding="utf-8"))
        j = MS.jour(MIDI)
        self.assertEqual(data["jours"], {j: {"vue.accueil.mobile": 2, "provenance.moteur.mobile": 1, "fiche.proposition.mobile": 2}})
        self.assertEqual(set(data), {"version", "fuseau", "conservation_jours", "jours"})
        self.assertEqual(self.c.memoire, {})

    def test_jours_separes_et_conservation_de_13_mois(self):
        vieux = (date.fromisoformat(MS.jour(MIDI)) - timedelta(days=MS.CONSERVATION_JOURS + 1)).isoformat()
        garde = (date.fromisoformat(MS.jour(MIDI)) - timedelta(days=MS.CONSERVATION_JOURS - 1)).isoformat()
        MS.ecrire(self.fichier, {**MS.vide(), "jours": {vieux: {"vue.accueil.mobile": 5}, garde: {"vue.accueil.mobile": 3}}})
        self.c.ajouter(BON)
        self.h.t += 86400  # lendemain
        self.c.ajouter({"v": 1, "a": "ordinateur", "e": {"affichage.sujet": 1}})
        self.c.vider()
        jours = json.loads(self.fichier.read_text(encoding="utf-8"))["jours"]
        self.assertNotIn(vieux, jours)
        self.assertEqual(jours[garde], {"vue.accueil.mobile": 3})
        self.assertEqual(jours[MS.jour(MIDI + 86400)], {"affichage.sujet.ordinateur": 1})
        self.assertEqual(jours[MS.jour(MIDI)]["vue.accueil.mobile"], 1)

    def test_fichier_illisible_n_est_pas_ecrase(self):
        self.fichier.parent.mkdir(parents=True)
        self.fichier.write_text("{abime", encoding="utf-8")
        self.c.ajouter(BON)
        with self.assertLogs(level="ERROR") as journal:
            self.c.vider()
        self.assertEqual(self.fichier.read_text(encoding="utf-8"), "{abime")
        self.assertNotIn("mobile", " ".join(journal.output))  # le diagnostic ne dit rien de l'envoi
        self.assertEqual(sum(self.c.memoire.values()), 4)    # garde en memoire pour la prochaine ecriture

    def test_envoi_refuse_ne_laisse_rien(self):
        with self.assertRaises(ValueError):
            self.c.ajouter({**BON, "e": {"vue.accueil": 1, "fiche.m-ada-0001": 1}})
        self.assertEqual(self.c.memoire, {})


class NoticeTests(unittest.TestCase):
    def test_une_seule_version_de_la_notice_est_servie(self):
        page = (RACINE / "web/constellation_2027.html").read_text(encoding="utf-8")
        sans, avec = MS.notice(page, False), MS.notice(page, True)
        # assertTrue / assertFalse : en cas d'echec, ne pas imprimer toute la page dans la console
        self.assertEqual(sans.count("ne mesure pas l’audience"), 2)
        self.assertFalse("mesureRefus" in sans or 'data-mesure="avec"' in sans)
        self.assertFalse("ne mesure pas l’audience" in avec or 'data-mesure="sans"' in avec)
        self.assertTrue('id="mesureRefus"' in avec and 'data-mesure="avec" hidden' not in avec)
        for mot in ("Do Not Track", "Global Privacy Control", "13 mois", "sans identifiant", "ni vendus ni transmis"):
            self.assertTrue(mot in avec, mot)

    def test_balise_d_activation(self):
        self.assertEqual(MS.meta(["Atlasdesprogrammes.fr", "<x>", "127.0.0.1"]),
                         '<meta name="atlas-mesure" content="hotes=127.0.0.1,atlasdesprogrammes.fr">')


class ServeurMesureTests(unittest.TestCase):
    PAGE = ('<html><head><title>Atlas</title><link rel="canonical" href="https://atlasdesprogrammes.fr/"></head><body>'
            '<p><span data-mesure="sans">Ne mesure pas l’audience.</span><span data-mesure="avec" hidden>Compte.</span></p>'
            '<!-- liens-accueil --></body></html>')
    EXPORT = {"candidates": [{"id": "a", "name": "Ada"}], "themes": [{"id": "sante", "label": "Santé"}],
              "proposals": [{"id": "m-a-1", "c": "a", "t": "sante", "title": "Un"}]}

    def demarrer(self, mesure):
        self.dir = Path(tempfile.mkdtemp())
        (self.dir / "web").mkdir()
        (self.dir / "donnees").mkdir()
        (self.dir / "web/constellation_2027.html").write_text(self.PAGE, encoding="utf-8")
        (self.dir / SC.EXPORT).write_text(json.dumps(self.EXPORT), encoding="utf-8")
        (self.dir / "web/constellation").mkdir()
        (self.dir / "web/constellation/mesure.js").write_bytes((RACINE / "web/constellation/mesure.js").read_bytes())
        self.srv = SC.Serveur(("127.0.0.1", 0), SC.fabriquer_handler(self.dir, recherche=False, mesure=mesure))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def requete(self, methode, chemin, corps=None, entetes=None):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1])
        donnees = json.dumps(corps).encode() if corps is not None else None
        h = {"Content-Type": "application/json", "X-Boussole": "1", **(entetes or {})} if methode == "POST" else {}
        c.request(methode, chemin, body=donnees, headers=h)
        r = c.getresponse()
        out = r.status, r.read().decode("utf-8", "replace")
        c.close()
        return out

    def totaux(self):
        self.srv.RequestHandlerClass.compteur.vider()
        f = self.dir / MS.FICHIER
        return json.loads(f.read_text(encoding="utf-8"))["jours"] if f.exists() else {}

    def test_fermee_par_defaut(self):
        self.demarrer(None)
        self.assertEqual(self.requete("POST", "/api/mesure", BON)[0], 404)
        page = self.requete("GET", "/")[1]
        self.assertNotIn("atlas-mesure", page)
        self.assertIn("Ne mesure pas", page)
        self.assertNotIn("Compte.", page)
        candidat = self.requete("GET", "/candidats/a")[1]
        self.assertNotIn("atlas-mesure", candidat)
        self.assertNotIn("mesure.js", candidat)
        self.assertEqual(self.requete("GET", "/web/constellation/mesure.js")[0], 200)  # chargee, mais inerte sans la balise
        self.assertFalse((self.dir / MS.FICHIER).exists())

    def test_ouverte_compte_la_liste_fermee_seulement(self):
        self.demarrer(MS.Reglage(intervalle=3600))
        page = self.requete("GET", "/")[1]
        self.assertIn('<meta name="atlas-mesure" content="hotes=atlasdesprogrammes.fr">', page)
        self.assertNotIn("Ne mesure pas", page)
        self.assertIn("Compte.", page)
        candidat = self.requete("GET", "/candidats/a")[1]
        self.assertIn('content="hotes=atlasdesprogrammes.fr"', candidat)
        self.assertIn('<script src="/web/constellation/mesure.js" defer></script>', candidat)
        self.assertEqual(self.requete("POST", "/api/mesure", BON), (204, ""))
        self.assertEqual(self.requete("POST", "/api/mesure", {**BON, "e": {"fiche.m-a-1": 1}})[0], 400)
        self.assertEqual(self.requete("POST", "/api/mesure", BON, {"X-Boussole": "0"})[0], 403)   # pas depuis un autre site
        self.assertEqual(self.requete("POST", "/api/mesure", BON, {"DNT": "1"})[0], 204)          # accepte, pas compte
        self.assertEqual(self.requete("POST", "/api/mesure", BON, {"Sec-GPC": "1"})[0], 204)
        totaux = self.totaux()
        self.assertEqual(list(totaux.values()), [{"vue.accueil.mobile": 1, "provenance.moteur.mobile": 1, "fiche.proposition.mobile": 2}])
        brut = (self.dir / MS.FICHIER).read_text(encoding="utf-8")
        for interdit in ("127.0.0.1", "m-a-1", "Ada", "http", "atlasdesprogrammes"):
            self.assertNotIn(interdit, brut)

    def test_debit_limite_par_adresse(self):
        self.demarrer(MS.Reglage(intervalle=3600))
        codes = [self.requete("POST", "/api/mesure", {"v": 1, "a": "mobile", "e": {"vue.accueil": 1}})[0] for _ in range(62)]
        self.assertEqual(codes.count(204), 60)
        self.assertEqual(codes[-1], 429)
        self.assertEqual(sum(next(iter(self.totaux().values())).values()), 60)

    def test_hotes_supplementaires_et_automates_annonces_a_la_page(self):
        self.demarrer(MS.Reglage(hotes=("127.0.0.1",), automates=True))
        self.assertIn('content="hotes=127.0.0.1,atlasdesprogrammes.fr;automates=1"', self.requete("GET", "/")[1])


class TableauDeBordTests(unittest.TestCase):
    def test_nombres_exacts(self):
        self.assertEqual([RM.montrer(n, " ") for n in (0, 1, 4, 15, 1234)], ["0", "1", "4", "15", "1 234"])

    def test_page_nombres_exacts_theme_et_mode_integre(self):
        j = MS.jour(MIDI)
        data = {**MS.vide(), "jours": {j: {"vue.accueil.mobile": 3, "vue.candidat.ordinateur": 1237, "fiche.proposition.mobile": 47,
                                            "provenance.linkedin.tablette": 2}}}
        html = RM.page(data, 7, RM.datetime(2026, 12, 24, 10, 0))
        for exact in ("1\u202f240", ">47<", ">2<"):
            self.assertIn(exact, html)
        self.assertIn("<h1>", html)
        self.assertNotIn("data-theme", html.split("<head>")[0])
        self.assertNotIn("FICTIVES", html)
        self.assertIn("FICTIVES", RM.page(RM.demo(), 28, RM.datetime(2026, 12, 24, 10, 0)))
        integre = RM.page(data, 7, RM.datetime(2026, 12, 24, 10, 0), "dark", True)
        self.assertIn('<html lang="fr" data-theme="dark" class="integre">', integre)
        self.assertNotIn("<h1>", integre)
        self.assertNotIn('data-theme="x"', RM.page(data, 7, RM.datetime(2026, 12, 24, 10, 0), 'x"><script>', True))

    def test_libelles_pour_toute_la_liste(self):
        self.assertEqual({e: set(v[1]) for e, v in RM.SECTIONS.items()}, {e: set(v) for e, v in MS.EVENEMENTS.items()})


class OubliDesAdressesTests(unittest.TestCase):
    def test_adresse_oubliee_apres_la_fenetre_de_la_mesure(self):
        from unittest import mock
        d = SC.Contributions(Path(tempfile.mkdtemp()))
        with mock.patch.object(SC.time, "monotonic", return_value=1000.0):
            d.nettoye = 1000.0
            d.limiter("mesure", "192.0.2.1")
            d.limiter("signalement", "192.0.2.9")       # fenetre d'un jour : gardee
        with mock.patch.object(SC.time, "monotonic", return_value=1000.0 + 3600 + 601):
            d.limiter("mesure", "192.0.2.2")
        self.assertEqual(set(d.depots), {("mesure", "192.0.2.2"), ("signalement", "192.0.2.9")})


class PaquetTests(unittest.TestCase):
    def test_module_publie_et_exige_par_l_installateur(self):
        self.assertIn("mesure_2027.py", PQ.FICHIERS)
        self.assertIn("web/constellation/mesure.js", SC.ANNEXES)
        installateur = (RACINE / "deploiement/installer_paquet.sh").read_text(encoding="utf-8")
        self.assertIn("mesure_2027.py", re.search(r'ESSENTIELS="([^"]*)"', installateur).group(1).split())
        service = (RACINE / "deploiement/boussole-constellation.service").read_text(encoding="utf-8")
        self.assertNotIn("--mesure", service)  # rien n'est ouvert en ligne sans decision
        self.assertIn("donnees/mesure_2027.json)", installateur)  # un paquet ne remplace jamais les totaux du VPS


if __name__ == "__main__":
    unittest.main()
