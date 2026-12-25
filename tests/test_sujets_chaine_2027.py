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
        lu = R.lire_tout(self.donnees, export)
        self.ecrire(R.REPONSES, {"reponses": {"m-roussel-1": {**R.signature(export["proposals"][0], lu), "codes": ["A"]}}})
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
        correction = R.correction_de(export["proposals"][1], lu, ["N"], "Titre trop affirmatif.")
        self.ecrire(R.REPONSES, {**brut, "corrections": {"m-roussel-2": correction}})
        R.completer_export(export, self.donnees)
        self.assertEqual(export["proposals"][1]["rp"], ["N"])
        # texte ou question modifies : la lecture ne vaut plus
        export["proposals"][1]["title"] = "Autre titre"
        self.assertEqual(R.completer_export(export, self.donnees), 1)
        export["proposals"][1]["title"] = "Ouvrir des lits"
        self.ecrire(R.QUESTIONS, {"questions": {"hopital": [{**QUESTIONS["hopital"][0], "question": "Autre question ?"}]}})
        self.assertEqual(R.completer_export(export, self.donnees), 0)
        self.assertNotIn("q", export["sous_themes"][0])
        self.assertTrue(all("rp" not in p for p in export["proposals"]))

    def test_signature_de_chaque_source(self):
        r = self.export()["proposals"][1]
        lu = R.Lu(QUESTIONS, {"hopital": "règle 1"}, {}, {}, {})
        q = QUESTIONS["hopital"][0]
        for source in (lu.initial, lu.modele, lu.corrections):
            source[r["id"]] = {**R.signature(r, lu), "codes": ["B"], "vu": R.contenu_lu(r, lu), "methode": R.METHODE}
            self.assertEqual(R.codes_de(r, lu), ["B"])
            self.assertIsNone(R.codes_de({**r, "quote": "nouvelle"}, lu))
            self.assertIsNone(R.codes_de(r, lu._replace(regles={"hopital": "règle 2"})))
            for champ in ("CONSIGNE", "MASQUAGE", "METHODE"):
                with mock.patch.object(R, champ, "modifié"):
                    self.assertIsNone(R.codes_de(r, lu))
            for modif in ({"question": "Autre ?"}, {"options": {"B": "Ouvrir", "A": "Fermer"}}, {"cle": "b"}):
                self.assertIsNone(R.codes_de(r, lu._replace(questions={"hopital": [{**q, **modif}]})))
            presentation = lu._replace(questions={"hopital": [{**q, "court": "Lits", "camps": []}]})
            self.assertEqual(R.codes_de(r, presentation), ["B"])
            if source is lu.modele:
                self.assertIsNone(R.codes_de(r, lu._replace(noms={"Roussel"})))
                self.assertIsNone(R.codes_de(r, lu._replace(libelles={"hopital": "Hôpital"})))
            del source[r["id"]]["q"]
            self.assertIsNone(R.codes_de(r, lu))
            source.clear()
        lu.initial[r["id"]] = {**R.signature(r, lu), "codes": ["B"]}
        lu.corrections[r["id"]] = {"codes": ["N"]}
        self.assertEqual(R.codes_de(r, lu), ["B"])
        lu.corrections[r["id"]] = R.correction_de({**r, "title": "ancien"}, lu, ["A"], "Autre version")
        self.assertEqual(R.codes_de(r, lu), ["B"])

    def test_un_libelle_court_se_lit_seul(self):
        # la fiche l'écrit sans sa question (« Questions auxquelles elle ne touche pas : déficit, … ») : pas de mot vague,
        # ni le nom d'une ligne de la même fiche, qui parle d'autre chose
        questions = json.loads((Path(R.__file__).parent / "donnees" / R.QUESTIONS).read_text(encoding="utf-8"))["questions"]
        reserves = {"moyen", "financement", "précision", "public touché", "instrument juridique", "budget"}
        for st, qs in questions.items():
            courts = [q["court"].lower() for q in qs]
            with self.subTest(sujet=st):
                self.assertEqual(len(set(courts)), len(courts))
                self.assertFalse(reserves & set(courts))

    def test_lot_invalide_rejete_en_entier(self):
        a, b = {"id": "1", "a": "A"}, {"id": "2", "a": "X"}
        for lot in ([a], [a, a], [a, {**b, "id": "3"}], [a, {**b, "a": []}], [a, {**b, "b": "A"}]):
            with self.assertRaises(ValueError):
                R.lire(reponse({"reponses": lot}), [a, b], QUESTIONS["hopital"])

    def test_essai_reutilise_les_lectures_selon_le_contenu_masque(self):
        export = self.export()
        self.ecrire(R.QUESTIONS, {"questions": QUESTIONS})
        lu = R.lire_tout(self.donnees, export)
        self.ecrire(R.REPONSES, {"reponses": {r["id"]: {**R.signature(r, lu), "codes": ["A"]}
                                              for r in export["proposals"]}})
        with mock.patch("builtins.print"):
            R.essai(export, self.racine, 2, 1, 1.0, self.appel)
            self.ecrire(R.QUESTIONS, {"questions": {"hopital": [{**QUESTIONS["hopital"][0], "camps": []}]}})
            R.essai(export, self.racine, 2, 1, 1.0, self.appel)
            self.assertEqual(len(self.envoyes), 1)
            export["candidates"] = []
            R.essai(export, self.racine, 2, 1, 1.0, self.appel)
            self.assertEqual(len(self.envoyes), 2)
            self.assertIn("Roussel", self.envoyes[-1])
            self.assertNotIn("Fermer des lits", self.envoyes[-1])

    def test_consigne_de_plusieurs_questions_et_cle_coherente(self):
        qs = [{**QUESTIONS["hopital"][0], "cle": k} for k in "abcd"]
        demande = R.requete("modele", "low", "sujet", qs, "règle", [])
        self.assertTrue(demande["messages"][0]["content"].startswith(R.consigne(qs)))
        self.assertNotIn("deux questions", R.consigne(qs))
        self.assertNotEqual(R.empreinte_questions(qs, "règle"), R.empreinte_questions(qs[::-1], "règle"))

    def test_essai_compare_au_codage_initial_sans_rien_poser(self):
        export = self.export()
        self.ecrire(R.QUESTIONS, {"questions": QUESTIONS})
        self.ecrire(R.REPONSES, {"reponses": {r["id"]: {**R.signature(r, R.lire_tout(self.donnees)), "codes": ["A"]}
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
