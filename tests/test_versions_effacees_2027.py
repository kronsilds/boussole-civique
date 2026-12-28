import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path

import base_2027 as B
import versions_effacees_2027 as V


def version(n, date, titre, citation, nature=None):
    return {"n": n, "date": date, "title": titre, "description": titre + ".", "nature": nature,
            "sources": [{"document_id": "d", "quote": citation}]}


def mesure(uid, *versions, statut="active", cand="roussel"):
    return {"uid": uid, "candidate_id": cand, "statut": statut, "versions": list(versions)}


AVANT, JOUR = "2026-12-01T00:00:00+00:00", "2026-12-25T01:05:20+00:00"
BASE = {"mesures": [
    mesure("m-1", version(1, AVANT, "Les deux", "geler les loyers et rénover les logements"),          # perdue
           version(2, JOUR, "Loyers", "geler les loyers", "modifiee"), version(3, JOUR, "Logements", "rénover les logements", "modifiee")),
    mesure("m-2", version(1, JOUR, "Écoles", "ouvrir des écoles"), version(2, JOUR, "Crèches", "ouvrir des crèches", "modifiee")),
    mesure("m-3", version(1, AVANT, "Écoles", "nous allons ouvrir des écoles partout")),                  # l'affiche encore
    mesure("m-4", version(1, JOUR, "Trains", "relancer les trains de nuit"),                             # precision
           version(2, JOUR, "Trains de nuit", "dix lignes de nuit en cinq ans", "precisee")),
    mesure("m-5", version(1, AVANT, "Eau", "protéger l'eau"), version(2, JOUR, "Rivières", "protéger les rivières", "modifiee")),  # une seule
    mesure("m-6", version(1, JOUR, "Santé", "ouvrir des lits"), version(2, JOUR, "Santé", "Ouvrir des lits d'hôpital", "modifiee")),   # meme phrase
    mesure("m-7", version(1, JOUR, "Mer", "aider la pêche"), version(2, JOUR, "Ports", "agrandir les ports", "modifiee"), statut="remplacee"),
    mesure("m-8", version(1, AVANT, "Loyers", "geler les loyers"), cand="ruffin"),                       # autre candidat : ne compte pas
]}


class VersionsEffaceesTests(unittest.TestCase):
    def test_groupes(self):
        avant = copy.deepcopy(BASE)
        cas = V.effacees(BASE)
        self.assertEqual([(x["uid"], x["version"], x["groupe"], x["ailleurs"]) for x in cas],
                         [("m-1", 2, "absente", []), ("m-2", 1, "ailleurs", ["m-3"]), ("m-4", 1, "precision", [])])
        self.assertEqual(BASE, avant)
        court, complet = V.rapport(cas), V.rapport(cas, toutes=True)
        self.assertIn("m-1", court)
        self.assertNotIn("m-2", court)
        self.assertTrue(all(u in complet for u in ("m-1", "m-2", "m-4")))
        self.assertIn("0 textes", V.rapport([]))

    def test_commande_en_lecture_seule(self):
        with tempfile.TemporaryDirectory() as racine:
            fichier = Path(racine) / "donnees" / "base_2027.json"
            B.ecrire_json(fichier, BASE)
            octets, sortie = fichier.read_bytes(), io.StringIO()
            with contextlib.redirect_stdout(sortie):
                self.assertEqual(V.main(["--racine", racine, "--json"]), 0)
            self.assertEqual(len(json.loads(sortie.getvalue())), 3)
            self.assertEqual((fichier.read_bytes(), [p.name for p in Path(racine).rglob("*") if p.is_file()]), (octets, ["base_2027.json"]))
        with tempfile.TemporaryDirectory() as vide, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(V.main(["--racine", vide]), 2)


if __name__ == "__main__":
    unittest.main()
