"""Liste des sous-themes (donnees/sous_themes_2027.json) : coherence avec les themes, identifiants uniques, libelles de sujet."""
import json
import re
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
POSITION = re.compile(r"^(interdiction|suppression|abrogation|abolition|hausse|baisse|r[ée]tablissement|sortie|fin (?!de vie))", re.I)


class SousThemes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.liste = json.loads((RACINE / "donnees/sous_themes_2027.json").read_text(encoding="utf-8"))
        cls.themes = {t["id"] for t in json.loads((RACINE / "donnees/themes_2027.json").read_text(encoding="utf-8"))["themes"]}

    def test_identifiants_uniques_et_formes(self):
        ids = [s["id"] for s in self.liste["sous_themes"]]
        self.assertEqual(len(ids), len(set(ids)))
        for i in ids:
            self.assertRegex(i, r"^[a-z0-9]+(-[a-z0-9]+)*$")

    def test_chaque_sous_theme_depend_d_un_theme_connu(self):
        for s in self.liste["sous_themes"]:
            self.assertIn(s["theme"], self.themes, s["id"])

    def test_un_libelle_dit_un_sujet_pas_une_position(self):
        for s in self.liste["sous_themes"]:
            self.assertTrue(s["label"].strip(), s["id"])
            self.assertIsNone(POSITION.search(s["label"]), s["label"])

    def test_seuils_de_publication_declares(self):
        regles = self.liste["regles"]
        self.assertGreaterEqual(regles["page_candidats_min"], 3)
        self.assertGreaterEqual(regles["page_propositions_min"], 15)


if __name__ == "__main__":
    unittest.main()
