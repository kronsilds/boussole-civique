"""Extension de navigateur (extension_2027.py) : ce qu'elle contient, et ce qu'elle fait sur un site qui n'est pas a nous.

Aucun reseau : le site est fabrique et repondu par le navigateur de test. Les tests d'interface demandent un Chromium complet (celui de
Playwright, ou PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH) ; sans lui, ils sont sautes."""
import gzip
import hashlib
import http.server
import json
import os
import re
import shutil
import tempfile
import threading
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
<nav><a id="menu" href="/delta">Une autre page</a> <button id="passer">Passer sans recharger</button> <button id="hors">Hors du programme</button> <a id="pdf" href="/pdf?utm_source=exemple#page=2">PDF connu</a> <a id="pdfneuf" href="/pdf" target="_blank">PDF nouvel onglet</a> <a id="pdfinconnu" href="/inconnu.pdf">PDF inconnu</a></nav>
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
    CHEZ = ATLAS   # adresse de l'Atlas dans l'extension chargee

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
        d = PR.lire(cls.dir / EX.EXPORT)
        cls.piege = json.dumps(d).encode()   # un titre y porte une balise
        d = json.loads(json.dumps(d).replace("<img src=x onerror=PIRATE=1>", "<b class=x>PIRATE</b>"))   # inoffensif : ecrit comme du texte
        X.ecrire(cls.dir / EX.EXPORT, {**d, "meta": {**d["meta"], "genere_le": "2026-12-20T08:00:00+00:00"}})
        with unittest.mock.patch.object(EX, "SITES", ("exemple.invalid",)), unittest.mock.patch.object(EX, "HOTES_PDF", ("exemple.invalid",)):
            cls.fichiers = EX.fichiers(cls.dir, ("exemple.invalid",), cls.CHEZ)
            cls.lot = json.loads(gzip.decompress(cls.fichiers["donnees/lot.json.gz"]))
            # celle des magasins, avec les donnees du site public et non celles du dossier
            export = PR.lire(cls.dir / EX.EXPORT)
            cls.en_ligne = json.dumps({**export, "meta": {**export["meta"], "genere_le": "2026-12-24T18:33:07+00:00"}, "proposals": [p for p in export["proposals"] if "m-b-1" not in (p["id"], p.get("rv"))]}).encode()
            cls.publique = EX.fichiers(cls.dir, ("exemple.invalid",), ATLAS, cls.en_ligne, True)
            cls.lot_public = json.loads(gzip.decompress(cls.publique["donnees/lot.json.gz"]))
        cls.ext = cls.dir / "extension"
        contenus = dict(cls.publique if cls.PUBLIQUE else cls.fichiers)
        if cls.ACCORD:   # le navigateur de test ne sait pas repondre a la demande d'autorisation : la voici donnee d'avance
            m = json.loads(contenus["manifest.json"])
            m["host_permissions"] = m.pop("optional_host_permissions")
            contenus["manifest.json"] = json.dumps(m).encode()
        EX.ecrire(cls.ext, contenus)


class ContenuTests(Dossier):
    def test_deux_permissions_et_seulement_les_sites_choisis(self):
        m = json.loads(self.fichiers["manifest.json"])
        self.assertEqual(m["permissions"], ["alarms", "sidePanel"])
        self.assertEqual(m["content_scripts"][0]["matches"], ["https://exemple.invalid/*", "https://www.exemple.invalid/*"])
        self.assertEqual(m["content_scripts"][1]["matches"], ["https://exemple.invalid/*", "https://www.exemple.invalid/*", "https://atlas.invalid/*"])
        self.assertEqual(m["content_scripts"][1]["js"], ["navigation.js", "pdf_liens.js"])
        self.assertEqual(m["side_panel"], {"default_path": "panneau.html"})
        for cle in ("host_permissions", "optional_permissions", "web_accessible_resources", "externally_connectable"):
            self.assertNotIn(cle, m)
        csp = m["content_security_policy"]["extension_pages"]
        self.assertIn("default-src 'none'", csp)
        # les hotes des PDF, et eux seuls : demandes au visiteur le moment venu, jamais a l'installation, et fermes au panneau et a la liste
        self.assertEqual(m["optional_host_permissions"], ["https://exemple.invalid/*", "https://www.exemple.invalid/*"])
        self.assertIn("connect-src 'self' https://atlas.invalid/extension/donnees/1/ https://exemple.invalid https://www.exemple.invalid;", csp)
        self.assertNotRegex(csp, r"http:|\*|'unsafe-eval'")
        for page in ("panneau.html", "pages.html"):
            self.assertIn("content=\"connect-src 'self'; script-src 'self'\"", self.fichiers[page].decode(), page)
        self.assertEqual(EX.origines("static1.exemple.org"), ["https://static1.exemple.org/*"])

    def test_rien_ne_sait_appeler_un_serveur(self):
        """Le script du site n'a aucun moyen d'envoyer ; ceux de l'extension ne lisent que ses propres fichiers."""
        reseau = r"\bfetch\s*\(|XMLHttpRequest|sendBeacon|WebSocket|EventSource|new Image\b|importScripts|\beval\s*\(|new Function"
        self.assertNotRegex(self.fichiers["contenu.js"].decode(), reseau)
        for nom in ("panneau.js", "pages.js", "porte.js"):
            self.assertNotRegex(self.fichiers[nom].decode(), reseau, nom)
        self.assertEqual(re.findall(r"fetch\(([^)]*\))", self.fichiers["coffre.js"].decode()), ['moi("donnees/manifeste.json")', 'moi("donnees/lot.json.gz")'])
        # une seule demande sort, vers une adresse fixe, sans cookie ni page d'origine ni renvoi ailleurs
        lot = self.fichiers["lot.js"].decode()
        self.assertEqual(re.findall(r"fetch\(([^,)]*)", lot), ["chrome.runtime.getURL(\"donnees/manifeste.json\"", "ICI + nom"])
        self.assertIn('credentials: "omit", referrerPolicy: "no-referrer", redirect: "error"', lot)
        self.assertEqual(re.findall(r"demander\(\"([^\"]+)\"", lot), ["manifeste.json", "lot.json.gz"])
        self.assertEqual(re.findall(r"importScripts\((.*)\)", self.fichiers["fond.js"].decode()), ['"adresse.js", "coffre.js", "lot.js", "navigation.js"'])
        self.assertNotIn("lot.js", self.fichiers["panneau.html"].decode() + self.fichiers["pages.html"].decode() + self.fichiers["lecteur.html"].decode())
        self.assertNotRegex(lot + self.fichiers["coffre.js"].decode() + self.fichiers["fond.js"].decode(), r"innerHTML|\beval\s*\(|new Function|XMLHttpRequest|sendBeacon")

    def test_aucun_document_de_candidat_dans_le_dossier(self):
        """Des citations deja publiees et quelques mots autour ; ni la page archivee, ni une image, ni un PDF."""
        self.assertFalse([n for n in self.fichiers if n.endswith((".html", ".pdf", ".bin", ".webp", ".jpg")) and n not in ("panneau.html", "pages.html", "lecteur.html")])
        tout = json.dumps({k: v for k, v in self.lot.items() if k != "atlas"}, ensure_ascii=False).encode()
        for ailleurs in ((X.SUITE[3:78] * 2).encode(), b"tiers.invalid", b"href="):
            self.assertNotIn(ailleurs, tout)
        d = self.lot["documents"][self.cles["web"]]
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
        # les fiches : celles de l'export, dans les seuls champs que la fiche montre
        export = json.loads((self.dir / "donnees/donnees_interface_2027.json").read_bytes())
        self.assertEqual(self.lot["atlas"]["proposals"], [{k: v for k, v in x.items() if k in EX.CHAMPS} for x in export["proposals"]])
        self.assertEqual(set(self.lot["atlas"]), {"meta", "schema", "themes", "sous_themes", "candidates", "proposals"})
        self.assertFalse({"ctx", "cx", "original", "tb"} & EX.CHAMPS)
        self.assertNotRegex(self.fichiers["panneau.html"].decode(), r"<script(?![^>]*\bsrc=)")

    def test_les_pages_se_retrouvent_par_leur_adresse(self):
        p = self.lot
        self.assertEqual(set(p["adresses"].values()), {self.cles["web"], self.cles["delta"], self.cles["autre"]})   # jamais le PDF
        for url in ("https://www.exemple.invalid/web/", "https://exemple.invalid/web#haut"):
            self.assertEqual(EX.adresse_nue(url), "exemple.invalid/web")
        self.assertTrue(all("ou" not in x for x in p["pages"]))   # dit seulement quand deux pages ont le meme titre
        self.assertEqual(EX.adresse_nue("https://exemple.invalid/web?p=2"), "exemple.invalid/web?p=2")

    def test_toutes_les_fiches_sans_contour_restent_lisibles(self):
        p = self.lot
        absentes = {x["id"]: x for x in p["sans_contour"]}
        self.assertEqual(set(absentes), {x["id"] for x in p["atlas"]["proposals"]} - set(p["places"]))
        self.assertEqual(p["nombres"]["sans_contour"], len(absentes))
        self.assertTrue(all(x["raison"] in ("hors_catalogue","citation_modifiee","ancrage_non_verifie","source_non_preparee") for x in absentes.values()))
        self.assertTrue(all(x["cles"] == sorted(set(x["cles"])) for x in absentes.values()))

    def test_tous_les_candidats_y_sont_par_leur_site_ou_par_l_atlas(self):
        """Un PDF s'ouvre dans le lecteur de l'extension, qui va le chercher ou il est publie : aucun lien vers une copie."""
        p = self.lot
        self.assertEqual([c["id"] for c in p["candidats"]], ["a", "b", "d"])
        self.assertEqual([(x["c"], x["url"], x.get("pdf")) for x in p["pages"] if x["c"] == "a"], [("a", SITE + "/pdf", 1)])
        d = self.lot["documents"][self.cles["pdf"]]
        self.assertEqual(d["url"], f"{SITE}/pdf")
        self.assertTrue(all(f["p"] in (1, 2, 3) for x in d["propositions"] for f in x["f"]))
        self.assertNotIn(b"/programme/", b"".join(v for n, v in self.fichiers.items() if n.startswith(("pages.", "panneau.", "lecteur."))) + json.dumps(self.lot).encode())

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
        pages = {p["cle"]: p for p in self.lot["pages"]}
        self.assertEqual(pages[self.cles["autre"]]["s"], {"impots": 1})
        self.assertEqual(pages[self.cles["web"]]["s"]["impots"], 4)   # la reprise compte avec sa reference
        self.assertEqual((self.lot["sujets"]["d"]["impots"], self.lot["places"]["m-d-2"]), (1, [self.cles["autre"]]))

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
        passages = [f for d in self.lot["documents"].values() for p in d["propositions"] for f in p["f"]]
        self.assertTrue(any("av" not in f for f in passages))

    def test_la_version_publique_ne_dit_que_ce_que_le_site_en_ligne_dit(self):
        m = json.loads(self.publique["manifest.json"])
        self.assertEqual((m["name"], m["homepage_url"], m["permissions"]), (EX.NOM_PUBLIC, ATLAS + "/", ["alarms", "sidePanel"]))
        self.assertLessEqual(len(m["description"]), 132)   # limite des magasins
        self.assertNotIn("Chrome", m["name"] + m["description"])   # Edge refuse le nom d'un autre navigateur
        self.assertEqual(self.lot_public["instantane"], hashlib.sha256(self.en_ligne).hexdigest())
        self.assertNotIn('"m-b-1"', json.dumps(self.lot_public))
        self.assertIn('"m-b-1"', json.dumps(self.lot))
        self.assertEqual(self.publique["adresse.js"].decode(), f'const ATLAS = "{ATLAS}";\nconst ETOILE_ATLAS = "{EX.etoile()}";\n')
        tout = b"".join(v for n, v in self.publique.items() if not n.startswith(("atlas/", "pdfjs/", "pdf/")) and not n.endswith((".gz", ".png")))
        for interdit in ("127.0.0.1", "localhost", "(essai)", "Essai local"):
            self.assertNotIn(interdit.encode(), tout, interdit)

    def test_une_page_dont_plus_rien_n_est_publie_n_y_est_pas(self):
        vide = json.loads(self.en_ligne)
        vide["proposals"] = [p for p in vide["proposals"] if p["c"] != "d"]
        with unittest.mock.patch.object(EX, "SITES", ("exemple.invalid",)), unittest.mock.patch.object(EX, "HOTES_PDF", ("exemple.invalid",)):
            f = EX.fichiers(self.dir, ("exemple.invalid",), ATLAS, json.dumps(vide).encode(), True)
        self.assertEqual({p["c"] for p in json.loads(gzip.decompress(f["donnees/lot.json.gz"]))["pages"]}, {"a", "b"})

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
        for mots in ("n’envoie rien de ce que vous lisez", "toutes les six heures", "adresse IP", "Elle ne dépend jamais d’une page que vous ouvrez", "panneau latéral", "usage limité", "Limited Use", "contact@"):
            self.assertIn(mots, page)
        self.assertIn(f'href="https://atlas.invalid{EX.PC.CONFIDENTIALITE}"', page)
        for f in ("web/extension/pages.js", "web/extension/panneau.js"):
            self.assertIn(EX.PC.CONFIDENTIALITE, (ICI / f).read_text(encoding="utf-8"))
        code = "".join(self.fichiers[f].decode() for f in ("contenu.js", "fond.js", "panneau.js", "pages.js", "lecteur.js", "coffre.js", "lot.js"))
        self.assertNotRegex(code.replace(EX.RL.SCRIPTS[-1], ""), r"chrome\.(storage|cookies|history|identity|webRequest)|document\.cookie\s*=")
        self.assertNotRegex("".join(self.fichiers[f].decode() for f in ("contenu.js", "fond.js", "panneau.js", "pages.js", "lecteur.js")), r"indexedDB\.")   # le coffre seul range

    def test_un_texte_refuse_par_l_extension_arrete_la_publication(self):
        d = json.loads(self.piege)
        d["meta"]["genere_le"] = "2026-12-20T08:00:00+00:00"
        with unittest.mock.patch.object(EX, "SITES", ("exemple.invalid",)), self.assertRaisesRegex(SystemExit, "m-b-4/title"):
            EX.lot(self.dir, json.dumps(d).encode())
        regle = (ICI / "web/extension/lot.js").read_text(encoding="utf-8")
        for morceau in ("javascript|vbscript|data|file|blob|filesystem", "script|iframe|object|embed|svg|img|style|link|meta|base|form"):   # la meme regle des deux cotes
            self.assertIn(morceau, regle)
            self.assertIn(morceau, EX.EXECUTABLE.pattern)

    def test_memes_donnees_meme_version(self):
        """Dans deux processus dont les ensembles n'ont pas le meme ordre : une version qui change toute seule ferait tout retelecharger."""
        import subprocess, sys
        code = ("import sys, extension_2027 as E; from pathlib import Path; E.SITES = E.HOTES_PDF = ('exemple.invalid',); r = Path(sys.argv[1]); "
                "print(E.lot(r, (r / E.EXPORT).read_bytes())['version'])")
        vues = {subprocess.run([sys.executable, "-c", code, str(self.dir)], cwd=ICI, env={**os.environ, "PYTHONHASHSEED": str(n)}, capture_output=True, text=True, check=True).stdout.strip() for n in (1, 2, 3)}
        self.assertEqual(vues, {self.lot["version"]})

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
        self.cible = None

    def _recevoir(self, m):
        d = json.loads(m["message"])
        self.recus[d.get("id")] = d

    def ouvert(self):
        return [t["targetId"] for t in self.cdp.send("Target.getTargets")["targetInfos"] if "panneau.html" in t["url"] and (self.cible is None or t["targetId"] == self.cible)]

    def js(self, code):
        if not self.sid:
            self.cible = self.ouvert()[0]
            self.sid = self.cdp.send("Target.attachToTarget", {"targetId": self.cible, "flatten": False})["sessionId"]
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
    ACTIVER = True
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
        cls.lancement = lambda profil: pw.chromium.launch_persistent_context(str(profil), executable_path=executable, headless=False, no_viewport=True, locale="fr-FR", args=[
            "--headless=new", "--screen-info={1900x1000}", "--window-size=1300,900", f"--disable-extensions-except={cls.ext}", f"--load-extension={cls.ext}"])
        cls.brancher()
        cls.addClassCleanup(lambda: cls.ctx.close())

    @classmethod
    def brancher(cls):
        cls.ctx = cls.lancement(cls.dir / "profil")
        cls.demandes = []
        cls.ctx.on("request", lambda r: cls.demandes.append(r.url))
        octets = pdf(*X.PAGES)
        cls.ctx.route(re.compile("^https:"), lambda r: r.fulfill(content_type="application/pdf", body=octets) if r.request.url.endswith("/pdf") else r.fulfill(content_type="text/html; charset=utf-8", body=CORPS if r.request.url.endswith("/web") else AUTRE if r.request.url.endswith("/autre") else X.DELTA))
        if cls.ACTIVER:
            if not cls.ctx.service_workers: cls.ctx.wait_for_event("serviceworker")
            worker = cls.ctx.service_workers[0]
            if not worker.evaluate("Coffre.active()"):
                # Première utilisation réelle : l'accord se donne depuis le popup, pas en modifiant le stockage du navigateur.
                pop = cls.ctx.new_page(); pop.goto(worker.url.rsplit("/",1)[0]+"/pages.html")
                pop.get_by_role("button", name="J’accepte et j’active l’analyse locale").click()
                pop.locator("#liste section").first.wait_for(); pop.close()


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
        # Le panneau est lié à l’onglet et est fermé avec lui.
        return page, p

    def en_face(self, titre="Impôt sur la fortune"):
        """La page de Bob, une proposition gardee, puis Dan en face, choisi parmi ceux qui parlent du sujet."""
        page, p = self.ouvrir()
        page.mouse.click(page.evaluate("innerWidth") - 16, page.evaluate("innerHeight") * .38 + 22)
        self.attendre(p.ouvert, page)
        self.attendre(lambda: p.js("document.querySelectorAll('.pg-liste li button').length") == 4, page)
        p.js(f"[...document.querySelectorAll('.pg-liste li button')].find(b => b.textContent === {json.dumps(titre)}).click()")
        self.attendre(lambda: p.js("!!document.querySelector('.pg-ailleurs button')"), page)
        p.js("[...document.querySelectorAll('.px-tete button')].find(b => b.textContent === 'Miroir').click()")
        self.assertIn("Qui mettre en face de Bob Bravo", p.js("document.querySelector('#detail').innerText"))
        avant = set(self.ctx.pages)
        p.js("[...document.querySelectorAll('#detail .pg-ailleurs button')].find(b => b.textContent.includes('Delta')).click()")
        self.attendre(lambda: len(set(self.ctx.pages)-avant) == 1, page)
        b = next(iter(set(self.ctx.pages)-avant))
        # Déclenche le chargement du site fictif dans le second onglet réel, même si le navigateur retarde les requêtes des onglets inactifs.
        b.bring_to_front()
        b.wait_for_url(SITE + "/autre")
        page.bring_to_front()
        self.addCleanup(lambda: b.is_closed() or b.close())
        self.attendre(lambda: p.js("!!document.querySelector('.pg-verdict')"), page)
        return page, b, p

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


class ActivationTests(Navigateur):
    ACTIVER = False

    def test_activation_explicite_et_retrait_sans_trace_de_lecture(self):
        page=self.ctx.new_page(); self.addCleanup(page.close); page.goto(SITE+"/web")
        pop=self.ctx.new_page(); self.addCleanup(pop.close); pop.goto(f"chrome-extension://{self.identifiant()}/pages.html")
        pop.get_by_role("button",name="J’accepte et j’active l’analyse locale").wait_for()
        worker=self.ctx.service_workers[0]
        # Même un appel manuel de vérification ne doit rien déclencher avant l'accord.
        self.assertFalse(worker.evaluate("Coffre.active()"))
        self.assertTrue(pop.evaluate("chrome.runtime.sendMessage({quoi:'actualiser'})"))
        self.assertFalse(worker.evaluate("Coffre.etat().then(e=>!!e?.essai)"))
        self.assertEqual(page.locator("atlas-porte,atlas-contours").count(),0)
        pop.get_by_role("button",name="J’accepte et j’active l’analyse locale").click(); pop.locator("#liste section").first.wait_for()
        self.attendre(lambda:page.locator("atlas-porte").count() and page.locator("atlas-contours").count(),page)
        self.assertTrue(worker.evaluate("Coffre.active()"))
        pop.reload(); pop.locator("#liste section").first.wait_for()
        pop.get_by_role("button",name="Désactiver l’analyse locale").click()
        pop.get_by_role("button",name="J’accepte et j’active l’analyse locale").wait_for()
        self.attendre(lambda:not page.locator("atlas-porte,atlas-contours").count(),page)
        self.assertFalse(worker.evaluate("Coffre.active()"))
        self.assertEqual(worker.evaluate("Coffre.etat().then(e=>e.activation)"),0)
        page.reload(); page.wait_for_timeout(600); self.assertEqual(page.locator("atlas-porte,atlas-contours").count(),0)

    def test_lecteur_et_panneau_inactifs(self):
        for nom in ["lecteur.html?cle="+self.cles['pdf'],"panneau.html"]:
            p=self.ctx.new_page();self.addCleanup(p.close);p.goto(f"chrome-extension://{self.identifiant()}/"+nom)
            p.get_by_role("button",name="J’accepte et j’active l’analyse locale").wait_for()
            self.assertEqual(p.locator(".pg-page, #detail").count(),0)
            self.assertFalse(any(u.endswith('/pdf') for u in self.demandes))


class SiteTests(Navigateur):
    def setUp(self):
        # Le panneau natif est désormais persistant par fenêtre, même si le dernier onglet du test est fermé.
        # Chaque test commence avec le même état navigateur (panneau fermé), sans fermer un onglet en cours de test.
        page = self.ctx.pages[0]
        self.fermer_panneau(page, Panneau(page))
        for autre in self.ctx.pages[1:]:
            autre.close()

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

    def test_pdf_connu_ouvre_le_lecteur_et_garde_les_autres_onglets(self):
        page, p = self.ouvrir()
        autre, _ = self.ouvrir("/autre")
        page.bring_to_front()
        page.locator("#pdf").click()
        page.wait_for_url(re.compile(r"chrome-extension://.*/lecteur\.html\?"))
        self.assertIn(f"cle={self.cles['pdf']}", page.url)
        self.assertIn("page=2", page.url)
        self.assertEqual(autre.url, SITE + "/autre")

    def test_un_lien_pdf_depuis_le_site_atlas_ouvre_le_lecteur(self):
        page = self.ctx.new_page()
        self.addCleanup(page.close)
        page.route(ATLAS + "/sources", lambda r: r.fulfill(content_type="text/html", body=f'<a href="{SITE}/pdf#page=3">Lire la source</a>'))
        page.goto(ATLAS + "/sources")
        page.wait_for_timeout(600)
        page.get_by_text("Lire la source").click()
        page.wait_for_url(re.compile(r"chrome-extension://.*/lecteur\.html\?"))
        self.assertIn(f"cle={self.cles['pdf']}", page.url)
        self.assertIn("page=3", page.url)

    def test_pdf_connu_nouvel_onglet_et_pdf_inconnu_intact(self):
        page, p = self.ouvrir()
        with self.ctx.expect_page() as nouveau:
            page.locator("#pdfneuf").click()
        lecteur = nouveau.value
        self.addCleanup(lecteur.close)
        lecteur.wait_for_url(re.compile(r"chrome-extension://.*/lecteur\.html\?"))
        self.assertIn(f"cle={self.cles['pdf']}", lecteur.url)
        self.assertEqual(page.url, SITE + "/web")
        page.bring_to_front()
        page.locator("#pdfinconnu").click()
        page.wait_for_url(SITE + "/inconnu.pdf")

    def test_onglets_independants_le_choix_ne_modifie_que_son_onglet(self):
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p1"))
        self.assertIn("Suppression des impôts de production", self.fiche(page, p))
        id1 = p.js("chrome.windows.getCurrent().then(w=>chrome.tabs.query({active:true,windowId:w.id})).then(l=>l[0].id)")
        self.assertTrue(id1)
        autre, q = self.ouvrir("/autre")
        autre.bring_to_front()
        autre.mouse.click(*self.dans(autre, "#d2"))
        self.attendre(lambda: "Dan Delta" in self.fiche(autre, q), autre)
        self.assertEqual(p.cible, q.cible)  # même panneau natif, mais contexte de lecture différent
        self.assertNotEqual(id1, q.js("chrome.windows.getCurrent().then(w=>chrome.tabs.query({active:true,windowId:w.id})).then(l=>l[0].id)"))
        q.js("document.querySelector('.px-face').click()")
        self.attendre(lambda: q.js("!!document.querySelector('.px-chercher')"), autre)
        q.js("document.querySelector('.px-chercher').value='Ada Alpha'; document.querySelector('.px-chercher').dispatchEvent(new Event('input'))")
        q.js("[...document.querySelectorAll('.px-tous li:not([hidden]) button')].find(b => !b.closest('details').hidden).click()")
        autre.wait_for_url(re.compile(r"chrome-extension://.*/lecteur\.html\?"))
        self.assertIn(f"cle={self.cles['pdf']}", autre.url)
        self.assertEqual(page.url, SITE + "/web")
        page.bring_to_front()
        self.assertIn("garde", self.traces(page)["m-b-1"][1])
        self.attendre(lambda: "Suppression des impôts de production" in self.fiche(page,p), page)

    # --- miroir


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

    def test_miroir_autres_candidats_remplace_b_dans_la_meme_vue(self):
        page, b, p = self.en_face()
        liste = lambda: p.js("[...document.querySelectorAll('.px-autres-candidats button')].map(e=>e.getAttribute('aria-label'))")
        self.assertEqual(liste(), ["Comparer avec Ada Alpha en B"])
        # Le suivi optionnel peut être désactivé : le choix du candidat quand même mène au sujet voulu.
        p.js("[...document.querySelectorAll('.pg-barre button')].find(x => x.textContent === 'Suivre le sujet').click()")
        avant = set(self.ctx.pages)
        p.js("document.querySelector('.px-autres-candidats button').click()")
        self.attendre(lambda: 'lecteur.html' in b.url, page)
        b.bring_to_front(); page.bring_to_front()
        self.attendre(lambda: p.js("document.querySelectorAll('.px-face')[1]?.getAttribute('aria-label')") == "En face : Ada Alpha. Changer", page)
        self.attendre(lambda: b.locator('.pg-trace.garde[data-id="m-a-1"]').count(), page)
        self.assertEqual(set(self.ctx.pages), avant)
        self.assertIn("garde", self.traces(page)["m-b-2"][1])
        self.assertEqual(liste(), ["Comparer avec Dan Delta en B"])
        self.assertEqual(self.erreurs, [])

    def test_miroir_fiche_b_autres_candidats_remplace_a(self):
        page, b, p = self.en_face()
        p.js("document.querySelector('.pg-barre [aria-label=\"Fiche entière : Dan Delta\"]').click()")
        self.attendre(lambda: p.js("document.querySelector('.px-autres-candidats button')?.getAttribute('aria-label')") == "Comparer avec Ada Alpha en A", page)
        avant = set(self.ctx.pages)
        p.js("document.querySelector('.px-autres-candidats button').click()")
        self.attendre(lambda: 'lecteur.html' in page.url, page)
        self.attendre(lambda: page.locator('.pg-trace.garde[data-id="m-a-1"]').count(), page)
        self.assertEqual(set(self.ctx.pages), avant)
        self.assertEqual(b.url, SITE + "/autre")
        self.assertIn("garde", self.traces(b)["m-d-2"][1])
        self.assertEqual(self.erreurs, [])

    def test_miroir_inverse_puis_quitte_en_gardant_l_onglet_d_origine(self):
        page, b, p = self.en_face()
        p.js("document.querySelector('.px-tete [aria-label=\"Inverser A et B\"]').click()")
        self.attendre(lambda: self.traces(page).get("m-b-2", (None,))[0] == "oppose" and self.traces(b)["m-d-2"][0] is None, page)
        p.js("document.querySelector('.px-tete [aria-label=\"Quitter le miroir\"]').click()")
        self.attendre(b.is_closed, page)
        self.assertFalse(page.is_closed())
        self.attendre(lambda: {rel for rel, _ in self.traces(page).values()} == {None}, page)
        self.attendre(lambda: "Bob Bravo" in p.js("document.querySelector('.px-tete').innerText") and p.js("document.querySelectorAll('.px-face').length === 1"), page)

    def test_la_citation_se_replie_quand_le_passage_est_entoure(self):
        """Comparaison : les résumés et l'analyse sont lisibles ; la citation exacte et la source sont déjà à l'écran. En fiche entière, elles restent accessibles."""
        page, b, p = self.en_face()
        texte = p.js("document.querySelector('#detail').innerText")
        self.assertIn("En bref : Impôt sur la fortune.", texte)
        self.assertIn("En bref : Baisse d’impôts.", texte)
        self.assertEqual(p.js("document.querySelectorAll('.pg-cote .fiche-lecture').length"), 2)
        self.assertEqual(p.js("document.querySelectorAll('.pg-cote .fiche-source,.pg-cote .px-passage,.pg-cote blockquote').length"), 0)
        # Les liens qui mènent à l'Atlas (origine exacte) portent l'icône ; pas la flèche générique.
        self.assertTrue(p.js("[...document.querySelectorAll('#detail .sj-actions a')].every(a => a.classList.contains('px-lien-atlas') && getComputedStyle(a,'::after').backgroundImage.includes('icone-32.png'))"))
        self.assertTrue(p.js("document.querySelector('.detail-head button.fil-lien.px-lien-atlas') !== null"))
        # Le passage n'est plus entouré : la preuve redevient accessible.
        p.js("[...document.querySelectorAll('.pg-barre button')].find(x => x.textContent === 'Contours').click()")
        self.attendre(lambda: p.js("document.querySelectorAll('.pg-cote .fiche-source').length") == 2, page)
        self.assertTrue(p.js("[...document.querySelectorAll('.pg-cote .fiche-source a')].every(a => !a.classList.contains('px-lien-atlas'))"))
        p.js("[...document.querySelectorAll('.pg-barre button')].find(x => x.textContent === 'Contours').click()")
        self.attendre(lambda: p.js("document.querySelectorAll('.pg-cote .fiche-source').length") == 0, page)
        p.js("document.querySelector('.px-tete [aria-label=\"Quitter le miroir\"]').click()")
        self.attendre(lambda: p.js("document.querySelector('.px-passage button')?.textContent") == "Passage entouré dans la page", page)
        page.evaluate("scrollTo(0, document.documentElement.scrollHeight)")
        vu = "(() => { const r = document.querySelector('#p2').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; })()"
        page.evaluate("document.body.style.paddingBottom = '3000px'")
        page.mouse.move(300,300); page.mouse.wheel(0,2900)  # un vrai geste met fin à la correction de largeur
        self.attendre(lambda: not page.evaluate(vu), page)
        p.js("document.querySelector('.px-passage button').click()")
        self.attendre(lambda: page.evaluate(vu), page)
        self.assertEqual(self.erreurs, [])

    def test_miroir_inverser_echange_aussi_les_places(self):
        """A reste a gauche. Ici, deux fenetres ; dans une vue partagee, l'onglet de droite passe avant l'autre."""
        page, b, p = self.en_face()
        places = "chrome.windows.getAll({ populate: true }).then(l => l.filter(f => f.tabs.length).map(f => [f.id, f.left, f.width]))"
        avant = {i: (x, l) for i, x, l in p.js(places)}
        bouton = "document.querySelector('.px-tete [aria-label=\\\"Inverser A et B\\\"]').click()"
        if len(avant) == 1:   # Chrome récent/Edge : vraie vue partagée, les deux onglets restent dans cette fenêtre.
            proprio = p.js("chrome.windows.getCurrent().then(w=>chrome.tabs.query({active:true,windowId:w.id})).then(l=>l[0].id)")
            onglets = "chrome.tabs.query({windowId:" + str(next(iter(avant))) + "}).then(l=>l.map(t=>[t.id,t.index,t.splitViewId ?? -1]))"
            ong = p.js(onglets)
            a = next(t for t in ong if t[0] == proprio)
            b = next(t for t in ong if t[0] != proprio and t[2] == a[2] and t[1] == a[1]+1)
            def indices():
                return {i: k for i,k,_ in p.js(onglets)}
            p.js(bouton)
            self.attendre(lambda: indices()[b[0]] < indices()[a[0]], page)
            self.assertEqual(p.js("document.querySelector('.px-face').getAttribute('aria-label')"), "En A : Dan Delta. Changer")
            p.js(bouton)
            self.attendre(lambda: indices()[a[0]] < indices()[b[0]], page)
        else:
            gauche, droite = sorted(avant, key=lambda i: avant[i][0])[-2:]
            p.js(bouton)
            def echangees():
                f = {i: (x, l) for i, x, l in p.js(places)}
                return f[droite][0] < f[gauche][0] and (f[droite][1], f[gauche][1]) == (avant[droite][1], avant[gauche][1])
            self.attendre(echangees, page)
            self.assertEqual(p.js("document.querySelector('.px-face').getAttribute('aria-label')"), "En A : Dan Delta. Changer")
            p.js(bouton)
            self.attendre(lambda: {i: x for i, x, _ in p.js(places)}[gauche] == avant[gauche][0], page)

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

    def test_miroir_le_programme_de_a_se_change_comme_celui_de_b(self):
        page, b, p = self.en_face()
        self.assertEqual(p.js("[...document.querySelectorAll('.px-face')].map(x => x.getAttribute('aria-label'))"), ["En A : Bob Bravo. Changer", "En face : Dan Delta. Changer"])
        p.js("document.querySelector('.px-face').click()")
        texte = p.js("document.querySelector('#detail').innerText")
        self.assertIn("Qui mettre en face de Dan Delta", texte)
        self.assertIn("SUR LE MÊME SUJET", texte.upper())
        self.assertEqual(p.js("[...document.querySelectorAll('.px-tous summary b')].map(x => x.textContent)"), ["Ada Alpha", "Bob Bravo"])   # pas celui d'en face
        p.js("[...document.querySelectorAll('#detail .pg-ailleurs button')].find(x => x.textContent.includes('Alpha')).click()")
        self.attendre(lambda: "lecteur.html" in page.url and page.locator('.pg-trace.garde[data-id="m-a-1"]').count(), page)   # et tout de suite au meme sujet
        self.attendre(lambda: "En A : Ada Alpha. Changer" == p.js("document.querySelector('.px-face').getAttribute('aria-label')") and p.js("!!document.querySelector('.pg-verdict')"), page)
        self.assertIn("garde", self.traces(b)["m-d-2"][1])   # B n'a pas bouge

    def test_sans_miroir_le_nom_ouvre_la_liste_des_programmes(self):
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p2"))
        self.fiche(page, p)
        p.js("document.querySelector('.px-face').click()")
        self.assertIn("Lire un autre programme", p.js("document.querySelector('#detail').innerText"))
        p.js("[...document.querySelectorAll('.px-tous button')].find(b => b.closest('details').textContent.includes('Delta')).click()")
        self.attendre(lambda: page.url.endswith(("/delta", "/autre")) and "Dan Delta" in p.js("document.querySelector('.px-tete').innerText"), page)
        self.assertEqual(len([x for x in self.ctx.pages if "exemple" in x.url]), 1)   # le meme onglet

    def test_le_passage_lu_reste_en_place_quand_la_page_change_de_largeur(self):
        """Panneau ou miroir ouvert puis ferme : le texte du dessus se remet en lignes, le passage garde ne part ni plus bas ni plus haut."""
        page, p = self.ouvrir()
        page.evaluate("""() => { document.body.style.width = 'auto'; for (const q of ['#p2', '#f']) { const t = document.createElement('div'); t.textContent = 'Un texte assez long pour changer de hauteur avec la largeur. '.repeat(160); document.querySelector(q).before(t) } }""")
        page.wait_for_timeout(900)
        haut, dehors = lambda: page.locator("#p2").bounding_box()["y"], lambda: page.evaluate("document.querySelector('#p2').offsetTop")
        x, y = self.dans(page, "#p2")
        avant, place = haut(), dehors()
        page.mouse.click(x, y)
        self.fiche(page, p)   # le panneau prend sa largeur
        self.attendre(lambda: dehors() > place + 200, page)
        page.wait_for_timeout(1100)
        self.assertAlmostEqual(haut(), avant, delta=6)
        self.fermer_panneau(page, p)
        self.attendre(lambda: abs(dehors() - place) < 5, page)
        page.wait_for_timeout(1100)
        self.assertAlmostEqual(haut(), avant, delta=6)
        page.mouse.move(300, 300)   # le visiteur est parti lire ailleurs : on ne le ramene pas au passage
        page.mouse.wheel(0, -1200)
        page.wait_for_timeout(400)
        ailleurs = haut()
        self.assertGreater(ailleurs, avant + 1000)
        self.assertEqual(self.erreurs, [])

    def test_miroir_s_arrete_si_le_second_onglet_est_ferme(self):
        page, b, p = self.en_face()
        b.close()
        self.attendre(lambda: p.js("document.querySelectorAll('.px-face').length === 1") and "Impôt sur la fortune" in p.js("document.querySelector('#detail').innerText"), page)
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

    def test_miroir_focus_b_puis_onglet_exterieur_retrouve_le_miroir(self):
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p2")); self.fiche(page, p)
        # Same-window split where supported; simulate only split creation elsewhere, not the side-panel or focus APIs.
        native=p.js("typeof chrome.tabs.createSplit === 'function'")
        p.js("if(typeof chrome.tabs.createSplit !== 'function') chrome.tabs.createSplit=async()=>7; 1")
        self.attendre(lambda: p.js("!!document.querySelector('.pg-ailleurs button')"), page)
        avant=set(self.ctx.pages)
        p.js("[...document.querySelectorAll('.pg-ailleurs button')].find(b=>b.textContent.includes('Delta')).click()")
        self.attendre(lambda: len(set(self.ctx.pages)-avant) == 1, page)
        b = next(iter(set(self.ctx.pages)-avant))
        self.addCleanup(lambda: b.is_closed() or b.close())
        b.goto(SITE+'/autre')
        self.attendre(lambda: p.js("!!document.querySelector('[aria-label=\"Quitter le miroir\"]')"), page)
        cible=p.cible
        largeur=b.evaluate("innerWidth")
        b.bring_to_front(); b.mouse.click(10,100) # geste ordinaire, aucune demande d’ouverture de panneau
        if native:
            b.wait_for_timeout(300)
            self.assertAlmostEqual(b.evaluate("innerWidth"),largeur,delta=8)
        b.mouse.click(*self.dans(b,"#d2"))
        self.attendre(lambda: p.js("!!document.querySelector('[aria-label=\"Quitter le miroir\"]')"), b)
        self.assertEqual(p.cible,cible)
        c,q=self.ouvrir("/web"); c.bring_to_front(); c.mouse.click(*self.dans(c,"#p1"))
        self.attendre(lambda: q.js("!document.querySelector('[aria-label=\"Quitter le miroir\"]')"), c)
        self.assertEqual(q.cible,cible)
        b.bring_to_front()
        self.attendre(lambda: p.js("!!document.querySelector('[aria-label=\"Quitter le miroir\"]')"), b)
        self.assertEqual(p.cible,cible)
        page.bring_to_front()
        self.attendre(lambda: p.js("!!document.querySelector('[aria-label=\"Quitter le miroir\"]')"), page)

    # --- PDF d'origine

    def ouvrir_pdf(self):
        page = self.ctx.new_page()
        self.addCleanup(page.close)
        self.erreurs = []
        page.on("pageerror", lambda e: self.erreurs.append(str(e)))
        self.demandes.clear()
        page.goto(f"chrome-extension://{self.identifiant()}/lecteur.html?cle={self.cles['pdf']}")
        p = Panneau(page)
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
        source = p.js("document.querySelector('.fiche-source a')?.href")
        self.assertIn(f"lecteur.html?cle={self.cles['pdf']}", source)
        self.assertIn("page=1", source)
        self.assertIn("garde", page.locator('.pg-trace[data-id="m-a-1"]').first.get_attribute("class"))
        page.mouse.move(5, 5)
        p.js("document.querySelector('.px-fiche .pg-barre button').click()")   # la liste : ce qui n'a pas de contour a sa raison
        self.attendre(lambda: p.js("!!document.querySelector('#detail details')"), page)
        self.assertIn("rien ne s’en voit sur la page", p.js("document.querySelector('#detail details').textContent"))
        p.js("[...document.querySelectorAll('.pg-liste li button')].find(b => b.textContent === 'Deux réacteurs par région').click()")
        self.attendre(lambda: page.evaluate("""(() => { const r = document.querySelector('.pg-trace.garde[data-id="m-a-2"] .pg-forme')?.getBoundingClientRect(); return !!r && r.top > 52 && r.bottom < innerHeight })()"""), page)
        self.assertEqual(self.erreurs, [])

    def test_pdf_la_ligne_lue_reste_en_place_quand_la_largeur_change(self):
        page, p = self.ouvrir_pdf()
        self.clic(page, "m-a-1")
        self.fiche(page, p)
        self.fermer_panneau(page, p)
        page.wait_for_timeout(900)
        lire = "(() => { const r = document.querySelectorAll('.pg-page')[1].getBoundingClientRect(); return [(innerHeight * .28 - r.top) / r.height, r.width] })()"
        page.evaluate("(() => { const r = document.querySelectorAll('.pg-page')[1].getBoundingClientRect(); scrollBy({ top: r.top + r.height * .5 - innerHeight * .28, behavior: 'instant' }) })()")
        page.wait_for_timeout(300)
        part, large = page.evaluate(lire)
        cdp = page.context.new_cdp_session(page)
        f = cdp.send("Browser.getWindowForTarget")
        self.addCleanup(cdp.send, "Browser.setWindowBounds", {"windowId": f["windowId"], "bounds": {"width": f["bounds"]["width"]}})
        cdp.send("Browser.setWindowBounds", {"windowId": f["windowId"], "bounds": {"width": 640}})
        self.attendre(lambda: page.evaluate(lire)[1] < large - 100, page)
        page.wait_for_timeout(300)
        self.assertAlmostEqual(page.evaluate(lire)[0], part, delta=.01)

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

    def test_pdf_le_zoom_se_voit_et_garde_sa_place(self):
        page, p = self.ouvrir_pdf()
        large, mots = (lambda: page.locator(".pg-page").first.bounding_box()["width"]), page.get_by_role("group", name="Taille du document")
        self.assertIn("100 %", mots.inner_text())
        self.clic(page, "m-a-1")
        self.fiche(page, p)   # le panneau ouvert retrecit la fenetre
        page.wait_for_timeout(500)
        depart = large()
        avant = page.locator('.pg-trace[data-id="m-a-1"] .pg-forme').first.bounding_box()
        page.mouse.move(avant["x"] + 25, avant["y"] + 6)
        page.keyboard.down("Control"); page.mouse.wheel(0, -240); page.keyboard.up("Control")   # sous le pointeur, le passage reste sous le pointeur
        self.attendre(lambda: large() > 1.15 * depart, page)
        page.wait_for_timeout(500)
        apres = page.locator('.pg-trace[data-id="m-a-1"] .pg-forme').first.bounding_box()
        self.assertLess(abs(apres["y"] - avant["y"]), 25)
        for _ in range(4):
            page.get_by_role("button", name="Agrandir").click()
        self.attendre(lambda: page.evaluate("Math.abs(document.querySelector('.pg-toile').width - document.querySelector('.pg-page').clientWidth) < 3"), page)   # redessine, net
        self.assertGreater(page.evaluate("document.documentElement.scrollWidth - innerWidth"), 200)   # on se deplace dans la page, la barre reste
        page.evaluate("scrollTo({ left: 9999, behavior: 'instant' })")
        b = page.locator("header").bounding_box()
        self.assertLess(abs(b["x"]), 1)
        self.assertAlmostEqual(b["width"], page.evaluate("document.documentElement.clientWidth"), delta=1)
        page.get_by_role("button", name="Ajuster à la largeur").click()
        self.assertAlmostEqual(large(), page.evaluate("document.documentElement.clientWidth"), delta=16)
        page.keyboard.press("Control+0")
        self.assertAlmostEqual(large(), depart, delta=1)

    def test_miroir_un_pdf_face_a_un_site(self):
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p2"))
        self.fiche(page, p)
        self.attendre(lambda: p.js("!!document.querySelector('.pg-ailleurs button')"), page)
        self.assertIn("PDF", p.js("[...document.querySelectorAll('.px-tete button')].find(b => b.textContent === 'Miroir').click(), document.querySelector('.px-tous').innerText"))
        p.js("[...document.querySelectorAll('.px-tous button')].find(b => b.closest('details').textContent.includes('Alpha')).click()")
        self.attendre(lambda: any("lecteur.html" in x.url for x in self.ctx.pages), page)
        b = next(x for x in self.ctx.pages if "lecteur.html" in x.url)
        self.addCleanup(lambda: b.is_closed() or b.close())
        self.attendre(lambda: b.locator('.pg-trace.garde[data-id="m-a-1"][data-rel="meme"]').count(), page)
        self.assertIn("Même catégorie de réponse", p.js("document.querySelector('.pg-verdict').innerText"))
        cible=p.cible
        b.bring_to_front(); b.mouse.click(10,100)
        self.assertIn(cible,p.ouvert())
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
        self.assertEqual(p.js("(async () => [localStorage.length, sessionStorage.length, document.cookie, (await indexedDB.databases()).map(b => b.name).join(), (await caches.keys()).length, typeof chrome.storage])()"),
                         [0, 0, "", "atlas", 0, "undefined"])
        # dans le coffre, des donnees publiques, deux heures et l’accord explicite : rien de la page visitee ni de ce qui a ete choisi
        etat = p.js("Coffre.etat()")
        self.assertLessEqual(set(etat), {"schema", "actif", "precedent", "date", "source", "embarque", "refusee", "essai", "verifie", "erreur", "activation"})
        self.assertEqual(etat["activation"], 1)
        self.assertNotIn("m-b-2", json.dumps(etat))


class DonneesTests(Navigateur):
    """Les donnees publiees par l'Atlas : un vrai petit serveur sur ce PC, que chaque test regle."""
    @classmethod
    def setUpClass(cls):
        cls.vues, cls.mode, cls.paquet = [], {}, {}

        class H(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"   # comme le site derriere Caddy : Chrome ne compare pas l'ETag d'une reponse HTTP/1.0

            def log_message(self, *a):
                pass

            def do_GET(self):
                nom = self.path.rsplit("/", 1)[1]
                cls.vues.append((self.path, dict(self.headers)))
                brut = cls.paquet.get(nom, b"")
                if cls.mode.get("coupe") == nom:   # la connexion tombe au milieu
                    self.send_response(200); self.send_header("Content-Length", str(len(brut))); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers()
                    self.wfile.write(brut[:len(brut) // 2]); self.wfile.flush(); self.close_connection = True; return
                etag = '"' + hashlib.sha256(brut).hexdigest()[:24] + '"'
                code = cls.mode.get("code") or (304 if self.headers.get("If-None-Match") == etag else 200)
                self.send_response(code)
                self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Cache-Control", "no-cache"); self.send_header("ETag", etag)
                if code == 302:
                    self.send_header("Location", "/ailleurs/" + nom)
                if code == 200:
                    self.send_header("Content-Length", str(len(brut)))
                elif code != 304:
                    self.send_header("Content-Length", "0")
                self.end_headers()
                if code == 200:
                    self.wfile.write(brut)
        serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        cls.addClassCleanup(serveur.server_close); cls.addClassCleanup(serveur.shutdown)
        cls.CHEZ = f"http://127.0.0.1:{serveur.server_address[1]}"
        super().setUpClass()

    def setUp(self):
        self.mode.clear(); self.paquet.clear(); self.paquet.update(EX.publier_lot(self.lot)); self.vues.clear()
        self.assertTrue(self.service("Lot.pret().then(() => true)"))

    def service(self, code):
        self.identifiant()
        return self.ctx.service_workers[0].evaluate(code)

    def actif(self):
        return self.service("Coffre.etat()")

    def nouveau(self, changer, **manifeste):
        """Un autre lot, publie dans les formes : seul son contenu peut etre faux."""
        l = json.loads(json.dumps(self.lot))
        changer(l)
        l["version"] = "2027-01-05-" + hashlib.sha256(json.dumps(l).encode()).hexdigest()[:12]
        publie = EX.publier_lot(l)
        if manifeste:
            publie["manifeste.json"] = json.dumps(json.loads(publie["manifeste.json"]) | manifeste).encode()
        self.paquet.update(publie)
        return l["version"]

    @staticmethod
    def titre(mots):
        def changer(l):
            for x in l["atlas"]["proposals"]:
                if x["id"] == "m-b-1":
                    x["title"] = mots
        return changer

    def actualiser(self):
        self.service("Lot.actualiser(true).then(() => true)")
        return self.actif()

    def test_une_mise_a_jour_entiere_puis_rien_tant_que_rien_ne_change(self):
        v = self.nouveau(self.titre("Un titre plus recent"))
        page = self.ctx.new_page(); self.addCleanup(page.close)
        page.goto(f"chrome-extension://{self.identifiant()}/pages.html")
        page.get_by_role("button", name="Actualiser").click()
        page.get_by_role("button", name="Afficher les nouvelles données").click()
        page.get_by_text("Vérifiées le").wait_for()
        e = self.actif()
        self.assertEqual((e["actif"], e["source"], e["erreur"]), (v, "atlas", None))
        self.assertEqual([c for c, _ in self.vues], ["/extension/donnees/1/manifeste.json", "/extension/donnees/1/lot.json.gz"])   # tout, d'un coup, sans dire quoi que ce soit
        for _, h in self.vues:
            self.assertFalse({"Cookie", "Referer", "Authorization"} & set(h))
        self.vues.clear(); self.actualiser()
        self.assertEqual([c for c, _ in self.vues], ["/extension/donnees/1/manifeste.json"])
        self.vues.clear(); self.service("Lot.actualiser().then(() => true)")
        self.assertEqual(self.vues, [])   # demarrage et minuterie coup sur coup : une seule demande par heure

    def test_rien_n_est_renvoye_si_rien_n_a_change(self):
        """Dans un navigateur sans reponses fabriquees (elles coupent son cache) : il compare l'ETag lui-meme et recoit un 304."""
        ctx = type(self).lancement(self.dir / "autre-profil")
        self.addCleanup(ctx.close)
        service = ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event("serviceworker")
        for _ in range(2):
            service.evaluate("Lot.actualiser(true).then(() => true)")
        self.assertEqual([c.rsplit("/", 1)[1] for c, _ in self.vues], ["manifeste.json"] * 2)   # meme version que le lot livre : lui n'est pas demande
        self.assertEqual(self.vues[1][1].get("If-None-Match"), '"' + hashlib.sha256(self.paquet["manifeste.json"]).hexdigest()[:24] + '"')
        self.assertIsNone(service.evaluate("Coffre.etat()")["erreur"])

    def test_visiter_une_page_ne_demande_rien(self):
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p2"))
        self.fiche(page, p)
        self.assertEqual(self.vues, [])

    def test_ce_qui_est_faux_est_refuse_et_l_ancien_reste(self):
        avant = self.actif()["actif"]
        pages = lambda l: l["documents"][self.cles["web"]]["propositions"]
        def vider(l): l["atlas"]["proposals"] = []
        def uid(l): l["atlas"]["proposals"][0]["id"] = "../m-1"
        def double(l): l["atlas"]["proposals"].append(dict(l["atlas"]["proposals"][0])); l["nombres"]["fiches"] += 1
        def orpheline(l): pages(l)[0]["id"] = "m-b-999"
        def script(l): l["atlas"]["proposals"][0]["title"] = "Bonjour <script>alert(1)</script>"
        def lien(l): l["atlas"]["proposals"][0]["url"] = "javascript:alert(1)"
        def vote(l): l["atlas"]["proposals"][0]["votes"] = [{"u": "ftp://exemple.invalid/"}]
        def couleur(l): l["documents"][self.cles["web"]]["candidat"]["color"] = "red;background:url(https://tiers.invalid)"
        def nombres(l): l["nombres"]["passages"] += 1
        def ailleurs(l): l["adresses"]["exemple.invalid/web"] = "inconnue-000000"
        for changer in (vider, uid, double, orpheline, script, lien, vote, couleur, nombres, ailleurs):
            with self.subTest(changer.__name__):
                self.nouveau(changer)
                e = self.actualiser()
                self.assertEqual((e["actif"], e["erreur"]["code"]), (avant, "invalide"))
        for quoi, code in (({"schema": 2}, "incompatible"), ({"extension_min": "9.0"}, "incompatible"), ({"taille": 10 ** 9}, "invalide"), ({"plus": 1}, "invalide"),
                           ({"sha256": "0" * 64}, "incomplet"), ({"taille_brute": 1000}, "invalide"), ({"instantane": "0" * 64}, "invalide"), ({"version": "2027-01-05-000000000000"}, "invalide")):
            with self.subTest(str(quoi)):
                self.nouveau(self.titre("Autre"), **quoi)
                e = self.actualiser()
                self.assertEqual((e["actif"], e["erreur"]["code"]), (avant, code))
        self.paquet["manifeste.json"] = b"<html>portail wifi</html>"
        self.assertEqual(self.actualiser()["erreur"]["code"], "invalide")
        self.paquet["manifeste.json"] = b" " * 5000
        self.assertEqual(self.actualiser()["erreur"]["code"], "invalide")
        self.assertEqual({k.split("/")[0] for k in self.service("Coffre.ouvrir().then(b => Coffre.attendre(b.transaction('lots').objectStore('lots').getAllKeys()))")} - {"etat", avant, self.actif()["precedent"]}, set())

    def test_coupures_et_reponses_inattendues(self):
        avant = self.actif()["actif"]
        v = self.nouveau(self.titre("Apres la coupure"))
        for mode, code in (({"code": 503}, "indisponible"), ({"code": 404}, "indisponible"), ({"code": 302}, "hors_ligne"), ({"coupe": "manifeste.json"}, "hors_ligne"), ({"coupe": "lot.json.gz"}, "hors_ligne")):
            with self.subTest(str(mode)):
                self.mode.clear(); self.mode.update(mode)
                e = self.actualiser()
                self.assertEqual((e["actif"], e["erreur"]["code"]), (avant, code))
        page = self.ctx.new_page(); self.addCleanup(page.close)
        page.goto(f"chrome-extension://{self.identifiant()}/pages.html")
        page.get_by_text("Ces données restent utilisables").wait_for()
        self.mode.clear()
        e = self.actualiser()   # la connexion revient
        self.assertEqual((e["actif"], e["erreur"]), (v, None))
        self.assertFalse(any("ailleurs" in c for c, _ in self.vues))   # un renvoi n'est pas suivi

    def test_deux_demandes_en_meme_temps_n_en_font_qu_une(self):
        v = self.nouveau(self.titre("Ensemble"))
        self.service("Promise.all([Lot.actualiser(true), Lot.actualiser(true), Lot.actualiser()]).then(() => true)")
        self.assertEqual((self.actif()["actif"], len(self.vues)), (v, 2))

    def test_une_ecriture_interrompue_ne_laisse_rien(self):
        avant = self.actif()
        code = self.service("""(async () => { const { manifeste, octets } = await Coffre.embarque(), l = await Lot.ouvrirLot(octets, manifeste);
          l.version = '2027-02-02-aaaaaaaaaaaa'; l.documents['zz-casse'] = { f: () => 1 };
          try { await Lot.ranger(l, {}); return 'range'; } catch (e) { return e.code; } })()""")
        self.assertEqual((code, self.actif()), ("stockage", avant))
        cles = self.service("Coffre.ouvrir().then(b => Coffre.attendre(b.transaction('lots').objectStore('lots').getAllKeys()))")
        self.assertFalse([c for c in cles if c.startswith("2027-02-02")])
        self.assertIn(avant["actif"] + "/index", cles)

    def test_miroir_un_choix_dans_b_ouvre_en_a_la_page_du_site_qui_en_parle(self):
        """La page ouverte en A n'a pas ce sujet, une autre du meme site l'a : A y va, choisit le passage et la comparaison se fait."""
        def changer(l):
            next(x for x in l["atlas"]["proposals"] if x["id"] == "m-b-4").update(st="logement")
            next(x for x in l["pages"] if x["cle"] == self.cles["web"])["s"].update(logement=1)
        v = self.nouveau(changer)
        self.assertEqual(self.actualiser()["actif"], v)
        page, b, p = self.en_face()   # Bob en A, Dan en B, a la page qui parle des impots
        p.js("document.querySelector('.px-tete [aria-label=\"Inverser A et B\"]').click()")
        self.attendre(lambda: self.traces(page)["m-b-2"][0], page)
        garde = lambda q, i: "garde" in (self.traces(q).get(i) or (None, ""))[1]
        page.mouse.click(*self.dans(page, "#p4"))
        self.attendre(lambda: garde(page, "m-b-4"), page)
        self.attendre(lambda: b.url.endswith("/delta") and garde(b, "m-d-1"), page)
        self.attendre(lambda: p.js("!!document.querySelector('.pg-verdict')"), page)
        page.wait_for_timeout(800)
        self.assertTrue(garde(page, "m-b-4"))   # B, qui a choisi, ne bouge pas
        page.mouse.click(*self.dans(page, "#p2"))   # et retour : le sujet d'avant est sur l'autre page
        self.attendre(lambda: b.url.endswith("/autre") and garde(b, "m-d-2"), page)
        self.assertEqual(self.erreurs, [])

    def test_une_autre_citation_que_le_passage_entoure_reste_ecrite(self):
        """La fiche cite parfois un autre passage que celui de la page : ce que la page ne montre pas ne se replie pas."""
        def changer(l): next(x for x in l["atlas"]["proposals"] if x["id"] == "m-b-2").update(quote="Une phrase lue dans un autre document.")
        self.nouveau(changer); self.actualiser()
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p2"))
        texte = self.fiche(page, p)
        self.assertIn("Une phrase lue dans un autre document.", texte)
        self.assertIn("n’est pas le passage entouré", texte)
        self.assertEqual(p.js("document.querySelectorAll('.px-passage').length"), 0)

    def _source_du_miroir(self, pdf_source=False):
        """Deux occurrences d'un même UID : une accroche dans le document lu, le texte exact ailleurs."""
        import copy
        uid, candidat, cle = ("m-d-2", "d", "d-abcdef") if pdf_source else ("m-b-2", "b", "b-abcdef")
        chemin = "/bob/pdf" if pdf_source else "/source-bob"
        quote = "Creer un impot sur les grandes entreprises du pays" if pdf_source else "Isoler tous les logements du pays en dix ans."
        url = SITE + chemin
        def changer(l):
            base = self.cles["pdf" if pdf_source else "delta"]
            page = copy.deepcopy(next(x for x in l["pages"] if x["cle"] == base))
            doc = copy.deepcopy(l["documents"][base])
            page.update(cle=cle, c=candidat, url=url, titre="Source précise", n=1, s={"impots":1})
            doc.update(cle=cle, url=url, titre="Source précise", candidat=copy.deepcopy(next(c for c in l["candidats"] if c["id"] == candidat)))
            ancre = {"q":quote, **({"p":1} if pdf_source else {})}
            original = next(y for x in l["documents"].values() for y in x["propositions"] if y["id"] == uid)
            doc["propositions"] = [{**original, "f":[ancre]}]
            l["pages"].append(page); l["documents"][cle]=doc; l["places"][uid].append(cle)
            if not pdf_source: l["adresses"]["exemple.invalid"+chemin]=cle
            l["nombres"]["pages"]+=1; l["nombres"]["propositions"]+=1; l["nombres"]["passages"]+=1
            next(x for x in l["atlas"]["proposals"] if x["id"]==uid).update(url=url+("#page=1" if pdf_source else ""), page=1 if pdf_source else None, quote=quote, src="Source précise")
        premier = self.ctx.pages[0]; self.fermer_panneau(premier, Panneau(premier))
        version = self.nouveau(changer); self.assertEqual(self.actualiser()["actif"],version)
        page, b, p = self.en_face()
        # Le choix initial de Dan dans le catalogue peut préférer l'occurrence source ; pour le test, revenir au document à accroche.
        if pdf_source and b.url != SITE+"/autre":
            b.goto(SITE+"/autre")
            self.attendre(lambda: "garde" in (self.traces(b).get("m-d-2") or (None,""))[1], page)
        cible, reste, autre_cote = (b, page, "B") if pdf_source else (page,b,"A")
        self.attendre(lambda: p.js(f"!!document.querySelector('.fiche-source a[data-cadre={autre_cote}]')"),page)
        self.assertIn("n’est pas le passage entouré",p.js("document.querySelector('#detail').innerText"))
        self.assertEqual(p.js("getComputedStyle(document.querySelector('.detail-head button.fil-lien.px-lien-atlas'),'::after').alignSelf"),"center")
        onglets=set(self.ctx.pages); reste_url=reste.url
        p.js(f"document.querySelector('.fiche-source a[data-cadre={autre_cote}]').click()")
        self.attendre(lambda: ('lecteur.html' in cible.url and 'page=1' in cible.url) if pdf_source else cible.url==url,page)
        cible.bring_to_front(); reste.bring_to_front()
        if pdf_source:self.attendre(lambda: cible.locator(f'.pg-trace.garde[data-id="{uid}"]').count(),reste)
        else:self.attendre(lambda: "garde" in (self.traces(cible).get(uid) or (None,""))[1],reste)
        self.assertEqual(set(self.ctx.pages),onglets); self.assertEqual(reste.url,reste_url)
        self.assertTrue(p.js("!!document.querySelector('[aria-label=\"Quitter le miroir\"]')"))
        self.assertNotIn("n’est pas le passage entouré",p.js("document.querySelector('#detail').innerText"))
        self.assertEqual(self.erreurs,[])

    def test_source_alternative_html_ouvre_dans_a(self):
        self._source_du_miroir()

    def test_source_alternative_pdf_ouvre_dans_b(self):
        self._source_du_miroir(pdf_source=True)

    def test_source_alternative_non_cataloguee_garde_lien_externe(self):
        def changer(l):next(x for x in l["atlas"]["proposals"] if x["id"]=="m-b-2").update(url="https://inconnu.invalid/autre",quote="Phrase non cataloguée.")
        premier=self.ctx.pages[0]; self.fermer_panneau(premier,Panneau(premier))
        version=self.nouveau(changer); self.assertEqual(self.actualiser()["actif"],version); page,b,p=self.en_face()
        self.attendre(lambda: p.js("document.querySelector('.pg-cote .fiche-source a[href]')?.href") == "https://inconnu.invalid/autre",page)
        self.assertEqual(p.js("document.querySelector('.pg-cote .fiche-source a[href]').href"),"https://inconnu.invalid/autre")
        self.assertEqual(p.js("document.querySelector('.pg-cote .fiche-source a[href]').target"),"_blank")
        self.assertFalse(p.js("!!document.querySelector('.pg-cote .fiche-source a[data-cadre]')"))

    def test_un_refus_n_est_pas_retelecharge_a_chaque_heure(self):
        def faux(l): l["nombres"]["fiches"] += 1
        self.nouveau(faux); self.actualiser(); self.vues.clear()
        self.service("Lot.actualiser().then(() => true)")
        self.service("(async () => { const b = await Coffre.ouvrir(), t = b.transaction('lots', 'readwrite').objectStore('lots'), e = await Coffre.attendre(t.get('etat')); await Coffre.attendre(t.put({ ...e, essai: Date.now() - 7 * 36e5 }, 'etat')); return true })()")
        self.service("Lot.actualiser().then(() => true)")
        self.assertEqual([c.rsplit("/", 1)[1] for c, _ in self.vues], ["manifeste.json"])

    def test_un_site_inconnu_de_l_extension_est_laisse_de_cote(self):
        """Une donnee ne peut pas ouvrir un site que l'extension installee n'a pas le droit de lire."""
        def ailleurs(l):
            cle = self.cles["autre"]
            for x in (l["documents"][cle], next(d for d in l["pages"] if d["cle"] == cle)):
                x["url"] = "https://nouveau.invalid/programme"
            pdf_ = self.cles["pdf"]
            for x in (l["documents"][pdf_], next(d for d in l["pages"] if d["cle"] == pdf_)):
                x["url"] = "https://nouveau.invalid/programme.pdf"
        v = self.nouveau(ailleurs)
        self.assertEqual(self.actualiser()["actif"], v)
        page = self.ctx.new_page(); self.addCleanup(page.close)
        page.goto(f"chrome-extension://{self.identifiant()}/pages.html")
        page.get_by_text("2 pages d’un site que cette version").wait_for()
        self.assertFalse([u for u in page.locator("#liste a").evaluate_all("l => l.map(a => a.href)") if "nouveau" in u or "lecteur" in u])
        page.goto(f"chrome-extension://{self.identifiant()}/lecteur.html?cle={pdf_}" if (pdf_ := self.cles["pdf"]) else "")
        page.get_by_role("heading", name="Document inconnu").wait_for()

    def test_un_panneau_ouvert_ne_melange_pas_deux_versions(self):
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p1"))
        ancien = p.js("(document.querySelector('.px-pied button').hidden)") if self.fiche(page, p) else None
        self.assertTrue(ancien)
        def changer(l):
            self.titre("Titre de la version deux")(l)
            for x in l["documents"][self.cles["web"]]["propositions"]:
                if x["id"] == "m-b-1":
                    x["title"] = "Titre de la version deux"
        v = self.nouveau(changer)
        self.assertEqual(self.actualiser()["actif"], v)
        self.attendre(lambda: not p.js("document.querySelector('.px-pied button').hidden"), page)
        self.assertNotIn("version deux", p.js("document.body.innerText"))   # la lecture en cours n'est pas derangee
        page.reload()   # la page relue recoit d'abord le nouveau lot, puis suit celui du panneau
        self.attendre(lambda: page.locator("atlas-porte").count() and p.js("document.querySelector('#detail').innerText.length > 40"), page)
        page.wait_for_timeout(600)
        page.mouse.click(*self.dans(page, "#p1"))
        self.attendre(lambda: "Suppression des impôts de production" in p.js("document.querySelector('#detail').innerText"), page)
        self.assertNotIn("version deux", p.js("document.body.innerText"))
        p.js("document.querySelector('.px-pied button').click()")
        page.wait_for_timeout(1200)
        page.mouse.click(*self.dans(page, "#p1"))
        self.attendre(lambda: "Titre de la version deux" in p.js("document.querySelector('#detail')?.innerText || ''"), page)
        self.assertEqual(self.erreurs, [])

    def test_redemarrage_sans_reseau_mise_a_jour_de_l_extension_et_coffre_abime(self):
        v = self.nouveau(self.titre("Garde apres redemarrage"))
        self.assertEqual(self.actualiser()["actif"], v)
        poser = "(async () => { const b = await Coffre.ouvrir(), t = b.transaction('lots', 'readwrite').objectStore('lots'), e = await Coffre.attendre(t.get('etat')); %s; return true })()"
        self.mode["code"] = 503
        def relancer():
            self.ctx.close(); type(self).brancher(); self.assertTrue(self.service("Lot.pret().then(() => true)"))
        relancer()
        self.assertEqual(self.actif()["actif"], v)
        page, p = self.ouvrir()
        page.mouse.click(*self.dans(page, "#p1"))
        self.assertIn("Garde apres redemarrage", self.fiche(page, p))
        page.close()
        # une nouvelle version de l'extension livre des donnees plus recentes que celles du coffre : elles prennent la place
        self.service(poser % "await Coffre.attendre(t.put({ ...e, embarque: 'autre', date: '2020-01-01T00:00:00+00:00' }, 'etat'))")
        relancer()
        self.assertEqual((self.actif()["actif"], self.actif()["source"]), (self.lot["version"], "extension"))
        self.service(poser % "await Coffre.attendre(t.delete(e.actif + '/index'))")
        relancer()   # coffre abime : le lot livre avec l'extension le repare
        self.assertTrue(self.service("Coffre.acces().then(a => a.part('index')).then(i => i.pages.length > 0)"))
        self.assertIsNotNone(self.service("Coffre.acces().then(a => a.etat)"))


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
