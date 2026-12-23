import unittest

import essai_blocs_2027 as EB
import questionnaire_q2_2027 as Q2


def lecture(cond: float, **reponses):
    """Lecture simulee : condition de l'economie et reponses brutes (choice, confiance 0,9)."""
    brut = {q: {"type": "choice", "choice": v, "confidence": .9} for q, v in reponses.items()}
    return {"conditions": {c: cond for c in Q2.CONDITIONS}, "brut": brut}


GAUCHE = {"eco_depense": "augmente", "eco_marche": "encadre", "eco_transfert": "vers_modestes_ou_salaries"}
NEUTRE = {"eco_depense": "inchange", "eco_marche": "inchange", "eco_transfert": "neutre"}


class RegleOuverture(unittest.TestCase):
    def test_gate_ferme_un_bloc_sous_le_seuil(self):
        self.assertIsNone(EB.signe_lecture("eco", lecture(.2, **GAUCHE), "gate"))
        self.assertEqual(EB.signe_lecture("eco", lecture(.8, **GAUCHE), "gate"), -1)

    def test_libre_ignore_la_condition(self):
        self.assertEqual(EB.signe_lecture("eco", lecture(.2, **GAUCHE), "libre"), -1)

    def test_mixte_rouvre_seulement_une_reponse_forte_non_neutre(self):
        self.assertEqual(EB.signe_lecture("eco", lecture(.2, **GAUCHE), "mixte"), -1)
        self.assertIsNone(EB.signe_lecture("eco", lecture(.2, **NEUTRE), "mixte"))

    def test_humain_sans_bloc_ouvert_n_a_pas_de_note(self):
        self.assertIsNone(EB.signe_humain("eco", {"blocs": ["a_soc"], **GAUCHE}))
        self.assertEqual(EB.signe_humain("eco", {"blocs": ["a_eco"], **GAUCHE}), -1)

    def test_analyse_compte_les_categories(self):
        humains = {"u": {"blocs": ["a_eco"], **GAUCHE}}
        lectures = {"u": {"l1": lecture(.8, **GAUCHE), "l2": lecture(.2, **GAUCHE)}}
        res = EB.analyser(humains, lectures)
        self.assertEqual(res["fiches"], 1)
        self.assertEqual(res["axes"]["eco"]["regles"]["gate"], {"meme_signe": 1, "note_manquante": 1})
        self.assertEqual(res["axes"]["eco"]["regles"]["libre"], {"meme_signe": 2})
        self.assertEqual(res["ouverture"]["a_eco"], {"11": 1})


if __name__ == "__main__":
    unittest.main()
