"""Mesure d'audience dans un vrai navigateur, sur un vrai serveur et une copie temporaire du site, toutes les requêtes interceptées.

Ce que ces tests prouvent : la page n'envoie que des compteurs de la liste fermée, au seul serveur du site, sans référent ni
cookie, sans adresse ni texte ni identifiant de candidat, de thème, de sujet ou de proposition ; chaque geste compte une fois,
et un changement fait par le code (lien, vue prête) ne compte pas ; rien ne part sans --mesure, avec Do Not Track ou Global
Privacy Control, après un refus, depuis un navigateur piloté ou sur un autre hôte ; la page reste utilisable.
Navigateur : Chromium de Playwright, ou celui de PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH ; sans lui, les tests sont sautés."""
import json
import os
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import urlsplit

import mesure_2027 as MS
import serveur_constellation_2027 as SC
from test_fiche_interface_2027 import EXPORT

RACINE = Path(SC.__file__).resolve().parent
# Rien de ce qui désigne un choix politique, un texte tapé ou une adresse ne doit se trouver dans un envoi de mesure.
INTERDITS = ["Ada", "Alpha", "Bob", "Bravo", "Dan", "Delta", "Eve", "Echo", "mixte", "ailleurs", "indeterminee", "autre-aspect",
             "non-lue", "relue", "securite", "Sécurité", "mineurs", "Justice", "excuse", "retraite", "exemple", "http", "127.0.0.1",
             "linkedin.com", "google", "#", "?", "=", "/", "candidats=", "masques\"", "atlas.test"]


class MoteurFactice:
    """Recherche par le sens sans index ni appel payant : rend toujours la même proposition."""
    def disponible(self):
        return True

    def manque(self):
        return ""

    def chercher(self, q, garder=None):
        return {"resultats": [["mixte", 0.9]], "faible": False}


class MesureNavigateurTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("Test navigateur facultatif, installer Playwright et Chromium")
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        executable = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
        if not executable and not Path(pw.chromium.executable_path).is_file():
            raise unittest.SkipTest("Chromium absent, installer le navigateur Playwright ou définir PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
        cls.navigateur = pw.chromium.launch(executable_path=executable)
        cls.addClassCleanup(cls.navigateur.close)
        cls.site = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.site, True)
        shutil.copytree(RACINE / "web/constellation", cls.site / "web/constellation")
        shutil.copyfile(RACINE / "web/constellation_2027.html", cls.site / "web/constellation_2027.html")
        (cls.site / "donnees").mkdir()
        (cls.site / SC.EXPORT).write_text(json.dumps(EXPORT), encoding="utf-8")

    def setUp(self):
        self.erreurs, self.requetes = [], []

    def tearDown(self):
        self.assertEqual(self.erreurs, [])

    # ---------- serveur et navigateur ----------
    def serveur(self, mesure=MS.Reglage(hotes=("127.0.0.1",), automates=True, intervalle=3600)):
        dossier = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, dossier, True)
        shutil.copytree(self.site, dossier, dirs_exist_ok=True)
        handler = SC.fabriquer_handler(dossier, contributions=False, recherche=MoteurFactice(), mesure=mesure)
        srv = SC.Serveur(("127.0.0.1", 0), handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.dossier, self.handler = dossier, handler
        self.base = f"http://127.0.0.1:{srv.server_address[1]}"
        return self.base

    def page(self, init="", **options):
        contexte = self.navigateur.new_context(reduced_motion="reduce", viewport=options.pop("viewport", {"width": 1440, "height": 1000}),
                                               **options)
        self.addCleanup(contexte.close)
        if init:
            contexte.add_init_script(init)
        # Rien ne sort de la machine : toute adresse hors du serveur de test est coupée (le lien vers un document source compris).
        contexte.route("**/*", lambda r: r.continue_() if r.request.url.startswith(self.base) else r.abort())
        page = contexte.new_page()
        page.on("pageerror", lambda e: self.erreurs.append(e.stack or str(e)))
        page.on("request", lambda r: self.requetes.append(r))
        return page

    @staticmethod
    def garder_les_liens_sortants(page):
        """Un lien vers un document source s'ouvrirait (onglet ou même page) : le test garde la page, après le comptage."""
        page.evaluate("document.addEventListener('click', e => { if (e.target.closest('a[href^=\"http\"]')) e.preventDefault(); })")

    def ouvrir(self, page, chemin="/", referent=None):
        page.goto(self.base + chemin, referer=referent)
        page.wait_for_function("() => typeof D !== 'undefined' && D && D.proposals")
        return page

    def envoyer(self, page):
        """Vide la file de la page (comme à sa fermeture), puis les totaux du serveur sur le disque."""
        avant = len(self.envois())
        page.evaluate("mesureEnvoyer()")
        if page.evaluate("MESURE.actif"):
            page.wait_for_timeout(300)
        page.wait_for_load_state("networkidle")
        self.handler.compteur.vider()
        return self.envois()[avant:]

    def envois(self):
        return [r for r in self.requetes if urlsplit(r.url).path == "/api/mesure"]

    def totaux(self):
        f = self.dossier / MS.FICHIER
        if not f.exists():
            return {}
        jours = json.loads(f.read_text(encoding="utf-8"))["jours"]
        somme = {}
        for t in jours.values():
            for cle, n in t.items():
                somme[cle] = somme.get(cle, 0) + n
        return somme

    def verifier_reseau(self):
        """Aucune requête hors du site ; les envois de mesure sont des compteurs de la liste fermée, sans référent ni cookie."""
        for r in self.requetes:
            self.assertTrue(r.url.startswith(self.base), r.url)
            if r.method == "POST":
                self.assertIn(urlsplit(r.url).path, ("/api/mesure", "/api/recherche"))
        for r in self.envois():
            self.assertEqual(r.url, self.base + "/api/mesure")  # ni requête ni fragment
            entetes = {k.lower(): v for k, v in r.all_headers().items()}
            self.assertNotIn("referer", entetes)
            self.assertNotIn("cookie", entetes)
            corps = r.post_data
            for mot in INTERDITS:
                self.assertNotIn(mot, corps, f"{mot!r} dans un envoi de mesure")
            lu = json.loads(corps)
            self.assertEqual(set(lu), {"v", "a", "e"})
            self.assertIn(lu["a"], MS.APPAREILS)
            self.assertTrue(set(lu["e"]) <= MS.CLES, lu["e"])
            self.assertTrue(all(type(n) is int and 0 < n <= MS.MAX_PAR_CLE for n in lu["e"].values()))

    # ---------- les tests ----------
    def test_parcours_compte_chaque_geste_une_fois_sans_rien_reveler(self):
        self.serveur()
        page = self.ouvrir(self.page(), "/", referent="https://www.linkedin.com/feed/update/urn:li:activity:123/")
        page.locator('#accueil button.porte[data-porte="carte"]').click()
        sujet = page.locator('#niveauChoix button[data-vue="sujet"]')
        sujet.click(); sujet.click()                                   # le second clic ne change rien
        page.locator('#niveauChoix button[data-vue="carte"]').click()
        page.locator("#viewToggle").click()                            # liste
        page.locator("#tabProps").click()                              # onglet des propositions : un tri
        page.locator("#search").click()
        page.keyboard.type("ex", delay=30)  # deux lettres, recherche locale uniquement
        page.locator("#search").press("Enter")
        page.wait_for_timeout(1700)
        page.locator("#table tbody tr", has_text="Fin de l’excuse").first.click()
        fiche = page.locator("#detail")
        fiche.locator(".fiche-titre").wait_for()
        fiche.locator(".fiche-citation summary").click()
        fiche.locator("button.contexte").first.click()                 # passage complet
        self.garder_les_liens_sortants(page)
        fiche.locator(".fiche-source a").first.click()                 # document source
        page.locator("#search").fill("")
        page.locator("#masked").click(); page.locator("#masked").click()
        page.locator("#candsBtn").click()
        puces = page.locator("#legend .chip")
        puces.nth(0).click(); puces.nth(1).click()                     # deux candidats : une comparaison
        page.keyboard.press("Escape")
        page.locator("#vuesBtn").click()
        page.locator("#vuesPanneau .vues-ligne > button[type=button]").click()   # « Copier »
        page.locator("#vuesPanneau button.vue-choix", has_text="Vue d’ensemble").click()  # vue prête : la carte, déjà comptée
        page.goto(self.base + "/#coulisses")                           # adresse tapée : pas un geste dans la page
        lien = page.locator('a[data-page="methode"]').first
        if not lien.is_visible():
            page.locator(".nav-plus").click()                          # menu « Plus » sur un écran étroit
        lien.click()
        page.locator("#page-methode a.page-retour").click()
        page.keyboard.press("?")                                       # aide
        page.keyboard.press("Escape")
        page.locator("#search").fill("retraite à 60 ans")
        page.locator("#search").press("Enter")                         # par le sens : le texte part à /api/recherche, pas à la mesure
        page.wait_for_function("() => !SENS_ATTENTE")
        envois = self.envoyer(page)
        self.assertTrue(envois)
        self.verifier_reseau()
        t = {k.removesuffix(".ordinateur"): n for k, n in self.totaux().items()}
        attendu = {"vue.accueil": 1, "provenance.linkedin": 1, "accueil.carte": 1, "affichage.sujet": 1, "affichage.carte": 1,
                   "affichage.liste": 1,
                   "recherche.mots": 1, "recherche.sens": 1, "source.passage": 1, "source.document": 1, "noms_masques.active": 1,
                   "noms_masques.desactive": 1, "filtre.candidats": 1, "filtre.comparaison": 1, "partage.lien": 1,
                   "outil.vue_prete": 1, "rubrique.methode": 1, "outil.aide": 1}
        for cle, n in attendu.items():
            self.assertEqual(t.get(cle), n, f"{cle} : {t}")
        self.assertGreaterEqual(t.get("fiche.proposition", 0), 1)
        self.assertGreaterEqual(t.get("filtre.tri", 0), 1)
        self.assertNotIn("rubrique.coulisses", t)                      # arrivée par l'adresse, sans geste
        self.assertNotIn("vue.vue_precise", t)                         # même page : un seul chargement compté par goto
        self.assertTrue(all(k.endswith(".ordinateur") for k in self.totaux()))
        # Recherche par le sens : son texte part bien au moteur (fonction annoncée), jamais à la mesure.
        self.assertTrue(any(urlsplit(r.url).path == "/api/recherche" and "retraite" in (r.post_data or "") for r in self.requetes))

    def test_meme_fiche_et_rendus_repetes_ne_comptent_qu_une_fois(self):
        self.serveur()
        page = self.ouvrir(self.page(), "/#carte?vue=liste&onglet=propositions")
        ligne = page.locator("#table tbody tr", has_text="Fin de l’excuse").first
        ligne.click()
        page.locator("#detail .fiche-titre").wait_for()
        for _ in range(3):
            page.locator("#themeToggle").click()                       # redessine tout, la fiche reste la même
        page.set_viewport_size({"width": 1300, "height": 900})
        page.wait_for_timeout(200)
        self.envoyer(page)
        self.verifier_reseau()
        t = self.totaux()
        self.assertEqual(t.get("fiche.proposition.ordinateur"), 1, t)
        self.assertEqual(t.get("vue.vue_precise.ordinateur"), 1, t)     # lien avec réglages : une vue précise, sans dire laquelle
        self.assertFalse([k for k in t if k.startswith(("filtre.", "affichage."))], t)

    def test_rien_ne_part_sans_l_option_mesure(self):
        self.serveur(mesure=None)
        page = self.ouvrir(self.page(), "/")
        self.assertEqual(page.locator('meta[name="atlas-mesure"]').count(), 0)
        page.locator('#accueil button.porte[data-porte="carte"]').click()
        page.locator('#niveauChoix button[data-vue="sujet"]').click()
        page.locator('#niveauChoix button[data-vue="carte"]').click()
        page.locator("#viewToggle").click()
        page.locator("#search").fill("excuse")
        page.wait_for_timeout(1500)
        self.assertEqual(page.evaluate("[MESURE.ouverte, MESURE.actif, MESURE.raison]"), [False, False, "fermee"])
        page.evaluate("mesureEnvoyer()")
        page.goto(self.base + "/#mentions")
        texte = page.locator("#page-mentions").inner_text()
        self.assertIn("ne mesure pas l’audience", texte)
        self.assertEqual(page.locator("#mesureRefus").count(), 0)
        self.assertEqual(self.envois(), [])
        self.assertFalse((self.dossier / MS.FICHIER).exists())
        self.verifier_reseau()

    def test_ne_pas_suivre_dnt_et_gpc(self):
        self.serveur()
        for init, nom in (("Object.defineProperty(Navigator.prototype, 'doNotTrack', {get: () => '1'})", "DNT"),
                          ("Object.defineProperty(Navigator.prototype, 'globalPrivacyControl', {get: () => true})", "GPC")):
            with self.subTest(nom):
                page = self.ouvrir(self.page(init), "/#carte?affichage=sujet")
                page.locator('#niveauChoix button[data-vue="carte"]').click()
                page.locator("#viewToggle").click()
                page.evaluate("mesureEnvoyer()")
                self.assertEqual(page.evaluate("MESURE.raison"), "nepassuivre")
                page.goto(self.base + "/#mesure-audience")
                self.assertIn("demande à ne pas être suivi", page.locator("#mesureEtat").inner_text())
                self.assertTrue(page.locator("#mesureRefus").is_hidden())
        self.assertEqual(self.envois(), [])
        self.verifier_reseau()

    def test_refus_garde_dans_le_navigateur_puis_retour(self):
        self.serveur()
        page = self.ouvrir(self.page(), "/#mesure-audience")
        bouton = page.locator("#mesureRefus")
        self.assertEqual(bouton.inner_text(), "Ne pas compter mes visites")
        bouton.click()                                                 # le chargement en file est oublié
        self.assertEqual(page.evaluate("localStorage.getItem('atlas-mesure')"), "refus")
        self.assertIn("ne compte rien", page.locator("#mesureEtat").inner_text())
        page.goto(self.base + "/#carte?affichage=sujet")
        page.wait_for_function("() => typeof D !== 'undefined' && D && D.proposals")
        page.reload()
        page.wait_for_function("() => typeof D !== 'undefined' && D && D.proposals")
        page.locator('#niveauChoix button[data-vue="carte"]').click()
        page.evaluate("mesureEnvoyer()")
        page.wait_for_timeout(200)
        self.assertEqual(self.envois(), [])
        page.goto(self.base + "/#mesure-audience")
        page.locator("#mesureRefus").click()                           # revenir : seuls les gestes suivants comptent
        self.assertIsNone(page.evaluate("localStorage.getItem('atlas-mesure')"))
        page.locator("#page-mentions a.page-retour").click()
        page.locator('#niveauChoix button[data-vue="rangees"]').click()
        self.envoyer(page)
        self.verifier_reseau()
        self.assertEqual(self.totaux(), {"affichage.rangees.ordinateur": 1})

    def test_navigateur_pilote_et_autre_hote_exclus(self):
        for reglage, raison in ((MS.Reglage(hotes=("127.0.0.1",), intervalle=3600), "automate"),
                                (MS.Reglage(automates=True, intervalle=3600), "hote")):
            with self.subTest(raison):
                self.requetes = []
                self.serveur(reglage)
                page = self.ouvrir(self.page(), "/#carte?affichage=sujet")
                self.assertTrue(page.evaluate("navigator.webdriver"))
                page.locator('#niveauChoix button[data-vue="carte"]').click()
                page.evaluate("mesureEnvoyer()")
                self.assertEqual(page.evaluate("MESURE.raison"), raison)
                self.assertEqual(self.envois(), [])
                self.verifier_reseau()

    def test_telephone_et_provenances(self):
        self.serveur()
        page = self.ouvrir(self.page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True),
                           "/#carte?affichage=sujet", referent="https://www.google.fr/")
        familles = page.evaluate("""() => Object.fromEntries(["www.google.fr", "gemini.google.com", "l.facebook.com", "lnkd.in", "t.co",
            "www.lemonde.fr", "actu.fr", "bsky.app", "www.wikipedia.org", "", location.hostname].map(h => [h, mesureFamilleHote(h)]))""")
        self.assertEqual(familles, {"www.google.fr": "moteur", "gemini.google.com": "assistant", "l.facebook.com": "facebook",
                                    "lnkd.in": "linkedin", "t.co": "x", "www.lemonde.fr": "presse", "actu.fr": "presse",
                                    "bsky.app": "autre_reseau", "www.wikipedia.org": "autre", "": "direct", "127.0.0.1": "interne"})
        self.envoyer(page)
        self.verifier_reseau()
        self.assertEqual(self.totaux(), {"vue.vue_precise.mobile": 1, "provenance.moteur.mobile": 1})

    def test_pages_fixes(self):
        self.serveur()
        page = self.page()
        page.goto(self.base + "/candidats/a", referer="https://www.qwant.com/")
        page.wait_for_function("() => typeof mesureEnvoyer === 'function'")
        self.garder_les_liens_sortants(page)
        page.locator("article .source a").first.click()
        page.locator("details:has(form.chercher) > summary").first.click()
        page.locator("form.chercher #chercher").fill("retraite")
        page.locator("form.chercher #chercher").press("Enter")
        page.locator(".resultats article").first.wait_for()
        page.locator("form.chercher #chercher").fill("document")
        page.locator("form.chercher #chercher").press("Enter")
        page.locator(".resultats article").nth(1).wait_for()
        self.envoyer(page)
        self.verifier_reseau()
        self.assertEqual(self.totaux(), {"vue.candidat.ordinateur": 1, "provenance.moteur.ordinateur": 1, "source.document.ordinateur": 1,
                                         "recherche.sens.ordinateur": 1, "recherche.mots.ordinateur": 1})


if __name__ == "__main__":
    unittest.main()
