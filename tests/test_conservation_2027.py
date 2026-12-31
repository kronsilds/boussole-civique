"""Une phrase qui n'est plus citée nulle part doit se voir. Aucun appel."""
import json
import tempfile
import unittest
from pathlib import Path

import conservation_2027 as CO


def export(*lignes):
    return {"proposals": [{"id": f"m-{c}-{i}", "c": c, "title": f"T{i}", "quote": q} for i, c, q in lignes]}


class ConservationTests(unittest.TestCase):
    AVANT = export((1, "a", "Créer un service public du logement ; bloquer tous les loyers pendant cinq ans."), (2, "a", "Oui au vélo"))

    def uids(self, apres, textes=None):
        return {r["uid"]: r["manque"] for r in CO.pertes(self.AVANT, apres, textes)}

    def test_rien_de_perdu(self):
        self.assertEqual(self.uids(self.AVANT), {})
        # la phrase coupée en deux fiches, l'une avec d'autres signes, reste entière
        self.assertEqual(self.uids(export((1, "a", "créer un service public du logement"), (3, "a", "Bloquer tous les loyers pendant cinq ans"), (2, "a", "Oui au vélo !"))), {})

    def test_un_morceau_perdu(self):
        self.assertEqual(self.uids(export((1, "a", "Créer un service public du logement"), (2, "a", "Oui au vélo"))), {"m-a-1": ["bloquer tous les loyers pendant cinq ans"]})

    def test_un_autre_candidat_ne_compte_pas(self):
        self.assertIn("m-a-2", self.uids(export((1, "a", self.AVANT["proposals"][0]["quote"]), (2, "b", "Oui au vélo"))))

    def test_un_mot_plus_long_n_est_pas_la_phrase(self):
        self.assertIn("m-a-2", self.uids(export((1, "a", self.AVANT["proposals"][0]["quote"]), (2, "a", "Oui au vélodrome"))))

    def test_citation_entiere_dans_les_documents_du_bon_candidat(self):
        with tempfile.TemporaryDirectory() as dossier:
            d = Path(dossier)
            (d / "a.json").write_text(json.dumps({"text": "Oui au vélo. Créer un service public."}), encoding="utf-8")
            (d / "manifest.json").write_text(json.dumps({"documents": [{"bindings": [{"candidate_id": "a"}], "text_path": "a.json"}]}), encoding="utf-8")
            e = export((1, "a", "OUI, au vélo !"), (2, "a", "Créer un service public du logement"),
                       (3, "b", "Oui au vélo"), (4, "a", ""), (5, "a", "Oui au vélo"))
            for r in e["proposals"][:4]:
                r["badge"] = "non_reprise"
            CO.signaler_citations(e, d)
            self.assertEqual([r.get("citation_presente") for r in e["proposals"]], [True, False, None, None, None])

    def test_retiree_du_programme(self):
        d = Path(tempfile.mkdtemp())
        (d / "texts").mkdir()
        (d / "texts" / "x.json").write_text(json.dumps({"segments": [{"text": "Bloquer tous les loyers"}, {"text": "pendant cinq ans."}]}), encoding="utf-8")
        (d / "manifest.json").write_text(json.dumps({"documents": {"x": {"id": "x", "bindings": [{"candidate_id": "a"}], "text_path": "texts\\x.json"}}}), encoding="utf-8")
        x = {r["uid"]: r["present"] for r in CO.pertes(self.AVANT, export(), CO.programmes(d, {"a"}))}
        self.assertEqual(x, {"m-a-1": ["bloquer tous les loyers pendant cinq ans"], "m-a-2": []})


if __name__ == "__main__":
    unittest.main()
