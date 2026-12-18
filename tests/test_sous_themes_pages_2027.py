"""Classement applique a l'export et pages /themes/<theme>/<sous-theme> (aucun appel)."""
import json
import tempfile
import unittest
from pathlib import Path

import pages_candidats_2027 as PC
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
        export, base = jeu(candidats=2, chacun=10)
        self.appliquer(export, base)
        self.assertNotIn("/themes/sante/hopital", PC.pages(export))
        self.assertNotIn("Sujet :", PC.pages(export)["/themes/sante"])


if __name__ == "__main__":
    unittest.main()
