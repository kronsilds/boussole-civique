"""Classement applique a l'export et pages /themes/<theme>/<sous-theme> (aucun appel)."""
import json
import tempfile
import unittest
from pathlib import Path

import pages_candidats_2027 as PC
import reponses_sujets_2027 as R
import sous_themes_2027 as S


def jeu(candidats=3, chacun=5):
    mesures, rows = [], []
    for c in range(candidats):
        for n in range(chacun):
            uid = f"m-c{c}-{n}"
            mesures.append({"uid": uid, "versions": [{"title": f"T{c}{n}", "description": "d"}]})
            rows.append({"id": uid, "c": f"c{c}", "t": "sante", "title": f"T{c}{n}"})
    export = {"meta": {}, "proposals": rows, "themes": [{"id": "sante", "label": "Santé"}],
              "candidates": [{"id": f"c{c}", "name": f"C{c}"} for c in range(candidats)]}
    return export, {"mesures": mesures}


class Appliquer(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.addCleanup(self.dossier.cleanup)
        self.d = Path(self.dossier.name)
        liste = {"regles": {"page_candidats_min": 3, "page_propositions_min": 15},
                 "sous_themes": [{"id": "hopital", "theme": "sante", "label": "Hôpital", "titre": "Hôpital public"}]}
        (self.d / "sous_themes_2027.json").write_text(json.dumps(liste), encoding="utf-8")

    def appliquer(self, export, base):
        lus = {m["uid"]: ["hopital", S.empreinte_texte(m)] for m in base["mesures"]}
        (self.d / "classement_sous_themes_2027.json").write_text(json.dumps(lus), encoding="utf-8")
        return S.completer_export(export, base, self.d)

    def test_sans_classement_l_export_ne_change_pas(self):
        export, base = jeu()
        self.assertEqual(S.completer_export(export, base, self.d), 0)
        self.assertNotIn("sous_themes", export)

    def test_texte_modifie_perd_son_sous_theme(self):
        export, base = jeu()
        self.appliquer(export, base)
        base["mesures"][0]["versions"].append({"title": "autre", "description": "d"})
        self.assertEqual(S.completer_export(export, base, self.d), 14)
        self.assertNotIn("st", export["proposals"][0])

    def test_page_publiee_seulement_au_dessus_des_seuils(self):
        export, base = jeu()
        self.appliquer(export, base)
        pages = PC.pages(export)
        self.assertIn("/themes/sante/hopital", pages)
        self.assertIn("/themes/sante/hopital", PC.chemins(export))
        self.assertIn("Hôpital public", pages["/themes/sante"])
        self.assertIn("Les 2 autres propositions", pages["/themes/sante/hopital"])
        self.assertIn('name="sujet" value="hopital"', pages["/themes/sante/hopital"])
        self.assertIn('name="affichage" value="sujet"', pages["/themes/sante/hopital"])
        export, base = jeu(candidats=2, chacun=10)
        self.appliquer(export, base)
        self.assertNotIn("/themes/sante/hopital", PC.pages(export))
        self.assertNotIn("Sujet :", PC.pages(export)["/themes/sante"])


QUESTION = {"cle": "f", "question": "Ouvrir ou fermer des lits ?", "options": {"A": "Fermer", "B": "Garder", "C": "Ouvrir"},
            "camps": [["A"], ["B", "C"]]}


def jeu_repondu(codes):
    """Une proposition par candidat, dans le sujet « hopital » ; code None : proposition pas encore lue."""
    export, _ = jeu(candidats=len(codes), chacun=1)
    export["sous_themes"] = [{"id": "hopital", "t": "sante", "label": "Hôpital", "page": True, "q": [QUESTION]}]
    for row, code in zip(export["proposals"], codes):
        row["st"] = "hopital"
        if code:
            row["rp"] = code
    return export


class Reponses(unittest.TestCase):
    def test_les_vues_de_carte_restent_des_fragments_sur_toutes_les_pages(self):
        pages = PC.pages(jeu_repondu(["C", "C", "A"]))
        for chemin, page in pages.items():
            with self.subTest(chemin=chemin):
                self.assertNotIn('href="/?', page)
        self.assertIn('href="/#carte?fiche=c0"', pages["/candidats/c0"])
        self.assertIn('href="/#carte?etoile=c0:sante"', pages["/candidats/c0/sante"])
        self.assertIn('href="/#carte?proposition=m-c0-0"', pages["/candidats/c0"])
        self.assertIn('href="/#carte?themes=sante"', pages["/themes/sante"])
        self.assertIn('href="/themes/sante/hopital"', pages["/themes/sante"])

    def test_meme_opposee_autre(self):
        for a, b, attendu in (("A", "A", "meme"), ("A", "C", "oppose"), ("B", "C", "autre"), ("A", "X", "sans"), ("N", "N", "sans")):
            self.assertEqual(PC.relation([QUESTION], a, b), attendu, a + b)

    def test_comparaisons_distinctes_et_categorie_sans_camps(self):
        qs = [QUESTION, {**QUESTION, "cle": "g", "question": "Qui paie ?"}]
        self.assertEqual(PC.relation(qs, "AA", "AC"), "mixte")
        export = jeu_repondu([None, None, None])
        export["sous_themes"][0]["q"] = qs
        export["proposals"][0]["rp"] = ["A", "A"]
        export["proposals"][1]["rp"] = ["A", "C"]
        def extrait():
            return PC.pages(export)["/themes/sante/hopital"].split('<article id="m-c0-0"')[1].split("</article>")[0]
        haut, bas = extrait().split("Qui paie ?")
        self.assertIn("= même catégorie de réponse", haut)
        self.assertNotIn("≠ catégorie de réponse opposée", haut)
        self.assertIn("≠ catégorie de réponse opposée", bas)
        self.assertNotIn("= même catégorie de réponse", bas)
        export["sous_themes"][0]["q"] = [{**QUESTION, "camps": []}]
        description = extrait()
        self.assertIn("même catégorie descriptive", description)
        self.assertNotIn("même catégorie de réponse", description)
        self.assertNotIn("opposées", description)
        export["sous_themes"][0]["q"] = [QUESTION, {**QUESTION, "cle": "g", "camps": []}]
        export["proposals"][0]["rp"] = ["N", "A"]
        export["proposals"][1]["rp"] = ["A", "A"]
        consultation = extrait()
        self.assertIn("<b>Réponse non déterminée d’après l’extrait</b>", consultation)
        self.assertLess(consultation.index(f"<b>{QUESTION['options']['A']}</b>"), consultation.index("Réponse non déterminée"))  # la réponse trouvée d'abord
        self.assertIn("même catégorie descriptive", consultation)
        self.assertNotIn("catégorie de réponse opposée", consultation)

    def test_la_page_classe_les_autres_candidats(self):
        page = PC.pages(jeu_repondu(["C", "C", "A", "B"]))["/themes/sante/hopital"]
        premier = page.split('<article id="m-c0-0"')[1].split("</article>")[0]
        self.assertIn("<b>Ouvrir</b>", premier)
        self.assertIn("= même catégorie de réponse : <b>1</b>", premier)
        self.assertIn("≠ catégorie de réponse opposée : <b>1</b>", premier)
        self.assertIn("· autre catégorie : <b>1</b>", premier)
        self.assertIn("non vérifié", page)
        self.assertIn('href="/#carte?sujet=hopital"', page)
        self.assertIn('href="/#carte?sujet=hopital&amp;proposition=m-c0-0"', page)
        self.assertIn('<section id="c-c1" data-c="c1"', page)
        self.assertIn('class="cadran"', page)
        self.assertIn(PC.SCRIPT_SUJET, page)

    def test_meme_titre_avec_ou_sans_question(self):
        """Sous une fiche, avec question (reponses) ou sans (voisins) : le meme repli, le meme titre, suivi des nombres."""
        export = jeu_repondu(["C", "C", "A"])
        export["proposals"][0]["px"] = ["m-c1-0", "m-c2-0"]
        avec = PC.pages(export)["/themes/sante/hopital"].split('<article id="m-c0-0"')[1].split("</article>")[0]
        del export["sous_themes"][0]["q"]
        sans = PC.pages(export)["/themes/sante/hopital"].split('<article id="m-c0-0"')[1].split("</article>")[0]
        for bloc in (avec, sans):
            self.assertIn('<details class="repli"><summary><span class="repli-t"><span>Le même sujet chez d’autres candidats'
                          '</span><span class="comptes">', bloc)
        self.assertIn("<b>2</b> candidats", sans)

    def test_la_question_mene_a_la_vue_sujet_de_la_carte(self):
        page = PC.pages(jeu_repondu(["C", "C", "A"]))["/themes/sante/hopital"]
        premier = page.split('<article id="m-c0-0"')[1].split("</article>")[0]
        self.assertIn('<p class="rep-r"><a href="/#carte?sujet=hopital&amp;affichage=sujet&amp;proposition=m-c0-0" '
                      'title="Qui répond quoi, sur la carte">Ouvrir ou fermer des lits ?</a>', premier)
        # deux questions : chaque lien dit laquelle, pour que la carte defile jusqu'a elle
        export = jeu_repondu([None, None, None])
        export["sous_themes"][0]["q"] = [QUESTION, {**QUESTION, "cle": "g", "question": "Qui paie ?"}]
        for row, code in zip(export["proposals"], (["X", "B"], ["A", "B"], ["C", "A"])):
            row["rp"] = code
        premier = PC.pages(export)["/themes/sante/hopital"].split('<article id="m-c0-0"')[1].split("</article>")[0]
        self.assertIn('proposition=m-c0-0&amp;question=g" title="Qui répond quoi, sur la carte">Qui paie ?</a>', premier)
        self.assertNotIn("question=f", premier)

    def test_pas_encore_lue_n_est_pas_sans_reponse(self):
        page = PC.pages(jeu_repondu(["X", None, "A"]))["/themes/sante/hopital"]
        article = lambda uid: page.split(f'<article id="{uid}"')[1].split("</article>")[0]
        self.assertIn("Ne touche pas à la question du sujet : la proposition porte sur un autre aspect.", article("m-c0-0"))
        self.assertNotIn("Ne touche pas", article("m-c1-0"))
        self.assertNotIn('class="rep"', article("m-c1-0"))

    def test_sans_question_la_page_n_annonce_aucune_reponse(self):
        export = jeu_repondu(["C", "A", "B"])
        del export["sous_themes"][0]["q"]
        page = PC.pages(export)["/themes/sante/hopital"]
        self.assertNotIn("même catégorie", page)
        self.assertNotIn('class="rep', page.split("<main>")[1])

    def test_reponses_posees_sur_l_export_si_le_texte_n_a_pas_change(self):
        with tempfile.TemporaryDirectory() as dossier:
            d, export = Path(dossier), jeu_repondu([None, None, None])
            export["sous_themes"][0].pop("q")
            lu = R.Lu({"hopital": [QUESTION]}, {}, {}, {}, {})
            lues = {row["id"]: {**R.signature(row, lu), "codes": ["A"]} for row in export["proposals"]}
            lues["m-c1-0"]["texte"] = "ancien"
            (d / R.QUESTIONS).write_text(json.dumps({"questions": {"hopital": [QUESTION]}}), encoding="utf-8")
            corr = R.correction_de(export["proposals"][2], lu, ["N"], "Non établi")
            (d / R.REPONSES).write_text(json.dumps({"reponses": lues, "corrections": {"m-c2-0": corr}}), encoding="utf-8")
            self.assertEqual(R.completer_export(export, d), 2)
            self.assertEqual([row.get("rp") for row in export["proposals"]], [["A"], None, ["N"]])
            self.assertEqual(export["sous_themes"][0]["q"], [QUESTION])
            (d / R.REPONSES).unlink()
            self.assertEqual(R.completer_export(export, d), 0)
            self.assertNotIn("q", export["sous_themes"][0])
            self.assertTrue(all("rp" not in row for row in export["proposals"]))


if __name__ == "__main__":
    unittest.main()
