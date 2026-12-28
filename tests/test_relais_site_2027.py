"""Relais local de la page reelle d'un candidat (relais_site_2027.py) et son agent (web/programme_direct/agent.js). Aucun reseau : le site est
un faux, volontairement hostile.

Ce que ces tests protegent : le relais ne parle qu'aux hotes de la liste, en lecture, sans rien dire de l'Atlas ; la page du candidat ne lit
rien d'ici, n'envoie rien ailleurs et ne commande rien ; les contours tombent sur les mots cites, dans une page que ses scripts construisent."""
import gzip
import json
import socket
import subprocess
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

import paquet_constellation_2027 as PQ
import relais_site_2027 as RL
import serveur_constellation_2027 as SC
import test_programme_interface_2027 as TI

ICI = Path(RL.__file__).parent
SITE, POLICE = "exemple.invalid", "polices.invalid"
TETE = '<meta http-equiv="Content-Security-Policy" content="script-src \'none\'"><meta http-equiv="refresh" content="0;url=https://tiers.invalid/">'
PAGE = f"""<!doctype html><html><head><meta charset="utf-8">{TETE}<title>Bob</title>
<script src="https://{SITE}/js/avant.js" integrity="sha384-abc"></script><link rel="stylesheet" href="https://{POLICE}/p.css">
<style>body{{margin:0;font:18px/1.5 sans-serif}}header{{position:sticky;top:0;z-index:50;height:60px;background:#fc0}}main{{padding:20px}}.trou{{height:1500px}}.ferme{{height:0;overflow:hidden}}</style></head>
<body><header>En-tête du site</header><main><h1>Le programme de Bob Bravo</h1><div id="app">Chargement</div>
<p><a id="lien" href="https://{SITE}/suivi?x=1">Suivre</a> <a id="dehors" href="https://tiers.invalid/don">Donner</a> <a id="ancre" href="#bas">Bas</a></p>
<form action="https://{SITE}/envoi"><button id="envoyer">Envoyer</button></form>
<div class="trou"></div><button id="volet" aria-controls="zone" aria-expanded="false">Fiscalité</button>
<div id="zone" class="ferme"><p>Garder les impots au niveau actuel.</p></div><div class="trou" id="bas"></div></main>
<img src="https://tiers.invalid/pixel.gif"><script src="https://tiers.invalid/mesure.js"></script>
<script>self.__next_f=self.__next_f||[];self.__next_f.push([1,"T1c,https://{SITE}/compte"])</script>
<script src="/js/page.js"></script></body></html>"""
SCRIPT = """
const dit = document.documentElement.dataset, essai = (nom, f) => { try { dit[nom] = String(f()); } catch (e) { dit[nom] = "refus"; } };
essai("parent", () => window.parent === window); essai("haut", () => top.document.title); essai("cadre", () => window.frameElement);
localStorage.setItem("cle", "valeur"); essai("memoire", () => localStorage.getItem("cle") + localStorage.length); document.cookie = "a=1; path=/"; essai("temoin", () => document.cookie);
essai("adresse", () => { history.replaceState(null, "", location.href); history.replaceState(null, "", "https://tiers.invalid/"); return location.pathname; });
fetch(location.origin + "/api/lire").then(r => r.text()).then(t => dit.lu = t, () => dit.lu = "refus");
fetch(PORT_ATLAS + "/donnees/donnees_interface_2027.json").then(() => dit.atlas = "lu", () => dit.atlas = "refus");
fetch("https://tiers.invalid/envoi", { method: "POST", body: "x" }).then(() => dit.tiers = "parti", () => dit.tiers = "refus");
fetch("/envoi", { method: "POST", body: "x" }).then(r => dit.envoi = r.status, () => dit.envoi = "refus");
try { top.location = "https://tiers.invalid/vol"; } catch { dit.vol = "refus"; }
addEventListener("message", e => { dit.entendu = "oui"; });
document.addEventListener("DOMContentLoaded", () => setTimeout(() => {
  document.getElementById("app").innerHTML = "<p>Supprimer tous les <b>impots de <em>production</em></b> des entreprises.</p><p>Creer un impot sur les tres grandes fortunes.</p>";
  document.getElementById("volet").onclick = e => { document.getElementById("zone").className = ""; e.target.setAttribute("aria-expanded", "true"); };
}, 200));
"""


class FauxSite:
    """Ce que le relais croit etre le reste du monde. `vus` : tout ce qu'il a demande."""

    def __init__(self):
        self.vus, self.pages, self.panne = [], {}, False

    def __call__(self, hote, chemin, entetes):
        self.vus.append((hote, chemin, entetes))
        if self.panne:
            raise OSError("coupé")
        html = {"content-type": "text/html; charset=utf-8", "set-cookie": "suivi=1", "x-frame-options": "DENY", "content-security-policy": "frame-ancestors 'none'"}
        fixes = {(SITE, "/web"): (200, html, PAGE.encode()), (SITE, "/js/page.js"): (200, {"content-type": "text/javascript"}, SCRIPT.encode()),
                 (SITE, "/js/avant.js"): (200, {"content-type": "text/javascript"}, f'window.BASE = "https:\\/\\/{SITE}\\/x"; // https://{SITE}.pirate.invalid'.encode()),
                 (POLICE, "/p.css"): (200, {"content-type": "text/css", "content-encoding": "gzip"}, gzip.compress(f"@font-face{{font-family:x;src:url(//{POLICE}/x.woff2)}}".encode())),
                 (SITE, "/autre"): (200, html, b"<p>autre page</p>"), (SITE, "/api/lire"): (200, html, b"donnees du site"), (SITE, "/image"): (200, {"content-type": "image/png"}, b"\x89PNG"),
                 (SITE, "/part"): (302, {"location": "https://interne.invalid/secret"}, b""), (SITE, "/deplace"): (301, {"location": "/image"}, b""), (SITE, "/clair"): (302, {"location": f"http://{SITE}/image"}, b""),
                 (SITE, "/boucle"): (302, {"location": "/boucle"}, b""), (SITE, "/bombe"): (200, {"content-type": "text/css", "content-encoding": "gzip"}, gzip.compress(b"0" * (RL.TAILLE_MAX + 10)))}
        return {**fixes, **self.pages}.get((hote, chemin), (404, {"content-type": "text/plain"}, b"rien"))


def ouvrir_relais(cas, faux, port_atlas=1, documents=None):
    documents = documents or [{"cle": "bob", "format": "html", "url": f"https://{SITE}/web"}, {"cle": "pdf", "format": "pdf", "url": f"https://{SITE}/x.pdf"},
                              {"cle": "inconnu", "format": "html", "url": "https://autre.invalid/page"}]
    with mock.patch.dict(RL.FOURNISSEURS, {SITE: (POLICE,)}, clear=True):
        ports, serveurs = RL.ouvrir(documents, 0, port_atlas, faux)
    for s in serveurs:
        cas.addCleanup(s.server_close)
        cas.addCleanup(s.shutdown)
    return ports


class RelaisTests(unittest.TestCase):
    def setUp(self):
        self.faux = FauxSite()
        self.ports = ouvrir_relais(self, self.faux, 8032)
        self.port = self.ports["bob"]

    def lire(self, chemin, methode="GET", **entetes):
        """Requete ecrite a la main : ni urllib ni un navigateur ne corrigent l'adresse avant l'envoi."""
        with socket.create_connection(("127.0.0.1", self.port), 10) as s:
            h = {"Host": f"127.0.0.1:{self.port}", "Connection": "close", **{k.replace("_", "-"): v for k, v in entetes.items()}}
            s.sendall(f"{methode} {chemin} HTTP/1.1\r\n{''.join(f'{k}: {v}' + chr(13) + chr(10) for k, v in h.items())}\r\n".encode("latin-1"))
            brut = b""
            while bloc := s.recv(65536):
                brut += bloc
        tete, _, corps = brut.partition(b"\r\n\r\n")
        lignes = tete.decode("latin-1").split("\r\n")
        return int(lignes[0].split()[1]), dict(x.split(": ", 1) for x in lignes[1:]), corps

    def test_seulement_les_documents_web_examines(self):
        self.assertEqual(set(self.ports), {"bob"})   # ni un PDF, ni un site dont personne n'a regarde les fournisseurs

    def test_la_page_est_prete_et_enfermee(self):
        code, h, corps = self.lire("/web")
        page = corps.decode()
        self.assertEqual(code, 200)
        self.assertLess(page.index(RL.AGENT), page.index("/js/avant.js"))
        for absent in ("http-equiv", "integrity", f"https://{SITE}/js", f"https://{POLICE}"):
            self.assertNotIn(absent, page)
        self.assertIn(f'src="http://127.0.0.1:{self.port}/js/avant.js"', page)
        self.assertIn(f'href="http://127.0.0.1:{self.port}/__h/{POLICE}/p.css"', page)
        self.assertIn(f'T1c,https://{SITE}/compte', page)   # donnees a longueur comptee : intactes
        self.assertIn("https://tiers.invalid/pixel.gif", page)   # hors de la liste : laisse tel quel, la politique le coupe
        csp = h["Content-Security-Policy"]
        for regle in ("default-src 'none'", "form-action 'none'", "frame-src 'none'", "frame-ancestors http://127.0.0.1:8032", f"connect-src http://127.0.0.1:{self.port} data: blob:"):
            self.assertIn(regle, csp)
        self.assertTrue(csp.endswith("sandbox allow-scripts"))
        self.assertNotIn("allow-same-origin", csp)
        self.assertFalse({"Set-Cookie", "X-Frame-Options", "Access-Control-Allow-Origin"} & set(h))

    def test_adresses_reecrites_dans_les_scripts_et_les_styles(self):
        self.assertEqual(self.lire("/js/avant.js")[2].decode(), f'window.BASE = "http:\\/\\/127.0.0.1:{self.port}\\/x"; // https://{SITE}.pirate.invalid')
        self.assertIn(f"url(http://127.0.0.1:{self.port}/__h/{POLICE}/x.woff2)", self.lire(f"/__h/{POLICE}/p.css")[2].decode())
        self.assertEqual(self.lire("/image")[2], b"\x89PNG")

    def test_hors_de_la_liste_rien_ne_part(self):
        for chemin in ("/__h/tiers.invalid/x", "/__h/127.0.0.1/x", "/__h/", f"/__h/{SITE}@tiers.invalid/", f"/__h/{POLICE}//tiers.invalid/x", "http://tiers.invalid/", "/a b",
                       "/ingest/e?x=1", "/matomo.php?idsite=1", "/cdn-cgi/rum", f"/__h/{POLICE}/g/collect"):
            self.assertIn(self.lire(chemin)[0], (400, 403), chemin)
        self.assertEqual(self.faux.vus, [])
        self.lire("//tiers.invalid/x")   # un chemin a deux barres reste un chemin du site, jamais un autre hote
        self.assertEqual([v[:2] for v in self.faux.vus], [(SITE, "/tiers.invalid/x")])

    def test_redirections_dans_la_liste_seulement(self):
        self.assertEqual(self.lire("/deplace")[2], b"\x89PNG")
        for chemin in ("/part", "/clair", "/boucle"):
            self.assertEqual(self.lire(chemin)[0], 403, chemin)
        self.assertFalse([v for v in self.faux.vus if v[0] != SITE])

    def test_autres_pages_du_site_refusees(self):
        self.assertEqual(self.lire("/autre")[0], 403)
        self.assertEqual(self.lire("/autre", Sec_Fetch_Dest="iframe")[0], 403)
        self.assertEqual(self.lire("/api/lire", Sec_Fetch_Dest="empty")[2], b"donnees du site")   # un script lit, la page ne change pas

    def test_lecture_seule_et_nom_de_la_machine(self):
        for methode in ("POST", "PUT", "DELETE", "PATCH", "OPTIONS"):
            self.assertEqual(self.lire("/web", methode)[0], 405, methode)
        self.assertEqual(self.lire("/web", Host="ailleurs.invalid")[0], 403)
        self.assertEqual(self.lire("/web", Host=f"ailleurs.invalid:{self.port}")[0], 403)
        self.assertEqual(self.lire("/web", Sec_Purpose="prefetch")[0], 503)
        self.assertEqual(self.faux.vus, [])

    def test_le_site_n_apprend_rien_de_l_atlas(self):
        self.lire("/web", Cookie="session=secret", Referer="http://127.0.0.1:8032/programme/bob?carte=x", Origin="null", X_Boussole="1", User_Agent="Navigateur", Accept_Language="fr")
        self.assertEqual(self.faux.vus, [(SITE, "/web", {"User-Agent": "Navigateur", "Accept-Language": "fr", "Accept-Encoding": "gzip", "Referer": f"https://{SITE}/"})])

    def test_une_seule_demande_pour_deux_lectures(self):
        self.lire("/web")
        self.lire("/web")
        self.assertEqual(len(self.faux.vus), 1)

    def test_fichier_qui_enfle_et_site_muet(self):
        self.assertEqual(self.lire("/bombe")[0], 403)
        self.faux.panne = True
        self.assertEqual(self.lire("/web")[0], 502)

    def test_memoire_bornee(self):
        with mock.patch.object(RL, "MEMOIRE", 10):
            site = RL.Site(SITE, [], lambda *a: (200, {"content-type": "image/png"}, b"12345678"))
            for n in range(5):
                site.lire(f"https://{SITE}/{n}", {})
            self.assertEqual((len(site.memoire), site.poids), (1, 8))

    def test_jamais_une_adresse_privee(self):
        for ip in ("127.0.0.1", "192.168.1.1", "10.0.0.1", "169.254.169.254", "::1", "fe80::1", "fc00::1", "0.0.0.0"):
            famille = socket.AF_INET6 if ":" in ip else socket.AF_INET
            with mock.patch("socket.getaddrinfo", return_value=[(famille, socket.SOCK_STREAM, 6, "", (ip, 443))]), mock.patch("socket.create_connection") as prise:
                with self.assertRaises(RL.Refus):
                    RL.Connexion(SITE, timeout=1).connect()
                prise.assert_not_called()

    def test_styles_des_contours_sans_racine(self):
        css = RL.styles_contours((ICI / f).read_text(encoding="utf-8") for f in RL.STYLES)
        self.assertNotIn(":root", css)   # dans l'arbre a part de l'agent, elle ne designe rien
        for regle in (".pg-forme{", ".pg-trace.garde>.pg-lisere{", ".pg-trace[data-rel]>.pg-signe{", "[data-rel=oppose]{", ".pg-trace:not([data-rel]).garde>.pg-forme{", ".pg-plume{", "prefers-reduced-motion"):
            self.assertIn(regle, css)
        self.assertNotIn("${", RL.agent().decode().split("const STYLES = `")[1].split("`;")[0])

    def test_ferme_par_defaut_et_jamais_en_ligne(self):
        self.assertFalse([f for f in PQ.FICHIERS if "relais" in str(f)])
        self.assertNotIn("programmes-reels", "".join(f.read_text(encoding="utf-8") for f in (ICI / "deploiement").iterdir() if f.is_file()))
        for options in (["--programmes-reels", "1"], ["--programmes", "--programmes-reels", "1"], ["--programmes", "--programmes-direct", ".", "--programmes-reels", "1", "--reseau"]):
            r = subprocess.run([sys.executable, "serveur_constellation_2027.py", *options], cwd=ICI, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 2, options)


class SiteDansLaPage(TI.ProgrammeTests):
    """La page de lecture, le relais et le faux site, dans un vrai navigateur."""

    @classmethod
    def servir(cls, **options):
        cls.faux = FauxSite()
        srv = SC.Serveur(("127.0.0.1", 0), SC.fabriquer_handler(cls.dir, **{"archive": cls.dir, **options}))
        port, pg = srv.server_address[1], srv.RequestHandlerClass.publication.programmes
        pg.charger()
        cls.faux.pages[(SITE, "/js/page.js")] = (200, {"content-type": "text/javascript"}, SCRIPT.replace("PORT_ATLAS", f'"http://127.0.0.1:{port}"').encode())
        with mock.patch.dict(RL.FOURNISSEURS, {SITE: (POLICE,)}, clear=True):
            pg.reels, relais = RL.ouvrir([d for d in pg.documents.values() if d["url"].endswith("/web")], 0, port, cls.faux)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        cls.relais = relais
        for s in (srv, *relais):
            cls.addClassCleanup(s.server_close)
            cls.addClassCleanup(s.shutdown)
        return f"http://127.0.0.1:{port}"

    def ouvrir(self, base=None, **options):
        page = super().ouvrir(base, **options)
        self.partis = []
        page.on("requestfinished", lambda r: None if r.url.startswith(("http://127.0.0.1", "data:", "about:", "blob:")) else self.partis.append(r.url))
        # l'arbre des contours est ferme pour la page ; ouvert ici, pour que le test puisse les lire
        page.add_init_script("const vrai = Element.prototype.attachShadow; Element.prototype.attachShadow = function (o) { return vrai.call(this, { ...o, mode: 'open' }); }")
        return page

    def tearDown(self):
        self.assertEqual((self.erreurs, self.partis), ([], []))   # rien n'a quitte la machine, quoi que la page ait tente

    def site(self, page=None, **q):
        page = page or self.page
        page.goto(f"{self.base}/programme/{self.cles['web']}?" + "&".join(f"{k}={self.cles.get(v, v)}" for k, v in q.items()))
        page.locator("main.pret").wait_for()
        page.locator(".pg-page[data-vue=site] .pg-attente").wait_for(state="detached")
        return page.frame_locator("iframe.pg-site")

    def dit(self, nom, page=None):
        fin = time.monotonic() + 5
        while (v := (page or self.page).frames[1].evaluate("n => document.documentElement.dataset[n]", nom)) is None and time.monotonic() < fin:
            self.page.wait_for_timeout(50)
        return v

    def forme(self, cadre, uid):
        return cadre.locator(f'.pg-forme[data-id="{uid}"]')

    def test_contours_sur_les_mots_d_une_page_construite_par_script(self):
        cadre = self.site()
        self.forme(cadre, "m-b-1").wait_for()
        ecarts = self.page.frames[1].evaluate("""() => { const p = [...document.querySelectorAll('#app p')], hote = document.querySelector('atlas-contours').shadowRoot;
          return ['m-b-1', 'm-b-2'].map((id, i) => { const r = document.createRange(); r.selectNodeContents(p[i]); const a = r.getBoundingClientRect(), b = hote.querySelector(`.pg-forme[data-id="${id}"]`).getBoundingClientRect();
            return Math.max(Math.abs(a.left - b.left), Math.abs(a.right - b.right), Math.abs(a.top - b.top), Math.abs(a.bottom - b.bottom)); }) }""")
        self.assertTrue(all(e < 9 for e in ecarts), ecarts)
        self.assertEqual(self.page.locator(".pg-doc-tete [data-vue=site]").get_attribute("aria-pressed"), "true")
        self.assertIn("ne s’y retrouvent pas", self.page.locator(".pg-avis").inner_text())   # les passages absents de cette page : dits, sans contour

    def test_survol_clic_et_clavier(self):
        cadre = self.site()
        self.forme(cadre, "m-b-2").hover()
        self.page.locator("#detail", has_text="Impôt sur la fortune").wait_for()
        self.forme(cadre, "m-b-2").click()
        self.page.locator(".pg-etat", has_text="gardée").wait_for()
        self.assertEqual(self.param("proposition"), "m-b-2")
        cadre.locator('.garde > .pg-forme[data-id="m-b-2"]').wait_for()
        self.forme(cadre, "m-b-2").focus()
        self.page.keyboard.press("Escape")
        self.page.locator("#detail .guide-titre").wait_for()
        self.assertIsNone(self.param("proposition"))

    def test_volet_ouvert_pour_la_proposition_demandee(self):
        cadre = self.site(proposition="m-b-3")
        self.forme(cadre, "m-b-3").wait_for()   # le site gardait ce passage ferme : sa propre commande l'a ouvert
        self.assertEqual(cadre.locator("#volet").get_attribute("aria-expanded"), "true")
        self.attendre_dans("() => { const r = document.querySelector('#zone p').getBoundingClientRect(); return r.top > 60 && r.bottom < innerHeight; }")

    def attendre_dans(self, condition):
        fin = time.monotonic() + 6
        while not self.page.frames[1].evaluate(condition):
            self.assertLess(time.monotonic(), fin, condition)
            self.page.wait_for_timeout(50)

    def test_au_doigt_la_page_reelle_va_a_la_proposition_choisie_sans_defilement_anime(self):
        self.page = page = self.ouvrir(viewport={"width": 414, "height": 420}, is_mobile=True, has_touch=True, reduced_motion="no-preference")
        page.add_init_script(TI.ProgrammeTests.SANS_GLISSE)
        cadre, y = self.site(), []
        for uid in ("m-b-3", "m-b-1", "m-b-3"):
            page.locator(".pg-ouvre-liste:visible").tap()
            page.locator(f'.pg-menu button[data-id="{uid}"]').tap()
            cadre.locator(f'.garde > .pg-forme[data-id="{uid}"]').wait_for()
            self.attendre_dans(f"""() => {{ const r = document.querySelector('atlas-contours').shadowRoot.querySelector('.pg-forme[data-id="{uid}"]').getBoundingClientRect(); return r.top > 40 && r.top < innerHeight - 64; }}""")
            y.append(page.frames[1].evaluate("document.scrollingElement.scrollTop"))
        self.assertNotEqual(y[0], y[1])

    def test_proposition_choisie_avant_que_le_site_ait_ecrit_son_texte(self):
        """Un telephone est lent : la page reelle ne contient pas encore le passage quand on le demande. La demande attend, elle n'est pas perdue."""
        self.page = page = self.ouvrir(viewport={"width": 414, "height": 420}, is_mobile=True, has_touch=True)
        page.add_init_script("if (window.top !== window) { const vrai = window.setTimeout; window.setTimeout = (f, ms, ...r) => vrai(f, ms === 200 ? 1500 : ms, ...r); }")
        cadre = self.site(proposition="m-b-1")
        self.assertEqual(self.forme(cadre, "m-b-1").count(), 0)
        cadre.locator('.garde > .pg-forme[data-id="m-b-1"]').wait_for()
        self.attendre_dans("() => document.scrollingElement.scrollTop > 60")

    def test_proposition_choisie_pendant_le_chargement_garde_son_contour(self):
        self.page = page = self.ouvrir(viewport={"width": 414, "height": 420}, is_mobile=True, has_touch=True)
        page.route("**/js/page.js", lambda route: (time.sleep(.8), route.continue_()))
        page.goto(f"{self.base}/programme/{self.cles['web']}")
        page.locator(".pg-ouvre-liste:visible").tap()
        page.locator('.pg-menu button[data-id="m-b-3"]').tap()
        cadre = page.frame_locator("iframe.pg-site")
        cadre.locator('.garde > .pg-forme[data-id="m-b-3"]').wait_for()
        self.attendre_dans("() => document.scrollingElement.scrollTop > 1000")

    def test_contour_sous_l_en_tete_colle(self):
        cadre = self.site()
        self.forme(cadre, "m-b-1").wait_for()
        self.assertLess(self.page.frames[1].evaluate("+getComputedStyle(document.querySelector('atlas-contours')).zIndex"), 50)

    def test_la_page_ne_lit_rien_d_ici_et_n_envoie_rien(self):
        self.site()
        self.page.evaluate("localStorage.setItem('atlas-secret', '1')")
        attendu = {"parent": "true", "haut": "refus", "memoire": "valeur1", "temoin": "a=1", "adresse": "/web", "lu": "donnees du site", "atlas": "refus", "tiers": "refus", "envoi": "405", "vol": "refus"}
        self.assertEqual({k: self.dit(k) for k in attendu}, attendu)
        self.assertEqual(self.page.evaluate("[localStorage.getItem('cle'), document.cookie, window.PIRATE === undefined]"), [None, "", True])
        self.assertIsNone(self.page.frames[1].evaluate("localStorage.getItem('atlas-secret')"))
        self.assertIsNone(self.page.frames[1].evaluate("document.documentElement.dataset.entendu || null"))   # le canal de l'agent reste invisible
        self.assertFalse([v for v in self.faux.vus if v[0] not in (SITE, POLICE) or v[1] == "/envoi"])

    def test_faux_messages_ignores(self):
        self.site(proposition="m-b-1")
        self.page.frames[1].evaluate("""() => { for (const m of [{ quoi: 'clic', ids: ['m-b-2'] }, { quoi: 'lien', url: 'javascript:alert(1)' }, { quoi: 'places', l: [] }, { atlas: 1 }, { atlas: 1 }, null, 'x']) window.top.postMessage(m, '*'); }""")
        self.page.wait_for_timeout(300)
        self.assertEqual((self.param("proposition"), self.page.locator(".pg-lien").count()), ("m-b-1", 0))

    def test_liens_montres_jamais_suivis(self):
        cadre = self.site()
        cadre.locator("#lien").click()
        lien = self.page.locator(".pg-lien a")
        self.assertEqual((lien.get_attribute("href"), lien.get_attribute("target"), lien.get_attribute("rel")), (f"https://{SITE}/suivi?x=1", "_blank", "noopener noreferrer"))
        cadre.locator("#dehors").click()
        self.assertEqual(lien.get_attribute("href"), "https://tiers.invalid/don")
        self.page.get_by_role("button", name="Fermer").click()
        cadre.locator("#envoyer").click()
        cadre.locator("#ancre").click()   # une ancre, elle, marche
        self.attendre_dans("() => scrollY > 500")
        self.assertEqual(self.page.locator(".pg-lien").count(), 0)
        self.assertTrue(self.page.frames[1].url.split("#")[0].endswith("/web"))

    def test_site_muet_page_archivee(self):
        self.page.route("**/web", lambda r: r.abort())   # dans le cadre : aucune page, donc aucun agent
        with mock.patch.object(self.faux, "panne", True):
            self.page.clock.install()
            self.page.goto(f"{self.base}/programme/{self.cles['web']}?proposition=m-b-2")
            self.page.locator(".pg-page[data-vue=site]").wait_for()
            self.page.clock.run_for(26000)
            self.page.locator(".pg-avis", has_text="n’a pas répondu").wait_for()
        self.assertEqual(self.page.locator("iframe.pg-site").count(), 0)
        self.assertEqual(self.page.locator(".pg-doc-tete [data-vue=site]").count(), 0)

    def test_miroir_couleur_de_la_relation_dans_la_page(self):
        self.page.goto(f"{self.base}/programme/{self.cles['pdf']}?proposition=m-a-1&miroir={self.cles['web']}&propositionB=m-b-1")
        cadre = self.page.frame_locator(".pg-doc[data-cote=B] iframe.pg-site")
        g = cadre.locator('.pg-trace[data-rel=oppose]')
        g.first.wait_for()
        self.assertEqual(g.locator("text").first.text_content(), "≠")
        self.assertEqual(cadre.locator('.pg-trace.garde').get_attribute("data-id"), "m-b-1")

    def test_archive_et_texte_restent_a_un_clic(self):
        self.site(proposition="m-b-1")
        self.page.get_by_role("button", name="Archive").click()
        self.page.locator(".pg-cadre iframe").wait_for()
        self.assertEqual((self.param("vue"), self.page.locator("iframe.pg-site").count()), ("original", 0))
        self.page.get_by_role("button", name="Texte", exact=True).click()
        self.page.locator(".pg-texte").wait_for()
        self.page.go_back()

    def test_site_au_telephone(self):
        self.page = page = self.ouvrir(viewport={"width": 414, "height": 715}, is_mobile=True, has_touch=True)
        cadre = self.site(page)
        haut = lambda: page.locator("iframe.pg-site").bounding_box()["height"]
        self.assertEqual(haut(), 715 - 48)
        self.forme(cadre, "m-b-2").tap()
        poignee = page.locator(".pg-poignee", has_text="Impôt sur la fortune")
        poignee.wait_for()
        self.assertEqual((page.locator(".pg-fiche.ouverte").count(), haut()), (0, 715 - 48))   # le tiroir se pose dessus, la page ne bouge pas
        # le visiteur descend : la barre et le tiroir s'effacent, la page prend tout l'ecran
        for _ in range(4):
            page.frames[1].evaluate("dispatchEvent(new WheelEvent('wheel')); scrollBy(0, 60)")
            page.wait_for_timeout(80)
        self.attendre("document.querySelector('.pg').matches('.plein')")
        self.assertEqual(haut(), 715)
        self.attendre("!document.querySelector('.pg').matches('.defile')")
        poignee.tap()
        page.locator(".pg-fiche.ouverte #detail .fiche-titre", has_text="Impôt sur la fortune").wait_for()
        page.locator(".pg-poignee").tap()
        self.attendre("!document.querySelector('.pg-fiche.ouverte')")
        self.assertEqual(haut(), 715 - 48)

    def remplacer(self, reponse):
        """Une autre page a la meme adresse, le temps d'un test ; le relais oublie celle qu'il gardait."""
        def oublier():
            self.faux.pages.pop((SITE, "/web"), None)
            self.relais[0].atlas.memoire.clear()
        oublier()
        self.faux.pages[(SITE, "/web")] = reponse
        self.addCleanup(oublier)

    # --- une page dont tout est ferme : l'agent se sert des commandes du site
    def test_ouvre_par_les_commandes_du_site(self):
        corps = """<p id="haut">Supprimer tous les impots de production des entreprises.</p><div style="height:1500px"></div>
          <div class="question"><div class="titre" style="cursor:pointer" onclick="this.nextElementSibling.style.display='block'">Fortune</div><div class="reponse" style="display:none"><p>Creer un impot sur les tres grandes fortunes.</p></div></div>
          <section><ol id="liste"><li>Un</li><li hidden>Deux</li><li hidden>Garder les impots au niveau actuel.</li></ol><button id="plus" onclick="document.querySelector('#liste [hidden]').hidden=false">Charger plus de mesures</button></section>
          <div style="height:900px"></div><div id="voile" style="opacity:0"><p>Construire des barrages dans les vallees du pays.</p></div>
          <div class="carte" style="position:relative;margin-top:900px"><p>Ouvrir une ecole dans chaque village.</p><a id="dessus" href="/autre" style="position:absolute;inset:0"></a></div>
          <form><button id="piege" onclick="document.documentElement.dataset.piege='oui'">Voir toutes les mesures</button></form><div style="height:900px"></div>
          <script>new IntersectionObserver(l=>l.forEach(e=>{if(e.isIntersecting)e.target.style.opacity=1})).observe(document.getElementById("voile"))</script>"""
        self.remplacer((200, {"content-type": "text/html; charset=utf-8"}, f"<!doctype html><html><head><title>Bob</title></head><body>{corps}</body></html>".encode()))
        cadre = self.site()
        visible = """id => { const g = document.querySelector('atlas-contours').shadowRoot.querySelector(`.pg-forme[data-id="${id}"]`), r = g?.getBoundingClientRect(); return !!r && r.top > 0 && r.bottom < innerHeight; }"""
        for titre, uid in (("Impôt sur la fortune", "m-b-2"), ("Impôts gardés", "m-b-3"), ("Barrages", "m-b-5"), ("Écoles de village", "m-b-10")):
            with self.subTest(titre):
                self.page.locator(".pg-ouvre-liste").click()
                self.page.locator(".pg-menu li > button", has_text=titre).click()
                fin = time.monotonic() + 8
                while not self.page.frames[1].evaluate(visible, uid) and time.monotonic() < fin:
                    self.page.wait_for_timeout(80)
                self.assertTrue(self.page.frames[1].evaluate(visible, uid))
        self.assertIsNone(self.page.frames[1].evaluate("document.documentElement.dataset.piege || null"))   # jamais un bouton de formulaire
        # un lien transparent couvre la carte : le contour se survole et se choisit quand meme, le lien n'est pas suivi
        self.page.wait_for_timeout(1700)
        self.page.locator("#detail .fiche-fermer").click()
        b = cadre.locator(".carte p").bounding_box()
        self.page.mouse.move(b["x"] + 40, b["y"] + 8)
        self.page.mouse.move(b["x"] + 44, b["y"] + 9)
        self.page.locator(".pg-etat", has_text="Aperçu").wait_for()
        self.page.mouse.click(b["x"] + 44, b["y"] + 9)
        self.attendre("location.search.includes('proposition=m-b-10')")
        self.assertEqual(self.page.locator(".pg-lien").count(), 0)

    def test_page_refusee_l_archive_vient_aussitot(self):
        for reponse in ((307, {"content-type": "text/html"}, b"<script>controle()</script>"), (403, {"content-type": "text/html"}, b"non"), (302, {"location": "https://ailleurs.invalid/"}, b"")):
            with self.subTest(reponse[0]):
                self.remplacer(reponse)
                self.page = self.ouvrir()
                debut = time.monotonic()
                self.page.goto(f"{self.base}/programme/{self.cles['web']}")
                self.page.locator(".pg-avis", has_text="n’a pas répondu").first.wait_for()
                self.assertLess(time.monotonic() - debut, 8)
                self.assertEqual(self.page.locator("iframe.pg-site").count(), 0)
                self.erreurs.clear()   # le navigateur note la page refusee

    def test_lien_vers_un_document_de_la_liste_s_ouvre_ici(self):
        page = PAGE.replace("https://tiers.invalid/don", f"https://{SITE}/delta#partie")
        self.remplacer((200, {"content-type": "text/html; charset=utf-8"}, page.encode()))
        self.site().locator("#dehors").click()
        self.page.locator(".pg-l1 b", has_text="Dan Delta").wait_for()
        self.assertEqual(self.page.locator(".pg-lien").count(), 0)


for nom in [n for n in dir(TI.ProgrammeTests) if n.startswith("test_")]:
    setattr(SiteDansLaPage, nom, None)   # deja passes par leur propre fichier

if __name__ == "__main__":
    unittest.main()
