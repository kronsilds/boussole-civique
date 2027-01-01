"""Fiche d'une proposition et vue « Sujet » de la constellation, avec un export miniature et sans aucun appel réseau.

Ce que ces tests protègent : on sait toujours qui parle (résumé, document, Atlas), et une réponse non déterminée, une question
que la proposition n'aborde pas et une proposition pas encore lue ne se confondent jamais. Au clavier, fermer une fiche ramène à
la ligne ou à la marque qu'elle montrait. Les graphiques de la fiche disent la même chose que ses mots : chaque candidat compté une
fois, l'étoile du candidat à la même place que sur la carte, des noms écrits partout où une couleur les porte.
Navigateur : Chromium de Playwright, ou celui de PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH ; sans lui, les tests sont sautés."""
import os
import unittest
from pathlib import Path
from urllib.parse import urlsplit

import serveur_constellation_2027 as SC

QUESTIONS = [
    {"cle": "a", "court": "Excuse de minorité", "question": "Que prévoit la mesure pour l’excuse de minorité ?",
     "options": {"A": "La garder", "C": "La supprimer ou abaisser la majorité pénale"}, "echelle": ["A", "C"], "hors": [],
     "camps": [["A"], ["C"]]},
    {"cle": "b", "court": "Réponse pénale", "question": "Quelle réponse la mesure privilégie-t-elle ?",
     "options": {"A": "L’éducatif", "B": "L’enfermement"}, "echelle": ["A", "B"], "hors": [], "camps": []}]


def proposition(uid, c, titre, rp=None, **champs):
    p = {"id": uid, "c": c, "t": "securite", "st": "mineurs", "title": titre, "desc": "Ce que propose la mesure, en bref.",
         "quote": "Le document le dit ainsi.", "url": "https://exemple.test/programme", "src": "Le programme", "page": 4,
         "date": "2026-11", "imp": 31, "imp_src": {"programme": 31}, "prec": "precis", "v": {"soc": 52, "feasibility": 0, "rights_income": None},
         "cat": {"legal_instrument": "loi_ordinaire", "cost_estimate": "sans_impact_notable"}, "conf": {"soc": .8, "feasibility": .5},
         "meth": {k: "questionnaire-q2" for k in ("soc", "feasibility", "rights_income")}, "lec": {"m": 1}, "badge": "non_relue"}
    p.update(champs)
    if rp:
        p["rp"] = rp
    return p


EXPORT = {
    "meta": {"lecture": {"m": ["lecteur-1", "lecteur-2"], "arb": "arbitre"}},
    "schema": {k: {"label": k, "range": [0, 100] if k == "feasibility" else [-100, 100]}
               for k in ("eco", "soc", "ouverture", "sov", "ecolo", "rights_status", "feasibility")},
    "candidates": [{"id": "a", "name": "Ada Alpha", "last_name": "Alpha"}, {"id": "b", "name": "Bob Bravo", "last_name": "Bravo"},
                   {"id": "d", "name": "Dan Delta", "last_name": "Delta"}, {"id": "e", "name": "Eve Echo", "last_name": "Echo"}],
    "themes": [{"id": "securite", "label": "Sécurité"}],
    "sous_themes": [{"id": "mineurs", "t": "securite", "label": "Justice des mineurs", "page": True, "q": QUESTIONS}],
    "proposals": [
        proposition("mixte", "a", "Fin de l’excuse", ["C", "N"], ctx=["", "»"], cx="Un constat relevé ailleurs dans le document.",
                    quote="Ada Alpha veut changer la règle. « La justice doit évoluer."),
        proposition("ailleurs", "a", "Comparution immédiate", ["X", "B"]),
        proposition("indeterminee", "a", "Responsabilité", ["N", "N"], tags=["🦄 x"], prec="chiffre", v={"feasibility": 0, "rights_income": None}),
        proposition("autre-aspect", "a", "Autre aspect", ["X", "X"]),
        proposition("non-lue", "a", "Pas encore lue", badge=None),
        proposition("passage", "a", "Avec son passage", ["A", "A"], ctx=["Avant l’extrait.", "Après l’extrait."], badge="en_revision"),
        proposition("relue", "a", "Relue", ["C", "B"], badge=None, lec={"m": 1, "val": "2026-12-01"}, url=None, page=None, date=None),
        proposition("b1", "b", "Abaisser l’âge", ["C", "X"], v={"eco": -30, "soc": 52, "feasibility": 0}),
        proposition("d1", "d", "Garder l’excuse", ["A", "N"], lec={"m": 1, "val": "2026-12-02"}),
        proposition("e1", "e", "Aider les familles", ["X", "X"])]}


class FicheTests(unittest.TestCase):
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
        navigateur = pw.chromium.launch(executable_path=executable)
        cls.addClassCleanup(navigateur.close)
        cls.navigateur = navigateur
        cls.page = navigateur.new_page(reduced_motion="reduce", viewport={"width": 1440, "height": 1000})
        cls.erreurs = []
        cls.page.on("pageerror", lambda e: cls.erreurs.append(e.stack or str(e)))

        def repondre(route):
            chemin = urlsplit(route.request.url).path
            if chemin == "/" + SC.EXPORT:
                return route.fulfill(json=EXPORT)
            if chemin.startswith("/api/"):
                return route.fulfill(json={})
            fichier, mime = SC.FICHIERS[SC.PAGE if chemin == "/" else chemin]
            route.fulfill(path=Path(SC.__file__).parent / fichier, content_type=mime)
        cls.page.route("**/*", repondre)
        cls.repondre = staticmethod(repondre)

    def tearDown(self):
        erreurs, self.erreurs[:] = self.erreurs[:], []
        self.assertEqual(erreurs, [])

    def fiche(self, uid, affichage="sujet"):
        self.page.goto("about:blank")
        self.page.goto(f"http://atlas.test/#carte?affichage={affichage}&sujet=mineurs&proposition={uid}")
        self.page.locator("#detail .fiche-titre").wait_for()
        return self.page.locator("#detail")

    def textes(self, fiche, selecteur):
        return [t.replace("\xa0", " ") for t in fiche.locator(selecteur).all_inner_texts()]

    def test_phrase_coupee_par_un_changement_de_page(self):
        """La fiche montre la phrase entière et ses deux pages ; le reste de la page n'est pas écrit une seconde fois."""
        ajoutees = [
            proposition("coupee", "a", "Phrase coupée par la page", quote="Une police placée sous", page=30, badge=None,
                        qs=["contrôle exclusif d’Ada Alpha.", 31], ctx=["Avant l’extrait.", "Reste de la page."]),
            proposition("coupee-avant", "a", "Début page précédente", quote=", et une justice proche", page=31, badge=None,
                        qd=["Garantir une police", 30], ctx=["Reste de la page.", "Après l’extrait."])]
        EXPORT["proposals"] += ajoutees   # le temps de ce test : les autres comptent les propositions
        self.addCleanup(lambda: EXPORT["proposals"].__delitem__(slice(-len(ajoutees), None)))
        f = self.fiche("coupee")
        f.locator(".fiche-citation summary").click()
        self.assertEqual(self.textes(f, ".extrait .cit"), ["Une police placée sous contrôle exclusif d’Ada Alpha."])
        self.assertNotIn("Reste de la page", f.locator(".extrait").text_content())
        self.assertIn("Avant l’extrait.", f.locator(".extrait").text_content())
        self.assertIn("p. 30-31", f.locator(".fiche-source").first.inner_text())
        self.assertTrue(self.page.evaluate("matchesWords(propositionDe('coupee'), [foldText('contrôle exclusif')])"))
        f = self.fiche("coupee-avant")
        f.locator(".fiche-citation summary").click()
        self.assertEqual(self.textes(f, ".extrait .cit"), ["Garantir une police, et une justice proche"])
        self.assertNotIn("Reste de la page", f.locator(".extrait").text_content())
        self.assertIn("p. 30-31", f.locator(".fiche-source").first.inner_text())
        self.assertIn("p. 4,", self.fiche("passage").locator(".fiche-source").first.inner_text())

    def test_la_categorie_passe_avant_la_question_sans_reponse(self):
        f = self.fiche("mixte")
        ordre = f.locator(".sj-bloc > *").evaluate_all("es => es.map(e => e.className)")
        self.assertLess(next(i for i, c in enumerate(ordre) if "sj-reponse" in c), next(i for i, c in enumerate(ordre) if "sj-silence" in c))
        self.assertEqual(self.textes(f, ".sj-bloc > .sj-repartition li.ici b"), ["La supprimer ou abaisser la majorité pénale"])
        self.assertEqual(f.inner_text().count("La supprimer ou abaisser la majorité pénale"), 1)
        self.assertIn("peut n’en couvrir qu’un", f.locator(".sj-bloc").text_content())
        self.assertEqual(self.textes(f, ".sj-rel > summary"), ["= Même catégorie de réponse : Bravo", "≠ Catégorie de réponse opposée : Delta"])
        self.assertEqual(self.textes(f, ".sj-silence > summary"), ["Extrait ambigu : réponse pénale"])
        # une autre proposition du candidat répond à cette question dans la vue centrale : la fiche l'explique
        f.locator(".sj-silence > summary").click()
        self.assertIn("Comparution immédiate", f.locator(".sj-silence").inner_text())
        self.assertNotIn("Sa réponse", f.inner_text())

    def test_un_seul_constat_quand_rien_n_est_determine(self):
        f = self.fiche("indeterminee")
        self.assertEqual(f.locator(".sj-bloc > .sj-reponse").count(), 0)
        self.assertEqual(self.textes(f, ".sj-silence > summary"),
                         ["Extrait ambigu : excuse de minorité, réponse pénale"])
        self.assertEqual(f.locator(".sj-silence .sj-reponse").count(), 2)

    def test_les_silences_ne_se_confondent_pas(self):
        self.assertEqual(self.textes(self.fiche("autre-aspect"), ".sj-silence > summary"),
                         ["Questions auxquelles elle ne touche pas : excuse de minorité, réponse pénale"])
        self.assertEqual(self.textes(self.fiche("non-lue"), ".sj-silence > summary"),
                         ["Pas encore classée : excuse de minorité, réponse pénale"])
        vue = self.page.locator('.sj-question[data-q="a"]')
        self.assertEqual(self.textes(vue, ".sj-absents"), ["Autre aspect du sujet (1) : Echo."])
        self.assertEqual(self.textes(vue, ".sj-reste > summary"), ["1 proposition avec un extrait ambigu",
                         "3 propositions sur un autre aspect du sujet", "1 proposition en attente de lecture"])
        self.assertIn("Extrait ambigu (1) : Delta.", self.textes(self.page, '.sj-question[data-q="b"] .sj-absents'))

    def test_on_sait_qui_parle(self):
        f = self.fiche("mixte")
        self.assertEqual(self.textes(f, "#detailCorps > .fiche-voix"), ["Résumé"])
        self.assertIn("en bref", f.locator(".fiche-texte").inner_text())
        self.assertTrue(f.locator(".fiche-source").is_visible())
        self.assertFalse(f.locator(".extrait").is_visible())
        f.locator(".fiche-citation summary").press("Enter")
        # les guillemets sont ceux du document, le fermant laissé dans le contexte est rendu à l'extrait
        self.assertEqual(self.textes(f, "blockquote.extrait"), ["Ada Alpha veut changer la règle. « La justice doit évoluer. »"])
        self.assertEqual(self.textes(f, ".fiche-source"), ["Source : Le programme, p. 4, novembre 2026"])
        self.assertFalse(f.get_by_text("Un constat relevé ailleurs").is_visible())
        f.get_by_role("button", name="Lire le contexte").click()
        self.assertTrue(f.get_by_text("Un constat relevé ailleurs").is_visible())
        f = self.fiche("passage")
        f.locator(".fiche-citation summary").click()
        bouton = f.locator(".contexte")
        self.assertEqual((bouton.inner_text(), bouton.get_attribute("aria-expanded")), ("Lire le passage complet", "false"))
        bouton.press("Enter")
        self.assertEqual(bouton.get_attribute("aria-expanded"), "true")
        self.assertEqual(self.textes(f, "blockquote.extrait"), ["Avant l’extrait. Le document le dit ainsi. Après l’extrait."])
        self.assertEqual(self.textes(self.fiche("relue"), ".fiche-source"), ["Source : Le programme · sans lien public"])

    def test_on_sait_qui_a_ecrit_le_resume(self):
        """Un modèle ou la campagne, et si une personne a revu le texte. Noms masqués ou export sans auteur : « Résumé » seul."""
        ajoutees = [proposition("auto", "a", "Écrite par un modèle", ds="modele"), proposition("campagne", "a", "Écrite par la campagne", ds="campagne"),
                    proposition("auto-revue", "a", "Revue", ds="modele", dv="2026-12-22"),
                    proposition("campagne-revue", "a", "Complétée", ds="campagne", dv="2026-12-22", badge=None),
                    proposition("revue-cachee", "a", "Ce que propose la mesure, en bref", ds="modele", dv="2026-12-22"),
                    proposition("revue-non-reprise", "a", "Partie", ds="modele", dv="2026-12-22", badge="non_reprise")]
        EXPORT["proposals"] += ajoutees
        self.addCleanup(lambda: EXPORT["proposals"].__delitem__(slice(-len(ajoutees), None)))
        valide = "Résumé validé, pas les positions. Une personne a validé le texte du résumé le 22 décembre 2026."
        for uid, titre, relectures in (("auto", "Résumé automatique", ["Analyse par IA."]), ("campagne", "Résumé de la campagne", ["Analyse par IA."]),
                                       ("auto-revue", "Résumé automatique, revu par une personne", [valide]),
                                       ("campagne-revue", "Résumé de la campagne, modifié par l’Atlas", [valide]),
                                       ("revue-non-reprise", "Résumé automatique, revu par une personne", ["Non reprise.", valide])):
            with self.subTest(uid=uid):
                f = self.fiche(uid)
                self.assertEqual(self.textes(f, "#detailCorps > .fiche-voix")[0], titre)
                f.locator(".fiche-lecture summary").click()
                lues = self.textes(f, ".fiche-statut")
                self.assertEqual(len(lues), len(relectures))
                for lue, debut in zip(lues, relectures):
                    self.assertTrue(lue.startswith(debut), lue)
        # un résumé identique au titre n'est pas répété : la fiche ne parle pas non plus de sa validation
        f = self.fiche("revue-cachee")
        self.assertEqual(self.textes(f, "#detailCorps > .fiche-voix"), [])
        self.assertIn("Analyse par IA", f.locator(".fiche-lecture summary").inner_text())
        f = self.fiche("campagne-revue")
        self.page.evaluate("() => { state.masked = true; renderDetail(); }")
        self.assertEqual(self.textes(f, "#detailCorps > .fiche-voix")[0], "Résumé")
        # les pages disent combien, et ne prétendent plus qu'aucun texte n'a été validé
        for page in ("avertissement", "methode", "coulisses"):
            self.page.evaluate("p => { location.hash = p; }", page)
            self.page.locator("#page-" + page).wait_for()
            texte = self.page.locator("#page-" + page).inner_text()
            self.assertIn("Pour 2 propositions, le résumé est celui de la campagne", texte)
            self.assertIn("(le texte de 3 résumés a été validé par une personne)", texte)

    def test_relecture_accord_des_modeles_et_classement_sont_trois_choses(self):
        for uid, debut in (("mixte", "Analyse par IA."), ("relue", "Validation humaine enregistrée."), ("passage", "En révision."),
                           ("non-lue", "Pas de relecture enregistrée.")):
            f = self.fiche(uid)
            with self.subTest(uid=uid):
                self.assertTrue(f.locator(".fiche-statut").text_content().startswith(debut))
                codage = f.locator(".fiche-groupe .sj-codage")
                self.assertEqual(codage.inner_text().lower(), "classement automatique")
                self.assertIn("sans validation humaine", codage.get_attribute("title"))
        lecture = f.locator(".fiche-lecture")
        self.assertIn("Accord des modèles", lecture.locator("summary").inner_text())
        self.assertFalse(lecture.locator(".fiche-statut").is_visible())
        lecture.locator("summary").click()
        self.assertTrue(lecture.locator(".fiche-statut").is_visible())
        self.assertIn("Le classement par sujet est indépendant", lecture.inner_text())

    def test_la_relecture_dit_ce_qui_est_enregistre_et_rien_de_plus(self):
        # ni « personne n'a validé » (l'export ne le sait pas), ni « résumé et positions validés » (lec.val ne le dit pas)
        absence = "aucune validation humaine du résumé ni des positions n’est enregistrée pour cette version."
        for uid in ("mixte", "non-lue"):
            f = self.fiche(uid)
            f.locator(".fiche-lecture summary").click()
            self.assertIn(absence, f.locator(".fiche-statut").inner_text().lower())
        signale = "Un point signalé après cette décision attend une vérification."
        for uid, attend in (("relue", False), ("d1", True)):  # d1 : badge « non relue » posé après la validation
            with self.subTest(uid=uid):
                f = self.fiche(uid)
                f.locator(".fiche-lecture summary").click()
                textes = self.textes(f, ".fiche-statut")
                self.assertEqual(len(textes), 1)
                self.assertIn("L’enregistrement ne dit pas ce qui a été vérifié", textes[0])
                self.assertEqual(signale in textes[0], attend)

    def test_reperes_q3_distinguent_arbitrage_relecture_et_ambiguite(self):
        f = self.fiche("mixte")
        self.page.evaluate("""() => {
            D.meta.formules_q2 = {revenus: false};
            D.meta.questionnaire_q2 = {questions: {soc_autorite: {libelle: "Autorité"}}};
            const p = propositionDe('mixte');
            p.lec = {m: 1, methode: "q3-v1", arb: 1, lit: ["sens"], arbitrages: {soc_autorite: "lecteur2"},
                     raison: "Renforce la sanction.", sig: ["soc_autorite"], corrections: ["degre"]};
            renderDetail();
        }""")
        lecture = f.locator(".fiche-lecture")
        for texte in ("Désaccord arbitré", "Correction humaine", "À vérifier"):
            self.assertIn(texte, lecture.inner_text())
        self.assertNotIn("Accord des modèles", lecture.inner_text())
        self.assertEqual(f.locator(".sj-ambigu").count(), 1)
        lecture.locator("summary").click()
        for texte in ("Grille Q3", "Autorité", "Renforce la sanction."):
            self.assertIn(texte, lecture.inner_text())
        self.page.evaluate("""() => {
            const p = propositionDe('mixte');
            p.lec = {m: 1, methode: "q3-v1", destination_arbitree: true};
            p.rp = ["C", "X"]; renderDetail();
        }""")
        self.assertIn("Désaccord arbitré", lecture.inner_text())
        self.assertEqual(f.locator(".sj-ambigu").count(), 0)
        self.assertNotIn("Validation humaine enregistrée", lecture.inner_text())

    def test_un_texte_identique_est_lu_une_fois(self):
        f = self.fiche("passage")
        self.page.evaluate("""() => { propositionDe("passage").desc = "LE DOCUMENT LE DIT AINSI"; renderDetail(); }""")
        self.assertEqual(f.locator(".fiche-texte").count(), 0)
        self.assertEqual(self.textes(f, ".fiche-voix"), ["Citation"])
        self.assertEqual(f.inner_text().count("Le document le dit ainsi."), 1)
        self.page.evaluate("""() => { propositionDe("passage").desc = "Le document ne le dit pas ainsi."; renderDetail(); }""")
        self.assertTrue(f.locator(".fiche-texte").is_visible())
        self.assertFalse(f.locator(".extrait").is_visible())

    def test_le_resume_long_se_deplie_sans_ouvrir_la_citation(self):
        f = self.fiche("passage")
        texte = "Une mesure qui comporte plusieurs précisions. " * 7 + "Dernière précision."
        self.page.evaluate('t => { propositionDe("passage").desc = t; renderDetail(); }', texte)
        resume = f.locator(".fiche-texte")
        self.assertNotIn("Dernière précision", resume.inner_text())
        resume.get_by_role("button", name="Lire la suite").click()
        self.assertIn(texte, resume.inner_text())
        self.assertFalse(f.locator(".extrait").is_visible())

    def test_revision_et_presence_de_la_citation_sont_independantes(self):
        f = self.fiche("passage")
        for present, libelle in ((True, "Citation retrouvée"), (False, "Citation à vérifier")):
            self.page.evaluate("""present => {
                Object.assign(propositionDe('passage'), {badge: 'non_reprise', revision: true, citation_presente: present});
                renderDetail();
            }""", present)
            bilan = f.locator(".fiche-lecture summary").inner_text()
            self.assertIn("En révision", bilan)
            self.assertIn(libelle, bilan)
            self.assertNotIn("Non reprise", bilan)
        self.assertIn("ne permet pas de conclure à un retrait", f.locator(".fiche-lecture").text_content())

    def test_grille_intermediaire_et_axe_combine(self):
        donnees = {
            **EXPORT,
            "meta": {**EXPORT["meta"], "methodes": {"q3-v1": 10},
                     "formules_q2": {"revenus": "deux_lecteurs"},
                     "q3_intermediaire": {"hors_eco": {"n": 17, "moyen": 1.5, "max": 8}}},
            "proposals": [dict(p, he=True) if p["id"] == "passage" else p for p in EXPORT["proposals"]]}
        page = self.navigateur.new_page()
        self.addCleanup(page.close)
        page.on("pageerror", lambda e: self.erreurs.append(e.stack or str(e)))
        page.route("**/*", self.repondre)
        page.route("**/" + SC.EXPORT, lambda route: route.fulfill(json=donnees))
        page.goto("http://atlas.test/#methode")
        page.locator("#methodeHorsEco").wait_for(timeout=5000)
        self.assertEqual(page.locator("#methodeHorsEco [data-he=n]").inner_text(), "17")
        self.assertTrue(page.locator("#page-methode [data-revenus=deux]").is_visible())
        self.assertFalse(page.locator("#page-methode [data-revenus=sans]").is_visible())
        self.assertTrue(page.evaluate("AXES.revenu_effet == null && AXES.revenu_position == null"))
        self.assertIsNone(page.evaluate("ideologie({v:{sov:80,ecolo:-40}})"))
        self.assertIsNotNone(page.evaluate("ideologie({v:{eco:0,sov:80}})"))
        page.goto("http://atlas.test/#carte?affichage=sujet&sujet=mineurs&proposition=passage")
        page.locator("#detail .fiche-titre").wait_for(timeout=5000)
        self.assertIn("cette règle touche des professionnels", page.locator("#detail").text_content())
        self.assertNotIn("ainsi que sur l’effet sur les revenus", page.locator(".fiche-lecture").text_content())

    def test_revenus_deux_lecteurs_sur_mobile(self):
        revenus = ("revenu_position", "revenu_effet", "revenu_redistrib")
        donnees = {
            **EXPORT,
            "meta": {**EXPORT["meta"], "formules_q2": {"revenus": "deux_lecteurs"}},
            "schema": {**EXPORT["schema"], **{k: {"label": k, "range": [-100, 100]} for k in revenus}},
            "proposals": [dict(p, v={**p["v"], "revenu_effet": 50, "revenu_position": 0},
                               conf={**p["conf"], "revenu_effet": .36}) if p["id"] == "passage" else p
                          for p in EXPORT["proposals"]]}
        page = self.navigateur.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        self.addCleanup(page.close)
        page.on("pageerror", lambda e: self.erreurs.append(e.stack or str(e)))
        page.route("**/*", self.repondre)
        page.route("**/" + SC.EXPORT, lambda route: route.fulfill(json=donnees))
        page.goto("http://atlas.test/#carte?affichage=carte&x=revenu_effet&y=revenu_position&proposition=passage")
        page.locator("#detail .fiche-titre").wait_for(timeout=5000)
        self.assertTrue(page.evaluate("!!AXES.revenu_effet && !!AXES.revenu_position && !AXES.revenu_redistrib"))
        self.assertIn("expérimental", page.locator('.axe-choix[data-axe="x"] text').text_content())
        for nom, texte in (("Gain ou perte", "s’accordent sur le sens"), ("Ménages visés", "25 points")):
            ligne = page.locator("#detail .slider").filter(has_text=nom).first
            self.assertEqual(ligne.locator(".sl-conf").count(), 0)
            ligne.locator(".sl-info").tap(timeout=4000)
            self.assertIn(texte, ligne.locator(".sl-explication").inner_text())
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))

    def test_toucher_proposition_apercu_puis_validation(self):
        contexte = self.navigateur.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, reduced_motion="reduce")
        self.addCleanup(contexte.close)
        contexte.route("**/*", self.repondre)
        page = contexte.new_page()
        page.on("pageerror", lambda e: self.erreurs.append(e.stack or str(e)))
        page.goto("http://atlas.test/#carte?affichage=carte&x=eco&y=soc&themeOuvert=securite")
        page.locator(".carte-grand").tap()
        point = page.locator('#chart .star.pt[data-id="b1"] .hit').first
        page.wait_for_function("() => SCENE.G.W === document.querySelector('#chart').clientWidth")
        def toucher():
            point.tap()
            page.locator("#tooltip.apercu-point").wait_for(timeout=3500)
            self.assertIn("Ce que propose la mesure", page.locator("#tooltip").inner_text())
            self.assertTrue(page.locator("#gestesCarte").is_visible())
        avant = page.evaluate("[scrollY, state.selected]")
        toucher()
        self.assertEqual(page.evaluate("[scrollY, state.selected]"), avant)
        page.locator("#chart").tap(position={"x": 85, "y": 45}, force=True)
        self.assertFalse(page.locator("#tooltip.apercu-point").is_visible())
        toucher()
        point.tap()
        page.wait_for_function("() => state.selected?.prop === 'b1' && !document.querySelector('.agrandie')", timeout=3500)
        page.locator("#detail .backchart").tap()
        page.locator("#gestesCarte").wait_for(timeout=3500)
        toucher()
        page.locator("#tooltip button").tap()
        page.wait_for_function("() => !document.querySelector('.agrandie')", timeout=3500)
        self.assertIn("Abaisser l’âge", page.locator("#detail").inner_text())

        page.goto("about:blank")
        page.goto("http://atlas.test/#carte?affichage=rangees&x=soc&sujet=mineurs")
        ligne = page.locator('#rangeesView .sj-point[data-id="b1"]').first
        ligne.tap(timeout=5000)
        page.locator("#tooltip.apercu-point").wait_for(timeout=3500)
        self.assertIsNone(page.evaluate("state.selected?.prop"))
        page.locator("#tooltip button").tap()
        page.wait_for_function("() => state.selected?.prop === 'b1'", timeout=3500)

    def test_carte_tactile_choisir_lire_revenir(self):
        contexte = self.navigateur.new_context(viewport={"width": 320, "height": 640}, has_touch=True, is_mobile=True, reduced_motion="reduce")
        self.addCleanup(contexte.close)
        contexte.route("**/*", self.repondre)
        page = contexte.new_page()
        page.on("pageerror", lambda e: self.erreurs.append(e.stack or str(e)))
        page.goto("http://atlas.test/#carte?affichage=carte&x=eco&y=soc")
        page.get_by_role("button", name="Plein écran").wait_for()
        hauteur = page.locator("#chart").bounding_box()["height"]
        page.locator(".carte-grand").tap()
        page.locator("#gestesCarte").wait_for()
        self.assertIn("Pincez", page.locator("#gestesCarte").inner_text())
        self.assertGreater(page.locator("#chart").bounding_box()["height"], hauteur + 50)
        self.assertEqual(page.locator("#chartView").bounding_box()["y"], 0)
        self.assertTrue(page.evaluate("SCENE.compact && !document.querySelector('#chart').classList.contains('scrollmode')"))
        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), 320)
        debut = page.evaluate("CAM.x1 - CAM.x0")
        page.get_by_role("button", name="Zoomer", exact=True).tap()
        page.wait_for_function("largeur => CAM.x1 - CAM.x0 < largeur", arg=debut)
        page.locator("#carteLecture select").select_option("b")
        page.get_by_role("button", name="Voir la fiche ↓").tap()
        page.locator("#detail .backchart").wait_for()
        self.assertIn("Bravo", page.locator(".detail-head").inner_text())
        self.assertFalse(page.locator("#gestesCarte").is_visible())
        page.locator("#detail .backchart").tap()
        page.locator("#gestesCarte").wait_for()
        page.locator(".carte-grand").tap()
        self.assertEqual(page.locator("#chart").evaluate("e => getComputedStyle(e).touchAction"), "pan-y")
        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), 320)
        page.set_viewport_size({"width": 640, "height": 360})
        page.locator(".carte-grand").tap()
        page.wait_for_function("() => SCENE.G.W > 560 && SCENE.G.PH > 0")
        self.assertGreater(page.locator("#chart").bounding_box()["height"], 240)
        self.assertLessEqual(page.locator("#chartView").evaluate("e => e.scrollHeight"), 360)
        self.assertTrue(page.evaluate("() => { openRail('x'); return SCENE.G.PH >= SCENE.G0.PH / 2 - 1; }"))
        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), 640)
        page.goto("http://atlas.test/#carte?affichage=sujet&sujet=mineurs&proposition=mixte")
        aide = page.locator("#detail button.sl-conf").first
        aide.tap()
        self.assertEqual(aide.get_attribute("aria-expanded"), "true")
        self.assertIn("Confiance déclarée", page.locator("#detail .sl-explication:visible").inner_text())
        ligne = page.locator("#detail .sj-repartition li.ici button").first
        ligne.tap()
        self.assertIn("Bravo", ligne.locator(".rp-noms").inner_text())

    def test_le_detail_est_replie_mais_complet(self):
        f = self.fiche("indeterminee", "rangees")
        self.assertEqual(f.locator(".fiche-repli[open]").count(), 0)
        self.assertEqual(self.textes(f, ".fiche-apercu")[:3],
                         ["loi ordinaire", "chiffrée · place notable · Constitution ou accord international", "Obstacle juridique : majeur"])
        for titre in ("Caractéristiques de la mesure", "Autres axes"):
            f.locator(".fiche-repli > summary", has_text=titre).click()
        self.assertEqual(self.textes(f, ".vals th"), ["Précision", "Place dans le programme", "Public touché", "Instrument juridique", "Budget (indicatif)"])
        conf = f.locator(".slider", has_text="Obstacle juridique").locator(".sl-conf")
        self.assertEqual((conf.inner_text().strip(), conf.get_attribute("aria-label"), conf.locator("rect:not(.vide)").count(), conf.locator("rect").count()),
                         ("confiance", "confiance du modèle : moyenne", 2, 4))
        self.assertTrue(conf.get_attribute("title").startswith("Confiance déclarée par le modèle : moyenne (0,"))
        # l'état ouvert suit le lecteur d'une fiche à l'autre
        self.page.wait_for_function('DEPLIES.has("fiche|axes")')  # « toggle » arrive juste après le clic
        self.page.evaluate('goToProp({ key: "a|securite" }, D.proposals.find(p => p.id === "mixte"))')
        self.assertEqual(f.locator(".fiche-repli[open]").count(), 2)

    def test_noms_masques(self):
        f = self.fiche("mixte")
        self.page.evaluate('state.masked = true; render()')
        f.locator(".fiche-citation summary").click()
        texte = f.inner_text()
        self.assertNotIn("Alpha", texte)
        self.assertIn("[candidat] veut changer la règle", texte)
        self.assertIn("Source masquée", texte)
        self.assertEqual(f.locator('a[href^="http"], a[href^="/themes/"]').count(), 0)
        cache = f.locator("#detailCorps").inner_html()  # infobulles et textes pour lecteur d'écran compris
        for nom in ("Alpha", "Bravo", "Delta", "Echo"):
            self.assertNotIn(nom, cache)

    # ---------- les graphiques de la fiche ----------
    def test_la_jauge_dit_sa_valeur_et_montre_le_candidat(self):
        f = self.fiche("mixte")
        self.assertIn("où elle se place", [t.lower() for t in self.textes(f, ".fiche-groupe")])
        jauge = f.locator(".slider:visible")
        self.assertEqual(self.textes(jauge, ".sl-head > span:first-child"), ["Libertés et ordre : ordre, autorité"])
        self.assertEqual(jauge.get_attribute("aria-label").replace("\xa0", " "), "Libertés et ordre : ordre, autorité, sur une échelle de "
                         "« Libertés » à « Ordre, autorité ». Ada Alpha, tous thèmes réunis : ordre, autorité. Confiance du modèle : élevée")
        self.assertEqual((jauge.locator(".sl-etoile").count(), jauge.locator(".sl-borne").count(), jauge.locator(".sl-cran").count()), (1, 4, 0))
        self.assertEqual(self.textes(f, ".sl-cle > span")[0], "cette proposition")
        self.assertTrue(self.textes(f, ".sl-cle > span")[1].startswith("Alpha, tous thèmes réunis"))
        # aucune note d'orientation : ni jauge, ni groupe vide ; ses autres axes restent dans leur repli
        f = self.fiche("indeterminee")
        self.assertIn("Obstacle juridique : majeur", self.textes(f, ".fiche-apercu"))
        self.assertEqual(f.locator(".slider:visible").count(), 0)
        self.assertNotIn("où elle se place", [t.lower() for t in self.textes(f, ".fiche-groupe")])

    def test_l_etoile_de_la_jauge_est_celle_de_la_carte(self):
        self.fiche("b1", "carte")
        ecarts = self.page.evaluate("""() => { const o = []; for (const y of ["soc", "culturel"]) { state.x = "eco"; state.y = y;
          for (const c of centres(buildStars(visibleProps({ sujets: false })))) { const s = programmeDe(c.c);
            o.push([Math.abs(centreOf(s, "eco") - c.x), Math.abs(centreOf(s, y) - c.y)]); } } return o; }""")
        self.assertEqual(ecarts, [[0, 0], [0, 0]])

    def test_l_etoile_reste_sur_la_jauge_meme_sous_le_rond(self):
        # elle passait au-dessus de la piste quand le rond la couvrait : on croyait à un défaut
        self.fiche("mixte", "carte")
        mesures = self.page.evaluate("""() => { const p = D.proposals.find(q => q.id === "mixte"), programme = programmeDe(p.c), c = centreOf(programme, "soc");
          return [0, 2, 6, 40].map(d => { const s = slider("soc", { value: c - d, p, programme }); $("detailCorps").append(s);
            const [piste, etoile, rond] = [".sl-track", ".sl-etoile", ".sl-mark"].map(q => s.querySelector(q).getBoundingClientRect()), y = r => r.top + r.height / 2; s.remove();
            return [Math.abs(y(etoile) - y(piste)), Math.abs(y(rond) - y(piste)), etoile.width - rond.width]; }); }""")
        for dy_etoile, dy_rond, depasse in mesures:
            self.assertLess(max(dy_etoile, dy_rond), .6)
            self.assertGreaterEqual(depasse, 12)  # on voit ses branches autour du rond

    def test_la_confiance_en_barres(self):
        # quatre niveaux, une barre de plus à chaque fois ; le mot reste dans l'infobulle et pour les lecteurs d'écran
        f = self.fiche("mixte", "carte")
        self.assertEqual(self.page.evaluate("""() => [.2, .5, .7, .9].map(v => { const e = confianceEl(v); return [e.getAttribute("aria-label"), e.querySelectorAll("rect:not(.vide)").length]; })"""),
                         [[f"confiance du modèle : {mot}", i + 1] for i, mot in enumerate(("faible", "moyenne", "élevée", "très élevée"))])
        # les barres s'alignent d'une jauge à l'autre
        f.locator(".fiche-repli > summary", has_text="Autres axes").click()
        droites = self.page.evaluate('[...document.querySelectorAll("#detail .conf-barres")].map(e => Math.round(e.getBoundingClientRect().right))')
        self.assertGreater(len(droites), 1)
        self.assertEqual(len(set(droites)), 1)
        # sans bouton dans la jauge, elle est lue d'un bloc : la confiance y est dite
        f = self.fiche("mixte")
        self.assertIn(". Confiance du modèle : ", f.locator(".slider:visible").first.get_attribute("aria-label"))

    def test_les_paliers_ne_valent_que_pour_une_proposition(self):
        f = self.fiche("mixte", "rangees")
        f.locator(".fiche-repli > summary", has_text="Autres axes").click()
        obstacle = f.locator(".slider", has_text="Obstacle juridique")
        self.assertEqual((obstacle.locator(".sl-cran").count(), obstacle.locator(".sl-borne").count(), obstacle.locator(".sl-etoile").count()), (5, 0, 0))
        # la moyenne d'un thème peut tomber entre deux paliers : bornes des bandes, et pas d'étoile
        self.page.evaluate('state.x = "feasibility"; state.selected = { star: "a|securite" }; render()')
        jauge = f.locator(".slider:visible", has_text="Obstacle juridique").first
        self.assertEqual((jauge.locator(".sl-cran").count(), jauge.locator(".sl-borne").count(), jauge.locator(".sl-etoile").count()), (0, 4, 0))
        # aucune échelle ne va du mauvais au bon, ni ne se perd pour un daltonien
        self.assertEqual(self.page.evaluate('Object.keys(UI).filter(k => UI[k].colors?.includes("ochre") && UI[k].colors.includes("green"))'), [])

    def test_chaque_candidat_est_compte_une_fois(self):
        lire = """box => ({ lignes: [...box.querySelectorAll('li')].map(li => [li.querySelector('.rp-titre').textContent, li.querySelectorAll('.rp-etoile').length, li.querySelectorAll('.rp-etoile.vide').length]),
          colonnes: [...box.querySelector('li').querySelectorAll('.rp-case')].length, traits: box.querySelectorAll('.trait.debut').length, note: box.querySelector('p').textContent })"""
        f = self.fiche("mixte")
        r = f.locator(".sj-bloc > .sj-repartition").evaluate(lire)
        self.assertEqual(r["lignes"], [["La garder. 2 candidats : Delta, Alpha.", 2, 0],
                                       ["Cette proposition : La supprimer ou abaisser la majorité pénale. 2 candidats : Alpha, Bravo.", 2, 0],
                                       ["Autre aspect du sujet. 1 candidat : Echo.", 1, 1]])
        self.assertEqual((r["colonnes"], r["traits"]), (4, 1))  # quatre candidats, cinq étoiles, un trait pour Alpha
        self.assertEqual(r["note"], "4 candidats sur 4, une colonne chacun. Un trait relie les catégories d’un même candidat (1 en a plusieurs).")
        self.assertEqual(self.textes(f, ".sj-bloc > .sj-reste:not(.sj-rel):not(.sj-silence) > summary")[0], "Sans réponse classée : 1 candidat")
        # une question sans réponse : non déterminée et autre aspect ont chacune leur ligne
        f.locator(".sj-silence > summary").click()
        r = f.locator(".sj-silence .sj-repartition").evaluate(lire)
        self.assertEqual([x[0] for x in r["lignes"][2:]], ["Cette proposition : Réponse non déterminée. 1 candidat : Delta.", "Autre aspect du sujet. 2 candidats : Bravo, Echo."])
        # ni lu, ni parlé : deux silences de plus, que rien ne mélange
        self.page.evaluate("""() => { D.proposals = D.proposals.filter(p => p.id !== "e1"); delete D.proposals.find(p => p.id === "d1").rp; render(); }""")
        r = f.locator(".sj-bloc > .sj-repartition").evaluate(lire)
        self.assertEqual([x[0] for x in r["lignes"][2:]], ["Pas encore lues. 1 candidat : Delta."])
        self.assertTrue(r["note"].startswith("3 candidats sur 4, une colonne chacun ; 1 sans proposition sur ce sujet."))

    def test_les_noms_ouvrent_les_propositions(self):
        f = self.fiche("mixte")
        rang = f.locator(".sj-rel", has_text="Bravo")
        self.assertFalse(rang.locator(".sj-une").is_visible())
        rang.locator("summary").focus()
        self.page.keyboard.press("Enter")
        self.assertIn("Abaisser l’âge", rang.locator(".sj-une").inner_text())

    def test_un_pictogramme_a_toujours_ses_mots(self):
        for uid in ("mixte", "relue", "passage"):
            f = self.fiche(uid)
            muets = f.locator(".picto-mot").evaluate_all("es => es.filter(e => !e.parentElement.innerText.trim() && !e.parentElement.textContent.trim() || !e.querySelector('svg[aria-hidden=true]')).length")
            self.assertEqual((muets, f.locator(".picto-mot").count() >= 3), (0, True))
        # une coche seulement quand une validation est enregistrée
        for uid, picto in (("mixte", "analyseIA"), ("passage", "nonRelu"), ("non-lue", "nonRelu"), ("relue", "relu")):
            self.assertEqual(self.fiche(uid).locator(".fiche-statut .picto-mot").get_attribute("data-picto"), picto)

    def test_le_mot_donne_la_ligne_pas_le_picto(self):
        # haut du nom (le dernier texte) et milieu du signe qui le précède, par rapport au milieu du nom, pour chaque élément du sélecteur
        lire = """es => es.map(e => {
            const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), r = document.createRange(); while (w.nextNode()) r.selectNodeContents(w.currentNode);
            const mot = r.getClientRects()[0], signe = e.querySelector(".sg-theme, .sg-sujet, svg")?.getBoundingClientRect();
            return [mot.top, signe ? (signe.top + signe.bottom - mot.top - mot.bottom) / 2 : 0]; })"""
        def controler(selecteur, combien):
            mesures = self.page.locator(selecteur).evaluate_all(lire)
            self.assertEqual(len(mesures), combien, selecteur)
            self.assertLess(max(h for h, _ in mesures) - min(h for h, _ in mesures), .6, f"{selecteur} : une seule ligne")
            self.assertLess(max(abs(e) for _, e in mesures), 1.5, f"{selecteur} : picto centré sur le mot")
        self.fiche("mixte")
        controler("#detail nav.fil-titre > *", 3)  # thème › sujet
        controler("#detail .fil-qui > *", 1)  # candidat
        controler(".sj-reponses h2.nv-titre", 1)
        self.assertGreaterEqual(min(self.page.locator("#detail .fil-lien").evaluate_all("es => es.map(e => e.getBoundingClientRect().height)")), 23.9)
        self.vue("affichage=carte&etoile=a:securite", "#detail .fil-titre")
        controler("#detail .fil-titre > *", 3)

    # ---------- se repérer : la même adresse, la même marque, partout ----------
    def test_une_proposition_a_la_meme_adresse_partout(self):
        for debut in ("affichage=sujet&sujet=mineurs", "affichage=rangees&x=soc&sujet=mineurs", "affichage=rangees&x=soc", "affichage=carte&x=eco&y=soc"):
            with self.subTest(debut):
                self.vue(debut + "&proposition=b1", "#detail .fiche-titre")
                lire = "es => es.map(e => (e.dataset.item || '').split(':')[0]).join('')"
                self.assertEqual(self.page.locator(".fil-ariane li > :last-child").evaluate_all(lire), "tscp")
                self.assertEqual(self.page.locator("#detail .fil-titre [data-item]").evaluate_all(lire), "tsc")
        # un mot et un signe à chaque niveau : le picto du thème ne sert jamais au sujet
        fil = self.page.locator(".fil-ariane")
        self.assertEqual(fil.locator(".sg-mot").all_text_contents(), ["Thème", "Sujet"])
        self.assertEqual(fil.locator("[data-item='s:mineurs'] svg").count(), 0)
        self.assertEqual(fil.locator("[data-item='s:mineurs'] .sg-sujet").inner_text(), str(len(EXPORT["proposals"])))

    def test_un_nom_du_fil_mene_partout_au_meme_endroit(self):
        for affichage in ("rangees&x=soc", "carte&x=eco&y=soc"):
            with self.subTest(affichage):
                self.vue(f"affichage={affichage}&proposition=b1", "#detail .fiche-titre")
                self.page.locator(".fil-ariane [data-item='t:securite']").click()
                self.laisser_dessiner()
                self.assertEqual(self.page.evaluate("[state.selected.theme, forme(), state.hiddenCands.size]"), ["securite", affichage.split("&")[0], 0])

    def test_survoler_un_candidat_le_montre_dans_la_vue_et_la_fiche(self):
        self.fiche("mixte")
        for source in (".sj-reponses .sj-candidat[data-c='b']", "#detail .rp-case[data-item='c:b']", "#detail .sj-rel summary .nom-cand[data-item='c:b']"):
            with self.subTest(source):
                self.page.locator(source).first.hover()
                self.page.locator(".sj-rep.lie").first.wait_for()
                self.assertEqual(set(self.page.locator(".sj-rep.lie").evaluate_all("es => es.map(e => e.dataset.dans)")), {"c:b"})
                self.assertEqual(self.page.locator(".sj-rep.efface[data-dans='c:b']").count(), 0)
                self.assertGreater(self.page.locator(".sj-rep.efface").count(), 0)
                self.assertEqual(set(self.page.locator(".rp-case.lie").evaluate_all("es => es.map(e => e.dataset.item)")), {"c:b"})
                self.page.mouse.move(2, 2)
                self.page.wait_for_function("!document.querySelector('.lie, .proche, .efface')")

    def test_le_filet_du_candidat_ne_passe_pas_sous_les_fonds(self):
        self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
        for largeur in (1440, 390):
            with self.subTest(largeur):
                self.page.set_viewport_size({"width": largeur, "height": 1000})
                self.fiche("mixte")
                self.page.evaluate("mettreEnValeur('p:mixte')")
                filet, fonds = self.page.locator(".sj-rep.proche, .sj-rep.lie").first.evaluate("""e => { const f = getComputedStyle(e, "::before"), b = e.getBoundingClientRect();
                    return [b.left + parseFloat(f.left) + parseFloat(f.width), Math.min(...[...e.querySelectorAll("button")].map(x => x.getBoundingClientRect().left))]; }""")
                self.assertLessEqual(filet, fonds)

    def test_survoler_une_proposition_n_efface_rien_dans_un_texte(self):
        self.fiche("mixte")
        ici = self.page.locator("#reponsesView button[data-id='b1']")  # une ligne sous chaque question
        ici.first.hover()
        self.page.locator("#reponsesView button[data-id='b1'].lie").first.wait_for()
        self.assertEqual([ici.count(), self.page.locator("#reponsesView button.lie").count()], [2, 2])
        self.assertEqual(self.page.locator("#reponsesView .efface").count(), 0)
        self.page.mouse.move(2, 2)

    def test_le_survol_va_dans_les_deux_sens_sur_la_carte(self):
        self.vue("affichage=carte&x=eco&y=soc&proposition=b1", "#detail .fiche-titre")
        self.laisser_dessiner()
        self.page.locator(".fil-ariane [data-item='c:b']").hover()
        self.page.wait_for_function("HL.c === 'b'")
        self.page.mouse.move(2, 2)
        self.page.wait_for_function("HL.c == null && !document.querySelector('.lie')")
        self.page.evaluate("hoverCand('a')")  # la carte met un candidat en avant : la fiche le montre
        self.assertEqual(self.page.locator("#detail .rp-case.lie").evaluate_all("es => [...new Set(es.map(e => e.dataset.item))]"), ["c:a"])
        self.page.evaluate("HL.c = null; HL.star = false; applyHighlight()")
        self.assertEqual(self.page.locator(".lie").count(), 0)

    def test_la_pastille_survolee_dit_toujours_son_theme(self):
        nom = """c => { const t = document.querySelector(`#chart .etiq[data-c="${c}"][data-t="securite"] text.tl`); return t.classList.contains("cache") ? "" : t.textContent; }"""
        for vue in ("themeOuvert=securite", "themeOuvert=securite&proposition=b1", "etoile=b:securite", "etoiles=1"):
            with self.subTest(vue):
                self.vue("affichage=carte&x=eco&y=soc&" + vue, "#chart .star")
                self.page.wait_for_timeout(300)
                for marque in ('.star[data-c="b"]:not(.pt)', '.star.pt[data-id="b1"]'):
                    if not self.page.locator("#chart " + marque).count():
                        continue  # les propositions ne sont dessinées que dans un thème
                    self.page.mouse.move(5, 5)
                    self.page.locator(f"#chart {marque} .hit").first.hover(force=True)
                    self.page.wait_for_timeout(350)
                    self.assertIn(self.page.evaluate("themeName('securite')"), self.page.evaluate(nom, "b"), marque)

    def test_la_proposition_ouverte_est_cerclee(self):
        for affichage in ("rangees&x=soc&sujet=mineurs", "carte&x=eco&y=soc", "carte&x=eco&y=soc&sujet=mineurs"):
            with self.subTest(affichage):
                self.vue(f"affichage={affichage}&proposition=b1", "#detail .fiche-titre")
                self.page.locator("circle.repere-ouvert").first.wait_for()
                self.assertEqual(self.page.locator("circle.repere-ouvert").count(), 1)
                # mouvement réduit : l'anneau est là, immobile
                self.assertEqual(self.page.locator("circle.repere-ouvert").evaluate("e => getComputedStyle(e).animationName"), "none")
                self.page.locator("#detail .fiche-fermer").click()
                self.laisser_dessiner()
                self.assertEqual(self.page.locator("circle.repere-ouvert").count(), 0)

    def test_rien_ne_recouvre_les_marques_d_une_rangee_depliee(self):
        # chaque marque reçoit la souris en son centre : une ligne de séparation posée dessus la rendrait muette, clic compris
        self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
        for largeur in (1440, 500):
            with self.subTest(largeur):
                self.page.set_viewport_size({"width": largeur, "height": 1000})
                self.vue("affichage=rangees&x=soc&themeOuvert=securite", ".sj-rang[data-c='a'] .sj-rang-nom")
                self.page.locator(".sj-rang[data-c='a'] .sj-rang-nom").click()
                self.page.locator(".sj-rang.deplie .sj-point").first.wait_for()
                self.laisser_dessiner()
                bilan = self.page.locator(".sj-rang.deplie :is(.sj-point, .sj-sujet, .sj-moyeu)").evaluate_all("""es => es.map(e => {
                    const b = e.getBoundingClientRect(), t = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
                    return !!t?.closest(".sj-point, .sj-sujet, .sj-moyeu"); })""")
                self.assertGreater(len(bilan), 3)
                self.assertTrue(all(bilan), bilan)
                self.page.locator(".sj-rang.deplie .sj-sujet").first.hover()
                self.page.locator("#rangeesView.sj-compare .sj-sujet-ligne.correspond").wait_for()
                self.page.mouse.move(2, 2)
                self.page.locator(".sj-rang.deplie .sj-point").first.click()
                self.page.locator("#detail .fiche-titre").wait_for()

    def test_le_theme_survole_garde_son_picto_chez_les_autres(self):
        self.vue("affichage=rangees&x=soc&fiche=a", ".sj-rang[data-c='a'] .sj-pastille")
        self.page.locator(".sj-rang[data-c='a'] .sj-pastille").first.hover()
        self.page.locator(".sj-apercu .sj-pastille").first.wait_for(state="attached")
        # le même disque que les autres pastilles : rempli de la couleur du candidat, il cacherait son picto, de cette couleur aussi
        fond = "es => es.map(e => [getComputedStyle(e.querySelector('circle')).fill, !!e.querySelector('use')])"
        ordinaire = self.page.locator(".sj-rang[data-c='a'] .sj-pastille").evaluate_all(fond)[0]
        self.assertEqual(self.page.locator(".sj-apercu .sj-pastille").evaluate_all(fond), [ordinaire] * 3)
        self.assertTrue(ordinaire[1])
        self.page.mouse.move(2, 2)

    def test_ouvrir_une_proposition_amene_sa_ligne_a_l_ecran(self):
        self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
        self.page.set_viewport_size({"width": 1440, "height": 430})
        for redessin in ("", "state.hiddenCands.add('b'); render();"):  # la proposition d'un candidat masqué redessine toute la vue
            with self.subTest(redessin):
                self.fiche("mixte")
                self.page.evaluate("scrollTo(0, 0);" + redessin + "goToProp({ key: 'b|securite' }, propositionId('b1'))")
                self.page.wait_for_timeout(500)
                haut = self.page.locator("#reponsesView button.sel").evaluate_all("es => es.map(e => e.getBoundingClientRect().top)")
                self.assertTrue(any(60 < y < 420 for y in haut), haut)

    def test_montrer_la_ligne_ne_pousse_pas_la_fiche_hors_de_l_ecran(self):
        self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
        self.page.set_viewport_size({"width": 1440, "height": 430})
        self.fiche("mixte")
        self.assertFalse(self.page.locator('#reponsesView button[data-id="autre-aspect"]').first.is_visible())  # dans une liste repliée
        self.page.evaluate("scrollTo(0, 0); goToProp({ key: 'a|securite' }, propositionId('autre-aspect'))")
        self.page.wait_for_timeout(500)
        ligne, titre = (self.page.locator(s).first.bounding_box() for s in ("#reponsesView button.sel", "#detail .fiche-titre"))
        self.assertTrue(ligne and 60 < ligne["y"] < 420, ligne)
        self.assertTrue(titre and 60 < titre["y"] < 420, titre)

    def cadre(self):
        return self.page.evaluate("['x0', 'x1', 'y0', 'y1'].map(k => Math.round(CAM[k] * 100) / 100)")

    def test_v_montre_toute_l_etendue_des_axes_meme_dans_un_sujet(self):
        # la vue d'ensemble d'un sujet ou d'une recherche n'est qu'un morceau de la carte
        for vue in ("&sujet=mineurs&proposition=b1", "&sujet=mineurs", "&etoile=a:securite", "&recherche=excuse"):
            with self.subTest(vue):
                self.vue("affichage=carte&x=eco&y=soc" + vue, "#chart")
                self.page.wait_for_function("!!CAM && !!SCENE")
                self.page.wait_for_timeout(400)
                depart = self.cadre()
                self.page.keyboard.down("v")
                self.page.wait_for_timeout(700)
                x0, x1, y0, y1 = self.cadre()
                self.assertTrue(x0 <= -100 and x1 >= 100 and y0 <= -100 and y1 >= 100, (x0, x1, y0, y1))
                self.page.keyboard.up("v")
                self.page.wait_for_timeout(700)
                self.assertEqual(self.cadre(), depart)

    def test_v_montre_toute_la_carte_puis_rend_le_cadrage(self):
        self.vue("affichage=carte&x=eco&y=soc&proposition=b1", "#detail .fiche-titre")
        self.page.locator("circle.repere-ouvert").first.wait_for()
        self.page.evaluate("animate(CAM, zoomBy(4), 1, 1, null, 1); USER_CAM = true")
        self.page.wait_for_timeout(200)
        depart = self.cadre()
        surface = lambda c: (c[1] - c[0]) * (c[3] - c[2])
        self.page.keyboard.down("v")
        self.page.wait_for_timeout(700)
        self.assertGreater(surface(self.cadre()), 4 * surface(depart))
        self.page.keyboard.up("v")
        self.page.wait_for_timeout(700)
        self.assertEqual(self.cadre(), depart)
        # appui bref : la vue reste, les survols reprennent ; Échap la quitte sans fermer la fiche
        self.page.keyboard.press("v")
        self.page.wait_for_timeout(700)
        self.assertEqual(self.page.evaluate("[!!ENSEMBLE, surseoir()]"), [True, False])
        self.page.keyboard.press("Escape")
        self.page.wait_for_timeout(700)
        self.assertEqual(self.cadre(), depart)
        self.assertEqual(self.page.locator("#detail .fiche-titre").count(), 1)
        # changer d'affichage la referme ; dans un champ, V est une lettre
        self.page.keyboard.press("v")
        self.page.locator("#niveauChoix button").first.click()
        self.assertFalse(self.page.evaluate("!!ENSEMBLE"))
        self.vue("affichage=carte&x=eco&y=soc", "#chart .centre")
        self.page.locator("#search").focus()
        self.page.keyboard.press("v")
        self.assertEqual([self.page.locator("#search").input_value(), self.page.evaluate("!!ENSEMBLE")], ["v", False])
        self.page.locator("#search").fill("")

    # ---------- au clavier : où l'on se retrouve en fermant ----------
    def vue(self, parametres, attendre):
        self.page.goto("about:blank")
        self.page.goto("http://atlas.test/#carte?" + parametres)
        self.page.locator(attendre).first.wait_for()

    def laisser_dessiner(self):
        self.page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 60))))")

    def ouvrir(self, selecteur):
        self.page.locator(selecteur).focus()
        self.page.keyboard.press("Enter")
        self.page.locator("#detail .fiche-fermer").wait_for()
        self.laisser_dessiner()  # sur une colonne, la page défile jusqu'à la fiche, qui prend le focus

    def fermer(self, touche):
        if touche == "Enter":
            self.page.locator("#detail .fiche-fermer").focus()
        self.page.keyboard.press(touche)

    def assert_focus(self, selecteur):
        # la colonne qui se referme change la largeur de la vue, redessinée un instant plus tard : le focus doit y survivre
        self.laisser_dessiner()
        ici = self.page.evaluate("s => { const e = document.activeElement; return e.matches(s) || e.outerHTML.slice(0, 160); }", selecteur)
        self.assertIs(ici, True, f"{selecteur} attendu")

    def test_fermer_ramene_a_la_ligne_du_sujet(self):
        for largeur in (1440, 600):
            self.page.set_viewport_size({"width": largeur, "height": 1000})
            self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
            for touche in ("Enter", "Escape"):
                with self.subTest(largeur=largeur, touche=touche):
                    self.vue("affichage=sujet&sujet=mineurs", ".sj-question")
                    # la même proposition répond aux deux questions : on revient à celle d'où l'on vient
                    ligne = '.sj-question[data-q="b"] button[data-id="passage"]'
                    self.page.evaluate("DEPLIES.add('r|mineurs|1|A|a'); render()")
                    self.ouvrir(ligne)
                    self.fermer(touche)
                    self.assert_focus(ligne)
                    self.assertEqual(self.page.locator("#detail .fiche-titre").count(), 0)
                    nom = '.sj-question[data-q="b"] .sj-colonne:nth-child(2) .sj-candidat[data-c="a"]'
                    self.ouvrir(nom)
                    self.fermer(touche)
                    self.assert_focus(nom)

    def test_fermer_ramene_a_la_derniere_proposition_lue(self):
        self.vue("affichage=sujet&sujet=mineurs", ".sj-question")
        self.ouvrir('.sj-question[data-q="a"] button[data-id="b1"]')
        self.page.locator("#detail .sj-rel > summary", has_text="Delta").click()
        self.page.locator("#detail .sj-ligne button", has_text="Garder l’excuse").focus()
        self.page.keyboard.press("Enter")
        self.page.locator("#detail .fiche-titre", has_text="Garder l’excuse").wait_for()
        self.fermer("Enter")
        self.assert_focus('.sj-question[data-q="a"] button[data-id="d1"]')

    def test_fermer_ramene_a_la_marque_des_rangees(self):
        for touche in ("Enter", "Escape"):
            with self.subTest(touche=touche):
                self.vue("affichage=rangees&x=soc&y=eco", ".sj-rang-nom")
                for marque in (".sj-rang-nom", ".sj-astre"):
                    self.ouvrir(f'.sj-rang[data-c="b"] {marque}')
                    self.fermer(touche)
                    self.assert_focus(f'.sj-rang[data-c="b"] {marque}')
        # d'un cran à l'autre : la proposition, dans son thème, puis le candidat dont on avait ouvert le thème
        self.vue("affichage=rangees&x=soc&y=eco&etoiles=1", ".sj-pastille")
        self.ouvrir('.sj-rang[data-c="d"] .sj-pastille')
        self.page.evaluate("state.propsSujets = true; render()")
        self.ouvrir('.sj-point[data-id="d1"]')
        self.fermer("Enter")
        self.assert_focus('.sj-point[data-id="d1"]')
        self.fermer("Enter")
        self.assert_focus('.sj-rang[data-c="d"] .sj-pastille')

    def test_fermer_ramene_a_la_marque_de_la_carte_et_a_la_ligne_de_la_liste(self):
        for touche in ("Enter", "Escape"):
            with self.subTest(touche=touche):
                self.vue("affichage=carte&x=eco&y=soc", "#chart .centre")
                self.ouvrir('.centre[data-c="b"]')
                self.fermer(touche)
                self.assert_focus('.centre[data-c="b"]')
                self.vue("vue=liste&onglet=propositions&x=eco&y=soc", "#table tr[data-key]")
                self.ouvrir('tr[data-key="d1"]')
                self.fermer(touche)
                self.assert_focus('tr[data-key="d1"]')

    def test_fermer_ne_deplace_pas_un_focus_encore_en_place(self):
        self.vue("affichage=sujet&sujet=mineurs", ".sj-question")
        self.ouvrir('.sj-question[data-q="a"] button[data-id="b1"]')
        self.page.locator("#themeToggle").focus()
        self.page.keyboard.press("Escape")
        self.assert_focus("#themeToggle")
        # et la vue redessinée ensuite, pour une autre raison, ne l'emmène pas non plus
        self.page.keyboard.press("Tab")
        self.page.locator("#search").focus()
        self.page.evaluate("$('themeToggle').replaceWith($('themeToggle').cloneNode(true)); render()")
        self.assert_focus("#search")
        # à la souris, rien n'est mis en avant sans qu'on l'ait demandé
        self.page.locator('.sj-question[data-q="a"] button[data-id="b1"]').click()
        self.page.locator("#detail .fiche-fermer").click()
        self.assert_focus("body")

    def test_retirer_le_sujet_ramene_a_son_entree(self):
        for lire in (False, True):  # même après avoir lu une proposition du sujet
            with self.subTest(lire=lire):
                self.vue("affichage=sujet", ".nv-sujet")
                self.ouvrir(".nv-sujet")
                if lire:
                    self.ouvrir('.sj-question[data-q="a"] button[data-id="b1"]')
                    self.fermer("Enter")
                self.fermer("Enter")
                self.assert_focus('.nv-sujet[data-sujet="mineurs"]')

    # ---------- au clavier : dans la fiche, chaque commande la redessine ----------
    def activer(self, selecteur, **filtre):
        cible = self.page.locator(selecteur, **filtre).first
        cible.focus()
        cible.press("Enter")
        self.laisser_dessiner()

    def test_une_autre_fiche_se_lit_depuis_son_titre(self):
        for largeur in (1440, 600):
            self.page.set_viewport_size({"width": largeur, "height": 1000})
            self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
            with self.subTest(largeur=largeur):
                self.fiche("b1")
                self.page.locator("#detail .sj-rel > summary", has_text="Delta").click()
                self.activer("#detail .sj-ligne button", has_text="Garder l’excuse")
                self.assert_focus("#detail .fiche-titre")
                self.assertEqual(self.page.locator("#detail .fiche-titre").inner_text(), "Garder l’excuse")
                self.assertEqual(self.page.locator("#detail").get_attribute("aria-live"), "off")  # sinon toute la fiche est relue
                self.page.keyboard.press("Tab")
                self.assert_focus("#detail *")  # la suite de la fiche, pas le haut de la page
                self.activer("#detail .fil-qui button")
                self.assert_focus("#detail h3.fil-titre")
                self.assertIn("Dan Delta", self.page.locator("#detail h3.fil-titre").inner_text())

    def test_branches_des_fiches_sur_petit_ecran(self):
        self.page.set_viewport_size({"width": 320, "height": 740})
        self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
        for vue, racine in (("themeOuvert=securite", ".sj-racine .sg-theme"),
                            ("sujet=mineurs", ".sj-propositions .sj-qui .fiche-etoile"),
                            ("etoile=a:securite", ".fs-tete .fs-n")):
            with self.subTest(vue=vue):
                self.vue("affichage=carte&x=eco&y=soc&" + vue, "#detail " + racine)
                if vue == "sujet=mineurs":
                    self.activer('#detail .sj-groupe:has([data-item="c:a"]) > button')
                mesures = self.page.locator("#detail " + racine).first.evaluate("""picto => {
                    const liste = picto.closest('.sj-racine, .sj-qui, .fs-tete').nextElementSibling;
                    const rect = picto.getBoundingClientRect();
                    const ligne = liste.firstElementChild;
                    const branche = getComputedStyle(ligne, '::before');
                    const axe = ligne.getBoundingClientRect().left + parseFloat(branche.left);
                    return [axe - rect.left - rect.width / 2,
                            [...liste.querySelectorAll('button')].every(b =>
                                b.getBoundingClientRect().left > rect.right && b.scrollWidth <= b.clientWidth + 1)];
                }""")
                self.assertAlmostEqual(mesures[0], 0, delta=1)
                self.assertTrue(mesures[1])

    def test_deplier_trier_ou_filtrer_garde_la_commande(self):
        self.vue("affichage=rangees&x=soc&sujet=mineurs", "#detail .sj-groupe")
        plus = '#detail .sj-groupe:has([data-item="c:a"]) > button'
        for attendu in ("Replier", "+ 6 autres"):
            self.activer(plus)
            self.assert_focus(plus)
            self.assertEqual(self.page.evaluate("document.activeElement.textContent"), attendu)
        self.activer("#detail .sj-filtre > summary")
        puce = '#detail .sj-chip[data-item="c:b"]'
        self.activer(puce)
        self.assert_focus(puce + '[aria-pressed="true"]')
        # « Tout afficher » disparaît en servant : le titre, pas la commande voisine
        self.activer("#detail .sj-chips > button", has_text="Tout afficher")
        self.assert_focus("#detail h3.fil-titre")
        self.vue("affichage=rangees&x=soc&fiche=a", "#detail .tri .seg button")
        self.activer("#detail .tri .seg button >> nth=1")
        self.assert_focus("#detail .tri .seg button:nth-child(2)")

    def test_reduire_un_long_passage_garde_l_extrait_a_l_ecran(self):
        for largeur in (1440, 600):
            self.page.set_viewport_size({"width": largeur, "height": 500})
            self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
            with self.subTest(largeur=largeur):
                self.fiche("passage")
                self.page.evaluate("propositionId('passage').ctx = ['Avant l’extrait. '.repeat(400), 'Après.']; renderDetail()")
                self.page.locator("#detail .fiche-citation summary").click()
                bouton = self.page.locator("#detail .contexte")
                bouton.click()
                bouton.scroll_into_view_if_needed()
                bouton.click()
                self.laisser_dessiner()
                self.assertEqual(bouton.inner_text(), "Lire le passage complet")
                self.assertTrue(0 < bouton.bounding_box()["y"] < 480, bouton.bounding_box())

    def test_changer_de_vue_depuis_la_fiche_mene_a_la_proposition(self):
        self.fiche("b1", "rangees")
        self.activer("#detail .sj-btn", has_text="Comparer les candidats")
        self.assert_focus('.sj-question button[data-id="b1"]')
        self.activer("#detail .sj-actions button")
        self.assert_focus('#rangeesView .sj-point[data-id="b1"]')
        self.assertEqual(self.page.locator("#detail .fiche-titre").inner_text(), "Abaisser l’âge")
        self.page.set_viewport_size({"width": 600, "height": 1000})
        self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
        self.activer("#detail .backchart")
        self.assert_focus('#rangeesView .sj-point[data-id="b1"]')

    def test_a_la_souris_la_fiche_ne_prend_pas_le_focus(self):
        self.fiche("b1")
        self.page.locator("#detail .sj-rel > summary", has_text="Delta").click()
        self.page.locator("#detail .sj-ligne button", has_text="Garder l’excuse").click()
        self.page.locator("#detail .fiche-titre", has_text="Garder l’excuse").wait_for()
        self.laisser_dessiner()
        self.assertFalse(self.page.evaluate("document.activeElement.matches('h3')"))
        self.assertEqual(self.page.locator("#detail").get_attribute("aria-live"), "polite")

    def test_aide_axes_ne_deplace_pas_le_menu(self):
        """Les options restent sous le pointeur quand l’aide passe d’une phrase à un texte long."""
        for width, height in ((1440, 1000), (390, 844), (640, 360)):
            self.page.set_viewport_size({"width": width, "height": height})
            self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
            for forme, selecteur in (("carte", '.axe-choix[data-axe="x"]'), ("rangees", '.axe-bouton[data-axe="x"]')):
                with self.subTest(width=width, height=height, forme=forme):
                    self.vue(f"affichage={forme}&x=eco&y=soc", selecteur)
                    bouton = self.page.locator(selecteur).first
                    bouton.click()
                    menu = self.page.locator("#axePop")
                    menu.wait_for()
                    mesure = """() => ['#axePop', '#axePop .axe-pop-liste', '#axePop .axe-aide']
                        .map(s => {const e=document.querySelector(s), r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})"""
                    avant = self.page.evaluate(mesure)
                    options = menu.locator(".axe-pop-liste button")
                    textes = []
                    for i in range(options.count()):
                        option = options.nth(i)
                        option.dispatch_event("mouseenter")
                        textes.append(menu.locator(".axe-aide").inner_text())
                        self.assertEqual(self.page.evaluate(mesure), avant)
                    self.assertGreater(max(map(len, textes)), min(map(len, textes)))
                    self.page.keyboard.press("ArrowDown")
                    self.assertEqual(self.page.evaluate(mesure), avant)
                    self.page.keyboard.press("Escape")
                    self.assertEqual(menu.count(), 0)

    def test_un_axe_se_choisit_au_clavier_depuis_la_fiche(self):
        axes = lambda: self.page.evaluate("[state.x, state.y]")
        for vue, place, attendu in (("carte", "Axe vertical", ["eco", "soc"]), ("carte", "Axe horizontal", ["soc", "ecolo"]), ("rangees", "Axe des rangées", ["soc", "ecolo"])):
            with self.subTest(vue=vue, place=place):
                self.vue(f"affichage={vue}&x=eco&y=ecolo&proposition=b1", "#detail .fiche-titre")
                self.page.evaluate("document.querySelectorAll('#detail details').forEach(d => d.open = true)")
                self.activer('#detail .sl-axe[data-signe="soc"]')
                self.assertEqual(self.page.evaluate("document.activeElement.getAttribute('aria-expanded')"), "true")
                self.page.keyboard.press("Escape")  # referme le choix, pas la fiche
                self.assert_focus('.sl-axe[data-signe="soc"][aria-expanded="false"]')
                self.assertEqual(axes(), ["eco", "ecolo"])
                self.page.keyboard.press("Enter")
                for _ in range(3):
                    self.page.keyboard.press("Tab")
                    if self.page.evaluate("document.activeElement.textContent") == place:
                        break
                self.page.keyboard.press("Enter")
                self.laisser_dessiner()
                self.assertEqual(axes(), attendu)
                self.assert_focus('#detail .fiche-groupe ~ .slider .sl-axe[data-signe="soc"]')  # montée parmi les axes affichés
        self.vue("affichage=sujet&sujet=mineurs&proposition=b1", "#detail .fiche-titre")
        self.assertEqual(self.page.locator("#detail .sl-axe").count(), 0)  # aucun axe dans cette vue

    def test_les_commandes_de_la_fiche_sont_assez_grandes(self):
        mesure = """seuil => [...document.querySelectorAll('#detail :is(button, summary, a[href])')].filter(e => e.checkVisibility() && !e.closest('form'))
            .map(e => [e.className || e.localName, e.textContent.trim().slice(0, 30), e.getBoundingClientRect().height]).filter(([, , h]) => h < seuil)"""
        contexte = self.navigateur.new_context(viewport={"width": 390, "height": 900}, has_touch=True, is_mobile=True, reduced_motion="reduce")
        self.addCleanup(contexte.close)
        contexte.route("**/*", self.repondre)
        doigt, souris = contexte.new_page(), self.page
        self.addCleanup(setattr, type(self), "page", souris)
        for page in (souris, doigt):
            type(self).page = page
            for vue in ("affichage=sujet&sujet=mineurs&proposition=b1", "affichage=carte&x=eco&y=soc&etoile=a:securite", "affichage=carte&x=eco&y=soc&fiche=a", "affichage=rangees&x=soc&sujet=mineurs"):
                with self.subTest(vue, doigt=page is doigt):
                    self.vue(vue, "#detail .detail-head h3")
                    page.evaluate("document.querySelectorAll('#detail details').forEach(d => d.open = true)")
                    self.assertEqual(page.evaluate(mesure, 23.9), [])
                    if page is doigt:  # ce qu'on touche le plus
                        petites = page.evaluate(mesure, 43.9)
                        self.assertEqual([p for p in petites if any(c in p[0].split() for c in ("contexte", "fiche-fermer", "backchart", "sj-btn", "sj-chip", "sj-une", "sj-plus", "fiche-prop", "fs-nom"))], [])

    def test_les_textes_des_jauges_se_lisent(self):
        # 13 px pour le nom de l'axe et les pôles, 12 au moins pour le reste ; tableau des thèmes : rien de coupé, pistes d'une
        # même ligne à la même hauteur, chaque mot en face du décompte
        mesure = """() => { const q = s => [...document.querySelectorAll('#detail ' + s)].filter(e => e.checkVisibility()), taille = e => parseFloat(getComputedStyle(e).fontSize), petits = [], w = document.createTreeWalker($('detail'), NodeFilter.SHOW_TEXT);
            const bas = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getClientRects()[0].bottom; };
            for (let n; n = w.nextNode();) { const e = n.parentElement; if (n.data.trim() && e.closest('.slider, .sl-cle, .cand-themes') && e.checkVisibility() && taille(e) < 12) petits.push(e.className + ' ' + n.data); }
            return { petits, lus: q('.sl-head > span:first-child, .sl-poles').map(taille).filter(t => t < 13), coupes: q('.ct-qual, .ct-meta, .ct-poles span, .sl-poles span').filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent),
                ecarts: q('.cand-theme').map(l => [...l.querySelectorAll('.sl-mini')].map(e => e.getBoundingClientRect().top)).filter(([a, b]) => Math.abs(a - b) > .5).length,
                enFace: q('.cand-theme').flatMap(l => [...l.querySelectorAll('.ct-qual')].map(e => Math.abs(bas(e) - bas(l.querySelector('.ct-meta'))))).filter(x => x > 1).length }; }"""
        self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
        for largeur in (1440, 390):
            self.page.set_viewport_size({"width": largeur, "height": 1000})
            for vue in ("affichage=carte&x=eco&y=soc&proposition=b1", "affichage=carte&x=eco&y=soc&etoile=a:securite", "affichage=carte&x=eco&y=soc&fiche=a", "affichage=rangees&x=soc&fiche=a"):
                with self.subTest(vue, largeur=largeur):
                    self.vue(vue, "#detail .detail-head h3")
                    self.page.evaluate("document.querySelectorAll('#detail details').forEach(d => d.open = true)")
                    self.page.evaluate("document.querySelectorAll('#detail .ct-qual').forEach((e, i) => { if (i % 2) e.textContent = 'Plus d’État, redistribution'; })")
                    self.assertGreater(self.page.locator("#detail .slider").count(), 0)
                    self.assertEqual(self.page.evaluate(mesure), {"petits": [], "lus": [], "coupes": [], "ecarts": 0, "enFace": 0})
        ligne = self.page.locator("#detail .cand-theme").first  # décompte abrégé à l'écran, entier pour un lecteur d'écran
        self.assertRegex(ligne.locator(".ct-meta").inner_text(), r"^\d+\xa0prop\.")
        self.assertRegex(ligne.get_attribute("aria-label"), r" : \d+ propositions?\b")

    def test_taux_historique_q2_ne_devient_pas_un_score_q3(self):
        self.vue("affichage=carte&x=eco&y=soc&etoiles=1", "#chart .star")
        self.page.evaluate("""() => {
            D.meta.relecture_aleatoire = {publiable: true, genere_le: '2026-12-20T17:39:05+00:00', relues: 120,
                population: 12046, graine: 20271122, global: {justes: 258, lues: 466, taux_pondere: .55},
                fidelite: {fideles: 116, lues: 120}};
            location.hash = 'coulisses'; relectureAleatoire(D.meta.relecture_aleatoire);
        }""")
        box = self.page.locator("#page-coulisses")
        box.wait_for()
        historique = box.locator('#historique-q2')
        self.assertFalse(historique.evaluate('(el) => el.open'))
        texte = box.locator('[data-cl="relecture_alea"]').text_content()
        self.assertIn("Aucun taux de fiabilité global de Q3", texte)
        self.assertNotIn("55 %", texte)
        self.assertNotIn("258 sur 466", texte)
        self.assertNotIn("55 %", box.inner_text().replace("\xa0", " ").replace("\u202f", " "))
        historique.locator('summary').click()
        texte = historique.locator('[data-cl="aleatoire"]').inner_text().replace("\xa0", " ").replace("\u202f", " ")
        self.assertIn("20 décembre 2026", texte)
        self.assertIn("258 sur 466 (55 %)", texte)
        self.assertIn("ne mesure pas la fiabilité des notations Q3", texte)
        self.assertIn("historique Q2", box.locator("#clAleatoire").text_content())

    def test_les_pages_ne_disent_pas_relu_ce_qui_n_est_pas_enregistre(self):
        self.vue("affichage=carte&x=eco&y=soc&etoiles=1", "#chart .star")
        self.page.evaluate("location.hash = '#avertissement'")
        self.page.locator('[data-stat="relecture"]', has_text="Aujourd").wait_for()
        textes = {cle: self.page.locator(f'[data-stat="{cle}"]').text_content() for cle in ("relecture", "relecture2")}
        # « d1 » a le badge et une validation : sa fiche ne dit pas « Analyse par IA », la page ne la compte pas non plus
        self.assertEqual(textes["relecture"], "Aujourd’hui, une validation humaine est enregistrée pour 2 des 10 propositions publiées, dans leur version actuelle ; 6 (60 %) portent la mention « Analyse par IA ».")
        self.assertIn("une validation humaine est enregistrée pour 2 des 10", textes["relecture2"])
        self.assertTrue(self.page.evaluate("motValidees([{}, {}])").startswith("aucune validation humaine n’est enregistrée pour les 2 propositions"))

    def test_revenir_a_la_liste_sans_ligne_choisie(self):
        self.page.set_viewport_size({"width": 600, "height": 1000})
        self.addCleanup(self.page.set_viewport_size, {"width": 1440, "height": 1000})
        self.vue("vue=liste&onglet=propositions&x=eco&y=soc&fiche=a", "#detail .backchart")
        self.page.locator("#detail .backchart").focus()
        self.page.keyboard.press("Enter")
        self.assert_focus("#reglagesBtn")


if __name__ == "__main__":
    unittest.main()
