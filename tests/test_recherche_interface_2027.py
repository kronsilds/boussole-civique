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
