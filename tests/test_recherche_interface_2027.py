"""Recherche « Sens » dans la constellation, avec un export miniature et sans aucun appel réseau."""
import json
import os
import unittest
from pathlib import Path
from urllib.parse import urlsplit

import serveur_constellation_2027 as SC


class RechercheInterfaceTests(unittest.TestCase):
    def test_un_pictogramme_par_theme(self):
        racine = Path(SC.__file__).parent
        page = (racine / "web/constellation_2027.html").read_text(encoding="utf-8")
        for t in json.loads((racine / "donnees/themes_2027.json").read_text(encoding="utf-8"))["themes"]:
            self.assertIn(f'id="pi-{t["id"]}"', page)

    def test_sens_visible_et_utilisable_a_chaque_niveau(self):
        """Perdue deux fois au fil des refontes : dans chaque vue, sur grand écran et sur téléphone, le choix « Sens » est là et cherche."""
        try:
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("Test navigateur facultatif, installer Playwright et Chromium")
        questions = [{"cle": "q", "court": "Loyers", "question": "Que prévoit la mesure ?", "options": {"A": "Encadrer"},
                      "echelle": ["A"], "hors": [], "camps": []}]
        export = {
            "schema": {k: {"label": k, "range": [-100, 100]} for k in ("eco", "soc", "ouverture", "rights_status")},
            "candidates": [{"id": c, "name": n} for c, n in (("a", "Ada"), ("b", "Bob"), ("d", "Dan"))],
            "themes": [{"id": "logement", "label": "Logement"}],
            "sous_themes": [{"id": "loyers", "t": "logement", "label": "Loyers", "page": True, "q": questions}],
            "proposals": [{"id": c, "c": c, "t": "logement", "st": "loyers", "title": "Encadrer les loyers", "rp": ["A"],
                           "v": {"eco": -20, "soc": 10}} for c in ("a", "b", "d")],
        }
        ouverte, demandes = [True], []

        def repondre(route):
            chemin = urlsplit(route.request.url).path
            if chemin == "/" + SC.EXPORT:
                return route.fulfill(json=export)
            if chemin == "/api/contributions":
                return route.fulfill(json={"recherche": ouverte[0]})
            if chemin == "/api/recherche":
                demandes.append(route.request.post_data_json["q"])
                return route.fulfill(json={"resultats": [["a", 0.6]], "faible": False})
            fichier, mime = SC.FICHIERS[SC.PAGE if chemin == "/" else chemin]
            route.fulfill(path=Path(SC.__file__).parent / fichier, content_type=mime)

        niveaux = ("affichage=sujet", "affichage=sujet&themes=logement", "affichage=sujet&sujet=loyers", "affichage=sujet&sujet=loyers&proposition=a",
                   "affichage=rangees&x=eco", "affichage=rangees&x=eco&sujet=loyers", "affichage=carte&x=eco&y=soc",
                   "affichage=carte&x=eco&y=soc&proposition=a", "vue=liste")
        with sync_playwright() as pw:
            executable = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
            if not executable and not Path(pw.chromium.executable_path).is_file():
                self.skipTest("Chromium absent, installer le navigateur Playwright ou définir PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
            navigateur = pw.chromium.launch(executable_path=executable)
            for largeur in (1440, 730, 390):
                page = navigateur.new_page(reduced_motion="reduce", viewport={"width": largeur, "height": 844})
                page.set_default_timeout(5000)
                page.route("**/*", repondre)
                for niveau in niveaux:
                    with self.subTest(largeur=largeur, niveau=niveau):
                        demandes.clear()
                        page.goto("about:blank")
                        page.goto("http://atlas.test/#carte?" + niveau)
                        page.locator("#searchCount").filter(has_text="proposition").first.wait_for(state="attached")
                        if largeur < 1000:  # sur une colonne, un bouton de la barre ouvre la recherche, sans passer par « Filtres »
                            page.locator("#chercherBtn").click()
                            expect(page.locator("#search")).to_be_focused()
                        page.locator("#modeSens").click()
                        page.locator("#search").fill("logement")
                        page.locator("#search").press("Enter")
                        expect(page.locator("#searchCount")).to_contain_text("proche du sujet", timeout=5000)
                        self.assertEqual(demandes, ["logement"])
                page.close()
            # l'accueil de la première visite la propose aussi ; un serveur qui ne sait pas répondre ne la montre pas
            page = navigateur.new_page(reduced_motion="reduce")
            page.route("**/*", repondre)
            page.goto("http://atlas.test/#carte?affichage=sujet")
            expect(page.locator("#modeSens")).to_be_visible(timeout=5000)
            page.evaluate("ouvrirAccueil('chercher')")
            expect(page.locator(".accueil-recherche").get_by_role("button", name="Sens")).to_be_visible(timeout=5000)
            ouverte[0] = False
            page.goto("about:blank")
            page.goto("http://atlas.test/#carte?affichage=sujet")
            expect(page.locator("#modeSens")).to_be_hidden(timeout=5000)
            navigateur.close()

    def test_le_serveur_dit_pourquoi_la_recherche_est_fermee(self):
        import tempfile
        import recherche_semantique_2027 as RC
        with tempfile.TemporaryDirectory() as d:
            moteur = RC.EnLigne(Path(d))
            self.assertIn("index absent", moteur.manque())
            self.assertFalse(moteur.disponible())

    def test_resultats_masques_et_recherche_vide(self):
        try:
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("Test navigateur facultatif, installer Playwright et Chromium")

        export = {
            "schema": {k: {"label": k, "range": [-100, 100]} for k in ("eco", "soc", "ouverture", "rights_status")},
            "candidates": [{"id": "a", "name": "Ada"}, {"id": "r", "name": "Rémi", "status": "retire"}],
            "themes": [{"id": "logement", "label": "Logement"}, {"id": "retraites", "label": "Retraites"}],
            "proposals": [{"id": c, "c": c, "t": "logement", "title": "Encadrer les loyers", "v": {"eco": -20}}
                          for c in ("a", "r")],
        }
        demandes = []

        def repondre(route):
            chemin = urlsplit(route.request.url).path
            if chemin == "/" + SC.EXPORT:
                return route.fulfill(json=export)
            if chemin == "/api/contributions":
                return route.fulfill(json={"recherche": True})
            if chemin == "/api/recherche":
                q = route.request.post_data_json["q"]
                demandes.append(q)
                resultats = {"logement": [["a", 0.6], ["r", 0.5]],
                             "climat": [["a", 0.35], ["r", 0.22]]}.get(q, [])
                # L'API arrondit les scores après avoir calculé le signal de proximité.
                return route.fulfill(json={"resultats": resultats, "faible": q != "logement"})
            fichier, mime = SC.FICHIERS[SC.PAGE if chemin == "/" else chemin]
            route.fulfill(path=Path(SC.__file__).parent / fichier, content_type=mime)

        with sync_playwright() as pw:
            executable = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
            if not executable and not Path(pw.chromium.executable_path).is_file():
                self.skipTest("Chromium absent, installer le navigateur Playwright ou définir PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
            navigateur = pw.chromium.launch(executable_path=executable)
            page = navigateur.new_page(reduced_motion="reduce")
            page.route("**/*", repondre)
            lien = "http://atlas.test/#carte?affichage=sujet&recherche=logement&sens=1"
            page.goto(lien)
            compteur = page.locator("#searchCount")
            expect(compteur).to_have_text("2 propositions proches du sujet · 1 affichée")
            expect(page.locator("#reponsesView button[data-id]")).to_have_count(1)

            page.goto(lien + "&themes=retraites")
            expect(compteur).to_contain_text("2 propositions masquées")
            expect(page.locator("#reponsesView h2")).to_contain_text("Résultats masqués")
            compteur.get_by_role("button", name="Tout afficher, retraits compris").click()
            expect(compteur).to_have_text("2 propositions proches du sujet")
            expect(page.locator("#reponsesView button[data-id]")).to_have_count(2)
            self.assertEqual(demandes, ["logement"])

            climat = lien.replace("logement", "climat")
            page.goto(climat)
            note = "Le lien avec votre recherche peut être indirect."
            expect(compteur).to_have_text("2 propositions trouvées · 1 affichée · " + note)
            page.goto(climat + "&themes=retraites")
            expect(compteur).to_contain_text("2 propositions masquées")
            expect(compteur).not_to_contain_text(note)
            compteur.get_by_role("button", name="Tout afficher, retraits compris").click()
            expect(compteur).to_have_text("2 propositions trouvées · " + note)
            self.assertEqual(demandes, ["logement", "climat"])

            page.locator("#search").fill("sans correspondance")
            page.locator("#search").press("Enter")
            expect(compteur).to_have_text("Aucune proposition assez proche de ce sujet.")
            expect(compteur.get_by_role("button")).to_have_count(0)
            expect(page.locator("#reponsesView h2")).to_contain_text("Aucun résultat")
            navigateur.close()
