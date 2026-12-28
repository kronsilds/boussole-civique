"""Grille q3 (docs/notes/grille_q3_2027.md) : textes acceptes en A16, revenus separes, arbitre sans consigne contraire. Aucun reseau."""
import hashlib
import json
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

import arbitrage_q2_2027 as ARB
import base_2027 as B
import essai_q2_2027 as E
import questionnaire_2027 as Q1
import questionnaire_q2_2027 as Q2

# Empreintes des textes lus par les deux juges en A16, serie 2 (branche calibration-a16, textes_serie_2.json, « nouveau »).
TESTES = {"degre": "cca037f3751190670639eb14deae1651627257a198e6163eb71c05f8fdc86520", "eco_marche": "05f0bc306b2fa584007c10439b859873897a7d0866b409c46747aeee776edf32"}
REVENUS = ("income_direction", *Q1.AXES_REVENU, "statut_menages")


def au_hasard(rng):
    """Une lecture possible : chaque bloc ouvert ou ferme, puis une option au hasard."""
    ouvert = {c: rng.random() < .6 for c in Q2.CONDITIONS}
    return {k: rng.choice(list(q["options"])) if not q["condition"] or any(ouvert[c] for c in Q2.conditions_de(q)) else None
            for k, q in Q2.QUESTIONS.items()}


class TextesTests(unittest.TestCase):
    def test_textes_exactement_ceux_qui_ont_ete_testes(self):
        questions = E.questions_decision()
        for k, attendue in TESTES.items():
            texte = json.dumps([questions[k]["instructions"], list(questions[k]["criteria"])], ensure_ascii=False)
            self.assertEqual(hashlib.sha256(texte.encode("utf-8")).hexdigest(), attendue, k)

    def test_methode_neuve_et_appels_pleins(self):
        self.assertEqual((E.METHODE, ARB.METHODE), ("q3-v1", "arbitrage-q3-v1"))
        self.assertEqual([len(x) for x in E.LOTS], [16, 16, 16])
        self.assertLessEqual({*Q1.CLASSES_REVENU, "statut_menages"}, set(E.LOTS[0]))   # les retirer changerait la lecture des autres

    def test_l_arbitre_n_a_plus_de_consigne_contraire_au_degre(self):
        self.assertIn("choisis le plus bas", Q2.QUESTIONS["degre"]["question"])
        self.assertNotIn("niveau le plus faible", ARB.CONSIGNE)
        self.assertIn("`degre` et les questions `rev_` décrivent ce que le texte prévoit", E.CONSIGNE)

    def test_etalons_a_valider(self):
        d = json.loads((RACINE / "donnees" / "etalons_q3_2027.json").read_text(encoding="utf-8"))
        vus = {k: set() for k in TESTES}
        for u, e in d["etalons"].items():
            for k, options in e["attendu"].items():
                self.assertLessEqual(set(options), set(Q2.QUESTIONS[k]["options"]), u)
                vus[k].update(options)
        self.assertEqual(vus, {k: set(Q2.QUESTIONS[k]["options"]) for k in TESTES})   # chaque reponse a au moins un exemple


class RevenusSeparesTests(unittest.TestCase):
    def setUp(self):
        self.lectures = [au_hasard(random.Random(i)) for i in range(400)]

    def test_les_huit_axes_ne_dependent_pas_des_revenus(self):
        lus = 0
        for r in self.lectures:
            sans, _ = Q2.calculer(r)
            with mock.patch.object(Q2, "REVENUS_RETENUS", True):
                avec, _ = Q2.calculer(r)
            self.assertEqual({k: v for k, v in sans.items() if k not in REVENUS}, {k: v for k, v in avec.items() if k not in REVENUS})
            self.assertEqual({sans[k] for k in REVENUS}, {None})
            lus += avec["revenu_effet"] is not None
        self.assertGreater(lus, 100)   # le tirage contient bien des effets sur les revenus

    def test_un_desaccord_sur_les_revenus_n_appelle_plus_l_arbitre(self):
        for r in self.lectures:
            autre = {**r, **{k: "perd" for k in Q1.CLASSES_REVENU}, "statut_menages": "tous"}
            self.assertEqual(Q2.motifs_arbitrage(r, autre), [])
            self.assertFalse(Q2.aide_sans_effet({**r, "droits_statut": "reserve_nationaux"}, "Réserver le logement social"))

    def test_l_export_le_dit_a_la_page(self):
        f = B.exporter({"mesures": [], "candidates": [], "themes": [], "meta": {}}, {}, {})["meta"]["formules_q2"]
        self.assertIs(f["revenus"], False)
        self.assertEqual(set(f["motifs_arbitrage"]), {"sens", "portee", "degre"})
        page = "".join((RACINE / "web" / "constellation" / x).read_text(encoding="utf-8") for x in ("donnees.js", "etat.js", "fiche.js"))
        self.assertIn("if (sansRevenus() && AXES_REVENU.includes(k)) continue;", page)
        self.assertNotIn("Statu quo", page)   # une reforme peu detaillee n'est pas un maintien


if __name__ == "__main__":
    unittest.main()
