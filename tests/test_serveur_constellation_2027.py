import ast
import gzip
import http.client
import json
import re
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import serveur_constellation_2027 as SC


class ServeurConstellationTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        (self.dir / "web").mkdir()
        (self.dir / "donnees").mkdir()
        (self.dir / "web" / "constellation_2027.html").write_text("<title>Constellation</title>", encoding="utf-8")
        (self.dir / "donnees" / "donnees_interface_2027.json").write_text('{"proposals": []}', encoding="utf-8")
        (self.dir / "donnees" / "base_2027.json").write_text("{}", encoding="utf-8")
        (self.dir / ".env").write_text("SECRET=1", encoding="utf-8")
        self.srv = SC.Serveur(("127.0.0.1", 0), SC.fabriquer_handler(self.dir))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def get(self, chemin):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1])
        c.request("GET", chemin)
        r = c.getresponse()
        out = (r.status, r.getheader("Location"), r.read())
        c.close()
        return out

    def test_donnees_de_l_extension_seulement_si_elles_suivent_l_export(self):
        import hashlib
        adresse, dossier = "/extension/donnees/1/manifeste.json", self.dir / SC.DOSSIER_EXTENSION / "1"
        self.assertEqual(self.get(adresse)[0], 404)   # rien par defaut
        dossier.mkdir(parents=True)
        lot = gzip.compress(b'{"schema": 1}')
        export = (self.dir / SC.EXPORT).read_bytes()
        dit = {"sha256": hashlib.sha256(lot).hexdigest(), "instantane": hashlib.sha256(export).hexdigest()}
        (dossier / "lot.json.gz").write_bytes(lot)
        (dossier / "manifeste.json").write_text(json.dumps(dit), encoding="utf-8")
        status, entetes, corps = self.reponse(adresse, {})
        self.assertEqual((status, json.loads(corps), entetes["Access-Control-Allow-Origin"]), (200, dit, "*"))
        status, entetes, corps = self.reponse("/extension/donnees/1/lot.json.gz", {"Accept-Encoding": "gzip"})
        self.assertEqual((status, corps, entetes["Content-Type"], entetes.get("Content-Encoding")), (200, lot, "application/gzip", None))   # les octets de l'empreinte, tels quels
        self.assertEqual(self.reponse("/extension/donnees/1/lot.json.gz", {"If-None-Match": entetes["ETag"]})[0], 304)
        for ailleurs in ("/extension/donnees/2/manifeste.json", "/extension/donnees/1/autre.json", "/extension/donnees/1/../../base_2027.json", "/extension/donnees/"):
            self.assertEqual(self.get(ailleurs)[0], 404, ailleurs)
        (dossier / "lot.json.gz").write_bytes(lot + b"x")   # un envoi a moitie fait : ni l'un ni l'autre
        self.assertEqual(self.get(adresse)[0], 404)
        (dossier / "lot.json.gz").write_bytes(lot)
        self.assertEqual(self.get(adresse)[0], 200)
        (self.dir / SC.EXPORT).write_text('{"proposals": [], "neuf": 1}', encoding="utf-8")   # l'Atlas a change, pas elles
        self.assertEqual(self.get(adresse)[0], 404)

    def test_burst_of_visitors_is_served(self):
        self.assertGreaterEqual(SC.Serveur.request_queue_size, 64)
        with ThreadPoolExecutor(max_workers=60) as pool:
            codes = list(pool.map(lambda _: self.get(SC.PAGE)[0], range(120)))
        self.assertEqual(codes, [200] * 120)

    def test_presse_et_telechargements_limites_aux_ressources_publiques(self):
        dossier = self.dir / "diffusion-atlas"
        (dossier / "presse").mkdir(parents=True)
        (dossier / "presse.html").write_bytes(b"presse")
        (dossier / "presse/atlas-2027.csv").write_bytes(b"candidat;theme")
        (dossier / "presse/atlas.mp4").write_bytes(b"video")
        (dossier / "presse/brouillon.md").write_bytes(b"prive")
        self.assertEqual(self.get("/presse/")[:2], (301, "/presse"))
        self.assertEqual(self.reponse("/presse", {})[1]["Content-Security-Policy"], SC.CSP + "; media-src 'self'")
        self.assertEqual(self.get("/presse/brouillon.md")[0], 404)
        status, h, corps = self.reponse("/presse/atlas-2027.csv", {"Accept-Encoding": "gzip"})
        self.assertEqual((status, gzip.decompress(corps)), (200, b"candidat;theme"))
        self.assertEqual(h["Content-Disposition"], 'attachment; filename="atlas-2027.csv"')
        self.assertEqual(h["X-Robots-Tag"], "noindex")
        self.assertEqual(self.reponse("/presse/atlas.mp4", {"Accept-Encoding": "gzip"})[2], b"video")

    def test_video_lue_par_tranches(self):
        """Safari ne lit une vidéo que si le serveur répond aux demandes partielles ; elle se lit dans la page, sans « attachment »."""
        dossier = self.dir / "diffusion-atlas/presse"
        dossier.mkdir(parents=True)
        (dossier / "atlas.mp4").write_bytes(b"0123456789")
        (dossier / "atlas-2027.csv").write_bytes(b"candidat;theme")
        status, h, corps = self.reponse("/presse/atlas.mp4", {})
        self.assertEqual((status, corps, h["Accept-Ranges"]), (200, b"0123456789", "bytes"))
        self.assertNotIn("Content-Disposition", h)
        for demande, attendu, intervalle in (("bytes=0-1", b"01", "0-1"), ("bytes=4-", b"456789", "4-9"), ("bytes=-3", b"789", "7-9"),
                                             ("bytes=8-99", b"89", "8-9"), ("bytes=-99", b"0123456789", "0-9")):
            status, p, corps = self.reponse("/presse/atlas.mp4", {"Range": demande})
            self.assertEqual((status, corps, p["Content-Range"], p["Content-Length"]),
                             (206, attendu, f"bytes {intervalle}/10", str(len(attendu))), demande)
        for demande in ("bytes=5-2", "bytes=-", "bytes=0-1,4-5", "octets=0-1", "bytes=a-b"):   # rien à comprendre : tout est envoyé
            self.assertEqual(self.reponse("/presse/atlas.mp4", {"Range": demande})[::2], (200, b"0123456789"), demande)
        for demande in ("bytes=10-", "bytes=-0"):
            status, p, corps = self.reponse("/presse/atlas.mp4", {"Range": demande})
            self.assertEqual((status, corps, p["Content-Range"]), (416, b"", "bytes */10"), demande)
        # la vidéo a changé entre deux tranches : on repart du fichier entier, jamais d'un mélange des deux
        self.assertEqual(self.reponse("/presse/atlas.mp4", {"Range": "bytes=2-3", "If-Range": h["ETag"]})[0], 206)
        self.assertEqual(self.reponse("/presse/atlas.mp4", {"Range": "bytes=2-3", "If-Range": '"ancienne"'})[0], 200)
        self.assertEqual(self.reponse("/presse/atlas-2027.csv", {"Range": "bytes=0-1"})[::2], (200, b"candidat;theme"))

    def test_sharing_image_is_served_uncompressed(self):
        (self.dir / "web" / "partage_2027.png").write_bytes(b"\x89PNG-image")
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1])
        c.request("GET", "/web/partage_2027.png", headers={"Accept-Encoding": "gzip"})
        r = c.getresponse()
        self.assertEqual((r.status, r.getheader("Content-Type"), r.getheader("Content-Encoding"), r.read()),
                         (200, "image/png", None, b"\x89PNG-image"))
        c.close()

    def test_candidate_pages_link_the_same_topic_elsewhere(self):
        export = {"candidates": [{"id": "a", "name": "Ada"}, {"id": "b", "name": "Bob <B>"}],
                  "themes": [{"id": "sante", "label": "Santé"}],
                  "proposals": [{"id": "m-a-1", "c": "a", "t": "sante", "title": "Un", "px": ["m-b-1", "absent"]},
                                {"id": "m-b-1", "c": "b", "t": "sante", "title": "Deux <x>"}]}
        (self.dir / "donnees" / "donnees_interface_2027.json").write_text(json.dumps(export), encoding="utf-8")
        corps = self.get("/candidats/a/sante")[2].decode("utf-8")
        self.assertIn('<span>Bob &lt;B&gt;</span><a href="/candidats/b/sante#m-b-1">Deux &lt;x&gt;</a>', corps)
        self.assertIn('<article id="m-a-1">', corps)
        self.assertNotIn("<details>", self.get("/candidats/b/sante")[2].decode("utf-8"))  # sans voisin : rien

    def test_candidate_list_shows_every_declared_candidate(self):
        export = {"candidates": [{"id": "a", "name": "Ada", "last_name": "Ada"}],
                  "themes": [{"id": "sante", "label": "Santé"}],
                  "proposals": [{"id": "m-a-1", "c": "a", "t": "sante", "title": "Un"}],
                  "declares": [
                      {"id": "a", "name": "Ada", "last_name": "Ada", "programme": "https://a.test/"},
                      {"name": "Zoé <Z>", "last_name": "Zed", "programme": "https://z.test/", "ancien": "2022"},
                      {"name": "Max Rien", "last_name": "Rien", "programme": None, "verifie_le": "2026-12-14",
                       "source": "javascript:alert(1)"},
                      {"name": "Kim Parti", "last_name": "Parti", "programme": None,
                       "retrait": {"date": "2026-12-03", "source_url": "https://k.test/"}}]}
        (self.dir / "donnees" / "donnees_interface_2027.json").write_text(json.dumps(export), encoding="utf-8")
        corps = self.get("/candidats/")[2].decode("utf-8")
        self.assertEqual(corps.count("<b>Ada</b>"), 1)  # deja dans la grille : pas repete
        repere, reste = corps.split("Aucun programme trouvé (1)")
        self.assertIn("Programme repéré, pas encore lu (1)", repere)
        self.assertIn('<b>Zoé &lt;Z&gt;</b>', repere)
        self.assertIn('<a href="https://z.test/" rel="noopener noreferrer">Programme de 2022</a>', repere)
        self.assertIn("14 décembre 2026", reste)
        self.assertLess(reste.index("Max Rien"), reste.index("Candidatures retirées"))
        self.assertIn("Candidature retirée le 3 décembre 2026", reste.split("Candidatures retirées")[1])
        self.assertNotIn("javascript:", corps)
        self.assertEqual(self.get("/candidats/Max")[0], 404)  # pas de page propre

    def test_accueil_html_et_listes_structurees_suivent_les_pages_publiees(self):
        modele = Path(SC.__file__).parent / SC.PAGE.lstrip("/")
        fichier = self.dir / SC.PAGE.lstrip("/")
        fichier.write_bytes(modele.read_bytes())
        donnees = self.dir / SC.EXPORT
        export = {"meta": {"genere_le": "2026-12-18T12:00:00Z"},
                  "candidates": [{"id": "z", "name": "Zoé </script>"}, {"id": "b", "name": "B", "status": "retire"},
                                 {"id": "a", "name": "Ada"}, {"id": "vide", "name": "Sans texte"}],
                  "themes": [{"id": "energie", "label": "Énergie"}],
                  "sous_themes": [{"id": "nucleaire", "t": "energie", "label": "Nucléaire", "page": True}],
                  "proposals": [{"id": f"m-{c}", "c": c, "t": "energie", "st": "nucleaire", "title": "Titre"}
                                for c in ("a", "z", "b")]}
        donnees.write_text(json.dumps(export), encoding="utf-8")
        status, entetes, brut = self.reponse("/", {})
        self.assertEqual(status, 200)
        texte = brut.decode()
        self.assertIn("3 propositions", texte)
        self.assertIn("Zoé &lt;/script&gt;", texte)
        self.assertNotIn("/candidats/vide", texte)
        self.assertNotIn("/themes/retraites/age-depart", texte)
        schema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', texte, re.S)[1])
        collection = next(x for x in schema["@graph"] if x["@type"] == "CollectionPage")
        self.assertEqual(collection["dateModified"], "2026-12-18")
        listes = collection["mainEntity"]
        self.assertEqual([[x["name"] for x in l["itemListElement"]] for l in listes],
                         [["Quel avenir pour le nucléaire ?"], ["Ada", "Zoé </script>"], ["B"]])
        for liste in listes:
            for item in liste["itemListElement"]:
                chemin = item["url"].removeprefix("https://atlasdesprogrammes.fr")
                self.assertIn(f'href="{chemin}"', texte)
                self.assertEqual(self.get(chemin)[0], 200)
        # Le sujet passe sous le seuil lors de la relecture.
        export["sous_themes"][0]["page"] = False
        donnees.write_text(json.dumps(export), encoding="utf-8")
        status, _, brut = self.reponse("/", {"If-None-Match": entetes["ETag"]})
        self.assertEqual(status, 200)
        self.assertNotIn(b"/themes/energie/nucleaire", brut)
        fichier.write_text("<title>Autre version</title>", encoding="utf-8")
        self.assertEqual(self.get("/")[2], b"<title>Autre version</title>")

    def test_candidate_pages_are_built_from_the_export(self):
        export = {"candidates": [{"id": "a", "name": "Ada <Test>", "last_name": "Test"}],
                  "themes": [{"id": "sante", "label": "Santé"}],
                  "proposals": [{"id": "m-1", "c": "a", "t": "sante", "title": "Titre", "quote": "<script>x</script>",
                                 "url": "javascript:alert(1)"}]}
        (self.dir / "donnees" / "donnees_interface_2027.json").write_text(json.dumps(export), encoding="utf-8")
        self.assertEqual(self.get("/candidats")[:2], (301, "/candidats/"))
        self.assertEqual(self.get("/themes")[:2], (301, "/themes/"))
        theme = self.get("/themes/sante")
        self.assertEqual(theme[0], 200)
        self.assertIn(b'href="/candidats/a/sante"', theme[2])
        self.assertEqual(self.get("/themes/inconnu")[0], 404)
        self.assertEqual(self.get("/themes/")[0], 200)
        self.assertIn(b'href="/candidats/a"', self.get("/candidats/")[2])
        for chemin in ("/candidats/a", "/candidats/a/sante"):
            code, _, corps = self.get(chemin)
            self.assertEqual(code, 200)
            self.assertIn(b"&lt;script&gt;x&lt;/script&gt;", corps)
            self.assertIn(b"Ada &lt;Test&gt;", corps)
            self.assertNotIn(b"<script>x", corps)
            self.assertEqual(corps.count(b"<script"), 1)  # seulement la reprise du theme clair ou sombre, en tete
            self.assertNotIn(b"javascript:", corps)
            self.assertIn(b'<div class="haut">', corps)  # le nom du candidat reste en haut
            self.assertIn(b'aria-label="Pages du site"', corps)  # le bandeau du site, comme sur la carte
        for chemin in ("/candidats/b", "/candidats/a/logement", "/candidats/../.env", "/candidats/a/"):
            with self.subTest(chemin):
                self.assertEqual(self.get(chemin)[0], 404)

    def test_confidentialite_de_l_extension_sans_script_externe_ni_plan_du_site(self):
        status, h, corps = self.reponse(SC.PC.CONFIDENTIALITE, {})
        page = corps.decode("utf-8")
        self.assertEqual((status, h["Content-Security-Policy"]), (200, SC.CSP))
        self.assertIn("n’envoie rien de ce que vous lisez", page)
        self.assertNotRegex(page, r"<script[^>]+src=|atlas-mesure")
        self.assertIn('content="noindex"', page)
        self.assertNotIn(SC.PC.CONFIDENTIALITE, SC.PC.chemins(json.loads((self.dir / SC.EXPORT).read_text(encoding="utf-8"))))
        self.assertEqual(self.get("/extension")[0], 404)

    def test_only_page_and_export_are_served(self):
        self.assertEqual(self.get("/")[0], 200)  # la page est servie a son adresse canonique
        self.assertEqual(self.get("/")[2], self.get(SC.PAGE)[2])
        self.assertEqual(self.get("/index.html")[:2], (301, "/"))
        self.assertEqual(self.get("/donnees/donnees_interface_2027.json")[2], b'{"proposals": []}')
        for chemin in ("/.env", "/donnees/base_2027.json", "/donnees/", "/web/", "/logs/", "/web/../.env",
                       "/%2e%2e/.env", "/web/constellation_2027.html/../../.env", "/boussole_2027.py"):
            with self.subTest(chemin):
                status, _, corps = self.get(chemin)
                self.assertEqual(status, 404)
                self.assertNotIn(b"SECRET", corps)

    def test_stylesheets_and_scripts_of_the_page_are_served(self):
        page = (Path(SC.__file__).parent / "web/constellation_2027.html").read_text(encoding="utf-8")
        appeles = re.findall(r'(?:src|href)="/(web/constellation/[^"]+)"', page)
        self.assertEqual(appeles, list(SC.ANNEXES))  # la page et la liste du serveur, meme ordre
        self.assertEqual(sorted(f.name for f in (Path(SC.__file__).parent / "web/constellation").iterdir()),
                         sorted(Path(f).name for f in SC.ANNEXES + SC.ANNEXES_PAGES))
        (self.dir / "web/constellation").mkdir()
        (self.dir / "web/constellation/etat.js").write_text("const a = 1;", encoding="utf-8")
        status, h, corps = self.reponse("/web/constellation/etat.js", {})
        self.assertEqual((status, h["Content-Type"], corps), (200, "text/javascript; charset=utf-8", b"const a = 1;"))
        self.assertEqual(self.get("/web/constellation/autre.js")[0], 404)

    def test_robots_and_sitemap_are_served_when_packaged(self):
        self.assertEqual(self.get("/robots.txt")[0], 404)
        (self.dir / "web" / "robots.txt").write_text("User-agent: *", encoding="utf-8")
        (self.dir / "web" / "sitemap.xml").write_text("<urlset/>", encoding="utf-8")
        self.assertEqual(self.get("/robots.txt")[::2], (200, b"User-agent: *"))
        _, h, corps = self.reponse("/sitemap.xml", {})
        self.assertEqual((h["Content-Type"], corps), ("application/xml; charset=utf-8", b"<urlset/>"))

    def reponse(self, chemin, entetes):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1])
        c.request("GET", chemin, headers=entetes)
        r = c.getresponse()
        out = (r.status, dict(r.getheaders()), r.read())
        c.close()
        return out

    def test_compression_and_revalidation(self):
        chemin = "/donnees/donnees_interface_2027.json"
        status, h, corps = self.reponse(chemin, {"Accept-Encoding": "br, gzip"})
        self.assertEqual((status, h["Content-Encoding"], h["Vary"]), (200, "gzip", "Accept-Encoding"))
        self.assertEqual(gzip.decompress(corps), b'{"proposals": []}')
        status, h2, corps = self.reponse(chemin, {"Accept-Encoding": "gzip", "If-None-Match": h["ETag"]})
        self.assertEqual((status, corps), (304, b""))
        status, h3, corps = self.reponse(chemin, {"Accept-Encoding": "gzip;q=0"})
        self.assertEqual((status, corps), (200, b'{"proposals": []}'))
        self.assertNotIn("Content-Encoding", h3)
        self.assertNotEqual(h3["ETag"], h["ETag"])

    def test_changed_file_is_published_again(self):
        chemin = "/donnees/donnees_interface_2027.json"
        etag = self.reponse(chemin, {})[1]["ETag"]
        (self.dir / "donnees" / "donnees_interface_2027.json").write_text('{"proposals": [1, 2]}', encoding="utf-8")
        status, _, corps = self.reponse(chemin, {"If-None-Match": etag})
        self.assertEqual((status, corps), (200, b'{"proposals": [1, 2]}'))

    def test_security_headers(self):
        for chemin in (SC.PAGE, "/"):
            _, h, _ = self.reponse(chemin, {})
            self.assertIn("frame-ancestors 'none'", h["Content-Security-Policy"])
        self.assertEqual(h["Server"].split()[0], "Boussole")
        self.assertNotIn("Python", h["Server"])


class AdresseClientTests(unittest.TestCase):
    def test_forwarded_address_is_trusted_only_behind_local_proxy(self):
        self.assertEqual(SC.adresse_client("127.0.0.1", "203.0.113.9", True), "203.0.113.9")
        self.assertEqual(SC.adresse_client("127.0.0.1", "1.1.1.1, 203.0.113.9", True), "203.0.113.9")  # valeur du proxy
        self.assertEqual(SC.adresse_client("127.0.0.1", "203.0.113.9", False), "127.0.0.1")
        self.assertEqual(SC.adresse_client("198.51.100.7", "203.0.113.9", True), "198.51.100.7")  # pas le proxy local
        self.assertEqual(SC.adresse_client("127.0.0.1", "n'importe quoi", True), "127.0.0.1")
        self.assertEqual(SC.adresse_client("127.0.0.1", None, True), "127.0.0.1")

    def test_ipv6_is_grouped_by_network(self):
        a = SC.adresse_client("127.0.0.1", "2001:db8:1:2:aaaa::1", True)
        self.assertEqual(a, SC.adresse_client("127.0.0.1", "2001:db8:1:2:bbbb::2", True))
        self.assertNotEqual(a, SC.adresse_client("127.0.0.1", "2001:db8:1:3::1", True))
        self.assertEqual(SC.adresse_client("127.0.0.1", "::ffff:203.0.113.9", True), "203.0.113.9")


class ModulesEnLigneTests(unittest.TestCase):
    def test_online_server_needs_no_pipeline_module(self):
        racine = Path(SC.__file__).parent
        for nom, permis in (("serveur_constellation_2027.py", {"contributions_2027", "relecture_site_2027", "pages_candidats_2027", "recherche_semantique_2027",
                                                               "mesure_2027", "programmes_site_2027"}),
                            ("relecture_site_2027.py", {"contributions_2027"}), ("contributions_2027.py", set()),
                            ("pages_candidats_2027.py", set()), ("mesure_2027.py", set()), ("programmes_site_2027.py", {"pages_candidats_2027"})):
            arbre = ast.parse((racine / nom).read_text(encoding="utf-8"))
            modules = {a.name for n in arbre.body if isinstance(n, ast.Import) for a in n.names}
            modules |= {n.module for n in arbre.body if isinstance(n, ast.ImportFrom)}
            self.assertEqual({m for m in modules if m.endswith("_2027")}, permis, nom)


if __name__ == "__main__":
    unittest.main()
