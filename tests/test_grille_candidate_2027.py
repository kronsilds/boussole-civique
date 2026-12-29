"""Grille candidate et audit du contexte : gratuits, sans donnees locales ni reseau."""
import json
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audit_contexte_2027 as A  # noqa: E402
import essai_q2_2027 as E  # noqa: E402
import grille_candidate_2027 as G  # noqa: E402
import questionnaire_q2_2027 as Q2  # noqa: E402


class Grille(unittest.TestCase):
    def test_coherente_et_sans_effet_sur_q3(self):
        avant = json.dumps([E.questions_decision(), E.REGLES], ensure_ascii=False)
        self.assertEqual(G.controler(), [])
        self.assertEqual(json.dumps([E.questions_decision(), E.REGLES], ensure_ascii=False), avant)
        self.assertNotEqual(json.dumps(G.questions_decision(), ensure_ascii=False), json.dumps(E.questions_decision(), ensure_ascii=False))

    def test_les_textes_ecrits_sont_ceux_du_module(self):
        f = json.loads((Path(G.__file__).parent / G.DOSSIER / "textes.json").read_text(encoding="utf-8"))
        self.assertEqual((f["empreinte"], f["questions"]), (G.empreinte(), G.questions_decision()))

    def test_une_retouche_de_q3_ne_passe_pas_inapercue(self):
        with self.assertRaises(ValueError):
            G._remplacer("autre texte", [("texte de Q3", "x")], "essai")

    def test_absences_de_position(self):
        r = {k: None for k in Q2.QUESTIONS} | {"degre": "notable", "levier": "obligation_ou_interdiction"}
        vide = r | {"soc_autorite": "inchange", "soc_libertes": "inchange", "soc_egalite": "non"}
        oppose = r | {"soc_autorite": "renforce", "soc_libertes": "etend", "soc_egalite": "non"}
        self.assertEqual((Q2.calculer(vide)[0]["soc"], G.calculer(vide)[0]["soc"], G.calculer(oppose)[0]["soc"]), (0, None, 0))
        nucleaire = r | {"env_sens": "neutre", "ecolo_voie": "nucleaire_reduire"}
        v = G.calculer(nucleaire)[0]
        self.assertEqual((v["ecolo"], v["ecolo_voie"]), (None, "nucleaire_reduire"))

    def test_double_compte(self):
        r = {"eco_depense": "augmente", "eco_transfert": "vers_modestes_ou_salaries", "eco_destination": "prelevement"}
        self.assertEqual(G.double_compte(r), "prélèvement")
        self.assertEqual(G.double_compte(r | {"eco_transfert": "vers_aises_ou_entreprises"}), "sens contraires")
        self.assertIsNone(G.double_compte(r | {"eco_destination": "regalien"}))   # deja neutralisee par la regle de destination


class Audit(unittest.TestCase):
    def test_tirage_reproductible_et_proportionne(self):
        xs = [{"uid": str(i), "s": "a" if i % 4 else "b"} for i in range(400)]
        t = lambda g, l: [x["uid"] for x in A.systematique(l, 40, lambda x: (x["s"],), random.Random(g))]
        self.assertEqual(t(1, xs), t(1, xs[::-1]))
        self.assertEqual(len(set(t(1, xs))), 40)
        self.assertEqual(sum(int(u) % 4 == 0 for u in t(1, xs)), 10)

    def test_populations(self):
        vide = {a: None for a in Q2.AXES}
        self.assertEqual(A.population(vide, {}), "sans_bloc")
        self.assertEqual(A.population(vide, {"soc_egalite": "oui"}), "bloc_sans_position")
        self.assertEqual(A.population(vide | {"eco": 0}, {}), "un_axe")   # zero est une position
        self.assertEqual(A.population(vide | {"eco": 5, "soc": -3}, {}), "plusieurs_axes")

    def test_la_section_depasse_le_paragraphe(self):
        segs = [{"id": f"s{i}", "text": f"Paragraphe numero {i}."} for i in range(9)]
        s = A.section(segs, "s4", "Paragraphe numero 4.", 0)
        self.assertTrue("numero 0" in s and "numero 8" in s)
        self.assertEqual(A.section(segs, "absent", "x", 0), "")

    def test_comptes_par_population_sans_total(self):
        cle = [{"n": 1, "population": "un_axe", "uid": "a", "axes_q3": {"eco": -40}}, {"n": 2, "population": "un_axe", "uid": "b", "axes_q3": {"eco": 30}},
               {"n": 3, "population": "sans_bloc", "uid": "c", "axes_q3": {}}, {"n": 4, "population": "source_sans_fiche"}]
        rep = {"1": {"axes": {"eco": "-"}, "change": "oui", "axes2": {"eco": "-", "soc": "+"}, "lien": "condition", "raison": "x"},
               "2": {"axes": {"eco": "+"}, "change": "non"}, "3": {"axes": {"eco": "?"}, "change": "non"}, "4": {"mesure": "oui", "raison": "y"}}
        out, suite = A.comparer(cle, rep, {"un_axe": 100, "sans_bloc": 50, "source_sans_fiche": 20})
        self.assertEqual(out["un_axe"]["la section ajoute un axe"]["n"], 1)
        self.assertEqual(out["un_axe"]["axe manqué par Q3"]["n"], 1)
        self.assertEqual(out["sans_bloc"]["axe manqué par Q3"]["n"], 0)   # sujet touche sans cote clair : Q3 n'a rien manque
        self.assertEqual([x["n"] for x in suite], [1, 4])
        self.assertEqual(A.intervalle(6, 60), [4.7, 20.1])


if __name__ == "__main__":
    unittest.main()
