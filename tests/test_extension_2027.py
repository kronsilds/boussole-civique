"""Extension de navigateur (extension_2027.py) : ce qu'elle contient, et ce qu'elle fait sur un site qui n'est pas a nous.

Aucun reseau : le site est fabrique et repondu par le navigateur de test. Les tests d'interface demandent un Chromium complet (celui de
Playwright, ou PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH) ; sans lui, ils sont sautes."""
import gzip
import json
import os
import re
import shutil
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import extension_2027 as EX
import programmes_2027 as PR
import programmes_exemple as X
from test_pages_visibles_2027 import pdf

ICI = Path(EX.__file__).parent
SITE, ATLAS = "https://exemple.invalid", "https://atlas.invalid"
OUTILS = all(PR.importlib.util.find_spec(m) for m in ("pdfplumber", "pypdfium2", "PIL")) if hasattr(PR, "importlib") else True
CORPS = """<!doctype html><html lang="fr"><head><title>Site</title><style>body{margin:0 0 0 40px;font:18px/1.5 sans-serif;width:640px}</style></head><body>
<nav><a id="menu" href="/delta">Une autre page</a> <button id="passer">Passer sans recharger</button> <button id="hors">Hors du programme</button></nav>
<div id="cookies">Acceptez-vous les cookies ? <button id="refuser">Refuser</button></div><h1>Le programme de Bob Bravo</h1>
<p id="p1">Supprimer tous les <strong>impots de production</strong> des entreprises.</p><div style="height:900px"></div>
<p id="p2">Creer un impot sur les tres grandes fortunes.</p><p id="p3"><a id="lien" href="#ancre">Garder les impots au niveau actuel.</a></p>
<p id="p4">Parler des impots avec les entreprises.</p><form id="f"><input id="champ"><button id="envoi">Envoyer</button></form><div style="height:900px"></div>
<script>window.suivi=[];addEventListener('click',e=>suivi.push(e.target.id));f.addEventListener('submit',e=>{e.preventDefault();suivi.push('envoye')});
const aller=(u,h)=>{history.pushState({},'',u);document.querySelector('h1').textContent=h;document.querySelectorAll('p').forEach(p=>p.remove())};
hors.onclick=()=>aller('/contact','Contact');passer.onclick=()=>{aller('/delta','Dan Delta');const p=document.createElement('p');p.textContent='Isoler tous les logements du pays en dix ans.';document.querySelector('h1').after(p)}</script></body></html>"""


AUTRE = """<!doctype html><html lang="fr"><head><title>Autre</title></head><body><h1>Le programme de Dan Delta</h1><div style="height:1500px"></div>
<p id="d2">Baisser tous les impots.</p><div style="height:900px"></div></body></html>"""


@unittest.skipUnless(OUTILS, "pdfplumber, pypdfium2 et Pillow sont facultatifs")
class Dossier(unittest.TestCase):
    PUBLIQUE = False
    ACCORD = True

    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.dir, ignore_errors=True)
        cls.cles = X.atelier(cls.dir)
        # un second candidat sur le meme sujet, dans une page web : de quoi faire un miroir
        docs = PR.lire(cls.dir / "corpus_programmes/manifest.json")["documents"]
        liste = PR.lire(cls.dir / PR.LISTE)
        autre = PR.fiche_de(next(d["content_hash"] for k, d in docs.items() if k.startswith("61")), PR.Sources(cls.dir))
        X.ecrire(cls.dir / PR.LISTE, {**liste, "documents": [*liste["documents"], autre]})
        cls.cles["autre"] = autre["cle"]
        X.generer(cls.dir)
        with unittest.mock.patch.object(EX, "SITES", ("exemple.invalid",)), unittest.mock.patch.object(EX, "HOTES_PDF", ("exemple.invalid",)):
            cls.fichiers = EX.fichiers(cls.dir, ("exemple.invalid",), ATLAS)
            # celle des magasins, avec les donnees du site public et non celles du dossier
            export = PR.lire(cls.dir / EX.EXPORT)
            cls.en_ligne = json.dumps({**export, "meta": {**export["meta"], "genere_le": "2026-12-24T18:33:07+00:00"}, "proposals": [p for p in export["proposals"] if p["id"] != "m-b-1"]}).encode()
            cls.publique = EX.fichiers(cls.dir, ("exemple.invalid",), ATLAS, cls.en_ligne, True)
        cls.ext = cls.dir / "extension"
        contenus = dict(cls.publique if cls.PUBLIQUE else cls.fichiers)
        if cls.ACCORD:   # le navigateur de test ne sait pas repondre a la demande d'autorisation : la voici donnee d'avance
            m = json.loads(contenus["manifest.json"])
            m["host_permissions"] = m.pop("optional_host_permissions")
            contenus["manifest.json"] = json.dumps(m).encode()
        EX.ecrire(cls.ext, contenus)


class ContenuTests(Dossier):
    def test_une_seule_permission_et_seulement_les_sites_choisis(self):
        m = json.loads(self.fichiers["manifest.json"])
        self.assertEqual(m["permissions"], ["sidePanel"])
        self.assertEqual([c["matches"] for c in m["content_scripts"]], [["https://exemple.invalid/*", "https://www.exemple.invalid/*"]])
        self.assertEqual(m["side_panel"], {"default_path": "panneau.html"})
        for cle in ("host_permissions", "optional_permissions", "web_accessible_resources", "externally_connectable"):
            self.assertNotIn(cle, m)
        csp = m["content_security_policy"]["extension_pages"]
        self.assertIn("default-src 'none'", csp)
        # les hotes des PDF, et eux seuls : demandes au visiteur le moment venu, jamais a l'installation, et fermes au panneau et a la liste
        self.assertEqual(m["optional_host_permissions"], ["https://exemple.invalid/*", "https://www.exemple.invalid/*"])
        self.assertIn("connect-src 'self' https://exemple.invalid https://www.exemple.invalid;", csp)
        self.assertNotRegex(csp, r"http:|\*|'unsafe-eval'")
        for page in ("panneau.html", "pages.html"):
            self.assertIn("content=\"connect-src 'self'; script-src 'self'\"", self.fichiers[page].decode(), page)
        self.assertEqual(EX.origines("static1.exemple.org"), ["https://static1.exemple.org/*"])

    def test_rien_ne_sait_appeler_un_serveur(self):
        """Le script du site n'a aucun moyen d'envoyer ; ceux de l'extension ne lisent que ses propres fichiers."""
        reseau = r"\bfetch\s*\(|XMLHttpRequest|sendBeacon|WebSocket|EventSource|new Image\b|importScripts|\beval\s*\(|new Function"
        self.assertNotRegex(self.fichiers["contenu.js"].decode(), reseau)
        for nom in ("fond.js", "panneau.js", "pages.js"):
            code = self.fichiers[nom].decode()
            for appel in re.findall(r"fetch\(([^)]*)\)?", code):
                self.assertRegex(appel, r'^(chrome\.runtime\.getURL\(f|f|"donnees/[\w.]+")$', nom)
            self.assertNotRegex(code.replace("fetch(", ""), reseau, nom)

    def test_aucun_document_de_candidat_dans_le_dossier(self):
        """Des citations deja publiees et quelques mots autour ; ni la page archivee, ni une image, ni un PDF."""
        self.assertFalse([n for n in self.fichiers if n.endswith((".html", ".pdf", ".bin", ".webp", ".jpg")) and n not in ("panneau.html", "pages.html", "lecteur.html")])
        tout = b"".join(v for n, v in self.fichiers.items() if n.startswith("donnees/pages"))
        for ailleurs in ((X.SUITE[3:78] * 2).encode(), b"tiers.invalid", b"href="):
            self.assertNotIn(ailleurs, tout)
        d = json.loads(self.fichiers[f"donnees/pages/{self.cles['web']}.json"])
        self.assertEqual(set(d), {"cle", "titre", "url", "collecte", "candidat", "propositions"})
        self.assertLessEqual({k for p in d["propositions"] for k in p}, {"id", "title", "ro", "ref", "sans", "f"})
        self.assertLessEqual({k for p in d["propositions"] for f in p["f"] for k in f}, {"q", "av", "ap"})
        self.assertTrue(all(len(f.get("av", "")) <= 90 and len(f.get("ap", "")) <= 90 for p in d["propositions"] for f in p["f"]))

    def test_la_fiche_et_les_contours_sont_ceux_de_l_atlas(self):
        for nom in (*EX.FEUILLES_FICHE, *EX.SCRIPTS_FICHE):
            self.assertEqual(self.fichiers[f"atlas/{nom}"], (ICI / "web/constellation" / nom).read_bytes(), nom)
        code = self.fichiers["contenu.js"].decode()
        for f in EX.COMMUNS:
            self.assertIn((ICI / f).read_text(encoding="utf-8").replace('"use strict";', "", 1), code, f)
        self.assertEqual(gzip.decompress(self.fichiers["donnees/atlas.json.gz"]), (self.dir / "donnees/donnees_interface_2027.json").read_bytes())
        self.assertNotRegex(self.fichiers["panneau.html"].decode(), r"<script(?![^>]*\bsrc=)")

    def test_les_pages_se_retrouvent_par_leur_adresse(self):
        p = json.loads(self.fichiers["donnees/pages.json"])
        self.assertEqual(set(p["adresses"].values()), {self.cles["web"], self.cles["delta"], self.cles["autre"]})   # jamais le PDF
        for url in ("https://www.exemple.invalid/web/", "https://exemple.invalid/web#haut"):
            self.assertEqual(EX.adresse_nue(url), "exemple.invalid/web")
        self.assertTrue(all("ou" not in x for x in p["pages"]))   # dit seulement quand deux pages ont le meme titre
        self.assertEqual(EX.adresse_nue("https://exemple.invalid/web?p=2"), "exemple.invalid/web?p=2")

    def test_tous_les_candidats_y_sont_par_leur_site_ou_par_l_atlas(self):
        """Un PDF s'ouvre dans le lecteur de l'extension, qui va le chercher ou il est publie : aucun lien vers une copie."""
        p = json.loads(self.fichiers["donnees/pages.json"])
        self.assertEqual([c["id"] for c in p["candidats"]], ["a", "b", "d"])
        self.assertEqual([(x["c"], x["url"], x.get("pdf")) for x in p["pages"] if x["c"] == "a"], [("a", f"lecteur.html?cle={self.cles['pdf']}", 1)])
        d = json.loads(self.fichiers[f"donnees/pages/{self.cles['pdf']}.json"])
        self.assertEqual((d["url"], d["origines"]), (f"{SITE}/pdf", ["https://exemple.invalid/*", "https://www.exemple.invalid/*"]))
        self.assertTrue(all(f["p"] in (1, 2, 3) for x in d["propositions"] for f in x["f"]))
        self.assertNotIn(b"/programme/", b"".join(v for n, v in self.fichiers.items() if n.startswith(("donnees/pages", "pages.", "panneau.", "lecteur."))))

    def test_la_liste_des_sites_couvre_les_documents_prepares(self):
        self.assertEqual(EX.sites_absents(self.dir), ["exemple.invalid"])   # ni site connu, ni hote de PDF connu
        self.assertEqual(len(EX.HOTES_PDF), len(set(EX.HOTES_PDF)))
        self.assertEqual(len(EX.SITES), len(set(EX.SITES)))
        self.assertFalse([s for s in EX.SITES if s.startswith("www.") or not re.fullmatch(r"[a-z0-9-]+\.[a-z]+", s)])
        self.assertLessEqual({s.removeprefix("www.") for s in EX.RL.FOURNISSEURS}, set(EX.SITES))

    def test_un_media_n_est_touche_que_sur_ses_pages_connues(self):
        ou = EX.manifeste(("lcp.fr", "upr.fr"), ["lcp.fr/actualites/debat", "upr.fr/programme"])["content_scripts"][0]["matches"]
        self.assertEqual(ou, ["https://upr.fr/*", "https://www.upr.fr/*", "https://lcp.fr/actualites/debat*", "https://www.lcp.fr/actualites/debat*"])

    def test_plusieurs_documents_a_la_meme_adresse_font_une_page(self):
        une = {"cle": "x-1", "titre": "Un", "propositions": [{"id": "m1", "f": [{"q": "a"}]}, {"id": "m2", "f": [{"q": "b"}]}]}
        deux = {"cle": "x-2", "titre": "Deux", "propositions": [{"id": "m1", "f": [{"q": "a"}, {"q": "c"}]}]}
        page = EX.reunir([deux, une])
        self.assertEqual((page["cle"], [p["id"] for p in page["propositions"]]), ("x-1", ["m1", "m2"]))
        self.assertEqual([f["q"] for f in page["propositions"][0]["f"]], ["a", "c"])

    def test_de_quoi_choisir_le_second_document(self):
        """Les sujets de chaque page, ceux d'un candidat dans tous ses textes, et ou lire une proposition : des comptes et des identifiants."""
        pages = {p["cle"]: p for p in json.loads(self.fichiers["donnees/pages.json"])["pages"]}
        self.assertEqual(pages[self.cles["autre"]]["s"], {"impots": 1})
        self.assertEqual(pages[self.cles["web"]]["s"]["impots"], 4)   # la reprise compte avec sa reference
        m = json.loads(self.fichiers["donnees/miroir.json"])
        self.assertEqual(set(m), {"sujets", "propositions"})
        self.assertEqual((m["sujets"]["d"]["impots"], m["propositions"]["m-d-2"]), (1, [self.cles["autre"]]))
        self.assertNotIn("sujets", json.loads(self.fichiers[f"donnees/pages/{self.cles['web']}.json"]))

    def test_les_mots_autour_seulement_s_ils_departagent(self):
        """Une citation qui n'est qu'a un endroit part seule. Sinon, de quoi la situer, et jamais plus que ce qu'ancrage.js compare."""
        long = "un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept dix-huit"
        f = {"q": "Baisser tous les impôts.", "av": long + " ", "ap": " " + long}
        seule, deux = EX.lettres(f"{long} {f['q']} {long}"), EX.lettres(f"{f['q']} {long} {f['q']}")
        self.assertEqual(EX.autour(f, seule), {})
        for texte, g in ((deux, f), (seule, {**f, "q": "Baisser"}), (EX.lettres("autre chose"), f), (seule, {**f, "q": "aisser tous les impôts.", "av": "B"})):
            r = EX.autour(g, texte)
            self.assertTrue(g["av"].endswith(r["av"]) and g["ap"].startswith(r["ap"]) and r["ap"])
            self.assertLessEqual(max(len(re.sub(r"\s", "", x)) for x in r.values()), EX.MOTS)
        self.assertGreaterEqual(EX.MOTS, int(re.search(r"CONTEXTE = (\d+)", (ICI / "web/programme_direct/ancrage.js").read_text(encoding="utf-8"))[1]))
        passages = [f for n, v in self.fichiers.items() if n.startswith("donnees/pages/") for p in json.loads(v)["propositions"] for f in p["f"]]
        self.assertTrue(any("av" not in f for f in passages))

    def test_la_version_publique_ne_dit_que_ce_que_le_site_en_ligne_dit(self):
        m = json.loads(self.publique["manifest.json"])
        self.assertEqual((m["name"], m["homepage_url"], m["permissions"]), (EX.NOM_PUBLIC, ATLAS + "/", ["sidePanel"]))
        self.assertLessEqual(len(m["description"]), 132)   # limite des magasins
        self.assertNotIn("Chrome", m["name"] + m["description"])   # Edge refuse le nom d'un autre navigateur
        self.assertEqual(gzip.decompress(self.publique["donnees/atlas.json.gz"]), self.en_ligne)
        self.assertNotIn(b'"m-b-1"', self.publique["donnees/miroir.json"] + b"".join(v for n, v in self.publique.items() if n.startswith("donnees/pages/")))
        self.assertIn(b'"m-b-1"', b"".join(v for n, v in self.fichiers.items() if n.startswith("donnees/pages/")))
        self.assertEqual(self.publique["adresse.js"].decode(), f'const ATLAS = "{ATLAS}";\nconst ETOILE_ATLAS = "{EX.etoile()}";\nconst DONNEES = "24 décembre 2026";\n')
        tout = b"".join(v for n, v in self.publique.items() if not n.startswith(("atlas/", "pdfjs/", "pdf/")) and not n.endswith((".gz", ".png")))
        for interdit in ("127.0.0.1", "localhost", "(essai)", "Essai local"):
            self.assertNotIn(interdit.encode(), tout, interdit)

    def test_une_page_dont_plus_rien_n_est_publie_n_y_est_pas(self):
        vide = json.loads(self.en_ligne)
        vide["proposals"] = [p for p in vide["proposals"] if p["c"] != "d"]
        with unittest.mock.patch.object(EX, "SITES", ("exemple.invalid",)), unittest.mock.patch.object(EX, "HOTES_PDF", ("exemple.invalid",)):
            f = EX.fichiers(self.dir, ("exemple.invalid",), ATLAS, json.dumps(vide).encode(), True)
        self.assertEqual({p["c"] for p in json.loads(f["donnees/pages.json"])["pages"]}, {"a", "b"})

    def test_l_archive_est_celle_du_dossier_et_ne_change_pas_toute_seule(self):
        import zipfile
        a, b = self.dir / "a.zip", self.dir / "b.zip"
        EX.archiver(a, self.publique); EX.archiver(b, dict(reversed(self.publique.items())))
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with zipfile.ZipFile(a) as z:
            self.assertEqual({n: z.read(n) for n in z.namelist()}, self.publique)

    def test_la_page_de_confidentialite_dit_ce_que_fait_l_extension(self):
        """Elle nomme tous les sites, et n'annonce rien de moins que les permissions demandees."""
        page = EX.PC.page_confidentialite("https://atlas.invalid/")
        self.assertEqual([s for s in (*EX.SITES, *EX.HOTES_PDF) if s not in page], [])
        for mots in ("n’envoie rien, n’enregistre rien", "panneau latéral", "usage limité", "Limited Use", "contact@"):
            self.assertIn(mots, page)
        self.assertIn(f'href="https://atlas.invalid{EX.PC.CONFIDENTIALITE}"', page)
        for f in ("web/extension/pages.js", "web/extension/panneau.js"):
            self.assertIn(EX.PC.CONFIDENTIALITE, (ICI / f).read_text(encoding="utf-8"))
        code = "".join(self.fichiers[f].decode() for f in ("contenu.js", "fond.js", "panneau.js", "pages.js", "lecteur.js"))
        self.assertNotRegex(code.replace(EX.RL.SCRIPTS[-1], ""), r"chrome\.(storage|cookies|history|identity|webRequest)|document\.cookie\s*=|indexedDB\.")

    def test_un_autre_dossier_n_est_jamais_efface(self):
        autre = self.dir / "autre"
        autre.mkdir()
        (autre / "notes.txt").write_text("a garder", encoding="utf-8")
        with self.assertRaises(SystemExit):
            EX.ecrire(autre, self.fichiers)
        self.assertEqual((autre / "notes.txt").read_text(encoding="utf-8"), "a garder")

    def test_sites_et_adresse_de_l_atlas_controles(self):
        for args in (["plan", "--sites", "exemple.org"], ["plan", "--atlas", "http://ailleurs.fr"], ["plan", "--atlas", "https://a.fr/x?y"], ["publique", "--atlas", "http://127.0.0.1:8032"]):
            with self.assertRaises(SystemExit), open(os.devnull, "w") as muet, unittest.mock.patch("sys.stderr", muet):
                EX.main(args)


class Panneau:
    """Le vrai panneau lateral du navigateur : Playwright ne le range pas parmi les pages, on lui parle par le protocole de Chrome."""
    def __init__(self, page):
        self.page, self.n, self.recus = page, 0, {}
        self.cdp = page.context.new_cdp_session(page)
        self.cdp.on("Target.receivedMessageFromTarget", self._recevoir)
        self.sid = None

    def _recevoir(self, m):
        d = json.loads(m["message"])
        self.recus[d.get("id")] = d

    def ouvert(self):
        return [t["targetId"] for t in self.cdp.send("Target.getTargets")["targetInfos"] if "panneau.html" in t["url"]]

    def js(self, code):
        if not self.sid:
            self.sid = self.cdp.send("Target.attachToTarget", {"targetId": self.ouvert()[0], "flatten": False})["sessionId"]
        self.n += 1
        n = self.n
        self.cdp.send("Target.sendMessageToTarget", {"sessionId": self.sid, "message": json.dumps(
            {"id": n, "method": "Runtime.evaluate", "params": {"expression": code, "returnByValue": True, "awaitPromise": True, "userGesture": True}})})
        for _ in range(120):
            if n in self.recus:
                r = self.recus.pop(n)["result"]
                if "exceptionDetails" in r:
                    raise AssertionError(r["exceptionDetails"])
                return r["result"].get("value")
            self.page.wait_for_timeout(50)
        raise TimeoutError(code)


class Navigateur(Dossier):
    """Un navigateur ou l'extension est chargee, sur un site fabrique."""
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("Test navigateur facultatif, installer Playwright et Chromium")
        super().setUpClass()
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        executable = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH") or pw.chromium.executable_path
        if not Path(executable).is_file():
            raise unittest.SkipTest("Chromium absent, installer le navigateur Playwright ou définir PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
        cls.ctx = pw.chromium.launch_persistent_context(str(cls.dir / "profil"), executable_path=executable, headless=False, no_viewport=True, locale="fr-FR", args=[
            "--headless=new", "--screen-info={1900x1000}", "--window-size=1300,900", f"--disable-extensions-except={cls.ext}", f"--load-extension={cls.ext}"])
        cls.addClassCleanup(cls.ctx.close)
        cls.demandes = []
        cls.ctx.on("request", lambda r: cls.demandes.append(r.url))
        octets = pdf(*X.PAGES)
        cls.ctx.route(re.compile("^https?:"), lambda r: r.fulfill(content_type="application/pdf", body=octets) if r.request.url.endswith("/pdf") else r.fulfill(content_type="text/html; charset=utf-8", body=CORPS if r.request.url.endswith("/web") else AUTRE if r.request.url.endswith("/autre") else X.DELTA))

    def ouvrir(self, chemin="/web"):
        page = self.ctx.new_page()
        self.addCleanup(page.close)
        self.erreurs = []
        page.on("pageerror", lambda e: self.erreurs.append(str(e)))
        self.demandes.clear()
        page.goto(SITE + chemin)
        self.attendre(lambda: page.locator("atlas-porte").count() and page.locator("atlas-contours").count(), page)
        page.wait_for_timeout(700)   # les contours se posent au tour suivant
        p = Panneau(page)
        self.addCleanup(self.fermer_panneau, page, p)   # il est a la fenetre : il survivrait au test
        return page, p

    def identifiant(self):
        if not self.ctx.service_workers:
            self.ctx.wait_for_event("serviceworker")
        return self.ctx.service_workers[0].url.split("/")[2]

    def fermer_panneau(self, page, p):
        if not page.is_closed() and p.ouvert():
            p.cdp.send("Target.closeTarget", {"targetId": p.ouvert()[0]})
            self.attendre(lambda: not p.ouvert(), page)

    def attendre(self, condition, page, duree=8000):
        for _ in range(duree // 100):
            if condition():
                return
            page.wait_for_timeout(100)
        self.fail("rien au bout de %d s" % (duree / 1000))

    def dans(self, page, cible, x=60):
        page.locator(cible).scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        b = page.locator(cible).bounding_box()
        return b["x"] + x, b["y"] + b["height"] / 2

    def fiche(self, page, p):
        self.attendre(p.ouvert, page)
        self.attendre(lambda: p.js("!!document.querySelector('#detail .detail-head h2, #detail .detail-head h3')"), page)
        return p.js("document.querySelector('#detail').innerText")


class SiteTests(Navigateur):
    def test_un_clic_dans_le_texte_entoure_ouvre_la_fiche_de_la_carte(self):
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p1"))
        texte = self.fiche(page, p)
        self.assertIn("Suppression des impôts de production", texte)
        self.assertIn("Que prévoit la mesure pour les impôts des entreprises", texte)
        self.assertEqual(p.js("document.querySelector('#detail h1,#detail h2,#detail h3').closest('.detail-head') !== null"), True)
        self.assertEqual(self.erreurs, [])

    def test_le_site_garde_ses_gestes(self):
        """Lien, formulaire, demande de cookies, selection du texte : rien n'est retenu, rien n'est repondu a la place du visiteur."""
        page, p = self.ouvrir()
        page.locator("#lien").click()
        self.assertTrue(page.url.endswith("#ancre"))
        page.locator("#champ").fill("bonjour")
        page.locator("#envoi").click()
        x, y = self.dans(page, "#p2")
        page.mouse.move(x, y); page.mouse.down(); page.mouse.move(x + 150, y, steps=5); page.mouse.up()
        self.assertIn("impot", page.evaluate("String(getSelection())"))
        page.wait_for_timeout(500)
        self.assertEqual(p.ouvert(), [])
        self.assertTrue(page.locator("#cookies").is_visible())
        self.assertIn("envoye", page.evaluate("suivi"))
        self.assertNotIn("refuser", page.evaluate("suivi"))
        page.locator("#menu").click()
        page.wait_for_url(SITE + "/delta")

    def test_la_page_n_est_pas_changee_et_rien_ne_part(self):
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p1"))
        self.fiche(page, p)
        self.assertEqual([u for u in self.demandes if not u.endswith("/favicon.ico")], [SITE + "/web"])
        sans = page.evaluate("""() => { const d = document.documentElement.cloneNode(true); d.querySelectorAll('atlas-contours,atlas-porte').forEach(e => e.remove()); return d.outerHTML }""")
        self.assertEqual(sans, page.evaluate("t => new DOMParser().parseFromString(t, 'text/html').documentElement.outerHTML", CORPS))
        self.assertEqual(page.evaluate("[typeof Formes, typeof Ancrage, typeof CHEZ_LUI, typeof PORTE, localStorage.length, document.cookie]"), ["undefined"] * 4 + [0, ""])
        self.assertEqual(p.js(f"fetch('{SITE}/fuite').then(() => 'parti', () => 'refuse')"), "refuse")

    def test_sur_un_fond_sombre_le_contour_prend_les_couleurs_sombres(self):
        """L'arbre des contours est ferme : la couleur se lit sur l'image, a l'endroit du filet."""
        import io
        from PIL import Image
        page, p = self.ouvrir()
        page.evaluate("p1.style.cssText = 'background:#000;color:#fff;padding:12px;margin:0'")
        page.mouse.click(*self.dans(page, "#p1"))   # garde, le filet a deux pixels pleins
        self.attendre(p.ouvert, page)
        page.wait_for_timeout(2000)
        im = Image.open(io.BytesIO(page.locator("#p1").screenshot())).convert("RGB")
        filet = max(max(im.getpixel((x, y))) for x in range(60, 200, 20) for y in range(8, 17))   # au-dessus des lettres
        self.assertGreater(filet, 180)   # la couleur claire du candidat n'y donnerait que 154

    def test_le_panneau_mene_dans_la_page(self):
        page, p = self.ouvrir()
        page.mouse.click(page.evaluate("innerWidth") - 16, page.evaluate("innerHeight") * .38 + 22)   # la languette, dans un arbre ferme
        self.attendre(p.ouvert, page)
        self.attendre(lambda: p.js("document.querySelectorAll('.pg-liste li button').length") == 4, page)
        self.assertIn("citation introuvable dans la page d’aujourd’hui", p.js("document.querySelector('#detail details').textContent"))
        self.assertEqual(p.js("typeof PIRATE"), "undefined")   # un titre reste du texte
        haut = page.evaluate("scrollY")
        p.js("[...document.querySelectorAll('.pg-liste li button')].find(b => b.textContent === 'Impôt sur la fortune').click()")
        self.assertIn("Impôt sur la fortune", self.fiche(page, p))
        self.attendre(lambda: page.evaluate("scrollY") > haut + 200, page)
        r = page.evaluate("(() => { const b = p2.getBoundingClientRect(); return b.top >= 0 && b.bottom <= innerHeight })()")
        self.assertTrue(r)
        p.js("document.querySelector('.pg-pas button:last-child').click()")
        self.attendre(lambda: "Impôts gardés" in p.js("document.querySelector('#detail').innerText"), page)
        liens = p.js("[...document.querySelectorAll('#detail a[href]')].map(a => [a.href, a.target])")
        self.assertTrue(liens and all(h.startswith((ATLAS, SITE)) and t == "_blank" for h, t in liens), liens)

    def test_le_site_change_de_page_sans_la_recharger(self):
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p1"))
        self.fiche(page, p)
        page.evaluate("scrollTo(0, 0)")
        page.locator("#passer").click()
        self.attendre(lambda: "Isolation" in p.js("document.body.innerText"), page)
        self.assertEqual(page.evaluate("['atlas-contours','atlas-porte'].map(n => document.querySelectorAll(n).length)"), [1, 1])
        page.locator("#hors").click()
        self.attendre(lambda: "Aucune proposition de l’Atlas dans cet onglet" in p.js("document.body.innerText") and not page.locator("atlas-porte, atlas-contours").count(), page)
        self.assertEqual(self.erreurs, [])

    # --- miroir

    def traces(self, page):
        """Contours d'une page : identifiant -> (relation, classes). Le protocole de Chrome voit dans l'arbre ferme, le site non."""
        def noeuds(n):
            yield n
            for k in ("children", "shadowRoots"):
                for x in n.get(k, ()):
                    yield from noeuds(x)
        out = {}
        cdp = page.context.new_cdp_session(page)
        for n in noeuds(cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})["root"]):
            a = dict(zip(*[iter(n.get("attributes", []))] * 2))
            if "pg-trace" in a.get("class", "").split():
                out[a["data-id"]] = (a.get("data-rel"), set(a["class"].split()) - {"pg-trace"})
        cdp.detach()
        return out

    def en_face(self, titre="Impôt sur la fortune"):
        """La page de Bob, une proposition gardee, puis Dan en face, choisi parmi ceux qui parlent du sujet."""
        page, p = self.ouvrir()
        page.mouse.click(page.evaluate("innerWidth") - 16, page.evaluate("innerHeight") * .38 + 22)
        self.attendre(p.ouvert, page)
        self.attendre(lambda: p.js("document.querySelectorAll('.pg-liste li button').length") == 4, page)
        p.js(f"[...document.querySelectorAll('.pg-liste li button')].find(b => b.textContent === {json.dumps(titre)}).click()")
        self.attendre(lambda: p.js("!!document.querySelector('.pg-ailleurs button')"), page)
        p.js("document.querySelector('.px-tete button').click()")
        self.assertIn("Qui mettre en face de Bob Bravo", p.js("document.querySelector('#detail').innerText"))
        p.js("[...document.querySelectorAll('#detail .pg-ailleurs button')].find(b => b.textContent.includes('Delta')).click()")
        self.attendre(lambda: any(x.url.endswith("/autre") for x in self.ctx.pages), page)
        b = next(x for x in self.ctx.pages if x.url.endswith("/autre"))
        self.addCleanup(lambda: b.is_closed() or b.close())
        self.attendre(lambda: p.js("!!document.querySelector('.pg-verdict')"), page)
        return page, b, p

    def test_miroir_compare_et_colore_le_second_site(self):
        page, b, p = self.en_face()
        texte = p.js("document.querySelector('#detail').innerText")
        for mots in ("Bob Bravo", "Dan Delta", "Catégorie de réponse opposée", "Créer ou relever", "Supprimer", "non vérifié par une personne"):
            self.assertIn(mots.lower(), texte.lower())
        self.attendre(lambda: self.traces(b).get("m-d-2", (None,))[0] == "oppose", page)
        self.assertIn("garde", self.traces(b)["m-d-2"][1])
        self.assertEqual({rel for rel, _ in self.traces(page).values()}, {None})   # les couleurs de relation ne sont que dans B
        self.attendre(lambda: b.evaluate("(() => { const r = d2.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight })()"), page)
        # une autre proposition de A : B suit, et la couleur change
        page.mouse.click(*self.dans(page, "#p1"))
        self.attendre(lambda: self.traces(b)["m-d-2"][0] == "meme", page)
        self.attendre(lambda: "Même catégorie de réponse" in p.js("document.querySelector('.pg-verdict').innerText"), page)
        self.assertEqual({u for u in self.demandes if not u.endswith("/favicon.ico")}, {SITE + "/web", SITE + "/autre"})
        self.assertEqual(self.erreurs, [])

    def test_miroir_inverse_puis_quitte_en_gardant_l_onglet_d_origine(self):
        page, b, p = self.en_face()
        p.js("document.querySelector('.px-tete [aria-label=\"Inverser A et B\"]').click()")
        self.attendre(lambda: self.traces(page).get("m-b-2", (None,))[0] == "oppose" and self.traces(b)["m-d-2"][0] is None, page)
        p.js("document.querySelector('.px-tete [aria-label=\"Quitter le miroir\"]').click()")
        self.attendre(b.is_closed, page)
        self.assertFalse(page.is_closed())
        self.attendre(lambda: {rel for rel, _ in self.traces(page).values()} == {None}, page)
        self.attendre(lambda: "Bob Bravo" in p.js("document.querySelector('.px-tete').innerText") and p.js("!document.querySelector('.px-face')"), page)

    def test_miroir_un_choix_dans_b_mene_a_au_meme_sujet(self):
        """Et rien ne revient en arriere : A, mene par B, ne reprend pas la main sur ce qui vient d'y etre choisi."""
        page, b, p = self.en_face()
        garde = lambda x: {i for i, (_, c) in self.traces(x).items() if "garde" in c}
        p.js("document.querySelector('.px-tete [aria-label=\"Inverser A et B\"]').click()")   # B est la page de Bob, qui a d'autres sujets
        self.attendre(lambda: self.traces(b)["m-d-2"][0] is None and self.traces(page)["m-b-2"][0], page)
        page.keyboard.press("Escape"); b.keyboard.press("Escape")
        self.attendre(lambda: not garde(page) and not garde(b), page)
        page.mouse.click(*self.dans(page, "#p1"))
        self.attendre(lambda: garde(b) == {"m-d-2"}, page)
        choisi = garde(page)
        self.assertEqual(len(choisi), 1)
        page.wait_for_timeout(800)
        self.assertEqual((garde(page), garde(b)), (choisi, {"m-d-2"}))
        # sans le suivi, chacun reste ou il est
        p.js("[...document.querySelectorAll('.pg-barre button')].find(x => x.textContent === 'Suivre le sujet').click()")
        b.keyboard.press("Escape"); self.attendre(lambda: not garde(b), page)
        page.mouse.click(*self.dans(page, "#p2"))
        self.attendre(lambda: garde(page) not in (choisi, set()), page)
        page.wait_for_timeout(500)
        self.assertEqual(garde(b), set())
        self.assertEqual(self.erreurs, [])

    def test_miroir_s_arrete_si_le_second_onglet_est_ferme(self):
        page, b, p = self.en_face()
        b.close()
        self.attendre(lambda: p.js("!document.querySelector('.px-face')") and "Impôt sur la fortune" in p.js("document.querySelector('#detail').innerText"), page)
        self.assertEqual(self.erreurs, [])

    def test_miroir_dans_la_meme_fenetre_quand_le_navigateur_le_permet(self):
        """Chrome 155 et suivants. Le Chromium des tests est plus ancien : la commande est remplacee, on verifie ce qu'on lui demande."""
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p2"))
        self.fiche(page, p)
        p.js("chrome.tabs.createSplit = async l => { window.DEMANDE = await Promise.all(l.map(async id => { const t = await chrome.tabs.get(id); return [t.index, t.windowId, t.active] })); return 7 }; 1")
        self.attendre(lambda: p.js("!!document.querySelector('.pg-ailleurs button')"), page)
        fenetres, avant = p.js("chrome.windows.getAll().then(l => l.length)"), len(self.ctx.pages)
        p.js("document.querySelector('.pg-ailleurs button').click()")
        self.attendre(lambda: p.js("!!window.DEMANDE"), page)
        (i, f, actif), (j, g, second) = p.js("DEMANDE")
        self.assertEqual((j, g, actif, second, p.js("chrome.windows.getAll().then(l => l.length)")), (i + 1, f, True, False, fenetres))
        self.attendre(lambda: len(self.ctx.pages) == avant + 1, page)
        b = self.ctx.pages[-1]
        self.addCleanup(lambda: b.is_closed() or b.close())
        b.goto(SITE + "/autre")   # le faux site n'est pas servi a un onglet ouvert derriere : la page arrive en retard, le panneau s'y branche
        self.attendre(lambda: self.traces(b).get("m-d-2", (None,))[0] == "oppose", page)

    # --- PDF d'origine

    def ouvrir_pdf(self):
        page = self.ctx.new_page()
        self.addCleanup(page.close)
        self.erreurs = []
        page.on("pageerror", lambda e: self.erreurs.append(str(e)))
        self.demandes.clear()
        page.goto(f"chrome-extension://{self.identifiant()}/lecteur.html?cle={self.cles['pdf']}")
        p = Panneau(page)
        self.addCleanup(self.fermer_panneau, page, p)
        self.attendre(lambda: page.locator(".pg-trace").count() and page.locator("atlas-porte").count(), page)
        return page, p

    def clic(self, page, uid):
        forme = page.locator(f'.pg-trace[data-id="{uid}"] .pg-forme').first
        forme.scroll_into_view_if_needed()
        b = forme.bounding_box()
        page.mouse.click(b["x"] + 25, b["y"] + 6)

    def test_pdf_lu_a_son_adresse_avec_les_contours_et_la_fiche(self):
        page, p = self.ouvrir_pdf()
        self.assertEqual({u for u in self.demandes if u.startswith("http")}, {SITE + "/pdf"})   # celui qui le publie, personne d'autre
        self.assertIn("PDF d’origine, chez exemple.invalid", page.locator("header").inner_text())
        self.assertIn("1 / 3", page.locator("header").inner_text())
        self.clic(page, "m-a-1")
        self.assertIn("Impôt sur les grandes entreprises", self.fiche(page, p))
        self.assertIn("garde", page.locator('.pg-trace[data-id="m-a-1"]').first.get_attribute("class"))
        page.mouse.move(5, 5)
        p.js("document.querySelector('.px-fiche .pg-barre button').click()")   # la liste : ce qui n'a pas de contour a sa raison
        self.attendre(lambda: p.js("!!document.querySelector('#detail details')"), page)
        self.assertIn("rien ne s’en voit sur la page", p.js("document.querySelector('#detail details').textContent"))
        p.js("[...document.querySelectorAll('.pg-liste li button')].find(b => b.textContent === 'Deux réacteurs par région').click()")
        self.attendre(lambda: page.evaluate("""(() => { const r = document.querySelector('.pg-trace.garde[data-id="m-a-2"] .pg-forme')?.getBoundingClientRect(); return !!r && r.top > 52 && r.bottom < innerHeight })()"""), page)
        self.assertEqual(self.erreurs, [])

    def test_pdf_un_seul_contour_autour_des_mots_cites(self):
        """Le contour entoure les mots que le lecteur a poses, a l'echelle de depart et agrandi."""
        page, p = self.ouvrir_pdf()
        ecart = """() => { const f = document.querySelector('.pg-trace[data-id="m-a-1"] .pg-forme').getBoundingClientRect(), l = [...document.querySelectorAll('.pg-mots span')].filter(e => /Creer un impot|entreprises du pays/.test(e.textContent)).map(e => e.getBoundingClientRect());
          return [l.length, Math.min(...l.map(r => r.left)) - f.left, Math.min(...l.map(r => r.top)) - f.top, f.bottom - Math.max(...l.map(r => r.bottom))] }"""
        for _ in range(2):
            n, *bords = page.evaluate(ecart)
            self.assertEqual(n, 2)
            self.assertTrue(all(-6 < x < 14 for x in bords), bords)
            page.get_by_role("button", name="Agrandir").click()
            page.wait_for_timeout(700)

    def test_miroir_un_pdf_face_a_un_site(self):
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p2"))
        self.fiche(page, p)
        self.attendre(lambda: p.js("!!document.querySelector('.pg-ailleurs button')"), page)
        self.assertIn("PDF", p.js("document.querySelector('.px-tete button').click(), document.querySelector('.px-tous').innerText"))
        p.js("[...document.querySelectorAll('.px-tous button')].find(b => b.closest('details').textContent.includes('Alpha')).click()")
        self.attendre(lambda: any("lecteur.html" in x.url for x in self.ctx.pages), page)
        b = next(x for x in self.ctx.pages if "lecteur.html" in x.url)
        self.addCleanup(lambda: b.is_closed() or b.close())
        self.attendre(lambda: b.locator('.pg-trace.garde[data-id="m-a-1"][data-rel="meme"]').count(), page)
        self.assertIn("Même catégorie de réponse", p.js("document.querySelector('.pg-verdict').innerText"))
        self.clic(b, "m-a-8")   # un choix dans le PDF mene le site au meme sujet, quand il en parle ; sinon il ne bouge pas
        self.attendre(lambda: "Écoles" in p.js("document.querySelector('#detail').innerText"), page)
        self.assertEqual(self.erreurs, [])

    def test_pdf_absent_le_dit_et_garde_les_liens(self):
        page = self.ctx.new_page()
        self.addCleanup(page.close)
        page.route(SITE + "/pdf", lambda r: r.fulfill(status=404, body=""))
        page.goto(f"chrome-extension://{self.identifiant()}/lecteur.html?cle={self.cles['pdf']}")
        page.get_by_role("heading", name="Ce PDF n’a pas pu être lu").wait_for()
        self.assertIn("404", page.locator("main").inner_text())
        self.assertEqual(page.locator("main a").evaluate_all("l => l.map(a => a.href)"), [SITE + "/pdf", ATLAS + "/candidats/a"])
        page.goto(f"chrome-extension://{self.identifiant()}/lecteur.html?cle=../../manifest")
        page.get_by_role("heading", name="Document inconnu").wait_for()

    def test_rien_n_est_enregistre_et_le_signalement_se_fait_sur_l_atlas(self):
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p2"))
        self.fiche(page, p)
        self.assertEqual(p.js("[...document.querySelectorAll('#detail .px-signaler a')].map(a => [a.href, a.target])"), [[f"{ATLAS}/#carte?proposition=m-b-2", "_blank"]])
        self.assertEqual(p.js("document.querySelectorAll('#detail form').length"), 0)
        self.assertEqual(p.js("document.querySelector('.px-pied a').href"), ATLAS + EX.PC.CONFIDENTIALITE)
        self.assertEqual(p.js("(async () => [localStorage.length, sessionStorage.length, document.cookie, (await indexedDB.databases()).length, (await caches.keys()).length, typeof chrome.storage])()"),
                         [0, 0, "", 0, 0, "undefined"])


class PubliqueTests(Navigateur):
    PUBLIQUE, ACCORD = True, False

    def test_les_pages_et_le_panneau_menent_au_site_public(self):
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p2"))
        self.fiche(page, p)
        self.assertIn("données du 24 décembre 2026", p.js("document.querySelector('.px-pied').innerText"))
        fenetre = self.ctx.new_page()   # la liste du bouton
        self.addCleanup(fenetre.close)
        fenetre.goto(p.js("chrome.runtime.getURL('pages.html')"))
        fenetre.locator("#liste section").first.wait_for()
        self.assertEqual(fenetre.locator("#liste section").first.locator("a").evaluate_all("l => l.map(a => a.href)"), [p.js(f"chrome.runtime.getURL('lecteur.html?cle={self.cles['pdf']}')")])
        texte = fenetre.locator("body").inner_text()
        for mots in ("lecteur de l’extension", "Données du 24 décembre 2026", "L’Atlas est indépendant"):
            self.assertIn(mots, texte)
        self.assertEqual(fenetre.locator("#confidentialite").get_attribute("href"), ATLAS + EX.PC.CONFIDENTIALITE)
        self.assertEqual(self.erreurs, [])

    def test_sans_accord_un_pdf_n_est_pas_demande(self):
        page = self.ctx.new_page()
        self.addCleanup(page.close)
        self.demandes.clear()
        page.goto(f"chrome-extension://{self.identifiant()}/lecteur.html?cle={self.cles['pdf']}")
        page.get_by_role("button", name="Autoriser et lire").wait_for()
        self.assertIn("exemple.invalid", page.locator("main").inner_text())
        self.assertEqual([u for u in self.demandes if u.startswith("http")], [])
        self.assertEqual(page.get_by_role("link", name="Ouvrir le PDF sans contours").get_attribute("href"), SITE + "/pdf")

    def test_le_panneau_ne_peut_joindre_personne(self):
        """Les hotes des PDF ne sont ouverts qu'au lecteur."""
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p2"))
        self.fiche(page, p)
        self.assertEqual(p.js(f"fetch('{SITE}/pdf').then(() => 'parti', () => 'refuse')"), "refuse")


if __name__ == "__main__":
    unittest.main()
