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
    def servir(self, recherche, export=EXPORT):
        racine = Path(tempfile.mkdtemp())
        (racine / "donnees").mkdir()
        (racine / "donnees" / "donnees_interface_2027.json").write_text(json.dumps(export), encoding="utf-8")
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

    def test_mots_dedoublonnes_en_tete_et_repli_sur_panne(self):
        moteur = Faux()
        self.servir(moteur)
        code, resultat = self.chercher(q="titre a1", candidat="a")
        self.assertEqual(code, 200)
        self.assertTrue(resultat["elargie"])
        self.assertLess(resultat["html"].index("m-a-1"), resultat["html"].index("m-a-2"))
        self.assertEqual(resultat["html"].count('data-uid="m-a-1"'), 1)
        self.assertNotIn("m-b-1", resultat["html"])

        def panne(q, garder):
            raise SC.RC.Indisponible("interne")

        moteur.chercher = panne
        code, resultat = self.chercher(q="titre a1", candidat="a")
        self.assertEqual(code, 200)
        self.assertIn("m-a-1", resultat["html"])
        self.assertNotIn("m-a-2", resultat["html"])
        self.assertIn("indisponible", resultat["message"])
        self.assertNotIn("interne", resultat["message"])

    def test_perimetre_du_theme_et_du_sujet(self):
        export = {**EXPORT, "themes": EXPORT["themes"] + [{"id": "autre"}],
                  "sous_themes": [{"id": "hopital", "t": "sante", "label": "Hôpital", "page": True}],
                  "proposals": [{**p, "t": "autre", "st": "hopital"} if p["id"] == "m-a-1" else p for p in EXPORT["proposals"]]}
        self.servir(Faux(), export)
        code, resultat = self.chercher(q="titre a1", candidat="a", theme="sante")
        self.assertEqual(code, 200)
        self.assertIn("m-a-2", resultat["html"])
        self.assertNotIn("m-a-1", resultat["html"])
        code, resultat = self.chercher(q="loyer", sujet="hopital")
        self.assertEqual(code, 200)
        self.assertIn("m-a-1", resultat["html"])
        self.assertNotIn("m-a-2", resultat["html"])
        self.assertEqual(self.chercher(theme="inconnu")[0], 400)

    def test_un_mot_frequent_reste_local(self):
        moteur = Faux()
        moteur.chercher = lambda *args: self.fail("appel au moteur")
        export = {**EXPORT, "proposals": [{"id": f"m-a-{i}", "c": "a", "t": "sante", "title": "Hôpital"} for i in range(5)]}
        self.servir(moteur, export)
        code, resultat = self.chercher(q="hopital")
        self.assertEqual(code, 200)
        self.assertIn("m-a-0", resultat["html"])
        self.assertFalse(resultat["elargie"])

    def test_resume_et_citation_sur_une_page(self):
        p = {**EXPORT["proposals"][0], "desc": "En bref <a>.", "quote": "Extrait exact."}
        html = SC.PC.fiche(SC.PC.Corpus(EXPORT), p)
        self.assertLess(html.index("En bref &lt;a&gt;."), html.index("Lire la citation"))
        self.assertIn("Extrait exact.</blockquote></details>", html)
        self.assertEqual(SC.PC.fiche(SC.PC.Corpus(EXPORT), {**p, "desc": p["quote"]}).count("Extrait exact."), 1)

    def test_fiches_sans_poids_propre(self):
        """Une reprise se lit et se trouve sous la fiche qui la porte ; un texte sans mesure reste sur la page du candidat."""
        roles = {"m-a-2": {"ro": "reprise", "rv": "m-a-3"}, "m-a-3": {"ro": "incluse", "rv": "m-a-1"},
                 "m-a-4": {"ro": "sans_mesure", "t": None}, "m-a-5": {"ro": "a_classer", "t": None}}
        export = {**EXPORT, "proposals": [{**p, **roles.get(p["id"], {})} for p in EXPORT["proposals"] + [
            {"id": f"m-a-{n}", "c": "a", "t": "sante", "title": f"Fiche {n}", "quote": f"citation {n}"} for n in (3, 4, 5)]]}
        corpus = SC.PC.Corpus(export)
        self.assertEqual([p["id"] for p in corpus.rattachees["m-a-1"]], ["m-a-2", "m-a-3"])
        self.assertEqual(corpus.total("a"), 1)
        html = SC.PC.pages(export)["/candidats/a"]
        for n in range(1, 6):
            self.assertEqual(html.count(f'id="m-a-{n}"'), 1, n)
        self.assertLess(html.index('id="m-a-1"'), html.index('id="m-a-2"'))
        self.assertIn('id="sans-mesure"', html)
        self.assertIn('id="a-classer"', html)
        trouve = {"resultats": [["m-a-2", .6], ["m-a-1", .5], ["m-a-4", .4]], "faible": False}
        resultats = SC.resultats_html(corpus, trouve, "a")
        self.assertEqual(sum(str(v).count("<article") for v in resultats.values()), 1)

    def test_une_adresse_sans_page_mene_a_la_plus_proche(self):
        export = {**EXPORT, "themes": EXPORT["themes"] + [{"id": "culture", "label": "Culture"}],
                  "sous_themes": [{"id": "hopital", "t": "sante", "label": "Hôpital", "page": True}],
                  "proposals": [{**p, "st": "hopital"} for p in EXPORT["proposals"]]}
        corpus = SC.PC.Corpus(export)
        for chemin, vers in (("/candidats/a/culture", "/candidats/a"), ("/themes/culture/hopital", "/themes/sante/hopital"),
                             ("/themes/sante/ancien-sujet", "/themes/sante"), ("/candidats/a/sante", None),
                             ("/candidats/a/inconnu", None), ("/candidats/zoe/culture", None), ("/themes/culture/ancien", None)):
            with self.subTest(chemin):
                self.assertEqual(corpus.redirection(chemin), vers)

    def test_proximite_faible_avec_et_sans_resultat(self):
        corpus = SC.PC.Corpus(EXPORT)
        note = "Le lien avec votre recherche peut être indirect."
        trouve = {"resultats": [["m-a-1", 0.31]], "faible": True}
        self.assertEqual(SC.resultats_html(corpus, trouve, "a")["message"], "1 proposition trouvée · " + note)
        self.assertEqual(SC.resultats_html(corpus, trouve, "")["message"],
                         "Résultats pour 1 candidat · 3 propositions au plus par candidat · " + note)
        trouve["resultats"] = []
        self.assertEqual(SC.resultats_html(corpus, trouve, "a")["message"], "Aucune proposition assez proche de ce sujet.")


if __name__ == "__main__":
    unittest.main()
