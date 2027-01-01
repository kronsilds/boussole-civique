"""Version intermediaire de Q3 : gratuit, sans donnees locales ni reseau."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import q3_intermediaire_2027 as QI  # noqa: E402
import questionnaire_2027 as Q1  # noqa: E402

RIEN = dict.fromkeys(Q1.CLASSES_REVENU, "non_concernee")
PAGE = Path(__file__).resolve().parents[1] / "web"


def lu(**k):
    return {**RIEN, **k}


class Croiser(unittest.TestCase):
    def test_accord_et_moyenne(self):
        v = QI.croiser(lu(rev_modestes="gagne_fortement"), lu(rev_modestes="gagne"))
        self.assertEqual(v, {"revenu_effet": 75, "revenu_redistrib": -100, "revenu_position": -100})

    def test_un_seul_lecteur_ou_sens_contraires(self):
        self.assertIsNone(QI.croiser(lu(rev_modestes="gagne"), RIEN))
        self.assertIsNone(QI.croiser(RIEN, dict.fromkeys(Q1.CLASSES_REVENU)))
        v = QI.croiser(lu(rev_modestes="gagne"), lu(rev_modestes="perd"))
        self.assertEqual((v["revenu_effet"], v["revenu_redistrib"], v["revenu_position"]), (None, None, -100))
        v = QI.croiser(lu(rev_modestes="gagne"), lu(rev_tres_aises="gagne"))   # meme effet, menages differents
        self.assertEqual((v["revenu_effet"], v["revenu_redistrib"], v["revenu_position"]), (50, None, None))

    def test_regle_hors_economie(self):
        r = {"levier": "obligation_ou_interdiction", "taille_professionnels": "filiere", "eco_marche": None}
        self.assertTrue(QI.regle_hors_eco(r))
        self.assertFalse(QI.regle_hors_eco({**r, "eco_marche": "inchange"}))          # condition ouverte : la grille a juge
        self.assertFalse(QI.regle_hors_eco({**r, "taille_professionnels": None}))
        self.assertFalse(QI.regle_hors_eco({**r, "levier": "depense_ou_service"}))


class Export(unittest.TestCase):
    def setUp(self):
        r = {"levier": "obligation_ou_interdiction", "taille_professionnels": "filiere"}
        an = {"methode": "q3-v1", "campagne": "c", "date": "d", "reponses": r}
        self.base = {"mesures": [{"uid": u, "versions": [{}], "annotation": copy.deepcopy(an)} for u in "abc"]}
        self.export = {"meta": {"formules_q2": {"revenus": False, "x": 1}}, "proposals": [{"id": u, "title": u, "v": {"eco": None, "soc": 3, "revenu_effet": None}} for u in "abc"]}
        self.export["proposals"][2]["badge"] = "en_revision"
        v = {"revenu_effet": 50, "revenu_redistrib": -50, "revenu_position": None}
        lu_ = [1, "q3-v1", "c", "d"]
        self.extrait = {"revenus": {"a": {"lu": lu_, "v": v}, "b": {"lu": [2, "q3-v1", "c", "d"], "v": v}, "c": {"lu": lu_, "v": v}}, "hors_eco": {"max": 6.3}}

    def test_seuls_les_champs_prevus_changent(self):
        avant = copy.deepcopy(self.export)
        n = QI.poser(self.export, self.base, self.extrait)
        a, b, c = self.export["proposals"]
        self.assertEqual((a["v"]["revenu_effet"], a["v"]["income_direction"], a["v"]["soc"], a["he"]), (50, 50, 3, 1))
        self.assertIsNone(b["v"]["revenu_effet"])                       # texte change depuis l'extrait
        self.assertEqual(c, avant["proposals"][2])                      # ligne d'une ancienne version
        self.assertEqual((n["perimes"], n["regles_hors_eco"]), (1, 2))
        self.assertEqual(self.export["meta"]["q3_intermediaire"], {"hors_eco": {"max": 6.3, "n": 2}})
        self.assertEqual(QI.verifier(avant, self.export), [])
        self.export["proposals"][0]["v"]["soc"] = 4
        self.assertEqual(QI.verifier(avant, self.export), ["a"])

    def test_axes_ecartes_par_le_controle(self):
        x = QI.retenir(self.extrait, {"revenu_position": False, "revenu_effet": True, "revenu_redistrib": False})
        QI.poser(self.export, self.base, x)
        v = self.export["proposals"][0]["v"]
        self.assertEqual((v["revenu_effet"], v["revenu_redistrib"]), (50, None))
        x = QI.retenir(self.extrait, dict.fromkeys(("revenu_position", "revenu_effet", "revenu_redistrib"), False))
        e = {"meta": {"formules_q2": {"revenus": False}}, "proposals": []}
        QI.poser(e, self.base, x)
        self.assertEqual((x["revenus"], e["meta"]["formules_q2"]["revenus"]), ({}, False))

    def test_sans_extrait_rien_ne_change(self):
        avant = copy.deepcopy(self.export)
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(QI.completer_export(self.export, self.base, Path(d)))
            self.assertEqual(self.export, avant)
            (Path(d) / QI.NOM).write_text(json.dumps(self.extrait), encoding="utf-8")
            self.assertTrue(QI.completer_export(self.export, self.base, Path(d)))
            self.assertEqual(self.export["meta"]["formules_q2"], {"revenus": "deux_lecteurs", "x": 1})


class Controle(unittest.TestCase):
    CLE = [{"strate": k, "uid": "u", "effet": 50 if k == "deux" else None, "redistrib": -50 if k == "deux" else None} for k, n in QI.QUOTAS.items() for _ in range(n)]

    def decider(self, *reps):
        return QI.decider(self.CLE, dict(enumerate([r for r, n in reps for _ in range(n)], 1)))["decision"]

    def test_regle(self):
        tous = {"revenu_position": True, "revenu_effet": True, "revenu_redistrib": True}
        self.assertEqual(self.decider(("ogm", 20), ("n", 8), ("n", 12)), tous)
        self.assertEqual(self.decider(("ogm", 19), ("?", 9), ("n", 12)), dict.fromkeys(tous, False))
        self.assertEqual(self.decider(("ogm", 28), ("n", 6), ("ogm", 3), ("n", 3)), dict.fromkeys(tous, False))
        self.assertEqual(self.decider(("ogm", 25), ("oga", 3), ("n", 12)), {**tous, "revenu_redistrib": False})
        self.assertEqual(self.decider(("ogm", 25), ("opa", 3), ("n", 12)), {**tous, "revenu_effet": False})   # aises qui perdent : vers les modestes aussi
        self.assertEqual(QI.decider(self.CLE, {1: "n"})["manque"], list(range(2, 41)))

    def test_lecture_des_reponses(self):
        self.assertEqual(QI.lire_reponses("Contrôle revenus : 1:ogm 2:n 3:? 4:og_ 5:odt\nCommentaires\nCas 4 : 4:n"), {1: "ogm", 2: "n", 3: "?", 5: "odt"})

    def test_pages(self):
        page = (PAGE / "controle_revenus_2027.html").read_text(encoding="utf-8")
        self.assertEqual(page.count("__DATA__"), 1)
        self.assertNotIn("Société", page)
        html, js = (PAGE / "constellation_2027.html").read_text(encoding="utf-8"), (PAGE / "constellation" / "donnees.js").read_text(encoding="utf-8")
        self.assertEqual((html.count('data-revenus="sans"'), html.count('data-revenus="deux" hidden')), (2, 2))
        self.assertIn('revenus === "deux_lecteurs"', js)
        self.assertIn('id="methodeHorsEco" hidden', html)


if __name__ == "__main__":
    unittest.main()
