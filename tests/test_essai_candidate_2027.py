"""Essai de la grille candidate : gratuit, sans donnees locales ni reseau."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arbitrage_q2_2027 as ARB  # noqa: E402
import essai_candidate_2027 as C  # noqa: E402
import essai_q2_2027 as E  # noqa: E402
import grille_candidate_2027 as G  # noqa: E402
import questionnaire_q2_2027 as Q2  # noqa: E402


def etat():
    return json.dumps([E.questions_decision(), E.REGLES, ARB.CONSIGNE, Q2.CONDITIONS, Q2.QUESTIONS], ensure_ascii=False)


class Textes(unittest.TestCase):
    def test_les_lecteurs_et_l_arbitre_recoivent_la_candidate_puis_tout_revient(self):
        avant, it, attendues = etat(), C.inventes()[0]["item"], G.questions_decision()
        demande = lambda: E.methode_decision("score").requetes("ci/jev-1.16.0", it)  # noqa: E731
        q3 = demande()
        with C.grille("candidate"):
            cand = demande()
            self.assertEqual({k: v for x in cand for k, v in x["questions"].items()}, attendues)   # rappel du nucleaire compris
            self.assertTrue(all(G.REGLE_COMMUNE.strip() in json.dumps(x, ensure_ascii=False) for x in cand))
            self.assertIn(G.REGLE_COMMUNE.strip(), ARB.CONSIGNE)
        self.assertEqual((etat(), demande()), (avant, q3))
        with C.grille("q3"):
            self.assertEqual(demande(), q3)
        with self.assertRaises(RuntimeError), C.grille("candidate"):
            raise RuntimeError
        self.assertEqual(etat(), avant)

    def test_un_cas_invente_ne_montre_pas_la_reponse_attendue(self):
        for f, x in zip(C.inventes(), G.cas(), strict=True):
            self.assertEqual(set(f["item"]), {"id", "title", "description"})
            self.assertNotIn(x["id"], json.dumps(f["item"]))

    def test_choix_g(self):
        c = G.textes()[0]["a_eco"]
        self.assertIn("imposées aux entreprises", c["oui"])
        self.assertNotIn("une norme ou une interdiction qui protège l'environnement", c["non"])
        r = {"levier": "obligation_ou_interdiction", "taille_professionnels": "filiere"}
        self.assertTrue(C.regle_professionnels(r, None))
        self.assertFalse(C.regle_professionnels(r, 0) or C.regle_professionnels(r | {"taille_professionnels": None}, None))


class Bilan(unittest.TestCase):
    def cle(self, inventes=(50, 30)):
        h = [{"uid": "a", "lot": "hasard", "axe": "eco", "q3": 0, "candidate": -1}] * 4
        g = [{"uid": "b", "lot": "regles", "axe": "eco", "q3": 0, "candidate": -1}] * 2
        return {"changements": {"hasard": 9, "regles": 5}, "inventes": {"cas": 57, "candidate": inventes[0], "q3": inventes[1]}, "cas": h + g}

    def test_candidate_retenue_seulement_si_elle_fait_mieux(self):
        b = C.bilan(self.cle(), "Contrôle grille : 1:- 2:- 3:- 4:0 5:- 6:-\nCommentaires\nCas 1 : 2:+")
        self.assertEqual((b["lots"]["hasard"]["candidate"], b["lots"]["hasard"]["q3"]), (3, 1))
        self.assertEqual(b["decision"], {"grille": "retenue", "choix_G": "retenu", "axes_a_reecrire": "aucun"})
        self.assertEqual(C.bilan(self.cle((40, 30)), "1:- 2:- 3:- 4:0 5:- 6:-")["decision"]["grille"], "q3 reste")       # cas inventes mal lus
        b = C.bilan(self.cle(), "1:0 2:0 3:0 4:- 5:0 6:?")
        self.assertEqual(b["decision"], {"grille": "q3 reste", "choix_G": "retiré", "axes_a_reecrire": "eco"})
        self.assertEqual(b["lots"]["regles"]["incertains"], 1)
        b = C.bilan(self.cle(), "1:- 2:- 3:- 4:+ 5:- 6:-")
        self.assertEqual((b["lots"]["hasard"]["opposes_candidate"], b["decision"]["grille"]), (1, "q3 reste"))         # un sens oppose de plus
        self.assertEqual(C.bilan(self.cle(), "1:-")["manque"], [2, 3, 4, 5, 6])


if __name__ == "__main__":
    unittest.main()
