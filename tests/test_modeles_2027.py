"""Modeles de la chaine fixes dans le .env (modeles_2027.py) : valeurs, ecarts de ligne de commande, garde-fou d'extraction."""
import io
import os
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import modeles_2027 as M

HAIKU, TERRA = "anthropic/claude-haiku-5.5", "openai/gpt-6.1-terra"
CORPUS = {"documents": {"a": {"extraction": {"model": HAIKU}}, "b": {"extraction": {"model": HAIKU}},
                        "c": {"extraction": {"model": TERRA}}, "d": {}}}


def env(**valeurs):
    """Environnement sans variable de modele ni cle API (le vrai .env peut avoir ete charge par un autre test), puis celles-ci."""
    retirees = (*M.VARIABLES, "OPENROUTER_API_KEY", "CHEAPER_API_KEY")
    propre = {k: v for k, v in os.environ.items() if k not in retirees}
    return mock.patch.dict(os.environ, {**propre, **valeurs}, clear=True)


class ValeursTests(unittest.TestCase):
    def test_defaults_without_env(self):
        with env():
            self.assertEqual(M.valeur("notation"), (TERRA, "defaut du code"))
            self.assertEqual(M.modele("effort_notation"), "low")
            self.assertEqual(M.valeur("extraction"), (None, "aucune"))

    def test_env_overrides_default_and_empty_means_unset(self):
        with env(BOUSSOLE_MODELE_NOTATION="x/autre", BOUSSOLE_MODELE_EXTRACTION=""):
            self.assertEqual(M.valeur("notation"), ("x/autre", "BOUSSOLE_MODELE_NOTATION"))
            self.assertIsNone(M.modele("extraction"))

    def test_invalid_values_refused(self):
        with env(BOUSSOLE_EFFORT_NOTATION="extreme"), self.assertRaises(ValueError):
            M.modele("effort_notation")
        with env(BOUSSOLE_MODELE_EXTRACTION="x/y:online"), self.assertRaises(ValueError):
            M.modele("extraction")
        with env(BOUSSOLE_MODELE_NOTATION="terra"), self.assertRaises(ValueError):
            M.modele("notation")

    def test_command_line_gap_is_reported(self):
        with env(BOUSSOLE_MODELE_NOTATION="x/env"):
            sortie = io.StringIO()
            with redirect_stdout(sortie):
                self.assertEqual(M.choisir("notation", "x/essai"), "x/essai")
            self.assertIn("ATTENTION", sortie.getvalue())
            self.assertIn("x/env", sortie.getvalue())
            sortie = io.StringIO()
            with redirect_stdout(sortie):
                self.assertEqual(M.choisir("notation", "x/env"), "x/env")
                self.assertEqual(M.choisir("notation"), "x/env")
            self.assertEqual(sortie.getvalue(), "")


class FournisseursTests(unittest.TestCase):
    def test_provider_follows_model_name(self):
        self.assertEqual(M.fournisseur("nace-ai/drex-max"), "openrouter")
        self.assertEqual(M.variable_cle("nace-ai/drex-max"), "OPENROUTER_API_KEY")
        self.assertEqual(M.fournisseur("ci/drex-max-v1.1"), "cheaperinference")
        self.assertEqual(M.variable_cle("ci/drex-max-v1.1"), "CHEAPER_API_KEY")

    def test_readers_default_to_openrouter_models(self):
        with env():
            self.assertEqual((M.modele("lecteur1"), M.modele("lecteur2")),
                             ("nace-ai/drex-max", "perplexity/pplx-decider-v1.2"))
            self.assertEqual((M.modele("arbitre"), M.modele("effort_arbitre")), (TERRA, "low"))

    def test_readers_may_be_at_cheaperinference(self):
        with env(BOUSSOLE_MODELE_LECTEUR1="ci/drex-max-v1.1", BOUSSOLE_MODELE_LECTEUR2="ci/pplx-decider-v1.2"):
            self.assertEqual(M.valeur("lecteur1"), ("ci/drex-max-v1.1", "BOUSSOLE_MODELE_LECTEUR1"))
            self.assertEqual(M.fournisseur(M.modele("lecteur2")), "cheaperinference")

    def test_other_roles_refuse_cheaperinference(self):
        for role, nom in (("extraction", "BOUSSOLE_MODELE_EXTRACTION"), ("notation", "BOUSSOLE_MODELE_NOTATION"),
                          ("arbitre", "BOUSSOLE_MODELE_ARBITRE")):
            with env(**{nom: "ci/drex-max-v1.1"}), self.assertRaises(ValueError, msg=role) as cm:
                M.modele(role)
            self.assertIn("cheaperinference", str(cm.exception))

    def test_key_checked_before_any_call(self):
        with env(OPENROUTER_API_KEY="cle-or"):
            self.assertEqual(M.cle("nace-ai/drex-max"), "cle-or")
            with self.assertRaises(ValueError) as cm:
                M.cle("ci/drex-max-v1.1")
            self.assertIn("CHEAPER_API_KEY", str(cm.exception))
        with env(OPENROUTER_API_KEY="cle-or", CHEAPER_API_KEY="cle-ci"):
            self.assertEqual(M.cle("ci/drex-max-v1.1"), "cle-ci")

    def test_table_shows_provider_and_key_state_but_never_a_key(self):
        with env(BOUSSOLE_MODELE_LECTEUR1="ci/drex-max-v1.1", OPENROUTER_API_KEY="secret-or"):
            lignes = "\n".join(M.tableau(CORPUS))
            self.assertIn("cheaperinference (CHEAPER_API_KEY ABSENTE)", lignes)
            self.assertIn("openrouter (OPENROUTER_API_KEY presente)", lignes)
            self.assertNotIn("secret-or", lignes)


class ExtractionTests(unittest.TestCase):
    def test_corpus_model_is_most_frequent(self):
        self.assertEqual(M.modele_du_corpus(CORPUS), HAIKU)
        self.assertIsNone(M.modele_du_corpus({"documents": {}}))

    def test_extraction_model_priority(self):
        with env():
            self.assertEqual(M.modele_extraction(CORPUS), HAIKU)  # ni .env ni essai : le corpus
        with env(BOUSSOLE_MODELE_EXTRACTION="x/env"):
            self.assertEqual(M.modele_extraction(CORPUS), "x/env")
        with env(BOUSSOLE_MODELE_EXTRACTION="x/env"), redirect_stdout(io.StringIO()):
            self.assertEqual(M.modele_extraction(CORPUS, "x/essai"), "x/essai")

    def test_web_model_is_not_a_fallback(self):
        """OPENROUTER_WEB_MODEL (recherche web) avait fait extraire par Terra un corpus extrait par Haiku."""
        with env(OPENROUTER_WEB_MODEL=TERRA):
            self.assertEqual(M.modele_extraction(CORPUS), HAIKU)
            self.assertIsNone(M.modele_extraction({"documents": {}}))

    def test_guard_refuses_other_model_without_confirmation(self):
        with env():
            M.verifier_extraction(HAIKU, CORPUS)
            M.verifier_extraction(TERRA, {"documents": {}})  # corpus vide : rien a refaire
            with self.assertRaises(ValueError) as cm:
                M.verifier_extraction(TERRA, CORPUS)
            self.assertIn("--changer-modele", str(cm.exception))
            M.verifier_extraction(TERRA, CORPUS, changer=True)

    def test_table_names_the_origin(self):
        with env(BOUSSOLE_MODELE_NOTATION="x/env"):
            lignes = "\n".join(M.tableau(CORPUS))
            self.assertIn("modele du corpus", lignes)
            self.assertIn("BOUSSOLE_MODELE_NOTATION", lignes)
            self.assertIn(HAIKU, lignes)


if __name__ == "__main__":
    unittest.main()
