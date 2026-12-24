"""Rôles des propositions et catégorie du sujet dans l'export (aucun appel)."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import base_2027 as B
import controle_2027 as C
import reponses_sujets_2027 as R
import roles_2027 as RO
import sous_themes_2027 as S


class Roles(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.d = Path(dossier.name)
        # a : référence ; b : reprise de a ; c : incluse dans a ; d : sans mesure ; e : pas encore classée
        self.base = {"mesures": [{"uid": u, "statut": "active", "candidate_id": "x", "theme_id": "ancien",
                                  "versions": [{"n": 1, "title": f"Mesure {u}", "description": f"Texte {u}", "sources": []}]}
                                 for u in "abcde"]}
        self.export = {"meta": {}, "proposals": [{"id": u, "c": "x", "t": "ancien", "title": u, "v": {"eco": 10}} for u in "abcde"]}
        self.ecrire("sous_themes_2027.json", {"regles": {"page_candidats_min": 1, "page_propositions_min": 2},
                                              "sous_themes": [{"id": "hopital", "theme": "sante", "label": "Hôpital"}]})
        self.ecrire("classement_sous_themes_2027.json", {u: ["hopital" if u != "d" else None, self.marque(u)] for u in "abcd"})

    def ecrire(self, nom, contenu):
        (self.d / nom).write_text(json.dumps(contenu), encoding="utf-8")

    def mesure(self, u):
        return next(m for m in self.base["mesures"] if m["uid"] == u)

    def marque(self, u):
        return S.empreinte_texte(self.mesure(u))

    def activer(self, **autres):
        roles = {"b": ("reprise", ["a"]), "c": ("incluse", ["a"]), "d": ("sans_mesure", []), **autres}
        self.ecrire(RO.FICHIER, {"format": 1, "roles": {
            u: {"role": r, "vers": vers, "textes": {x: self.marque(x) for x in (u, *vers)}} for u, (r, vers) in roles.items()}})

    def passer(self):
        if RO.poser_roles(self.export, self.base, self.d):
            S.completer_export(self.export, self.base, self.d)
            RO.poser_categories(self.export)
        return {r["id"]: r for r in self.export["proposals"]}

    def test_journal_et_sources_ne_comptent_que_ce_qui_pese(self):
        self.activer()
        for m in self.base["mesures"]:
            m["ajoutee_le"] = "2026-12-01"
            m["versions"][0].update(date="2026-12-01", sources=[{"document_id": "doc"}])
        self.export["sources"] = [{"id": "doc", "c": "x", "n": 5}]
        RO.poser_roles(self.export, self.base, self.d)
        S.completer_export(self.export, self.base, self.d)
        RO.poser_categories(self.export, self.base)
        self.assertEqual(self.export["sources"][0]["n"], 1)
        self.assertEqual(self.export["journal"]["ouverture"]["propositions"], 1)

    def test_sans_fichier_l_export_ne_change_pas(self):
        avant = copy.deepcopy(self.export)
        self.passer()
        self.assertEqual(self.export, avant)
        self.assertEqual(C.roles(self.base, self.d), [])

    def test_roles_et_categorie(self):
        self.activer()
        rows = self.passer()
        self.assertEqual({u: r.get("ro") for u, r in rows.items()},
                         {"a": None, "b": "reprise", "c": "incluse", "d": "sans_mesure", "e": "a_classer"})
        self.assertEqual((rows["b"]["rv"], rows["b"]["t"]), ("a", "sante"))
        self.assertIsNone(rows["e"]["t"])  # l'ancien thème ne sert pas de repli
        self.assertEqual(self.export["meta"]["roles"], {"a_classer": 1, "compte": 1, "incluse": 1, "reprise": 1, "sans_mesure": 1})
        self.assertFalse(self.export["sous_themes"][0]["page"])  # une seule proposition pèse, sur les deux demandées
        self.assertEqual(self.mesure("a")["theme_id"], "ancien")

    def test_texte_change_la_decision_attend_une_relecture(self):
        self.activer()
        self.mesure("a")["versions"].append({"n": 2, "title": "Autre", "description": "Autre", "sources": []})
        self.assertNotIn(self.passer()["b"].get("ro"), RO.ROLES)
        self.assertEqual([x["uids"] for x in C.roles(self.base, self.d)], [["b"], ["c"]])

    def test_reference_absente_la_reprise_pese_de_nouveau(self):
        self.activer()
        self.export["proposals"] = self.export["proposals"][1:]
        self.assertNotIn("ro", self.passer()["b"])
        self.mesure("a")["statut"] = "rejetee"
        self.assertIn("absente", C.roles(self.base, self.d)[0]["detail"])

    def test_chaine_permise_boucle_refusee(self):
        self.activer(c=("incluse", ["e"]), b=("reprise", ["c"]))
        RO.charger(self.d)
        self.activer(a=("incluse", ["b"]))
        with self.assertRaises(ValueError):
            RO.charger(self.d)

    def test_role_d_un_export_precedent_efface(self):
        self.export["proposals"][0].update(ro="reprise", rv="b")
        self.assertNotIn("ro", self.passer()["a"])

    def test_etoiles_sans_les_reprises(self):
        avant = {"a": {"id": "a", "c": "x", "t": "sante", "v": {"eco": 0}}, "b": {"id": "b", "c": "x", "t": "sante", "v": {"eco": 0}}}
        apres = copy.deepcopy(avant)
        apres["b"].update(ro="reprise", v={"eco": 100})
        self.assertEqual(B.nouveautes(avant, {"proposals": list(apres.values())})["etoiles_deplacees"], [])

    def test_reponses_non_payees_pour_une_reprise(self):
        qs = [{"cle": "f", "question": "?", "options": {"A": "Oui", "B": "Non"}, "camps": [["A"], ["B"]]}]
        lu = R.Lu({"hopital": qs}, {}, {}, {}, {})
        export = {"proposals": [{"id": "a", "st": "hopital", "title": "a"}, {"id": "b", "st": "hopital", "title": "b", "ro": "reprise"}]}
        self.assertEqual([r["id"] for r in R.a_lire(export, lu)], ["a"])


class Appliquer(unittest.TestCase):
    def test_un_cache_perime_n_efface_pas_le_classement(self):
        with tempfile.TemporaryDirectory() as dossier:
            racine = Path(dossier)
            (racine / "donnees").mkdir()
            m = {"uid": "a", "statut": "active", "theme_id": "sante", "historique": {"corpus_id": "x"},
                 "versions": [{"title": "T", "description": "D"}]}
            B.ecrire_json(racine / "donnees/base_2027.json", {"candidates": [], "mesures": [m]})
            B.ecrire_json(racine / "donnees/sous_themes_2027.json", {"sous_themes": [{"id": "h", "theme": "sante", "label": "H"}]})
            fichier = S.fichier_classement(racine)
            B.ecrire_json(fichier, {"a": ["h", S.empreinte_texte(m)]})
            avant = fichier.read_bytes()
            with mock.patch.object(S.M, "choisir", side_effect=["modele", "low"]), self.assertRaisesRegex(ValueError, "Refus"):
                S.main(["--racine", dossier, "--appliquer"])
            self.assertEqual(fichier.read_bytes(), avant)


if __name__ == "__main__":
    unittest.main()
