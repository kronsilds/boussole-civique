"""Essai « en direct » de /programme/ : citations situees par le navigateur dans les pages web et le texte, PDF en images avec
l'original en option, contours arrondis. Petit dossier de programmes_exemple.py, vrai serveur, aucun reseau.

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
        for q in ("?moteur=direct", "?moteur=prepare", "?pdf=original"):
            self.assertEqual(self.lire(f"/programme/{cle}{q}", ferme)[1], page)
        self.assertNotIn(b"direct", self.lire("/programme/donnees/index.json", ferme)[1])
        self.assertEqual(self.lire(f"/programme/{cle}?moteur=prepare")[1], page)   # ouverte, la page ordinaire reste à un clic
        self.assertIn(b"/programme/direct/ancrage.js", self.lire(f"/programme/{cle}")[1])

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
        self.assertNotIn("wasm", self.lire(f"/programme/{self.cles['pdf']}")[2]["Content-Security-Policy"])   # la page, elle, n'y a pas droit

    def test_ni_dans_le_paquet_ni_en_ligne(self):
        self.assertFalse([f for f in PQ.FICHIERS if "programme_direct" in str(f)])
        self.assertNotIn("--programmes-direct", "".join(f.read_text(encoding="utf-8") for f in (ICI / "deploiement").iterdir() if f.is_file()))


class Navigateur(TI.ProgrammeTests):
    """Les tests de la page ordinaire, rejoues avec l'essai, puis ceux qui lui sont propres."""

    @classmethod
    def servir(cls, **options):
        return super().servir(**{"archive": cls.dir, **options})

    def direct(self, doc, page=None, **q):
        self.aller(doc, page, **q)

    def dessine(self, doc, page=None, **q):
        """Le PDF d'origine, au lieu de ses images."""
        self.aller(doc, page, **{"pdf": "original", **q})

    def traces(self, page=None):
        return (page or self.page).evaluate("""() => Object.fromEntries([...document.querySelectorAll('.pg-forme')].map(f => { const r = f.getBBox(); return [f.dataset.id + '@' + f.closest('.pg-page').dataset.n, [r.x, r.y, r.x + r.width, r.y + r.height]] }))""")

    def moteur(self, morceaux, **citation):
        page = self.ouvrir()
        page.goto("about:blank")
        page.add_script_tag(content=MOTEUR)
        r = page.evaluate("""([m, c]) => { const x = Ancrage.indexer(m), r = Ancrage.chercher(x, c);
          return r.de === undefined ? [r.etat, r.n] : [r.etat, r.egalite, Ancrage.morceaux(x, r.de, r.a).map(p => m[p.i].slice(p.de, p.a))] }""", [morceaux, citation])
        page.context.close()
        return r

    # --- le moteur seul
    def test_ecritures_differentes_des_memes_mots(self):
        for texte, q, attendu in (
                ("L\u2019ef\ufb01cacit\u00e9\u00a0de l\u2019\u00c9tat", "L'efficacite\u0301 de l'E\u0301tat", ["typographie", ["L\u2019ef\ufb01cacit\u00e9\u00a0de l\u2019\u00c9tat"]]),
                ("Avant. Cr\u00e9er  un\n\n imp\u00ad\u00f4t\u200b nouveau. Apr\u00e8s", "Cr\u00e9er un imp\u00f4t nouveau.", ["typographie", ["Cr\u00e9er  un\n\n imp\u00ad\u00f4t\u200b nouveau."]]),
                ("Avant.   Cr\u00e9er\n un\u00a0imp\u00f4t nouveau.", "Cr\u00e9er un imp\u00f4t nouveau.", ["identique", ["Cr\u00e9er\n un\u00a0imp\u00f4t nouveau."]]),   # seuls les blancs diffèrent
                ("\U0001f3e0 \U0001f3e0 B\u00e2tir des logements ici", "B\u00e2tir des logements", ["identique", ["B\u00e2tir des logements"]])):   # un pictogramme compte double en JavaScript
            self.assertEqual(self.moteur([texte], q=q), ["unique", *attendu])

    def test_balises_et_cesures(self):
        self.assertEqual(self.moteur(["Supprimer les ", "im", "pôts", " de production", " ici"], q="les impôts de production"),
                         ["unique", "identique", ["les", "im", "pôts", "de production"]])
        self.assertEqual(self.moteur(["Supprimer les ", "im", "pôts", " de production"], q="les im pôts de production"),   # la collecte met une espace à chaque balise
                         ["unique", "typographie", ["les", "im", "pôts", "de production"]])
        self.assertEqual(self.moteur(["une poli-\n", "tique nouvelle"], q="une politique nouvelle"), ["unique", "typographie", ["une poli-", "tique nouvelle"]])
        self.assertEqual(self.moteur(["une politique nouvelle"], q="une poli-\ntique nouvelle"), ["unique", "typographie", ["une politique nouvelle"]])
        self.assertEqual(self.moteur(["un après-guerre long"], q="un aprèsguerre long"), ["absent", 0])   # un vrai trait d'union reste une lettre

    def test_memes_lettres_autres_mots(self):
        """Sans les espaces, ces textes sont égaux. Ils ne disent pas la même chose : aucun contour."""
        for texte, q in (("Le passage piéton est refait.", "Le pas sage piéton est refait."), ("Il est pas sage de réduire.", "Il est passage de réduire."),
                         ("une aide de 3 5 euros par jour", "une aide de 35 euros par jour"), ("une aide de 10 000 euros par an", "une aide de 10000 euros par an"),
                         ("baisser de 3, 5 points la taxe", "baisser de 3,5 points la taxe"), ("pour la mer et la terre", "pour l amer et la terre"),
                         ("un terrain de 102 mètres carrés", "un terrain de 10² mètres carrés"), ("une part de 12 du budget total", "une part de ½ du budget total")):
            for a, b in ((texte, q), (q, texte)):
                with self.subTest(a, q=b):
                    self.assertIn(self.moteur([a], q=b)[0], ("decoupe", "absent"))

    def test_mots_entiers_aux_deux_bouts(self):
        self.assertEqual(self.moteur(["Interdire les surproductions agricoles intensivement."], q="productions agricoles intensive"), ["decoupe", 0])
        self.assertEqual(self.moteur(["Interdire les surproductions agricoles. Des productions agricoles."], q="productions agricoles"),
                         ["unique", "identique", ["productions agricoles"]])   # la seule en mots entiers, donc pas un doublon
        self.assertEqual(self.moteur(["D'autres politiques seront lancées."], q="es politiques seront", av="D'autr", ap=" lancées."),
                         ["unique", "identique", ["es politiques seront"]])   # la citation publiée coupait déjà ce mot

    def test_doublons_absents_et_texte_modifie(self):
        page = ["Pour les écoles rurales : ouvrir une classe par village. ", "Pour les écoles urbaines : ouvrir une classe par village. "]
        q = "ouvrir une classe par village."
        self.assertEqual(self.moteur(page, q=q), ["ambigu", 2])
        self.assertEqual(self.moteur(page, q=q, av="Pour les écoles urbaines : "), ["contexte", "identique", [q]])
        self.assertEqual(self.moteur(page, q=q, av="Pour les écoles de montagne : "), ["ambigu", 2])   # un entourage presque pareil ne départage rien
        self.assertEqual(self.moteur(page, q="ouvrir deux classes par village.", av="Pour les écoles urbaines : "), ["modifie", 0])
        self.assertEqual(self.moteur(page, q="fermer toutes les gares du pays"), ["absent", 0])
        self.assertEqual(self.moteur(["Dette : 3 %"], q="3 %"), ["ambigu", 1])   # trop court pour être cru seul
        self.assertEqual(self.moteur(["", "   "], q=q), ["absent", 0])

    def test_aucun_doublon_ne_se_cache(self):
        q = "ouvrir une classe par village"
        avec = lambda n, fin="": ["".join(f"Commune {i} : {q}. " for i in range(n)) + fin]
        self.assertEqual(self.moteur(avec(700), q=q), ["ambigu", 700])
        self.assertEqual(self.moteur(avec(700), q=q, av="Commune 650 : "), ["contexte", "identique", [q]])
        self.assertEqual(self.moteur(avec(700, f"Commune 3 : {q}. "), q=q, av="village. Commune 3 : ")[0], "ambigu")   # le second « 3 » est la 701e place
        self.assertEqual(self.moteur([f"On va {q}. Puis ouvrir une classe par vil-\n", "lage."], q=q), ["ambigu", 2])   # l'un des deux est coupé en bout de ligne

    def test_entourage_change_est_dit(self):
        lire = """([m, c]) => { const r = Ancrage.chercher(Ancrage.indexer(m), c); return [r.etat, r.entourage] }"""
        page = self.ouvrir()
        page.goto("about:blank")
        page.add_script_tag(content=MOTEUR)
        c = {"q": "ouvrir une classe par village", "av": "Nous allons, dès la rentrée, ", "ap": " et recruter des maîtres."}
        self.assertEqual(page.evaluate(lire, [["Nous allons, dès la rentrée, ouvrir une classe par village et recruter des maîtres."], c]), ["unique", True])
        self.assertEqual(page.evaluate(lire, [["Nos adversaires voulaient ouvrir une classe par village, ce serait ruineux."], c]), ["unique", False])

    def test_blocs_voisins_ne_font_pas_un_mot(self):
        page = self.ouvrir()
        page.goto("about:blank")
        page.set_content("<ul><li>Un pas</li><li>sage et mesuré</li></ul><p>Tenir le cap<br>ital public</p><p>Un pas<b>sage</b> couvert</p>")
        page.add_script_tag(content=MOTEUR)
        lire = "q => Ancrage.chercher(Ancrage.indexNoeuds(Ancrage.noeuds(document.body, null)), { q }).etat"
        self.assertEqual([page.evaluate(lire, q) for q in ("Un passage et mesuré", "Un pas sage et mesuré", "Tenir le capital public", "Un passage couvert")],
                         ["decoupe", "unique", "decoupe", "unique"])

    # --- dans la page
    def test_memes_contours_que_les_places_preparees(self):
        for doc, vue, ecart, plus in (("web", "original", .6, {}), ("web", "texte", .6, {}), ("pdf", "original", .01, {}), ("pdf", "original", 3, {"pdf": "original"}),
                                      ("pdf", "texte", .6, {}), ("delta", "original", .6, {})):
            with self.subTest(doc=doc, vue=vue, **plus):
                self.aller(doc, vue=vue, moteur="prepare")
                self.page.wait_for_timeout(250)
                ref = self.traces()
                self.direct(doc, vue=vue, finition="brute", **plus)
                self.page.wait_for_function("n => document.querySelectorAll('.pg-forme').length >= n", arg=len(ref))
                self.page.wait_for_timeout(250)
                lu = self.traces()
                self.assertEqual(set(lu), set(ref))
                for k in ref:
                    self.assertLess(max(abs(a - b) for a, b in zip(lu[k], ref[k])), ecart, k)

    def test_mots_du_pdf_selectionnables_et_contour_cliquable(self):
        self.dessine("pdf")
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
        self.dessine("pdf", miroir="pdf", zoom="100", pageB="3", pdfB="original", zoomB="200", suivre="0")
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
        """Un long PDF : les pages lointaines rendent leur mémoire, celles de l'écran ne se redessinent pas sans fin."""
        long = pdf(*X.PAGES[:2], *[[(20, 100, f"Page {i} du document", False)] for i in range(3, 41)])
        def longue(route):
            d = route.fetch().json()
            d["pages"] = [{**d["pages"][0], "n": i} for i in range(1, 41)]
            route.fulfill(json=d)
        page = self.ouvrir()
        page.route("**/direct/original/*", lambda r: r.fulfill(body=long, content_type="application/pdf"))
        page.route("**/direct/citations/*", longue)
        page.add_init_script("addEventListener('DOMContentLoaded', () => { const g = LecteurPDF.peindre; window.DESSINS = 0; LecteurPDF.peindre = (...a) => { DESSINS++; return g(...a); }; })")
        self.dessine("pdf", page, vue="original", zoom="100")
        for y in range(0, 15000, 700):
            page.evaluate("y => { document.querySelector('.pg-doc[data-cote=A] .pg-defile').scrollTop = y }", y)
            page.wait_for_timeout(60)
        page.wait_for_timeout(500)
        avant = page.evaluate("DESSINS")
        page.wait_for_timeout(400)
        self.assertEqual(page.evaluate("DESSINS"), avant)
        allumees = page.evaluate("[...document.querySelectorAll('.pg-toile')].filter(c => c.width).length")
        self.assertLess(allumees, 16)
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
        self.direct("pdf", vue="texte", proposition="m-a-1")
        self.page.locator(".pg-suite", has_text="le passage a changé").wait_for()
        self.direct("pdf", vue="texte", proposition="m-a-7")
        self.page.locator(".pg-suite", has_text="plusieurs fois, sans rien autour qui les distingue").wait_for()
        self.assertFalse({"m-a-1@1", "m-a-7@1"} & set(self.traces()))
        self.assertIn("dont 2 sans contour ici", self.page.locator(".pg-doc[data-cote=A] .pg-pied").inner_text())

    def test_page_scannee_jamais_situee(self):
        image = pdf(X.PAGES[0], X.PAGES[1], [])   # la troisième page n'a pas de texte, comme une page scannée
        self.page.route("**/direct/original/*", lambda r: r.fulfill(body=image, content_type="application/pdf"))
        self.dessine("pdf", proposition="m-a-2")
        self.page.locator(".pg-suite", has_text="page sans texte lisible, sans doute une image").wait_for()
        self.assertNotIn("m-a-2@3", self.traces())
        self.assertIn("m-a-2@2", self.traces())

    def test_pdf_illisible_images_en_secours(self):
        self.page.route("**/direct/original/*", lambda r: r.fulfill(body=b"%PDF-1.4 abime", content_type="application/pdf"))
        self.dessine("pdf", proposition="m-a-1")
        self.page.locator(".pg-avis", has_text="n’a pas pu être dessiné").wait_for()
        self.page.locator('.pg-page[data-n="1"] img').wait_for()
        self.page.locator(TI.GARDE).first.wait_for(state="attached")
        self.assertEqual(self.page.locator(".pg-toile").count(), 0)

    def test_retour_au_comportement_actuel(self):
        self.direct("web", proposition="m-b-1", moteur="prepare")
        self.assertEqual((self.param("proposition"), self.page.evaluate("typeof Ancrage")), ("m-b-1", "undefined"))

    # --- option B : un PDF garde ses images, l'original est au choix, sur ordinateur
    def test_pdf_en_images_et_original_au_choix(self):
        demandes = []
        self.page.on("request", lambda r: demandes.append(r.url))
        self.direct("pdf", proposition="m-a-1")
        self.page.locator('.pg-page[data-n="1"] img').wait_for()
        self.assertFalse([u for u in demandes if "/original/" in u or "pdfjs" in u])   # rien du PDF n'est demandé tant qu'on ne le choisit pas
        self.page.get_by_role("button", name="PDF d’origine").click()
        self.page.locator('.pg-page[data-n="1"] .pg-toile').wait_for(state="attached")
        self.page.locator(TI.GARDE).first.wait_for(state="attached")
        self.assertEqual((self.param("pdf"), self.param("proposition"), self.page.locator(".pg-page img").count()), ("original", "m-a-1", 0))
        self.assertNotIn("sans contour", self.page.locator(".pg-doc[data-cote=A] .pg-pied").inner_text())   # une page pas encore dessinee n'est pas un manque
        self.page.get_by_role("button", name="Page", exact=True).click()
        self.page.locator('.pg-page[data-n="1"] img').wait_for()
        self.assertIsNone(self.param("pdf"))

    def test_telephone_sans_pdf_dessine(self):
        demandes, page = [], self.ouvrir(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        page.on("request", lambda r: demandes.append(r.url))
        self.dessine("pdf", page, vue="original", proposition="m-a-1")
        page.locator('.pg-page[data-n="1"] img').wait_for()
        self.assertEqual((page.get_by_role("button", name="PDF d’origine").count(), page.locator(".pg-toile").count(), [u for u in demandes if "pdfjs" in u]), (0, 0, []))

    # --- la finition
    def test_contours_arrondis_sans_avaler_de_mot(self):
        """Arrondir et réunir ne change pas ce qui est désigné : les mots dans le contour sont exactement ceux du tracé d'origine."""
        lire = """() => { const b = document.querySelector('.pg-page'), f = b.querySelector('iframe'), doc = f.contentDocument, z = f.z, mots = [], t = b.querySelector('svg').createSVGPoint();
          for (const n of Ancrage.noeuds(doc.body, null)) for (const m of n.data.matchAll(/\\S+/g)) { const r = doc.createRange(); r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length); for (const q of r.getClientRects()) mots.push([m[0], (q.left + q.right) / 2 * z, (q.top + q.bottom) / 2 * z]); }
          return Object.fromEntries([...b.querySelectorAll('.pg-forme')].map(p => [p.dataset.id, mots.filter(([, x, y]) => { t.x = x; t.y = y; return p.isPointInFill(t); }).map(m => m[0]).join(' ')])) }""".replace("\\\\", "\\")
        for largeur in (1440, 900):
            self.page.set_viewport_size({"width": largeur, "height": 900})
            lus = []
            for finition in ("brute", "filet", "voile"):
                self.direct("web", vue="original", finition=finition)
                lus.append(self.page.evaluate(lire))
                self.assertEqual("Q" in self.page.locator(".pg-forme").first.get_attribute("d"), finition != "brute")
            self.assertEqual(lus[0], lus[1])
            self.assertEqual(lus[0], lus[2])
            self.assertEqual(lus[1]["m-b-2"], "Creer un impot sur les tres grandes fortunes.")

    def test_deux_citations_d_une_proposition_ne_comblent_pas_l_entre_deux(self):
        def deux(route):
            d = route.fetch().json()
            next(p for p in d["propositions"] if p["id"] == "m-b-2")["f"].append({"p": 1, "q": "Parler des impots avec les entreprises."})
            route.fulfill(json=d)
        for vue in ("original", "texte"):
            with self.subTest(vue=vue):
                page = self.ouvrir()
                page.route("**/direct/citations/*", deux)
                self.direct("web", page, vue=vue, proposition="m-b-2")
                self.assertEqual(page.evaluate("""() => { const p = document.querySelector('.pg-forme[data-id="m-b-2"]'), b = p.closest('.pg-page'), f = b.querySelector('iframe'), doc = f ? f.contentDocument : document;
                  const o = f ? { left: 0, top: 0 } : b.getBoundingClientRect(), z = f ? f.z : 1, t = b.querySelector('.pg-calque').createSVGPoint();
                  return ['Creer un', 'Garder les', 'Parler des'].map(m => { const n = Ancrage.noeuds(f ? doc.body : b.querySelector('.pg-texte'), null).find(n => n.data.includes(m)), r = doc.createRange(), i = n.data.indexOf(m);
                    r.setStart(n, i); r.setEnd(n, i + m.length); const q = r.getBoundingClientRect(); t.x = ((q.left + q.right) / 2 - o.left) * z; t.y = ((q.top + q.bottom) / 2 - o.top) * z; return p.isPointInFill(t); }) }"""), [True, False, True])

    def test_memes_mots_teinte_une_seule_fois(self):
        def meme(route):   # une seconde proposition sur la citation de m-b-3
            d = route.fetch().json()
            par = {p["id"]: p for p in d["propositions"]}
            par["m-b-4"]["f"] = [dict(f) for f in par["m-b-3"]["f"]]
            route.fulfill(json=d)
        self.page.route("**/direct/citations/*", meme)
        self.direct("web", vue="original")
        fond = lambda i: self.page.locator(f'.pg-forme[data-id="{i}"]').evaluate("e => getComputedStyle(e).fill")
        vides = [bool(re.search(r"/ 0\)$|, 0\)$|transparent", fond(i))) for i in ("m-b-3", "m-b-4")]
        self.assertEqual(sorted(vides), [False, True])
        dessous = "m-b-3" if vides[0] else "m-b-4"
        self.page.evaluate("i => { const u = new URL(location.href); u.searchParams.set('proposition', i); location.href = u }", dessous)   # lue, la seconde reprend son contour
        self.page.locator(f'.garde > .pg-forme[data-id="{dessous}"]').wait_for(state="attached")
        self.assertNotRegex(fond(dessous), r"/ 0\)$|, 0\)$|transparent")

    def test_une_seule_forme_par_passage(self):
        page = self.page
        self.direct("web")
        formes = lambda boites, coule=False: page.evaluate("([b, c]) => { const d = Formes.contour([b], 0, c); return [(d.match(/Z/g) || []).length, d.split('Z').at(-1), Formes.coin(d)] }", [boites, coule])
        self.assertEqual(formes([[100, 0, 400, 20], [20, 24, 390, 44], [20, 48, 200, 68]]), [1, "", [100, 0]])
        self.assertEqual(formes([[300, 0, 400, 20], [20, 24, 200, 44]]), [2, "M200 22L300 22", [300, 0]])   # fin de ligne puis début de la suivante : un fil les relie
        paragraphes = [[20, 0, 200, 20], [20, 52, 200, 72]]
        self.assertEqual(formes(paragraphes, True)[0], 1)   # page web ou texte : deux paragraphes d'une même citation
        self.assertEqual(formes(paragraphes)[0], 2)         # PDF : un intertitre peut être posé entre les deux
        self.assertEqual(formes([[20, 200, 200, 220], [300, 0, 480, 20]])[0], 2)   # deux colonnes restent deux formes
        fin = page.evaluate("Formes.contour([[[100, 0, 400, 20], [20, 24, 250, 44]]], 0)")
        self.assertNotIn("400 44", fin)   # la dernière ligne finit où finit la citation : un autre passage peut suivre
        self.assertIn("250", fin)

    def test_couleur_du_candidat_puis_de_la_relation(self):
        trait = lambda sel: self.page.locator(sel).first.evaluate("e => getComputedStyle(e).stroke")
        self.direct("web", vue="original")
        repos = trait(".pg-doc[data-cote=A] .pg-trace > .pg-forme")
        self.aller("pdf", miroir="web", vueB="original", proposition="m-a-1", propositionB="m-b-1")
        a, b = trait(".pg-doc[data-cote=A] .garde > .pg-forme"), trait('.pg-doc[data-cote=B] [data-rel=oppose] > .pg-forme')
        self.assertEqual(b, self.page.locator('.pg-doc[data-cote=B] [data-rel=oppose] circle').first.evaluate("e => getComputedStyle(e).fill"))   # le trait a la couleur du signe
        self.assertEqual(len({repos, a, b}), 3)
        self.assertEqual(self.page.locator(".pg-doc[data-cote=B] [data-rel=oppose] .pg-signe text").first.text_content(), "≠")
        self.assertEqual(self.page.locator(".pg-doc[data-cote=A] [data-rel]").count(), 0)
        ailleurs = self.page.locator(".pg-doc[data-cote=B] .ailleurs > .pg-forme").first.evaluate("e => getComputedStyle(e).fill")
        self.assertRegex(ailleurs, r"0\)$|transparent")   # hors sujet : ni teinte de candidat, ni relation

    def test_filet_lisible_en_clair_et_en_sombre(self):
        """Le contour gardé se distingue du fond (3 pour 1 au moins), même pour les couleurs les plus claires."""
        mesure = """couleur => { const p = document.querySelector('.pg-doc[data-cote=A]'); p.style.setProperty('--cc', couleur); p.style.setProperty('--cc-clair', couleur);
          const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), lire = v => { c.clearRect(0, 0, 1, 1); c.fillStyle = v; c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); };
          const l = v => v.map(x => (x /= 255) <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4).reduce((s, x, i) => s + x * [.2126, .7152, .0722][i], 0);
          const f = document.querySelector('.garde > .pg-forme'); f.style.transition = 'none';
          const [a, b] = [l(lire(getComputedStyle(f).stroke)), l(lire(getComputedStyle(f.closest('.pg-page')).backgroundColor))].sort((x, y) => y - x); return (a + .05) / (b + .05) }"""
        registre = json.loads((ICI / "donnees/candidats_2027.json").read_text(encoding="utf-8"))
        candidats = [c for v in registre.values() if isinstance(v, list) for c in v if isinstance(c, dict) and c.get("color")]
        self.assertGreater(len(candidats), 10)
        for theme, champ, vue in (("light", "color", "original"), ("light", "color", "texte"), ("dark", "color_sombre", "texte"), ("dark", "color", "original")):
            page = self.ouvrir(color_scheme=theme)
            self.direct("web", page, vue=vue, proposition="m-b-1")
            for c in candidats:
                self.assertGreater(page.evaluate(mesure, c.get(champ) or c["color"]), 3, f"{c['id']}, {theme}, {vue}")

    def test_mouvement_sobre_et_reduit(self):
        duree = "e => getComputedStyle(e).transitionDuration"
        self.direct("web", proposition="m-b-1")   # le navigateur des tests demande un mouvement réduit
        self.assertEqual(self.page.locator(".pg-forme").first.evaluate(duree), "0s")
        page = self.ouvrir(reduced_motion="no-preference")
        self.direct("web", page, vue="original")
        self.assertIn("0.18s", page.locator(".pg-forme").first.evaluate(duree))
        page.locator('.pg-forme[data-id="m-b-1"]').click()
        page.locator(".pg-plume").first.wait_for(state="attached")   # l'étoile trace le contour, une fois
        page.locator(".pg-plume").first.wait_for(state="detached")
        self.assertEqual(page.locator('.garde > .pg-etoile').evaluate("e => getComputedStyle(e).opacity"), "1")


for nom in [n for n in dir(TI.ProgrammeTests) if n.startswith("test_")]:
    setattr(Navigateur, nom, None)   # deja passes par leur propre fichier

if __name__ == "__main__":
    import unittest
    unittest.main()
