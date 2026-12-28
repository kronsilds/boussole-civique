"""Page /programme/ dans un vrai navigateur, avec le petit dossier de programmes_exemple.py et le vrai serveur, sur ce PC.

Ce que ces tests protegent : une proposition a un seul contour, a sa place et a toutes les echelles ; les quatre relations et les
absences ne se confondent pas ; l'adresse suffit a retrouver ce qu'on lisait ; la page archivee n'execute et n'appelle rien.
Navigateur : Chromium de Playwright, ou celui de PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH ; sans lui, les tests sont sautes."""
import os
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path

import programmes_exemple as X
import serveur_constellation_2027 as SC
from test_programmes_2027 import OUTILS

GARDE = ".pg-trace.garde"
RELATIONS = {"m-b-1": ("oppose", "Catégorie de réponse opposée"), "m-b-2": ("meme", "Même catégorie de réponse"), "m-b-3": ("autre", "Autre catégorie"),
             "m-b-4": ("sans", "Même sujet, réponses non comparables")}


@unittest.skipUnless(OUTILS, "pdfplumber, pypdfium2 et Pillow sont facultatifs")
class ProgrammeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("Test navigateur facultatif, installer Playwright et Chromium")
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        executable = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
        if not executable and not Path(pw.chromium.executable_path).is_file():
            raise unittest.SkipTest("Chromium absent, installer le navigateur Playwright ou définir PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
        cls.navigateur = pw.chromium.launch(executable_path=executable)
        cls.addClassCleanup(cls.navigateur.close)
        cls.dir = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.dir, ignore_errors=True)
        cls.cles = X.atelier(cls.dir)
        X.generer(cls.dir)
        ici = Path(SC.__file__).parent
        shutil.copytree(ici / "web/constellation", cls.dir / "web/constellation")
        shutil.copy(ici / "web/constellation_2027.html", cls.dir / "web")
        cls.base = cls.servir(programmes=True)

    @classmethod
    def servir(cls, **options):
        srv = SC.Serveur(("127.0.0.1", 0), SC.fabriquer_handler(cls.dir, **options))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        cls.addClassCleanup(srv.server_close)
        cls.addClassCleanup(srv.shutdown)
        return f"http://127.0.0.1:{srv.server_address[1]}"

    def setUp(self):
        self.page = self.ouvrir()

    def ouvrir(self, base=None, **options):
        contexte = self.navigateur.new_context(**{"reduced_motion": "reduce", "viewport": {"width": 1440, "height": 900}, **options})
        self.addCleanup(contexte.close)
        contexte.set_default_timeout(6000)   # tout est local : au-dela, c'est un echec
        page = contexte.new_page()
        self.erreurs, self.dehors = [], []
        page.on("pageerror", lambda e: None if "ViewTransition" in str(e) else self.erreurs.append(e.stack or str(e)))
        page.on("request", lambda r: None if r.url.startswith((self.base, base or self.base, "data:", "about:")) else self.dehors.append(r.url))
        return page

    def tearDown(self):
        self.assertEqual((self.erreurs, self.dehors), ([], []))

    def aller(self, doc, page=None, **q):
        page = page or self.page
        page.goto(f"{self.base}/programme/{self.cles.get(doc, doc)}?" + "&".join(f"{k}={self.cles.get(v, v)}" for k, v in q.items()))
        page.locator("main.pret").wait_for()
        page.locator(".pg-doc:visible .pg-calque").first.wait_for(state="attached")
        page.locator(":is(#detail .fiche-titre, #detail .guide-titre, .pg-fiche.vide)").first.wait_for(state="attached")
        page.locator("#detailCorps > .muted:only-child", has_text="Chargement").wait_for(state="detached")   # la fiche lit l'export entier
        return page

    def attendre(self, condition, page=None):
        """`wait_for_function` evalue du code dans la page, ce que sa politique de securite interdit."""
        fin = time.monotonic() + 6
        while not (page or self.page).evaluate(condition):
            self.assertLess(time.monotonic(), fin, condition)
            self.page.wait_for_timeout(40)

    def garde(self, cote="A"):
        return self.page.locator(f'.pg-doc[data-cote="{cote}"] {GARDE}')

    def param(self, nom, page=None):
        return (page or self.page).evaluate("n => new URLSearchParams(location.search).get(n)", nom)

    def fiche(self):
        return self.page.locator(".pg-fiche").inner_text().replace("\xa0", " ")

    def test_quatre_relations_et_leurs_mots(self):
        teintes = set()
        for uid, (relation, mots) in RELATIONS.items():
            with self.subTest(uid):
                self.aller("pdf", proposition="m-a-1", miroir="web", propositionB=uid)
                trace = self.garde("B")
                self.assertEqual((trace.get_attribute("data-id"), trace.get_attribute("data-rel")), (uid, relation))
                self.assertEqual(self.page.locator(".pg-verdict").first.get_attribute("data-rel"), relation)
                self.assertIn(mots, self.fiche())
                self.assertNotEqual(trace.locator(".pg-signe text").text_content(), "")   # jamais la couleur seule
                self.assertIn(mots, trace.locator(".pg-forme").get_attribute("aria-label"))
                self.assertIn("Classement automatique, non vérifié", self.fiche())
                teintes.add(trace.locator(".pg-forme").evaluate("e => getComputedStyle(e).stroke"))
                self.assertNotIn("data-rel", self.garde("A").evaluate("e => e.outerHTML.slice(0, 80)"))   # A reste a l'encre
        self.assertEqual(len(teintes), 4)

    def test_cas_mixte_et_categorie_descriptive(self):
        """Ni l'un ni l'autre ne passe pour un accord : le mixte montre chaque question, le descriptif dit qu'il n'a pas de contraire."""
        self.aller("pdf", proposition="m-a-7", miroir="web")
        self.assertEqual(self.garde("B").get_attribute("data-rel"), "mixte")
        self.assertEqual(self.page.locator(".pg-verdict.petit").evaluate_all("l => l.map(e => e.dataset.rel)"), ["meme", "oppose"])
        self.assertIn("Résultat différent selon la question", self.fiche())
        self.aller("pdf", proposition="m-a-8", miroir="web")
        self.assertEqual(self.garde("B").get_attribute("data-rel"), "categorie")
        self.assertIn("ne suffit pas à établir un accord", self.fiche())

    def test_sujet_sans_question(self):
        self.aller("pdf", proposition="m-a-2", miroir="web")
        self.assertEqual(self.param("propositionB"), "m-b-5")   # B suit le sujet de A
        self.assertIn("sans question commune", self.fiche())
        self.assertEqual(self.page.locator(".pg-verdict[data-rel=meme], .pg-verdict[data-rel=oppose]").count(), 0)

    def test_rien_a_comparer_se_dit_sans_tirets(self):
        """Des tirets au ras des lettres gênaient la lecture : un filet continu et plus pâle, et le « ? » reste."""
        self.aller("pdf", proposition="m-a-2", miroir="web")
        self.page.mouse.move(2, 2)
        b = self.page.locator('.pg-doc[data-cote="B"]')
        self.assertEqual(b.locator('.pg-trace[data-rel=noq] .pg-signe text').first.text_content(), "?")
        self.assertEqual(set(b.locator(".pg-forme").evaluate_all("l => l.map(e => getComputedStyle(e).strokeDasharray)")), {"none"})
        gris = lambda: b.locator('.pg-trace[data-rel=noq] > .pg-forme').first.evaluate("e => { const s = getComputedStyle(e); return [s.stroke, parseFloat(s.strokeWidth)] }")
        self.page.add_style_tag(content=".pg-forme{transition:none!important}")
        garde = gris()
        b.locator(".pg-trace[data-rel=noq]").first.evaluate("e => e.classList.remove('garde', 'vu')")
        repos = gris()
        self.assertLess(repos[1], garde[1])        # au repos, plus fin que le passage lu
        self.assertNotEqual(repos[0], garde[0])    # et plus pâle

    def test_la_fiche_est_celle_de_la_carte(self):
        """Une seule fiche pour tout le site : pour chaque proposition, la page écrit exactement ce qu'écrit la carte, avec le même style.
        Seule la source diffère quand la carte connaît la page annotée (`test_la_source_mene_a_la_page_annotee`) : on l'oublie ici."""
        lire = """() => { const d = document.getElementById('detail').cloneNode(true);
          d.querySelectorAll('.backchart, #unrated').forEach(e => e.remove());
          d.querySelectorAll('a[href^="#"]').forEach(a => a.setAttribute('href', '/' + a.getAttribute('href')));
          return [d.querySelector('.detail-head').innerHTML, d.querySelector('#detailCorps').innerHTML] }"""
        styles = """() => [...document.querySelectorAll('#detail, #detail *')].filter(e => !e.closest('#unrated, .backchart'))
          .map(e => { const s = getComputedStyle(e); return [e.localName, e.className.baseVal ?? e.className, s.font, s.color, s.backgroundColor, s.margin, s.padding, s.border, s.display].join('|') })"""
        carte = self.ouvrir()
        carte.goto(f"{self.base}/#carte?affichage=sujet&proposition=m-a-1")
        carte.locator("#detail .vers-document").first.wait_for()
        carte.evaluate("() => { PROGRAMMES = null; }")
        for doc, uid in (("pdf", "m-a-1"), ("pdf", "m-a-2"), ("pdf", "m-a-7"), ("web", "m-b-1"), ("web", "m-b-6")):
            with self.subTest(uid):
                carte.evaluate("u => { const p = propositionDe(u); state.selected = { prop: p.id, star: p.c + '|' + p.t }; renderDetail(); }", uid)
                self.aller(doc, proposition=uid)
                self.assertEqual(self.page.evaluate(lire), carte.evaluate(lire))
                self.assertEqual(self.page.evaluate(styles), carte.evaluate(styles))

    def test_miroir_garde_les_deux_candidats(self):
        """La comparaison met les deux propositions dans le même panneau ; la fiche entière de chacune reste à un clic."""
        self.aller("pdf", proposition="m-a-1", miroir="web", propositionB="m-b-1")
        self.assertEqual(self.page.locator("#detail .fil-qui").all_inner_texts(), ["A\nAda Alpha", "B\nBob Bravo"])
        self.assertEqual(self.page.locator("#detail .pg-cote blockquote.extrait").count(), 2)
        self.assertEqual(self.page.locator("#detail .slider").first.locator(".sl-mark").evaluate_all("l => l.map(e => e.dataset.cote)"), ["A", "B"])
        self.assertIn("A plus d’État", self.fiche())
        self.page.get_by_role("button", name="Fiche entière : Bob Bravo").click()
        self.assertEqual(self.page.locator("#detail .fil-qui").all_inner_texts(), ["Bob Bravo"])
        self.assertEqual(self.param("proposition"), "m-a-1")   # lire l'une ne défait pas la comparaison
        self.page.get_by_role("button", name="Comparer", exact=True).click()
        self.assertEqual(self.page.locator("#detail .pg-cote").count(), 2)

    def test_un_choix_dans_b_mene_a_au_meme_sujet(self):
        """Dans les deux sens. Si A n'a rien sur ce sujet, il reste où il est, et la comparaison le dit."""
        choisir = lambda uid: self.page.locator(f'.pg-trace[data-id="{uid}"] .pg-forme').first.click()
        self.aller("pdf", proposition="m-a-1", miroir="web")
        choisir("m-b-10")
        self.attendre("new URLSearchParams(location.search).get('proposition') === 'm-a-8'")
        self.assertEqual(self.param("propositionB"), "m-b-10")
        choisir("m-a-7")
        self.attendre("new URLSearchParams(location.search).get('propositionB') === 'm-b-9'")
        self.assertEqual(self.param("proposition"), "m-a-7")
        self.page.get_by_role("button", name="Suivre le sujet").click()
        choisir("m-b-10")
        self.attendre("new URLSearchParams(location.search).get('propositionB') === 'm-b-10'")
        self.assertEqual(self.param("proposition"), "m-a-7")
        self.aller("pdf", proposition="m-a-1", miroir="delta")
        choisir("m-d-1")
        self.attendre("new URLSearchParams(location.search).get('propositionB') === 'm-d-1'")
        self.assertEqual(self.param("proposition"), "m-a-1")
        self.assertIn("Aucune proposition sur ce sujet dans ce document A : rien n’est comparé.", self.fiche())

    def test_les_commandes_de_la_fiche_menent_au_document(self):
        self.aller("pdf", proposition="m-a-1")
        self.page.locator("#detail .sj-rel.oppose > summary").click()
        self.page.locator("#detail .sj-rel.oppose .sj-une", has_text="Bravo").click()   # une proposition d'un autre candidat : en regard
        self.page.locator("#detail .pg-verdict[data-rel=oppose]").wait_for()
        self.assertEqual((self.param("proposition"), self.param("miroir"), self.param("propositionB")), ("m-a-1", self.cles["web"], "m-b-1"))
        self.aller("pdf", proposition="m-a-1")
        self.page.get_by_role("button", name="Fermer la fiche").click()
        self.assertIsNone(self.param("proposition"))
        self.aller("pdf", proposition="m-a-1")
        self.page.locator("#detail .fil-qui .fil-lien").click()   # le candidat : sa fiche, sur la carte
        self.page.wait_for_url("**/#carte?*fiche=a*")

    def test_reprise_lue_avec_sa_reference(self):
        self.aller("pdf", proposition="m-a-1", miroir="web", propositionB="m-b-6")
        self.assertEqual(self.garde("B").get_attribute("data-rel"), "oppose")
        self.assertIn("Ce passage redit « Suppression des impôts de production »", self.fiche())

    def test_trois_absences(self):
        self.aller("pdf", proposition="m-a-1", miroir="delta")
        self.assertIn("Aucune proposition sur ce sujet dans ce document.", self.fiche())
        self.assertIn("Dan Delta lus par l’Atlas : 1 proposition", self.fiche())
        self.assertIsNone(self.param("propositionB"))
        self.aller("pdf", proposition="m-a-2", miroir="delta")
        self.assertIn("Cela ne dit pas que Dan Delta n’a pas de position", self.fiche())
        self.aller("pdf", proposition="m-a-6", miroir="web")   # un principe n'est compare a rien
        self.assertEqual(self.page.locator(".pg-trace[data-rel]").count(), 0)

    def test_un_contour_exact_a_toutes_les_echelles(self):
        """Le trace suit les lignes du texte de l'instantane, sans le rectangle qui les engloberait, a 100 comme a 150 %."""
        ecarts = """() => { const b = document.querySelector('.pg-page'), f = b.querySelector('iframe'), g = b.querySelector('.garde .pg-forme'), z = f.getBoundingClientRect(),
          k = z.width / f.offsetWidth, q = [...f.contentDocument.querySelectorAll('[data-ancre]')].filter(e => e.dataset.ancre.split(' ').includes(N)).flatMap(e => [...e.getClientRects()]),
          c = g.getBoundingClientRect(), x = (a, h) => Math.round(z[h] + a * k);
          return [c.left - x(Math.min(...q.map(r => r.left)), 'left'), c.right - x(Math.max(...q.map(r => r.right)), 'left'), c.top - x(Math.min(...q.map(r => r.top)), 'top'),
            c.bottom - x(Math.max(...q.map(r => r.bottom)), 'top')].map(Math.abs) }"""
        for zoom in ("100", "150"):
            self.aller("web", proposition="m-b-1", vue="original", zoom=zoom)
            numero = self.page.evaluate("async () => { const d = await (await fetch(location.pathname.replace('/programme/', '/programme/donnees/') + '.json')).json(); return String(d.propositions.findIndex(p => p.id === 'm-b-1')) }")
            self.assertEqual(self.page.locator(f"{GARDE} .pg-forme").count(), 1)
            for e in self.page.evaluate(ecarts.replace("N)", f"'{numero}')")):
                self.assertLess(e, 6, zoom)

    def test_union_orthogonale(self):
        self.aller("pdf")
        f = lambda p: self.page.evaluate("p => Formes.contour(p, 0)", p)
        self.assertEqual(f([[[10, 0, 90, 10], [0, 10, 50, 20]]]), "M10 0L90 0L90 10L50 10L50 20L0 20L0 10L10 10Z")   # deux lignes, un seul trace
        self.assertEqual(f([[[0, 0, 20, 10], [22, 0, 50, 10]]]).count("M"), 1)                                      # l'espace entre deux mots n'est pas un trou
        self.assertEqual(f([[[0, 80, 40, 90], [60, 0, 100, 10]]]).count("M"), 2)                                    # deux colonnes : deux morceaux
        self.assertEqual(f([]), "")

    def test_une_proposition_sur_deux_pages(self):
        self.aller("pdf", proposition="m-a-2")
        self.page.locator('.pg-page[data-n="3"] .pg-calque').wait_for(state="attached")
        self.assertEqual(self.garde().evaluate_all("l => l.map(g => g.closest('.pg-page').dataset.n)"), ["2", "3"])
        self.assertIn("Une proposition, 2 passages : p. 2, p. 3", self.fiche())
        self.page.get_by_role("button", name="p. 3", exact=True).click()
        self.attendre("new URLSearchParams(location.search).get('page') === '3'")
        self.assertEqual(self.param("proposition"), "m-a-2")

    def test_ancrage_partiel_dit_et_texte_en_secours(self):
        self.aller("pdf", proposition="m-a-4")
        self.assertIn("Contour partiel : présent dans le fichier, mais invisible sur la page.", self.fiche())
        self.aller("pdf", proposition="m-a-3")
        self.assertEqual(self.page.locator('.pg-trace[data-id="m-a-3"]').count(), 0)
        self.assertIn("Sans contour sur cette page", self.fiche())
        self.page.get_by_role("button", name="Texte", exact=True).click()
        self.page.locator('.pg-trace[data-id="m-a-3"]').wait_for(state="attached")
        self.assertEqual(self.param("vue"), "texte")

    def test_survol_passager_clic_garde_echap_libere(self):
        self.aller("web")
        forme = self.page.locator('.pg-trace[data-id="m-b-2"] .pg-forme')
        forme.hover()
        self.page.locator(".pg-etat", has_text="Aperçu").wait_for()
        self.assertIsNone(self.param("proposition"))
        self.page.locator(".pg-fil").hover()
        self.page.locator("#detail .guide-titre", has_text="Lire ce programme").wait_for()
        forme.click()
        self.page.locator(".pg-etat", has_text="Proposition gardée").wait_for()
        self.assertEqual(self.param("proposition"), "m-b-2")
        self.page.locator('.pg-trace[data-id="m-b-3"] .pg-forme').hover()   # un apercu n'efface pas ce qu'on garde
        self.page.locator("#detail .fiche-titre", has_text="Impôts gardés").wait_for()
        self.assertEqual(self.param("proposition"), "m-b-2")
        self.page.keyboard.press("Escape")
        self.assertIsNone(self.param("proposition"))

    def test_au_clavier(self):
        self.aller("web")
        self.assertEqual(self.page.locator('.pg-doc[data-cote="A"] .pg-forme[tabindex="0"]').count(), 1)   # un seul arret de tabulation
        self.page.locator('.pg-doc[data-cote="A"] .pg-forme[tabindex="0"]').focus()
        self.page.keyboard.press("ArrowDown")
        self.attendre("document.activeElement.dataset.id && document.activeElement.dataset.id !== 'm-b-7'")
        vise = self.page.evaluate("document.activeElement.dataset.id")
        self.page.keyboard.press("Enter")
        self.attendre("new URLSearchParams(location.search).has('proposition')")
        self.assertEqual(self.param("proposition"), vise)
        self.assertEqual(self.page.evaluate("document.activeElement.getAttribute('aria-pressed')"), "true")
        for bouton in self.page.locator(".pg button:visible").all():
            self.assertTrue((bouton.get_attribute("aria-label") or bouton.inner_text()).strip())

    def test_l_adresse_retrouve_la_vue_et_l_historique_la_remonte(self):
        self.aller("pdf", proposition="m-a-1")
        self.page.get_by_role("button", name="Miroir", exact=True).click()
        self.attendre("new URLSearchParams(location.search).has('propositionB')")
        self.page.locator('.pg-doc[data-cote="B"]').get_by_role("button", name="Agrandir").click()
        self.assertEqual((self.param("zoomB"), self.param("zoom")), ("125", None))   # chaque document a son echelle
        adresse, fiche = self.page.url, self.fiche()
        self.page.reload()
        self.page.locator("main.pret").wait_for()
        self.assertEqual((self.page.url, self.fiche()), (adresse, fiche))
        self.page.locator('.pg-doc[data-cote="B"] .pg-trace[data-id="m-b-3"] .pg-forme').click()
        self.assertEqual(self.param("propositionB"), "m-b-3")
        self.page.go_back()
        self.page.locator(f'.pg-doc[data-cote="B"] {GARDE}[data-id="{self.param("propositionB")}"]').wait_for(state="attached")
        self.assertEqual(self.page.url, adresse)
        self.page.go_back()
        self.page.locator("main:not(.miroir)").wait_for()
        self.assertEqual(self.param("proposition"), "m-a-1")

    def test_inverser(self):
        self.aller("pdf", proposition="m-a-1", miroir="web", propositionB="m-b-1")
        self.page.get_by_role("button", name="Inverser").click()
        self.attendre(f"location.pathname.endsWith('{self.cles['web']}')")
        self.assertEqual((self.param("proposition"), self.param("propositionB"), self.param("miroir")), ("m-b-1", "m-a-1", self.cles["pdf"]))
        self.assertEqual(self.garde("B").get_attribute("data-rel"), "oppose")

    def test_page_archivee_inerte(self):
        self.aller("web", vue="original")
        cadre = self.page.locator(".pg-cadre iframe")
        self.assertEqual(cadre.get_attribute("sandbox"), "allow-same-origin")
        self.assertIsNone(self.page.evaluate("window.PIRATE ?? document.querySelector('iframe').contentWindow.PIRATE ?? null"))
        self.assertEqual(cadre.evaluate("f => f.contentDocument.querySelectorAll('script,form,input,iframe,object,embed,link,[href],[src],[onclick]').length"), 0)
        self.assertEqual(self.page.locator('.pg-trace[data-id="m-b-5"]').count(), 1)   # un bloc qui attendait un script est montre
        self.assertEqual(self.page.locator('.pg-trace[data-id="m-b-6"]').count(), 1)   # hors du corps de la page : pas coupe pour autant
        self.assertEqual(cadre.evaluate("f => f.contentDocument.defaultView.getComputedStyle([...f.contentDocument.querySelectorAll('li [data-ancre]')][1]).color"), "rgb(29, 27, 23)")
        self.assertIn("Mise en page partielle", self.page.locator(".pg-avis").all_inner_texts()[0])
        self.assertEqual(self.dehors, [])

    def test_pas_de_contour_sur_des_mots_invisibles(self):
        self.aller("web", vue="original", proposition="m-b-8")
        self.assertEqual(self.page.locator('.pg-trace[data-id="m-b-8"]').count(), 0)
        self.assertIn("Sans contour sur cette page : présent dans le fichier, mais invisible sur la page.", self.fiche())
        self.aller("web", vue="texte", proposition="m-b-8")
        self.assertEqual(self.page.locator('.pg-trace[data-id="m-b-8"]').count(), 1)

    def test_la_source_mene_a_la_page_annotee(self):
        """Le titre de la source ouvre le passage annoté, et le document d'origine reste à côté. Le titre ne mène jamais à un autre
        document que celui qu'il nomme."""
        self.page.goto(f"{self.base}/#carte?affichage=sujet&sujet=impots&proposition=m-a-1")
        source = self.page.locator("#detail .fiche-source").first
        titre, origine = source.locator("a").nth(0), source.locator("a").nth(1)
        source.locator(".vers-document").wait_for()
        p = self.page.evaluate("(({ src, url }) => ({ src, url }))(D.proposals.find(p => p.id === 'm-a-1'))")
        self.assertEqual(source.locator("a").count(), 2)
        self.assertEqual(titre.text_content(), p["src"])
        self.assertRegex(titre.get_attribute("href"), rf"^/programme/{self.cles['pdf']}\?.*proposition=m-a-1")
        self.assertIsNone(titre.get_attribute("target"))
        self.assertEqual([origine.text_content(), origine.get_attribute("href"), origine.get_attribute("target"), origine.get_attribute("rel")],
                         ["Document d’origine", p["url"], "_blank", "noopener"])
        ailleurs = self.page.evaluate("""() => { const p = { ...D.proposals.find(p => p.id === 'm-a-1'), url: 'https://ailleurs.example/x#page=2' };
          return [titreSource(p, 'T').getAttribute('href'), suiteSource(p).at(-1).textContent, titreSource({ ...p, id: 'inconnue' }, 'T').getAttribute('href'), suiteSource({ ...p, id: 'inconnue' }).length, titreSource({ ...p, url: '' }, 'T')] }""")
        self.assertEqual(ailleurs, ["https://ailleurs.example/x#page=2", "Lire dans le document →", "https://ailleurs.example/x#page=2", 0, "T"])
        titre.click()
        self.page.locator("main.pret").wait_for()
        self.assertEqual(self.param("proposition"), "m-a-1")

    def test_aller_et_retour_avec_la_carte(self):
        self.page.goto(f"{self.base}/#carte?affichage=sujet&sujet=impots&candidats=a,b&proposition=m-a-1")
        lien = self.page.locator("#detail .vers-document").first
        lien.wait_for()
        vue = self.page.evaluate("location.hash")
        lien.click()
        self.page.locator("main.pret").wait_for()
        self.assertEqual(self.param("proposition"), "m-a-1")
        self.assertEqual(self.page.locator(".pg-retour").get_attribute("href"), "/" + vue)
        self.page.get_by_role("button", name="Miroir", exact=True).click()
        self.attendre("new URLSearchParams(location.search).has('miroir')")
        self.assertEqual(self.param("miroir"), self.cles["web"])   # un candidat de la vue quittee, qui parle du sujet
        self.page.get_by_role("link", name="Sur la carte").click()
        self.page.locator("#detail .vers-document").first.wait_for()
        self.assertIn("proposition=m-a-1", self.page.url)
        self.page.locator("#detail .vers-document").first.click()   # le miroir est retrouve
        self.page.locator("main.pret.miroir").wait_for()
        self.assertEqual((self.param("proposition"), self.param("miroir")), ("m-a-1", self.cles["web"]))

    def test_carte_sans_la_rubrique_et_noms_masques(self):
        ferme = self.servir()
        page = self.ouvrir(base=ferme)
        page.goto(f"{ferme}/#carte?affichage=sujet&sujet=impots&proposition=m-a-1")
        page.locator("#detail .fiche-source").first.wait_for()
        page.wait_for_load_state("networkidle")
        self.assertEqual(page.locator(".vers-document, .source-origine").count(), 0)
        self.assertEqual(page.locator("#detail .fiche-source a").first.get_attribute("target"), "_blank")   # le titre mène à l'original, comme avant
        self.page.goto(f"{self.base}/#carte?noms=masques&affichage=sujet&sujet=impots")
        self.page.wait_for_load_state("networkidle")
        self.assertEqual(self.page.evaluate("[pageAnnotee(D.proposals.find(p => p.id === 'm-a-1')), lireProgrammeDe('a').length]"), [None, 0])

    def test_parametres_hostiles_ignores(self):
        self.page.goto(f"{self.base}/programme/{self.cles['pdf']}?miroir=https://{X.TIERS}/&proposition=%3Cimg%20src=x%3E&zoom=9999&page=-3&carte=x%3Deco%22%3E%3Cscript%3E&vue=data:")
        self.page.locator("main.pret").wait_for()
        self.assertEqual(self.page.locator(".miroir, .garde").count(), 0)
        self.assertTrue(self.page.locator(".pg-retour").get_attribute("href").startswith("/#carte?"))
        self.assertEqual(self.page.locator("main script, main img[src='x']").count(), 0)

    def test_telephone(self):
        page = self.ouvrir(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
        self.page = page
        self.aller("pdf", proposition="m-a-1", miroir="web")
        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), 375)
        self.assertEqual(page.locator(".pg-doc:visible").count(), 1)
        self.assertEqual(page.locator("#detail:visible").count(), 0)   # on arrive sur le document
        page.get_by_role("button", name="B · Bravo").tap()
        self.assertEqual(page.locator(".pg-doc:visible").get_attribute("data-cote"), "B")
        # le contour est redessine quand B prend sa largeur : mesurer celui du moment, pas un element retenu avant
        self.attendre("""(() => { const g = document.querySelector('.pg-doc[data-cote="B"] .pg-trace.garde'), d = document.querySelector('.pg-doc[data-cote="B"] .pg-defile').getBoundingClientRect();
            const r = g?.getBoundingClientRect(); return !!r && r.height > 0 && r.top >= d.top - 1 && r.bottom <= d.bottom + 1 })()""")
        self.assertIn("Catégorie de réponse opposée", page.locator(".pg-poignee").inner_text())
        page.locator(".pg-poignee").tap()
        self.assertIn("Catégorie de réponse opposée", page.locator("#detail").inner_text())
        for b in page.locator(".pg button:visible, .pg select:visible").all():
            self.assertGreaterEqual(b.bounding_box()["height"], 24)

    def test_signature_de_l_atlas(self):
        """L'étoile creuse dit que le contour vient de l'Atlas : sur ce qu'on lit seulement, jamais à la place du signe d'une relation."""
        visibles = "[...document.querySelectorAll('.pg-etoile')].filter(e => getComputedStyle(e).opacity === '1').map(e => e.parentNode.dataset.id)"
        self.aller("pdf", proposition="m-a-1", miroir="web", propositionB="m-b-1")
        self.assertEqual(self.page.evaluate(visibles), ["m-a-1"])   # B porte « ≠ »
        self.assertIn("Contours ajoutés par l’Atlas", self.page.locator(".pg-pied").first.inner_text())
        self.assertEqual(self.page.locator(".pg-plume").count(), 0)   # mouvement réduit : l'étoile est là, rien ne bouge
        self.page = self.ouvrir(reduced_motion="no-preference")
        self.aller("web")
        self.attendre("!document.getAnimations({ subtree: true }).length")   # l'ouverture est finie
        self.page.locator('.pg-trace[data-id="m-b-2"] .pg-forme').click()
        self.attendre("document.querySelectorAll('.pg-plume').length === 1")
        self.assertEqual(self.page.evaluate("[...document.querySelectorAll('.ecrit')].map(g => g.dataset.id)"), ["m-b-2"])   # un seul à la fois
        self.attendre("!document.querySelector('.pg-plume, .ecrit') && !document.getAnimations({ subtree: true }).length")
        self.assertEqual(self.page.evaluate(visibles), ["m-b-2"])

    def test_mouvement_reduit_et_theme(self):
        self.aller("web", proposition="m-b-1")
        self.assertEqual(self.page.evaluate("document.getAnimations().length"), 0)
        fond = "getComputedStyle(document.getElementById('detail')).backgroundColor"
        clair = self.page.evaluate(fond)
        self.page.evaluate("document.documentElement.dataset.theme = 'dark'")
        self.attendre("document.documentElement.dataset.dark === '1'")
        self.assertNotEqual(self.page.evaluate(fond), clair)


    # --- la liste des propositions du document
    def test_liste_des_titres_du_document(self):
        self.aller("pdf", proposition="m-a-1")   # une proposition gardee : la liste reste a un clic
        bouton = self.page.locator(".pg-ouvre-liste")
        self.assertEqual(bouton.inner_text().split(), ["8", "propositions"])
        bouton.click()
        lignes = self.page.locator(".pg-menu li > button")
        self.assertEqual((lignes.count(), bouton.get_attribute("aria-expanded")), (8, "true"))
        self.assertIn("Impôt sur les grandes entreprises", self.page.locator('.pg-menu [aria-current=true]').inner_text())
        self.assertIn("p. 2", lignes.filter(has_text="Deux réacteurs par région").inner_text())
        self.assertIn("sans contour", lignes.filter(has_text="Passage caché").inner_text())
        lignes.filter(has_text="Écoles").hover()
        self.page.locator("#detail", has_text="Écoles").wait_for()   # un apercu, sans perdre la proposition gardee
        self.assertEqual(self.param("proposition"), "m-a-1")
        lignes.filter(has_text="Prix du service").click()
        self.page.locator(f'{GARDE}[data-id="m-a-7"]').first.wait_for(state="attached")
        self.assertEqual((self.param("proposition"), self.page.locator(".pg-menu").count()), ("m-a-7", 0))

    def test_liste_au_clavier_et_fermeture(self):
        self.aller("pdf")
        bouton = self.page.locator(".pg-ouvre-liste")
        bouton.press("Enter")
        self.page.locator(".pg-menu").wait_for()
        self.page.keyboard.press("ArrowDown")
        self.page.keyboard.press("Escape")
        self.assertEqual(self.page.locator(".pg-menu").count(), 0)
        self.assertTrue(bouton.evaluate("e => e === document.activeElement"))
        bouton.click()
        self.page.locator("#detailCorps").click(position={"x": 6, "y": 6})   # un clic ailleurs la ferme ; la fiche peut deja montrer la ligne au clavier
        self.assertEqual(self.page.locator(".pg-menu").count(), 0)

    def test_liste_en_miroir_dit_la_relation(self):
        self.aller("pdf", miroir="web", proposition="m-a-1")
        self.page.locator(".pg-doc[data-cote=B] .pg-ouvre-liste").click()
        ligne = self.page.locator('.pg-menu button[data-rel=oppose]').first
        self.assertEqual((ligne.locator("b").inner_text(), ligne.locator("b").get_attribute("title")), ("≠", "Catégorie de réponse opposée"))

    def telephone(self, **q):
        self.page = self.ouvrir(viewport={"width": 414, "height": 715}, is_mobile=True, has_touch=True)
        self.aller("pdf", **q)
        return self.page

    def test_au_telephone_le_document_a_tout_l_ecran_pendant_le_defilement(self):
        page = self.telephone(vue="original")
        haut = lambda: page.locator(".pg-doc:visible").bounding_box()["height"]
        self.assertEqual((haut(), page.locator(".pg-fiche.vide").count(), page.locator(".site:visible").count()), (715 - 48, 1, 0))   # ni tiroir, ni bandeau
        defile = "([dy, n]) => { const d = document.querySelector('.pg-doc .pg-defile'); d.dispatchEvent(new WheelEvent('wheel')); d.scrollBy(0, dy); }"
        for _ in range(4):
            page.evaluate(defile, [40, 0])
            page.wait_for_timeout(60)
        self.attendre("document.querySelector('.pg').matches('.plein.defile')")
        self.assertEqual(haut(), 715)
        self.attendre("!document.querySelector('.pg').matches('.defile')")   # arrete : le tiroir pourrait revenir, la barre reste au loin
        self.assertEqual(haut(), 715)
        for _ in range(3):
            page.evaluate(defile, [-25, 0])
            page.wait_for_timeout(60)
        self.attendre("!document.querySelector('.pg').matches('.plein')")   # remonter un peu la ramene

    def test_au_telephone_le_tiroir_apparait_s_ouvre_en_grand_et_se_referme(self):
        page = self.telephone()
        page.locator('.pg-trace[data-id="m-a-1"] .pg-forme').first.tap()
        poignee = page.locator(".pg-poignee", has_text="Impôt sur les grandes entreprises")
        poignee.wait_for()
        self.assertEqual((page.locator(".pg-fiche.ouverte").count(), round(715 - poignee.bounding_box()["y"])), (0, 63))   # le document reste devant
        poignee.tap()
        page.locator(".pg-fiche.ouverte #detail .fiche-titre").wait_for()
        self.assertGreater(page.locator("#detailCorps").bounding_box()["height"], 600)   # les details ont l'ecran
        page.locator(".pg-poignee", has_text="Revenir au programme").tap()
        self.attendre("!document.querySelector('.pg-fiche.ouverte')")
        self.assertEqual(self.param("proposition"), "m-a-1")
        page.locator('.pg-trace[data-id="m-a-1"] .pg-forme').first.tap()   # retoucher la proposition gardee l'ouvre aussi
        page.locator(".pg-fiche.ouverte").wait_for()
        for dy, etat in ((200, ".pg-fiche:not(.ouverte,.vide)"), (-120, ".pg-fiche.ouverte"), (200, ".pg-fiche:not(.ouverte,.vide)"), (60, ".pg-fiche.vide")):   # au doigt : baisser, monter, puis renvoyer
            b = page.locator(".pg-poignee").bounding_box()
            page.mouse.move(b["x"] + 60, b["y"] + 30)
            page.mouse.down()
            page.mouse.move(b["x"] + 60, b["y"] + 30 + dy, steps=4)
            page.mouse.up()
            self.attendre(f"document.querySelector('{etat}')")
        self.assertIsNone(self.param("proposition"))

    def test_au_telephone_les_commandes_sont_derriere_un_bouton(self):
        page = self.telephone()
        page.locator(".pg-ruban .pg-petit").last.tap()
        for role, texte in (("button", "Texte"), ("button", "Miroir"), ("link", "Constellation")):
            self.assertTrue(page.locator(".pg-reglages").get_by_role(role, name=texte, exact=True).first.is_visible())
        page.locator(".pg-reglages").get_by_role("button", name="Miroir").tap()
        page.locator(".pg-ruban .pg-cotes").wait_for()
        self.assertEqual(page.locator(".pg-reglages:visible").count(), 0)
        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), 414)

    # Un iPhone peut perdre un defilement anime (defauts WebKit 239605 et 263808) : aucun n'arrive ici, la proposition choisie si.
    SANS_GLISSE = "for (const n of ['scrollTo', 'scrollBy']) { const vrai = Element.prototype[n]; Element.prototype[n] = function (o, ...r) { if (o?.behavior !== 'smooth') return vrai.call(this, o, ...r); }; }"

    def test_au_doigt_la_page_va_a_la_proposition_choisie_sans_defilement_anime(self):
        self.page = page = self.ouvrir(viewport={"width": 414, "height": 420}, is_mobile=True, has_touch=True, reduced_motion="no-preference")
        page.add_init_script(self.SANS_GLISSE)
        for vue in ("original", "texte"):
            self.aller("pdf", page, vue=vue)
            for uid in ("m-a-8", "m-a-1", "m-a-8"):
                with self.subTest(vue=vue, uid=uid):
                    page.locator(".pg-ouvre-liste:visible").tap()
                    page.locator(f'.pg-menu button[data-id="{uid}"]').tap()
                    self.attendre(f"""[...document.querySelectorAll('.pg-trace.garde[data-id="{uid}"] .pg-forme')].some(e => {{ const r = e.getBoundingClientRect(); return r.width && r.top > 48 && r.top < {420 - 64}; }})""")

    def test_long_programme_au_telephone_n_ecrit_que_les_pages_voisines(self):
        """Deux cents pages de texte ecrites d'un coup font planter un telephone : la place visee arrive sans elles, et ne bouge pas quand on remonte."""
        self.page = page = self.ouvrir(viewport={"width": 414, "height": 715}, is_mobile=True, has_touch=True)
        def document(route):
            d = route.fetch().json()
            d["pages"] = [{**d["pages"][0], "n": n + 1} for n in range(60)]
            for p in d["propositions"]:
                for f in p["f"]:
                    f["p"] = 40 if f["p"] == 1 else 60
            route.fulfill(json=d)
        lus = []
        def texte(route):
            lus.append(route.request.url)
            route.fulfill(response=route.fetch(url=f"{self.base}/programme/donnees/{self.cles['pdf']}/1.json"))
        page.route(f"**/programme/donnees/{self.cles['pdf']}.json", document)
        page.route(f"**/programme/donnees/{self.cles['pdf']}/*.json", texte)
        self.aller("pdf", page, proposition="m-a-8")
        ou = "document.querySelector('.pg-page[data-n=\"40\"] .pg-trace.garde .pg-forme')?.getBoundingClientRect().top"
        self.attendre(f"{ou} > 60 && {ou} < 400")
        page.wait_for_timeout(1100)   # la derniere correction est passee
        self.assertLess(len(lus), 20)
        pire = page.evaluate("""async () => { const d = document.querySelector('.pg-doc .pg-defile'), image = () => new Promise(requestAnimationFrame); let pire = 0;
          for (let i = 0; i < 60; i++) { const e = document.elementFromPoint(200, 300)?.closest('.pg-texte p, .pg-texte h3'), a = e?.getBoundingClientRect().top; d.scrollTop -= 60; await image(); await image();
            if (e) pire = Math.max(pire, Math.abs(e.getBoundingClientRect().top - a - 60)); } return pire; }""")
        self.assertLess(pire, 3)

    def test_choisir_un_document_par_candidat(self):
        self.aller("pdf")
        self.page.locator(".pg-choix").click()
        self.assertEqual([x.split("\n")[0] for x in self.page.locator(".pg-menu .pg-qui").all_inner_texts()], ["Ada Alpha", "Bob Bravo", "Dan Delta"])
        self.assertEqual(self.page.locator(".pg-menu .pg-un").count(), 1)   # seul le candidat lu est deplie
        self.page.locator(".pg-menu [data-c=b]").click()
        self.assertIn("10 propositions", self.page.locator(".pg-menu .pg-un").text_content().replace("\u00a0", " "))
        self.page.locator(".pg-menu input").fill("delta")
        self.assertEqual(self.page.locator(".pg-menu .pg-qui").count(), 1)
        self.page.locator(".pg-menu .pg-un button").click()
        self.page.locator(".pg-l1 b", has_text="Dan Delta").wait_for()
        self.assertTrue(self.page.url.split("?")[0].endswith(self.cles["delta"]))

    def test_choisir_b_dit_qui_parle_du_sujet(self):
        self.aller("pdf", miroir="web", proposition="m-a-1")
        self.page.locator(".pg-doc[data-cote=B] .pg-choix").click()
        self.assertIn("rien sur ce sujet", self.page.locator(".pg-menu [data-c=d]").inner_text())
        self.page.locator(".pg-menu [data-c=a]").click()
        self.assertIn("2 sur ce sujet", self.page.locator(".pg-menu .pg-un").text_content())

    def test_liste_au_telephone_sans_ouvrir_la_feuille(self):
        page = self.ouvrir(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        self.aller("pdf", page)
        page.locator(".pg-ouvre-liste").tap()
        page.locator(".pg-menu li > button", has_text="Prix du service").tap()
        page.locator(".pg-poignee", has_text="Prix du service").wait_for()
        self.assertEqual(page.locator(".pg-fiche.ouverte").count(), 0)   # on voit d'abord la place, la fiche est a un toucher


if __name__ == "__main__":
    unittest.main()
