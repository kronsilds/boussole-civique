"""Fiche d'une proposition et vue « Sujet » de la constellation, avec un export miniature et sans aucun appel réseau.

Ce que ces tests protègent : on sait toujours qui parle (résumé, document, Atlas), et une réponse non déterminée, une question
que la proposition n'aborde pas et une proposition pas encore lue ne se confondent jamais.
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
               for k in ("eco", "soc", "ouverture", "rights_status", "feasibility")},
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
        proposition("b1", "b", "Abaisser l’âge", ["C", "X"]),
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
        cls.page = navigateur.new_page(reduced_motion="reduce", viewport={"width": 1440, "height": 1000})
        cls.erreurs = []
        cls.page.on("pageerror", lambda e: cls.erreurs.append(str(e)))

        def repondre(route):
            chemin = urlsplit(route.request.url).path
            if chemin == "/" + SC.EXPORT:
                return route.fulfill(json=EXPORT)
            if chemin.startswith("/api/"):
                return route.fulfill(json={})
            fichier, mime = SC.FICHIERS[SC.PAGE if chemin == "/" else chemin]
            route.fulfill(path=Path(SC.__file__).parent / fichier, content_type=mime)
        cls.page.route("**/*", repondre)

    def tearDown(self):
        self.assertEqual(self.erreurs, [])

    def fiche(self, uid, affichage="sujet"):
        self.page.goto("about:blank")
        self.page.goto(f"http://atlas.test/#carte?affichage={affichage}&sujet=mineurs&proposition={uid}")
        self.page.locator("#detail .fiche-titre").wait_for()
        return self.page.locator("#detail")

    def textes(self, fiche, selecteur):
        return [t.replace("\xa0", " ") for t in fiche.locator(selecteur).all_inner_texts()]

    def test_la_categorie_passe_avant_la_question_sans_reponse(self):
        f = self.fiche("mixte")
        ordre = f.locator(".sj-bloc > *").evaluate_all("es => es.map(e => e.className)")
        self.assertLess(next(i for i, c in enumerate(ordre) if "sj-reponse" in c), next(i for i, c in enumerate(ordre) if "sj-silence" in c))
        self.assertEqual(self.textes(f, ".sj-bloc > .sj-reponse b"), ["La supprimer ou abaisser la majorité pénale"])
        self.assertIn("peut n’en couvrir qu’un", f.locator(".sj-bloc > .sj-reponse").inner_text())
        self.assertEqual(self.textes(f, ".sj-rel"), ["= Même catégorie de réponse · 1 candidat", "≠ Catégorie de réponse opposée · 1 candidat"])
        self.assertEqual(self.textes(f, ".sj-silence > summary"), ["Réponse non déterminée d’après l’extrait : réponse pénale"])
        # une autre proposition du candidat répond à cette question dans la vue centrale : la fiche l'explique
        f.locator(".sj-silence > summary").click()
        self.assertIn("Comparution immédiate", f.locator(".sj-silence").inner_text())
        self.assertNotIn("Sa réponse", f.inner_text())

    def test_un_seul_constat_quand_rien_n_est_determine(self):
        f = self.fiche("indeterminee")
        self.assertEqual(f.locator(".sj-bloc > .sj-reponse").count(), 0)
        self.assertEqual(self.textes(f, ".sj-silence > summary"),
                         ["Réponse non déterminée d’après l’extrait : excuse de minorité, réponse pénale"])
        self.assertEqual(f.locator(".sj-silence .sj-reponse").count(), 2)

    def test_les_silences_ne_se_confondent_pas(self):
        self.assertEqual(self.textes(self.fiche("autre-aspect"), ".sj-silence > summary"),
                         ["Questions auxquelles elle ne touche pas : excuse de minorité, réponse pénale"])
        self.assertEqual(self.textes(self.fiche("non-lue"), ".sj-silence > summary"),
                         ["Pas encore classée : excuse de minorité, réponse pénale"])
        vue = self.page.locator('.sj-question[data-q="a"]')
        self.assertEqual(self.textes(vue, ".sj-absents"), ["Sur ce sujet, sans toucher à cette question (1) : Echo."])
        self.assertEqual(self.textes(vue, ".sj-reste > summary"), ["1 proposition sans réponse déterminée d’après l’extrait",
                         "3 propositions sur un autre aspect du sujet", "1 proposition en attente de lecture"])
        self.assertIn("Réponse non déterminée d’après leurs extraits (1) : Delta.", self.textes(self.page, '.sj-question[data-q="b"] .sj-absents'))

    def test_on_sait_qui_parle(self):
        f = self.fiche("mixte")
        self.assertEqual(self.textes(f, "#detailCorps > .fiche-voix"), ["Résumé · pas une citation", "Extrait du document source"])
        # les guillemets sont ceux du document, le fermant laissé dans le contexte est rendu à l'extrait
        self.assertEqual(self.textes(f, "blockquote.extrait"), ["Ada Alpha veut changer la règle. « La justice doit évoluer. »"])
        self.assertEqual(self.textes(f, ".fiche-source"), ["Source : Le programme, p. 4, novembre 2026"])
        self.assertFalse(f.get_by_text("Un constat relevé ailleurs").is_visible())
        f.get_by_role("button", name="Lire le contexte").click()
        self.assertTrue(f.get_by_text("Un constat relevé ailleurs").is_visible())
        f = self.fiche("passage")
        bouton = f.locator(".contexte")
        self.assertEqual((bouton.inner_text(), bouton.get_attribute("aria-expanded")), ("Lire le passage complet", "false"))
        bouton.press("Enter")
        self.assertEqual(bouton.get_attribute("aria-expanded"), "true")
        self.assertEqual(self.textes(f, "blockquote.extrait"), ["Avant l’extrait. Le document le dit ainsi. Après l’extrait."])
        self.assertEqual(self.textes(self.fiche("relue"), ".fiche-source"), ["Source : Le programme · sans lien public"])

    def test_relecture_accord_des_modeles_et_classement_sont_trois_choses(self):
        for uid, debut in (("mixte", "Non relue."), ("relue", "Validation humaine enregistrée."), ("passage", "En révision."),
                           ("non-lue", "Pas de relecture enregistrée.")):
            f = self.fiche(uid)
            with self.subTest(uid=uid):
                self.assertTrue(f.locator(".fiche-statut").inner_text().startswith(debut))
                self.assertIn("Automatique, non vérifié par une personne", f.locator(".sj-codage").inner_text())
        lecture = f.locator(".fiche-repli", has_text="Lecture par les modèles")
        self.assertIn("2 modèles d’accord", lecture.locator("summary").inner_text())
        self.assertFalse(lecture.get_by_text("n’est pas une vérification").is_visible())
        lecture.locator("summary").click()
        self.assertTrue(lecture.get_by_text("n’est pas une vérification").is_visible())

    def test_la_relecture_dit_ce_qui_est_enregistre_et_rien_de_plus(self):
        # ni « personne n'a validé » (l'export ne le sait pas), ni « résumé et positions validés » (lec.val ne le dit pas)
        absence = "aucune validation humaine du résumé ni des positions n’est enregistrée pour cette version."
        for uid in ("mixte", "non-lue"):
            self.assertIn(absence, self.fiche(uid).locator(".fiche-statut").inner_text().lower())
        signale = "Un point signalé après cette décision attend une vérification."
        for uid, attend in (("relue", False), ("d1", True)):  # d1 : badge « non relue » posé après la validation
            with self.subTest(uid=uid):
                textes = self.textes(self.fiche(uid), ".fiche-statut")
                self.assertEqual(len(textes), 1)
                self.assertIn("L’enregistrement ne dit pas ce qui a été vérifié", textes[0])
                self.assertEqual(signale in textes[0], attend)

    def test_le_detail_est_replie_mais_complet(self):
        f = self.fiche("indeterminee", "rangees")
        self.assertEqual(f.locator(".fiche-repli[open]").count(), 0)
        self.assertEqual(f.locator(".fiche-apercu").all_inner_texts()[:2],
                         ["chiffrée · place notable · Constitution ou accord international", "Obstacle juridique : majeur"])
        for titre in ("Caractéristiques de la mesure", "Autres axes"):
            f.locator(".fiche-repli > summary", has_text=titre).click()
        self.assertEqual(self.textes(f, ".vals th"), ["Précision", "Place dans le programme", "Public touché", "Instrument juridique", "Budget (indicatif)"])
        self.assertIn("confiance du modèle : moyenne", f.locator(".slider", has_text="Obstacle juridique").inner_text())
        # l'état ouvert suit le lecteur d'une fiche à l'autre
        self.page.wait_for_function('DEPLIES.has("fiche|axes")')  # « toggle » arrive juste après le clic
        self.page.evaluate('goToProp({ key: "a|securite" }, D.proposals.find(p => p.id === "mixte"))')
        self.assertEqual(f.locator(".fiche-repli[open]").count(), 2)

    def test_noms_masques(self):
        f = self.fiche("mixte")
        self.page.evaluate('state.masked = true; render()')
        texte = f.inner_text()
        self.assertNotIn("Alpha", texte)
        self.assertIn("[candidat] veut changer la règle", texte)
        self.assertIn("Source masquée", texte)
        self.assertEqual(f.locator('a[href^="http"], a[href^="/themes/"]').count(), 0)


if __name__ == "__main__":
    unittest.main()
