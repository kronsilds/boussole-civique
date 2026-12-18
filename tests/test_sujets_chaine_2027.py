"""Sous-themes et reponses aux questions dans la chaine : seules les nouveautes, sous plafond, a l'aveugle (aucun appel)."""
import contextlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import base_2027 as B
import boussole_2027 as BO
import reponses_sujets_2027 as R
import sous_themes_2027 as S

QUESTIONS = {"hopital": [{"cle": "a", "question": "Ouvrir ou fermer des lits ?", "options": {"A": "Fermer", "B": "Ouvrir"},
                          "camps": [["A"], ["B"]]}]}


def mesure(uid, titre, motifs=()):
    return {"uid": uid, "candidate_id": "roussel", "theme_id": "sante", "statut": "active", "file": [{"motif": m} for m in motifs],
            "versions": [{"title": titre, "description": "d"}], "historique": {"corpus_id": "corpus-" + uid}}


def reponse(contenu, cout=0.0):
    return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(contenu)}}], "usage": {"cost": cout}}


class Sujets(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.racine = Path(dossier.name)
        self.donnees = self.racine / "donnees"
        self.donnees.mkdir()
        self.envoyes = []
        # le journal des appels s'ouvre dans logs/ du dossier courant ; aucun vrai .env ni aucune vraie cle
        contexte = contextlib.chdir(self.racine)
        contexte.__enter__()
        self.addCleanup(contexte.__exit__, None, None, None)
        env = mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": "cle-factice"})
        env.start()
        self.addCleanup(env.stop)

    def ecrire(self, nom, contenu):
        (self.donnees / nom).write_text(json.dumps(contenu), encoding="utf-8")

    def appel(self, requete, delai, **_):
        corps = json.loads(requete.data)
        texte = corps["messages"][0]["content"]
        envoye = json.loads(texte[texte.index('\n{"') + 1:])
        self.envoyes.append(texte)
        if "sous_themes" in envoye:
            return reponse({"classements": [{"id": x["id"], "sous_theme": "hopital", "confiance": 0.9} for x in envoye["propositions"]]})
        return reponse({"reponses": [{"id": x["id"], "a": "B"} for x in envoye["propositions"]]})

    def base(self, *mesures):
        return {"candidates": [{"id": "roussel", "name": "Fabien Roussel", "last_name": "Roussel"}], "mesures": list(mesures)}

    def test_classement_des_seules_nouveautes_sous_plafond(self):
        self.ecrire("sous_themes_2027.json", {"regles": {"page_candidats_min": 1, "page_propositions_min": 1},
                                              "sous_themes": [{"id": "hopital", "theme": "sante", "label": "Hôpital"}]})
        ancienne, neuve = mesure("m-roussel-0001", "Ancienne"), mesure("m-roussel-0002", "Rouvrir des lits, dit Roussel")
        doublon = mesure("m-roussel-0003", "Doublon possible", ["rapprochement_incertain"])
        self.ecrire("classement_sous_themes_2027.json", {ancienne["uid"]: ["hopital", S.empreinte_texte(ancienne)]})
        base = self.base(ancienne, neuve, doublon)
        stats = S.completer_classement(self.racine, base, 0.0, self.appel)
        self.assertEqual((stats["a_classer"], stats["appliquees"], self.envoyes), (1, 0, []))  # plan : aucun appel
        stats = S.completer_classement(self.racine, base, 1.0, self.appel)
        self.assertEqual((stats["classees"], stats["appliquees"], len(self.envoyes)), (1, 1, 1))
        self.assertNotIn("Roussel", self.envoyes[0])
        self.assertNotIn("m-roussel", self.envoyes[0])
        lus = B.lire_json(S.fichier_classement(self.racine))
        self.assertEqual(sorted(lus), [ancienne["uid"], neuve["uid"]])
        self.assertEqual(S.completer_classement(self.racine, base, 1.0, self.appel)["a_classer"], 0)
        neuve["versions"].append({"title": "Texte modifié", "description": "d"})
        self.assertEqual(S.completer_classement(self.racine, base, 0.0, self.appel)["a_classer"], 1)

    def export(self):
        rows = [{"id": f"m-roussel-{n}", "c": "roussel", "st": "hopital", "title": t, "quote": q}
                for n, t, q in ((1, "Fermer des lits", "Nous fermerons des lits"), (2, "Ouvrir des lits", "Roussel ouvrira des lits"))]
        return {"candidates": [{"id": "roussel", "name": "Fabien Roussel", "last_name": "Roussel"}], "proposals": rows,
                "sous_themes": [{"id": "hopital", "label": "Hôpital"}]}

    def test_reponses_des_seules_propositions_pas_encore_lues(self):
        export = self.export()
        self.ecrire(R.QUESTIONS, {"questions": QUESTIONS, "regles": {"hopital": "« Fermer » → a=A."}})
        self.ecrire(R.REPONSES, {"reponses": {"m-roussel-1": {"st": "hopital", "texte": R.empreinte_texte(export["proposals"][0]),
                                                              "codes": ["A"]}}})
        stats = R.completer_reponses(export, self.racine, 0.0, self.appel)
        self.assertEqual((stats["a_lire"], stats["lues"], self.envoyes), (1, 0, []))
        stats = R.completer_reponses(export, self.racine, 1.0, self.appel)
        self.assertEqual((stats["lues"], len(self.envoyes)), (1, 1))
        self.assertNotIn("Roussel", self.envoyes[0])
        self.assertNotIn("m-roussel", self.envoyes[0])
        self.assertIn("a=A", self.envoyes[0])  # la regle du sujet accompagne la question
        self.assertNotIn("camps", self.envoyes[0])
        self.assertIn("Ouvrir des lits", Path(stats["a_verifier"]).read_text(encoding="utf-8"))
        self.assertEqual(R.completer_export(export, self.donnees), 2)
        self.assertEqual([r["rp"] for r in export["proposals"]], [["A"], ["B"]])
        # le codage initial n'est jamais reecrit ; une correction passe devant la lecture du modele
        brut = B.lire_json(self.donnees / R.REPONSES)
        self.assertEqual(list(brut["reponses"]), ["m-roussel-1"])
        self.ecrire(R.REPONSES, {**brut, "corrections": {"m-roussel-2": {"codes": ["N"]}}})
        R.completer_export(export, self.donnees)
        self.assertEqual(export["proposals"][1]["rp"], ["N"])
        # texte ou question modifies : la lecture ne vaut plus
        export["proposals"][1]["title"] = "Autre titre"
        self.assertEqual(R.completer_export(export, self.donnees), 1)
        export["proposals"][1]["title"] = "Ouvrir des lits"
        self.ecrire(R.QUESTIONS, {"questions": {"hopital": [{**QUESTIONS["hopital"][0], "question": "Autre question ?"}]}})
        self.assertEqual(R.completer_export(export, self.donnees), 1)

    def test_essai_compare_au_codage_initial_sans_rien_poser(self):
        export = self.export()
        self.ecrire(R.QUESTIONS, {"questions": QUESTIONS})
        self.ecrire(R.REPONSES, {"reponses": {r["id"]: {"st": "hopital", "texte": R.empreinte_texte(r), "codes": ["A"]}
                                              for r in export["proposals"]}})
        with mock.patch("builtins.print"):
            resume = R.essai(export, self.racine, 2, 1, 1.0, self.appel)
        self.assertIn("2 réponses comparées : 0 identiques (0 %), 2 dans des camps opposés.", resume)
        self.assertFalse((self.donnees / R.CACHE).exists())

    def test_sans_fichiers_la_chaine_passe_son_chemin(self):
        self.assertIsNone(S.completer_classement(self.racine, self.base(), 1.0, self.appel))
        self.assertIsNone(R.completer_reponses(self.export(), self.racine, 1.0, self.appel))
        c = {"donnees": self.donnees}
        with mock.patch.object(BO, "charger_base", return_value=self.base()), mock.patch("builtins.print"):
            self.assertIsNone(BO.classer_sous_themes(c, 1.0))
            self.assertIsNone(BO.lecteur_reponses(c, 1.0)(self.export()))


if __name__ == "__main__":
    unittest.main()
