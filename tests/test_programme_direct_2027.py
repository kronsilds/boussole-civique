"""Essai « en direct » de /programme/ : citations situees par le navigateur, PDF d'origine dessine sur place. Petit dossier de
programmes_exemple.py, vrai serveur, aucun reseau.

Ce que ces tests protegent : sans son option, rien ne change ; une citation est retrouvee mot pour mot, une seule fois, ou pas du
tout ; les contours tombent la ou les places preparees les mettaient ; un PDF illisible laisse la place aux images."""
import hashlib
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

import paquet_constellation_2027 as PQ
import programmes_exemple as X
import programmes_site_2027 as PG
import serveur_constellation_2027 as SC
import test_programme_interface_2027 as TI
import test_programmes_2027 as TP
from test_pages_visibles_2027 import pdf

ICI = Path(SC.__file__).parent
MOTEUR = (ICI / "web/programme_direct/ancrage.js").read_text(encoding="utf-8")


class Serveur(TP.Avec):
    def setUp(self):
        super().setUp()
        self.base = self.servir(self.dir)

    def servir(self, archive):
        import threading
        srv = SC.Serveur(("127.0.0.1", 0), SC.fabriquer_handler(self.dir, programmes=True, archive=archive))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return f"http://127.0.0.1:{srv.server_address[1]}"

    def lire(self, chemin, base=None, **entetes):
        try:
            with urllib.request.urlopen(urllib.request.Request((base or self.base) + chemin, headers={k.replace("_", "-"): v for k, v in entetes.items()}), timeout=10) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def test_ferme_sans_son_option(self):
        ferme, cle = self.servir(None), self.cles["pdf"]
        for chemin in (f"direct/original/{cle}", f"direct/citations/{cle}.json", "direct/ancrage.js", f"direct/{PG.PDFJS}/pdf.min.mjs", f"direct/instantane/{self.cles['web']}"):
            self.assertEqual(self.lire("/programme/" + chemin, ferme)[0], 404, chemin)
        page = self.lire(f"/programme/{cle}", ferme)[1]
        self.assertEqual(self.lire(f"/programme/{cle}?moteur=direct", ferme)[1], page)
        self.assertNotIn(b"direct", self.lire("/programme/donnees/index.json", ferme)[1])
        self.assertEqual(self.lire(f"/programme/{cle}")[1], page)   # ouverte, elle ne change pas la page ordinaire
        self.assertIn(b"/programme/direct/ancrage.js", self.lire(f"/programme/{cle}?moteur=direct")[1])

    def test_aucune_place_preparee_n_est_donnee(self):
        for nom in ("pdf", "web"):
            d = json.loads(self.lire(f"/programme/direct/citations/{self.cles[nom]}.json")[1])
            champs = {k for p in d["propositions"] for f in p["f"] for k in f}
            self.assertLessEqual(champs, {"p", "q", "m", "suite", "av", "ap"})
        nue, avec = (self.lire(f"/programme/{x}instantane/{self.cles['web']}")[1].decode() for x in ("direct/", ""))
        self.assertIn("data-ancre", avec)
        self.assertNotIn("data-ancre", nue)
        self.assertEqual(re.sub(r"<[^>]+>", "", nue), re.sub(r"<[^>]+>", "", avec))
        self.assertIn("sandbox", self.lire(f"/programme/direct/instantane/{self.cles['web']}")[2]["Content-Security-Policy"])

    def test_pdf_d_origine_octet_pour_octet(self):
        chemin, brut = f"/programme/direct/original/{self.cles['pdf']}", pdf(*X.PAGES)
        code, lu, h = self.lire(chemin)
        self.assertEqual((code, lu, h["Accept-Ranges"], h["X-Robots-Tag"]), (200, brut, "bytes", "noindex, noarchive"))
        code, lu, h = self.lire(chemin, Range="bytes=10-19")
        self.assertEqual((code, lu, h["Content-Range"]), (206, brut[10:20], f"bytes 10-19/{len(brut)}"))
        self.assertEqual(self.lire(chemin, Range=f"bytes={len(brut)}-")[0], 416)
        self.assertEqual(self.lire(chemin, If_None_Match=h["ETag"])[0], 304)
        self.assertEqual(self.lire(chemin, Host="ailleurs.exemple")[0], 404)
        for faux in (self.cles["web"], "inconnu", "../../../.env", f"{self.cles['pdf']}/../x"):
            self.assertEqual(self.lire(f"/programme/direct/original/{faux}")[0], 404)

    def test_archive_modifiee_refusee(self):
        fichier = self.dir / "corpus_programmes/documents" / f"{hashlib.sha256(pdf(*X.PAGES)).hexdigest()}.bin"
        brut = fichier.read_bytes()
        self.addCleanup(fichier.write_bytes, brut)
        fichier.write_bytes(brut + b" ")
        self.assertEqual(self.lire(f"/programme/direct/original/{self.cles['pdf']}")[0], 404)

    def test_bibliotheque_officielle_figee(self):
        lieu = ICI / "web/programme_direct" / PG.PDFJS
        fiche = json.loads((lieu / "PROVENANCE.json").read_text(encoding="utf-8"))
        presents = {p.relative_to(lieu).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in lieu.rglob("*") if p.is_file() and p.name != "PROVENANCE.json"}
        self.assertEqual(presents, fiche["fichiers_sha256"])
        self.assertTrue(PG.PDFJS.endswith(fiche["version"]))
        self.assertTrue({n.removeprefix(PG.PDFJS + "/") for n in PG.FICHIERS_DIRECT if n.startswith(PG.PDFJS)} <= set(presents))
        csp = self.lire(f"/programme/direct/{PG.PDFJS}/pdf.worker.min.mjs")[2]["Content-Security-Policy"]
        self.assertEqual(csp, "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'")
        self.assertNotIn("wasm", self.lire(f"/programme/{self.cles['pdf']}?moteur=direct")[2]["Content-Security-Policy"])   # la page, elle, n'y a pas droit

    def test_ni_dans_le_paquet_ni_en_ligne(self):
        self.assertFalse([f for f in PQ.FICHIERS if "programme_direct" in str(f)])
        self.assertNotIn("--programmes-direct", "".join(f.read_text(encoding="utf-8") for f in (ICI / "deploiement").iterdir() if f.is_file()))


class Navigateur(TI.ProgrammeTests):
    """Les tests de la page ordinaire, rejoues avec l'essai, puis ceux qui lui sont propres."""

    @classmethod
    def servir(cls, **options):
        return super().servir(**{"archive": cls.dir, **options})

    def direct(self, doc, page=None, **q):
        self.aller(doc, page, moteur="direct", **q)

    def traces(self, page=None):
        return (page or self.page).evaluate("""() => Object.fromEntries([...document.querySelectorAll('.pg-forme')].map(f => { const r = f.getBBox(); return [f.dataset.id + '@' + f.closest('.pg-page').dataset.n, [r.x, r.y, r.x + r.width, r.y + r.height]] }))""")

    def moteur(self, morceaux, **citation):
        page = self.ouvrir()
        page.goto("about:blank")
        page.add_script_tag(content=MOTEUR)
        r = page.evaluate("""([m, c]) => { const x = Ancrage.indexer(m), r = Ancrage.chercher(x, c);
          return r.de === undefined ? [r.etat, r.n] : [r.etat, r.voie, Ancrage.morceaux(x, r.de, r.a).map(p => m[p.i].slice(p.de, p.a))] }""", [morceaux, citation])
        page.context.close()
        return r

    # --- le moteur seul
    def test_ecritures_differentes_des_memes_mots(self):
        for texte, q, attendu in (
                ("L’ef\ufb01cacit\u00e9\u00a0de l\u2019\u00c9tat", "L'efficacite\u0301 de l'E\u0301tat", ["L’ef\ufb01cacit\u00e9\u00a0de l\u2019\u00c9tat"]),
                ("Avant. Cr\u00e9er  un\n\n imp\u00ad\u00f4t\u200b nouveau. Apr\u00e8s", "Cr\u00e9er un imp\u00f4t nouveau.", ["Cr\u00e9er  un\n\n imp\u00ad\u00f4t\u200b nouveau."]),
                ("\U0001f3e0 \U0001f3e0 B\u00e2tir des logements ici", "B\u00e2tir des logements", ["B\u00e2tir des logements"])):   # un pictogramme compte double en JavaScript
            self.assertEqual(self.moteur([texte], q=q), ["unique", "exacte", attendu])

    def test_balises_et_cesures(self):
        self.assertEqual(self.moteur(["Supprimer les ", "im", "pôts", " de production", " ici"], q="les impôts de production"),
                         ["unique", "exacte", ["les", "im", "pôts", "de production"]])
        self.assertEqual(self.moteur(["une poli-\n", "tique nouvelle"], q="une politique nouvelle"), ["unique", "cesure", ["une poli-", "tique nouvelle"]])
        self.assertEqual(self.moteur(["une politique nouvelle"], q="une poli-\ntique nouvelle"), ["unique", "cesure", ["une politique nouvelle"]])
        self.assertEqual(self.moteur(["un après-guerre long"], q="un aprèsguerre long"), ["absent", 0])   # un vrai trait d'union reste une lettre

    def test_doublons_absents_et_texte_modifie(self):
        page = ["Pour les écoles rurales : ouvrir une classe par village. ", "Pour les écoles urbaines : ouvrir une classe par village. "]
        q = "ouvrir une classe par village."
        self.assertEqual(self.moteur(page, q=q), ["ambigu", 2])
        self.assertEqual(self.moteur(page, q=q, av="Pour les écoles urbaines : "), ["contexte", "exacte", [q]])
        self.assertEqual(self.moteur(page, q=q, av="Pour les écoles de montagne : "), ["ambigu", 2])   # un entourage presque pareil ne départage rien
        self.assertEqual(self.moteur(page, q="ouvrir deux classes par village.", av="Pour les écoles urbaines : "), ["modifie", 0])
        self.assertEqual(self.moteur(page, q="fermer toutes les gares du pays"), ["absent", 0])
        self.assertEqual(self.moteur(["Dette : 3 %"], q="3 %"), ["ambigu", 1])   # trop court pour être cru seul
        self.assertEqual(self.moteur(["", "   "], q=q), ["absent", 0])

    # --- dans la page
    def test_memes_contours_que_les_places_preparees(self):
        for doc, vue, ecart in (("web", "original", .6), ("web", "texte", .6), ("pdf", "original", 3), ("pdf", "texte", .6), ("delta", "original", .6)):
            with self.subTest(doc=doc, vue=vue):
                self.aller(doc, vue=vue)
                self.page.wait_for_timeout(250)
                ref = self.traces()
                self.direct(doc, vue=vue)
                self.page.wait_for_function("n => document.querySelectorAll('.pg-forme').length >= n", arg=len(ref))
                self.page.wait_for_timeout(250)
                lu = self.traces()
                self.assertEqual(set(lu), set(ref))
                for k in ref:
                    self.assertLess(max(abs(a - b) for a, b in zip(lu[k], ref[k])), ecart, k)

    def test_mots_du_pdf_selectionnables_et_contour_cliquable(self):
        self.direct("pdf")
        self.assertIn("Creer un impot sur les grandes", self.page.locator('.pg-page[data-n="1"] .pg-mots').inner_text())
        r = self.page.locator('.pg-mots span', has_text="Creer un impot").bounding_box()
        self.page.mouse.move(r["x"] + 5, r["y"] + r["height"] / 2)
        self.page.mouse.down()
        self.page.mouse.move(r["x"] + r["width"] - 2, r["y"] + r["height"] / 2, steps=5)
        self.page.mouse.up()
        self.assertIn("impot", self.page.evaluate("getSelection().toString()"))
        self.assertIsNone(self.param("proposition"))   # sélectionner n'est pas choisir
        self.page.evaluate("getSelection().removeAllRanges()")
        self.page.mouse.click(r["x"] + 30, r["y"] + r["height"] / 2)
        self.page.locator("#detail .fiche-titre", has_text="Impôt sur les grandes entreprises").wait_for()
        self.assertEqual(self.param("proposition"), "m-a-1")

    def test_miroir_deux_pages_deux_zooms(self):
        self.direct("pdf", miroir="pdf", zoom="100", pageB="3", zoomB="200", suivre="0")
        a, b = (self.page.locator(f'.pg-doc[data-cote={c}]') for c in "AB")
        b.locator('.pg-page[data-n="3"] .pg-toile').wait_for(state="attached")
        self.assertEqual([x.locator("select[aria-label=Page]").input_value() for x in (a, b)], ["1", "3"])
        la, lb = (x.locator(".pg-toile").first.evaluate("c => [c.width, c.parentElement.clientWidth]") for x in (a, b))
        self.assertGreater(lb[1], 1.8 * la[1])
        for toile, large in (la, lb):
            self.assertLess(abs(toile - large), 3)   # dessinée à la taille montrée, pas étirée
        b.get_by_role("button", name="Agrandir").click()
        self.page.wait_for_function("() => { const c = document.querySelector('.pg-doc[data-cote=B] .pg-page[data-n=\"3\"] .pg-toile'); return Math.abs(c.width - c.parentElement.clientWidth) < 3 }")
        self.assertEqual(self.param("zoomB"), "250")

    def test_pages_eloignees_eteintes_sans_boucle(self):
        """Un long PDF au téléphone : les pages lointaines rendent leur mémoire, celles de l'écran ne se redessinent pas sans fin."""
        long = pdf(*X.PAGES[:2], *[[(20, 100, f"Page {i} du document", False)] for i in range(3, 41)])
        def longue(route):
            d = route.fetch().json()
            d["pages"] = [{**d["pages"][0], "n": i} for i in range(1, 41)]
            route.fulfill(json=d)
        page = self.ouvrir(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        page.route("**/direct/original/*", lambda r: r.fulfill(body=long, content_type="application/pdf"))
        page.route("**/direct/citations/*", longue)
        page.add_init_script("addEventListener('DOMContentLoaded', () => { const g = LecteurPDF.peindre; window.DESSINS = 0; LecteurPDF.peindre = (...a) => { DESSINS++; return g(...a); }; })")
        self.direct("pdf", page, vue="original", zoom="100")
        for y in range(0, 6000, 400):
            page.evaluate("y => { document.querySelector('.pg-doc[data-cote=A] .pg-defile').scrollTop = y }", y)
            page.wait_for_timeout(60)
        page.wait_for_timeout(500)
        avant = page.evaluate("DESSINS")
        page.wait_for_timeout(400)
        self.assertEqual(page.evaluate("DESSINS"), avant)
        allumees = page.evaluate("[...document.querySelectorAll('.pg-toile')].filter(c => c.width).length")
        self.assertLess(allumees, 12)
        self.assertGreater(avant, allumees)
        page.evaluate("document.querySelector('.pg-doc[data-cote=A] .pg-defile').scrollTop = 0")   # y revenir la redessine
        page.wait_for_function("document.querySelector('.pg-page[data-n=\"1\"] .pg-toile').width > 0")

    def test_citation_douteuse_sans_contour_et_dite(self):
        def changer(route):
            d = route.fetch().json()
            for p in d["propositions"]:
                if p["id"] == "m-a-1":
                    p["f"][0]["q"] = "Creer un impot sur les petites entreprises du pays"
                if p["id"] == "m-a-7":
                    p["f"] = [{"p": 1, "q": "Reduire la dette publique", "av": "", "ap": ""}]
            route.fulfill(json=d)
        self.page.route("**/direct/citations/*", changer)
        self.direct("pdf", proposition="m-a-1")
        self.page.locator(".pg-suite", has_text="le passage a changé").wait_for()
        self.direct("pdf", proposition="m-a-7")
        self.page.locator(".pg-suite", has_text="plusieurs fois, sans rien autour qui les distingue").wait_for()
        self.assertFalse({"m-a-1@1", "m-a-7@1"} & set(self.traces()))
        self.assertIn("sans contour", self.page.locator(".pg-essai").inner_text())

    def test_page_scannee_jamais_situee(self):
        image = pdf(X.PAGES[0], X.PAGES[1], [])   # la troisième page n'a pas de texte, comme une page scannée
        self.page.route("**/direct/original/*", lambda r: r.fulfill(body=image, content_type="application/pdf"))
        self.direct("pdf", proposition="m-a-2")
        self.page.locator(".pg-suite", has_text="page sans texte lisible, sans doute une image").wait_for()
        self.assertNotIn("m-a-2@3", self.traces())
        self.assertIn("m-a-2@2", self.traces())

    def test_pdf_illisible_images_en_secours(self):
        self.page.route("**/direct/original/*", lambda r: r.fulfill(body=b"%PDF-1.4 abime", content_type="application/pdf"))
        self.direct("pdf", proposition="m-a-1")
        self.page.locator(".pg-avis", has_text="n’a pas pu être dessiné").wait_for()
        self.page.locator('.pg-page[data-n="1"] img').wait_for()
        self.page.locator(TI.GARDE).first.wait_for(state="attached")
        self.assertEqual(self.page.locator(".pg-toile").count(), 0)

    def test_retour_au_comportement_actuel(self):
        self.direct("web", proposition="m-b-1")
        self.page.get_by_role("button", name="Préparés").click()
        self.page.wait_for_url(lambda u: "moteur" not in u)
        self.page.locator("main.pret").wait_for()
        self.assertEqual((self.param("proposition"), self.page.evaluate("typeof Ancrage")), ("m-b-1", "undefined"))


for nom in [n for n in dir(TI.ProgrammeTests) if n.startswith("test_")]:
    setattr(Navigateur, nom, None)   # deja passes par leur propre fichier

if __name__ == "__main__":
    import unittest
    unittest.main()
