"""Recherche des pages /candidats/ et /themes/ : script ajoute seulement si le serveur sait repondre, resultats mis en
forme et echappes, limites a un candidat ou groupes par candidat en lice. Moteur factice, aucun appel."""
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import serveur_constellation_2027 as SC

EXPORT = {"candidates": [{"id": "a", "name": "Ada", "color": "#112233"}, {"id": "b", "name": "Bob <B>"},
                         {"id": "r", "name": "Rémi", "status": "retire"}],
          "themes": [{"id": "sante", "label": "Santé"}],
          "proposals": [{"id": f"m-{c}-{n}", "c": c, "t": "sante", "title": f"Titre <{c}{n}>"}
                        for c, n in (("a", 1), ("a", 2), ("b", 1), ("r", 1))]}


class Faux:
    def disponible(self):
        return True

    def chercher(self, q, garder=None):
        uids = ["m-r-1", "m-b-1", "m-a-2", "m-a-1"]
        return {"resultats": [[u, 0.5] for u in uids if garder is None or u in garder], "faible": False}


class RecherchePagesTests(unittest.TestCase):
    def servir(self, recherche):
        racine = Path(tempfile.mkdtemp())
        (racine / "donnees").mkdir()
        (racine / "donnees" / "donnees_interface_2027.json").write_text(json.dumps(EXPORT), encoding="utf-8")
        srv = SC.Serveur(("127.0.0.1", 0), SC.fabriquer_handler(racine, False, recherche=recherche))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.url = f"http://127.0.0.1:{srv.server_address[1]}"

    def page(self, chemin):
        with urllib.request.urlopen(self.url + chemin) as r:
            return r.read().decode("utf-8")

    def chercher(self, **corps):
        req = urllib.request.Request(self.url + "/api/recherche", json.dumps({"q": "loyers", "pages": True, **corps}).encode(),
                                     {"Content-Type": "application/json", "X-Boussole": "1"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as exc:
            return exc.code, json.load(exc)

    def test_sans_recherche_la_page_reste_sans_script(self):
        self.servir(False)
        page = self.page("/candidats/a")
        self.assertNotIn("pages_recherche", page)
        self.assertEqual(page.count("<script"), 1)  # seulement la reprise du theme clair ou sombre, en tete

    def test_mots_et_lien_carte_conservent_le_perimetre(self):
        self.servir(False)
        page = self.page("/candidats/a/sante")
        self.assertIn('action="/" method="get" role="search"', page)
        self.assertIn('name="recherche"', page)
        self.assertIn('name="candidats" value="a"', page)
        self.assertIn('name="themes" value="sante"', page)
        self.assertIn('href="/#carte?etoile=a:sante"', page)
        theme = self.page("/themes/sante")
        self.assertIn('name="themes" value="sante"', theme)
        self.assertNotIn('name="candidats"', theme)
        self.assertNotIn("pages_recherche", theme)

    def test_script_et_resultats(self):
        self.servir(Faux())
        for chemin in ("/candidats/", "/candidats/a", "/candidats/a/sante", "/themes/", "/themes/sante"):
            self.assertIn('src="/web/constellation/pages_recherche.js"', self.page(chemin))

        code, un = self.chercher(candidat="a")
        self.assertEqual(code, 200)
        self.assertIn('<article data-uid="m-a-2">', un["html"])
        self.assertLess(un["html"].index("m-a-2"), un["html"].index("m-a-1"))  # le plus proche d'abord
        self.assertNotIn("m-b-1", un["html"])
        self.assertIn("Titre &lt;a1&gt;", un["html"])
        self.assertNotIn("<article id=", un["html"])

        code, tous = self.chercher()
        self.assertEqual(code, 200)
        self.assertIn("Bob &lt;B&gt;", tous["html"])
        self.assertNotIn("m-r-1", tous["html"])                               # candidature retiree
        self.assertLess(tous["html"].index("m-b-1"), tous["html"].index("m-a-2"))
        self.assertIn("2 candidats", tous["message"])
        self.assertEqual(self.chercher(candidat="zz")[0], 400)


if __name__ == "__main__":
    unittest.main()
