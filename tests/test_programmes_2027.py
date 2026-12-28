"""Programmes annotes : la place d'une citation est exacte ou n'est pas dite, la page archivee est inerte, et rien ne sort de ce PC.

Aucun reseau, aucun appel. Les tests qui lisent un PDF demandent pdfplumber, pypdfium2 et Pillow, facultatifs."""
import hashlib
import http.client
import importlib.util
import json
import re
import shutil
import socket
import tempfile
import threading
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

import paquet_constellation_2027 as PQ
import programmes_2027 as PR
import programmes_site_2027 as PG
import programmes_exemple as X
import serveur_constellation_2027 as SC

OUTILS = all(importlib.util.find_spec(m) for m in ("pdfplumber", "pypdfium2", "PIL"))


class Balises(HTMLParser):
    def __init__(self, texte):
        super().__init__()
        self.vues, self.attributs = set(), []
        self.feed(texte)

    def handle_starttag(self, tag, attrs):
        self.vues.add(tag)
        self.attributs += [(tag, k, v or "") for k, v in attrs]


@unittest.skipUnless(OUTILS, "pdfplumber, pypdfium2 et Pillow sont facultatifs")
class Avec(unittest.TestCase):
    """Le petit dossier de programmes_exemple.py, genere une fois."""

    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.dir, ignore_errors=True)
        cls.cles = X.atelier(cls.dir)
        cls.fiches, cls.fichiers = X.generer(cls.dir)

    def proposition(self, uid):
        return next(p for f in self.fiches.values() for p in f["propositions"] if p["id"] == uid)


class Ancres(Avec):
    def test_citation_retrouvee_mot_pour_mot_a_sa_place(self):
        for nom, cle in self.cles.items():
            f = self.fiches[cle]
            textes = {s["i"]: s["t"] for n in range(1, len(f["pages"]) + 1) for s in json.loads(self.fichiers[f"{cle}/texte-{n}.json"])}
            for p in f["propositions"]:
                for x in p["f"]:
                    self.assertEqual(textes[x["i"]][x["d"]:x["f"]], x["q"], p["id"])

    def test_une_boite_par_ligne_du_pdf(self):
        [f] = self.proposition("m-a-1")["f"]
        self.assertEqual(len(f["b"]), 2)
        for x0, y0, x1, y1 in f["b"]:
            self.assertTrue(0 <= x0 < x1 <= 100 and 0 <= y0 < y1 <= 100)
        self.assertGreater(f["b"][0][2], f["b"][1][2])   # la premiere ligne est la plus longue : pas un rectangle commun

    def test_une_proposition_sur_deux_pages_garde_un_seul_identifiant(self):
        p = self.proposition("m-a-2")
        self.assertEqual([f["p"] for f in p["f"]], [2, 3])
        self.assertEqual(PR.etat(p), "complet")
        self.assertEqual(sum(x["id"] == "m-a-2" for x in self.fiches[self.cles["pdf"]]["propositions"]), 1)

    def test_suite_de_phrase_sur_la_page_suivante(self):
        p = self.proposition("m-a-5")
        self.assertEqual([(f["p"], f["q"], f.get("suite")) for f in p["f"]],
                         [(2, "Une police placee sous", None), (3, "le controle du maire elu.", 1)])

    def test_ancrage_partiel_et_absent_sont_dits(self):
        partiel, absent = self.proposition("m-a-4"), self.proposition("m-a-3")
        self.assertEqual((PR.etat(partiel), PR.etat(absent)), ("partiel", "absent"))
        self.assertEqual([f.get("raison") for f in partiel["f"]], [None, "cachee"])
        self.assertNotIn("b", absent["f"][0])
        self.assertEqual(PR.etat(absent, original_demande=False), "complet")   # le texte restitue la montre quand meme
        self.assertEqual(self.proposition("m-b-7")["f"][0]["raison"], "hors_page")

    def test_rien_n_est_approche(self):
        """Une citation qui figure deux fois, ou des mots changes, ne recoivent pas de place."""
        lu = PR.LecturePDF(X.pdf(*X.PAGES))
        self.assertEqual(lu.situer(1, "Reduire la dette publique", None, None), (None, "texte_different"))
        self.assertEqual(lu.situer(1, "Reduire la dette publiqe", None, None), (None, "texte_different"))
        self.assertEqual(lu.situer(9, "Reduire", None, None), (None, "texte_different"))
        texte = PR.Sources(self.dir).texte(self.fiches[self.cles["pdf"]]["contenu"])["segments"][0]["text"]
        deux = [lu.situer(1, "Reduire la dette publique", texte, m.start())[0] for m in re.finditer("Reduire", texte)]
        self.assertEqual(len(deux), 2)
        self.assertNotEqual(deux[0], deux[1])   # la place notee dans la base distingue les deux

    def test_citation_decalee_dans_la_base(self):
        src = PR.Sources(self.dir)
        m = next(m for m in src.base["mesures"] if m["uid"] == "m-b-2")
        m["versions"][0]["sources"][0]["start"] += 1
        entree = next(d for d in PR.lire(self.dir / PR.LISTE)["documents"] if d["cle"] == self.cles["web"])
        p = next(p for p in PR.construire(entree, src)[0]["propositions"] if p["id"] == "m-b-2")
        self.assertEqual((p["f"], p["x"][0]["raison"]), ([], "citation_absente"))

    def test_texte_lu_sur_image(self):
        src = PR.Sources(self.dir)
        next(m for m in src.base["mesures"] if m["uid"] == "m-a-1")["versions"][0]["sources"][0]["source_method"] = "openrouter:mistral-ocr"
        entree = next(d for d in PR.lire(self.dir / PR.LISTE)["documents"] if d["cle"] == self.cles["pdf"])
        p = next(p for p in PR.construire(entree, src, self.dir / PR.DOSSIER)[0]["propositions"] if p["id"] == "m-a-1")
        self.assertEqual(p["f"][0]["raison"], "lu_sur_image")

    def test_deux_generations_identiques(self):
        self.assertEqual(X.generer(self.dir)[1], self.fichiers)

    def test_contenu_altere_ou_adresse_locale_refuses(self):
        entree = PR.lire(self.dir / PR.LISTE)["documents"][1]
        src = PR.Sources(self.dir)
        for url in ("file:///C:/secret.html", "javascript:alert(1)"):
            with self.assertRaises(ValueError):
                PR.construire({**entree, "url": url}, src)
        with mock.patch.object(Path, "read_bytes", lambda _: b"autre"), self.assertRaises(ValueError):
            src.contenu(entree["contenu"])


class PageInerte(Avec):
    """L'instantane : deux barrieres, la reecriture et la politique du serveur. Ici, la premiere."""

    def setUp(self):
        self.page = self.fichiers[f"{self.cles['web']}/instantane.html"].decode("utf-8")

    def test_ni_script_ni_lien_ni_formulaire(self):
        lu = Balises(self.page)
        self.assertEqual(lu.vues & {"script", "a:href", "form", "input", "iframe", "object", "embed", "link", "base", "use", "noscript", "img"}, set())
        self.assertEqual([x for x in lu.attributs if x[1].startswith("on") or x[1] in ("href", "src", "srcset", "action", "formaction", "http-equiv")], [])
        self.assertNotIn("PIRATE", self.page)

    def test_aucune_adresse_exterieure_chargeable(self):
        self.assertEqual(re.findall(r"url\(\s*[\"']?(?!data:)[^)]*", self.page, re.I), [])
        self.assertNotIn("@import", self.page)
        self.assertNotRegex(self.page, r"position\s*:\s*fixed")

    def test_texte_ecrit_en_toutes_lettres_reste_du_texte(self):
        self.assertIn("&lt;script&gt;alert(8)&lt;/script&gt;", self.page)

    def test_ancre_a_travers_les_balises(self):
        numero = next(i for i, p in enumerate(self.fiches[self.cles["web"]]["propositions"]) if p["id"] == "m-b-1")
        morceaux = re.findall(rf'<span data-ancre="{numero}">([^<]*)</span>', self.page)
        self.assertEqual("".join("".join(morceaux).split()), "Supprimertouslesimpotsdeproductiondesentreprises.")   # l'espace entre deux balises n'est a personne

    def test_ressources_manquantes_listees_jamais_telechargees(self):
        self.assertIn(f"https://{X.TIERS}/style.css", self.fiches[self.cles["web"]]["manquantes"])
        self.assertEqual(self.fiches[self.cles["web"]]["rendu"]["etat"], "partiel")
        self.assertIn("Image non archivée", self.page)

    def test_feuille_archivee_reprise_mais_neutralisee(self):
        corpus = self.dir / "corpus_programmes"
        css = f"p{{color:green;background:url(https://{X.TIERS}/y.png)}}</style><script>1</script>".encode()
        empreinte = PR.hashlib.sha256(css).hexdigest()
        (corpus / PR.RESSOURCES).mkdir()
        self.addCleanup(shutil.rmtree, corpus / PR.RESSOURCES)
        (corpus / PR.RESSOURCES / empreinte).write_bytes(css)
        X.ecrire(corpus / PR.RESSOURCES / "index.json", {f"https://{X.TIERS}/style.css": {"sha256": empreinte, "type": "text/css"}})
        entree = next(d for d in PR.lire(self.dir / PR.LISTE)["documents"] if d["cle"] == self.cles["web"])
        fiche, fichiers = PR.construire(entree, PR.Sources(self.dir))
        page = fichiers["instantane.html"].decode("utf-8")
        self.assertEqual(fiche["rendu"]["feuilles"]["reprises"], 1)
        self.assertIn("color:green;background:none", page)
        self.assertNotIn("script", Balises(page).vues)

    def test_memes_scripts_et_styles_que_la_carte(self):
        """La fiche n'est pas recopiee : un fichier ajoute a la carte doit l'etre ici, sinon la fiche s'arreterait en route."""
        import re
        import programmes_site_2027 as PG
        page = (Path(PG.__file__).parent / "web/constellation_2027.html").read_text(encoding="utf-8")
        scripts = [s for s in re.findall(r'<script src="/web/constellation/([\w.-]+)"', page) if s not in ("mesure.js", "demarrage.js")]
        self.assertEqual(list(PG.SCRIPTS), [*scripts, "programme_formes.js", "programme_miroir.js", "programme.js"])
        self.assertEqual(list(PG.FEUILLES), re.findall(r'<link rel="stylesheet" href="/web/constellation/([\w.-]+)"', page))

    def test_page_dite_complete_seulement_si_rien_ne_manque(self):
        """Une police absente ou des styles fabriques par un script laissent la page « partielle », et les icones sans police n'ont pas de carre vide."""
        with tempfile.TemporaryDirectory() as d:
            css, logo = b"@font-face{font-family:i;src:url(i.woff2)}.i::before{content:\"\\f52a\"}.t::before{content:\"Oui\"}", b"<svg xmlns='http://www.w3.org/2000/svg' onload='alert(1)'/>"
            index = {}
            for url, brut, forme in (("https://t.invalid/s.css", css, "text/css"), ("https://t.invalid/l.svg", logo, "image/svg+xml"), ("https://t.invalid/i.woff2", b"wOF2", "font/woff2")):
                index[url] = {"sha256": PR.hashlib.sha256(brut).hexdigest(), "type": forme}
                (Path(d) / index[url]["sha256"]).write_bytes(brut)

            def lire(sans=(), script=""):
                X.ecrire(Path(d) / "index.json", {u: x for u, x in index.items() if u not in sans})
                r = PR.Ressources(Path(d))
                page = PR.Instantane("https://t.invalid/", r)
                page.feed(f'<html><head><link rel="stylesheet" href="s.css">{script}</head><body><img src="l.svg" alt="Logo"><p>Un texte.</p></body></html>')
                return page.terminer(), page.ecrire({}), r
            page, html, r = lire()
            self.assertEqual((r.manquantes, page.images_absentes, page.style_par_script), ({}, 0, False))
            self.assertIn("f52a", html)
            self.assertIn('<img src="data:image/svg+xml;base64,', html)   # une image, jamais du SVG dans la page
            self.assertNotIn("<svg", html)
            _, html, r = lire(sans=["https://t.invalid/i.woff2"])
            self.assertEqual(r.manquantes, {"https://t.invalid/i.woff2": "police"})
            self.assertNotIn("f52a", html)
            self.assertIn('content:"Oui"', html)
            self.assertTrue(lire(script='<script src="https://cdn.tailwindcss.com"></script>')[0].style_par_script)

    def test_ecritures_detournees_des_styles(self):
        for css in ("a{background:u\\72l(//t.invalid/x)}", "a{background:URL( '//t.invalid/x' )}", "a{background:image-set('//t.invalid/x' 1x)}",
                    "@import '//t.invalid/x';", "@IMPORT url(//t.invalid/x) screen;", "a{b:url(//t.invalid/x", "a{behavior:url(//t.invalid/x)}",
                    "a{background:url(data:text/html,x)}", "a{background:url(data:image/svg+xml;base64,AAAA)}", "a{width:expression(alert(1))}",
                    "a{background:/**/url(/*x*/'//t.invalid/x')}"):
            propre = PR.css_inerte(css, "https://t.invalid/")
            self.assertNotRegex(propre, r"(?i)(?<![\w-])(url|image-set|expression|src)\s*\(|@import", css)
        self.assertIn('url("data:image/png;base64,AAAA")', PR.css_inerte("a{background:url(data:image/png;base64,AAAA)}", ""))


class Serveur(Avec):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ici = Path(SC.__file__).parent
        shutil.copytree(ici / "web/constellation", cls.dir / "web/constellation")
        shutil.copy(ici / "web/constellation_2027.html", cls.dir / "web")

    def servir(self, **options):
        srv = SC.Serveur(("127.0.0.1", 0), SC.fabriquer_handler(self.dir, **options))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.port = srv.server_address[1]
        return self

    def get(self, chemin, methode="GET", **entetes):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.putrequest(methode, chemin, skip_host="Host" in entetes)
        for k, v in entetes.items():
            c.putheader(k, v)
        c.endheaders()
        r = c.getresponse()
        out = r.status, dict(r.getheaders()), r.read()
        c.close()
        return out

    def test_ferme_par_defaut(self):
        self.servir()
        cle = self.cles["pdf"]
        for chemin in ("/programme/", f"/programme/{cle}", "/programme/donnees/index.json", f"/programme/images/{cle}/1-1100.webp", f"/programme/instantane/{cle}"):
            self.assertEqual(self.get(chemin)[0], 404, chemin)
        self.assertNotIn(b"programmes", self.get("/api/contributions")[2])
        self.assertNotIn(b"/programme/", self.get("/candidats/a")[2])

    def test_ouvert_sur_cette_machine_seulement(self):
        self.servir(programmes=True)
        self.assertEqual(self.get("/programme/")[0], 200)
        self.assertTrue(json.loads(self.get("/api/contributions")[2])["programmes"])
        for hote in ("pirate.invalid", f"pirate.invalid:{self.port}", "192.168.1.20", ""):
            self.assertEqual(self.get("/programme/donnees/index.json", Host=hote)[0], 404, hote)
        self.assertEqual(self.get("/programme/donnees/index.json", Host=f"localhost:{self.port}")[0], 200)

    def test_seuls_les_fichiers_de_la_liste_sont_servis(self):
        self.servir(programmes=True)
        web, pdf = self.cles["web"], self.cles["pdf"]
        self.assertEqual(self.get(f"/programme/instantane/{web}")[0], 200)
        self.assertEqual(self.get(f"/programme/images/{pdf}/3-2200.webp")[1]["Content-Type"], "image/webp")
        for chemin in ("/programme/../.env", f"/programme/instantane/{web}/../../index.json", f"/programme/instantane/{pdf}", "/programme/donnees/..%2findex.json",
                       f"/programme/images/{pdf}/4-1100.webp", f"/programme/images/{pdf}/1-1100.webp%00", "/donnees/programmes/index.json", "/programme/inconnu",
                       "/programme/instantane/https://exemple.invalid/", f"/programme/instantane?url=https://exemple.invalid/{web}", "/donnees/programmes_2027.json"):
            self.assertEqual(self.get(chemin)[0], 404, chemin)

    def test_le_serveur_n_ouvre_aucun_lien(self):
        """SSRF : aucune adresse d'une requete ou d'un document n'est jamais demandee."""
        self.servir(programmes=True)
        connecter, dehors = socket.socket.connect, []

        def surveiller(s, adresse):
            if adresse[:2] != ("127.0.0.1", self.port):
                dehors.append(adresse)
            return connecter(s, adresse)
        with mock.patch.object(socket.socket, "connect", surveiller), mock.patch.object(socket, "getaddrinfo", side_effect=lambda h, *a, **k: (
                [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", self.port))] if h == "127.0.0.1" else dehors.append(h) or [])):
            for chemin in ("/programme/", *(f"/programme/{c}?miroir=https://{X.TIERS}/&carte=https://{X.TIERS}/" for c in self.cles.values()),
                           *(f"/programme/donnees/{c}.json" for c in self.cles.values()), f"/programme/instantane/{self.cles['web']}"):
                self.assertEqual(self.get(chemin)[0], 200, chemin)
        self.assertEqual(dehors, [])

    def test_entetes(self):
        self.servir(programmes=True)
        page, instantane = self.get(f"/programme/{self.cles['web']}")[1], self.get(f"/programme/instantane/{self.cles['web']}")[1]
        for h in (page, instantane, self.get("/programme/donnees/index.json")[1]):
            self.assertIn("noindex", h["X-Robots-Tag"])
            self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        csp = instantane["Content-Security-Policy"]
        self.assertIn("default-src 'none'", csp)
        self.assertRegex(csp, r"sandbox allow-same-origin$")
        self.assertNotRegex(csp, r"script-src|https?:|allow-scripts|connect-src")
        self.assertIn("frame-src 'self'", page["Content-Security-Policy"])

    def test_liens_depuis_les_pages_des_candidats(self):
        self.servir(programmes=True)
        page = self.get("/candidats/a/economie")[2].decode("utf-8")
        self.assertIn(f"/programme/{self.cles['pdf']}?proposition=m-a-1", page)

    def test_page_sans_script_lisible_et_titres_echappes(self):
        self.servir(programmes=True)
        page = self.get(f"/programme/{self.cles['web']}")[2].decode("utf-8")
        self.assertIn("Supprimer tous les impots de production des entreprises.", page)
        self.assertIn("Dialogue &lt;img src=x", page)
        self.assertNotIn("<img src=x", page)

    def test_citation_changee_depuis(self):
        """L'export vit : une proposition dont la citation n'est plus la meme perd son contour, une proposition retiree disparait."""
        self.servir(programmes=True)
        fichier = self.dir / SC.EXPORT
        avant = fichier.read_text(encoding="utf-8")
        self.addCleanup(fichier.write_text, avant, encoding="utf-8")
        export = json.loads(avant)
        export["proposals"] = [p for p in export["proposals"] if p["id"] != "m-b-3"]
        next(p for p in export["proposals"] if p["id"] == "m-b-2")["quote"] = "Une autre phrase."
        X.ecrire(fichier, export)
        lu = {p["id"]: p for p in json.loads(self.get(f"/programme/donnees/{self.cles['web']}.json")[2])["propositions"]}
        self.assertNotIn("m-b-3", lu)
        self.assertEqual((lu["m-b-2"]["f"], lu["m-b-2"]["perimee"]), ([], 1))
        self.assertNotIn("m-b-2", json.loads(self.get("/programme/donnees/index.json")[2])["propositions"])

    def test_ce_que_dit_l_index(self):
        self.servir(programmes=True)
        i = json.loads(self.get("/programme/donnees/index.json")[2])
        self.assertEqual(i["sujets"]["d"], {"logement": 1, "impots": 1})                  # tout le corpus de Dan Delta
        delta = next(d for d in i["documents"] if d["cle"] == self.cles["delta"])
        self.assertEqual(delta["sujets"], {"logement": 1})                                # ce document-la n'en dit rien
        self.assertEqual(next(d for d in i["documents"] if d["cle"] == self.cles["web"])["sujets"]["impots"], 4)   # la reprise ne compte pas deux fois
        ref = next(p for p in json.loads(self.get(f"/programme/donnees/{self.cles['web']}.json")[2])["propositions"] if p["id"] == "m-b-6")["ref"]
        self.assertEqual(ref["id"], "m-b-1")


class PasPublie(unittest.TestCase):
    def test_refuse_derriere_un_proxy_ou_sur_le_reseau(self):
        for option in ("--proxy", "--reseau"):
            with mock.patch("sys.argv", ["serveur", "--programmes", option]), mock.patch("sys.stderr"), self.assertRaises(SystemExit) as arret:
                SC.main()
            self.assertNotEqual(arret.exception.code, 0)

    def test_le_paquet_n_emporte_aucun_document(self):
        noms = [str(f) for f in PQ.FICHIERS]
        self.assertIn("programmes_site_2027.py", noms)
        installateur = (Path(PQ.__file__).parent / "deploiement/installer_paquet.sh").read_text(encoding="utf-8")
        self.assertIn("programmes_site_2027.py", re.search(r'ESSENTIELS="([^"]*)"', installateur).group(1).split())   # le serveur l'importe
        self.assertNotIn("--programmes", "".join(f.read_text(encoding="utf-8") for f in (Path(PQ.__file__).parent / "deploiement").iterdir() if f.is_file()))
        self.assertEqual([n for n in noms if "donnees/programmes" in n.replace("\\", "/") or n == "programmes_2027.py"], [])

    def test_documents_ignores_par_git_et_liste_privee(self):
        ici = Path(PR.__file__).parent
        self.assertIn("/donnees/programmes/", (ici / ".gitignore").read_text(encoding="utf-8").splitlines())
        for d in PR.lire(ici / PR.LISTE)["documents"]:
            self.assertEqual(d["publication"], "prive")
            self.assertRegex(d["url"], r"^https?://[^#]+$")
            self.assertEqual(set(d) - {"anciens", "suivante"}, {"cle", "candidat", "document_id", "contenu", "url", "titre", "date", "publication"})   # aucun texte de tiers
            for h in (*d.get("anciens", []), *([d["suivante"]] if "suivante" in d else [])):
                self.assertRegex(h, r"^[0-9a-f]{64}$")

    def test_la_liste_couvre_tous_les_candidats_publies(self):
        ici = Path(PR.__file__).parent
        documents = PR.lire(ici / PR.LISTE)["documents"]
        self.assertGreaterEqual(len({d["candidat"] for d in documents}), 22)
        self.assertEqual(len({d["cle"] for d in documents}), len(documents))
        self.assertEqual(len({d["document_id"] for d in documents if "suivante" not in d}), sum("suivante" not in d for d in documents))   # une entree par document


@unittest.skipUnless(OUTILS, "pdfplumber, pypdfium2 et Pillow requis")
class Versions(unittest.TestCase):
    """Un document change : ses citations sont reprises dans la derniere version si elles y sont encore, mot pour mot et une seule fois."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        X.atelier(self.dir)
        ancien = next(d for d in PR.lire(self.dir / PR.LISTE)["documents"] if d["candidat"] == "b")
        self.ancien, self.doc = ancien["contenu"], ancien["document_id"]
        # la nouvelle version : une mesure retiree (m-b-2), une phrase redite (m-b-10), le reste intact
        page = (X.PIEGES.replace("<li>Creer un impot sur les tres grandes fortunes.</li>", "")
                .replace("<p>Ouvrir une ecole dans chaque village.</p>", "<p>Ouvrir une ecole dans chaque village.</p><p>Bis : Ouvrir une ecole dans chaque village.</p>")).encode()
        self.nouveau = hashlib.sha256(page).hexdigest()
        (self.dir / f"corpus_programmes/documents/{self.nouveau}.bin").write_bytes(page)
        forme, lus = X.P.extract_text(page, "text/html", None)
        X.ecrire(self.dir / f"corpus_programmes/texts/{self.nouveau}.json", {"content_hash": self.nouveau, "format": forme, "segments": [{**s, "id": f"n{i:05d}"} for i, s in enumerate(lus)]})
        manifeste = PR.lire(self.dir / "corpus_programmes/manifest.json")
        manifeste["documents"][self.doc] = {"content_hash": self.nouveau, "downloaded_at": "2026-12-20T10:00:00+00:00"}
        X.ecrire(self.dir / "corpus_programmes/manifest.json", manifeste)
        base = PR.lire(self.dir / "donnees/base_2027.json")
        for m in base["mesures"]:
            for s in m["versions"][-1]["sources"]:
                s["collected_at"] = "2026-12-01T10:00:00+00:00"
        X.ecrire(self.dir / "donnees/base_2027.json", base)
        self.src = PR.Sources(self.dir)

    def test_une_entree_par_document_et_l_ancienne_pour_ce_qui_a_disparu(self):
        liste = [d for d in PR.tous_les_documents(self.src) if d["candidat"] == "b"]
        self.assertEqual([(d["contenu"], "suivante" in d) for d in liste], [(self.nouveau, False), (self.ancien, True)])
        self.assertEqual((liste[0]["anciens"], liste[1]["suivante"], liste[1]["cle"]), ([self.ancien], self.nouveau, f"{liste[0]['cle']}-{self.ancien[:4]}"))
        (neuf, _), (vieux, _) = (PR.construire(d, self.src) for d in liste)
        ids = lambda f: {p["id"] for p in f["propositions"]}
        self.assertEqual(ids(vieux), {"m-b-2", "m-b-10"})          # retiree, ou plus unique : on ne choisit pas a sa place
        self.assertEqual(ids(neuf) & ids(vieux), set())
        p = next(p for p in neuf["propositions"] if p["id"] == "m-b-1")
        self.assertEqual((p["lu"], "raison" in p["f"][0]), ("2026-12-01", False))
        self.assertFalse(neuf["remplace"])
        self.assertTrue(vieux["remplace"])

    def test_un_fichier_sans_adresse_publique_n_entre_pas(self):
        for m in self.src.base["mesures"]:
            for s in m["versions"][-1]["sources"]:
                if m["uid"].startswith("m-d-"):
                    s["source_url"] = "file:///C:/depot/note.pdf"
        self.assertEqual({d["candidat"] for d in PR.tous_les_documents(self.src)}, {"a", "b"})

    def test_generer_puis_controler_en_ligne_de_commande(self):
        PR.ecrire_liste(self.dir / PR.LISTE, PR.tous_les_documents(self.src))
        with mock.patch("sys.stdout"):
            for action, code in (("generer", 0), ("controler", 0)):
                with mock.patch("sys.argv", ["programmes_2027.py", action, "--racine", str(self.dir), "--processus", "2"]):
                    self.assertEqual(PR.main(), code)
            cle = PR.lire(self.dir / PR.LISTE)["documents"][-1]["cle"]
            (self.dir / PR.DOSSIER / cle / "document.json").write_text("{}", encoding="utf-8")
            with mock.patch("sys.argv", ["programmes_2027.py", "controler", "--racine", str(self.dir), "--processus", "2"]):
                self.assertEqual(PR.main(), 1)


if __name__ == "__main__":
    unittest.main()
