"""Prix bornes de l'arbitre du banc A15 : la requete porte ses limites, la reservation est un vrai maximum. Aucun reseau."""
import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import arbitrage_q2_2027 as ARB
import essai_destination_2027 as ED
import essai_modeles_q2_v8_2027 as EM
import questionnaire_q2_2027 as Q2
import referentiel_mesures_2027 as M
import referentiel_prix_2027 as PX
import referentiel_q2_2027 as R
import test_referentiel_q2_2027 as T
from scoring_context_2027 import ScoringAPIError

TERRA, MUSE = "openai/gpt-6.1-terra", "meta/muse-ember-1.1"
ITEMS = {f"m-inventee-{i:04d}": T.item(i) for i in range(24)}


def corps(modele=TERRA, n=10):
    return ARB.requete(modele, PX.litiges_inventes(ITEMS, 1.0)[:n], "low")


class Bornes(unittest.TestCase):
    def test_seul_le_fournisseur_change(self):
        c = corps()
        b = PX.borner(c)
        self.assertEqual(b.pop("provider"), {"only": ["openai"], "require_parameters": True, "max_price": {"prompt": 1.0, "completion": 5.0}})
        self.assertEqual(b, c)   # meme question, memes options, meme effort que la requete gelee
        self.assertNotIn("provider", c)

    def test_cle_de_cache_inchangee(self):
        it = PX.litiges_inventes(ITEMS, 1.0)[0]
        avant = ARB.cle(TERRA, it, "low")
        PX.borner(ARB.requete(TERRA, [it], "low"))
        self.assertEqual(ARB.cle(TERRA, it, "low"), avant)

    def test_requete_sans_limite_refusee(self):
        c, b = corps(), PX.borner(corps())
        cas = [c, {**b, "provider": {"only": ["openai"]}}, {**b, "provider": {**b["provider"], "max_price": {"prompt": 2.0, "completion": 10.0}}},
               {**b, "provider": {**b["provider"], "only": ["openai", "openai/fast"]}}, {k: v for k, v in b.items() if k != "max_tokens"},
               {**b, "plugins": [{"id": "web"}]}, {**b, "service_tier": "priority"}, {**b, "models": [MUSE]}]
        for x in cas:
            with self.assertRaises(ValueError):
                PX.maximum(x)
        with self.assertRaisesRegex(ValueError, "Aucun prix"):
            PX.borner({**c, "model": "openai/gpt-6.2-sol"})
        long = copy.deepcopy(b)
        long["messages"][0]["content"] += "é" * 400000
        with self.assertRaisesRegex(ValueError, "palier"):
            PX.maximum(long)

    def test_maximum_couvre_l_ecriture_en_cache(self):
        """Terra facture 1,25 $ l'entree ecrite en cache : un appel au tarif le plus haut, sortie pleine, reste sous la reservation."""
        b = PX.borner(corps())
        jetons = EM.octets(b) / 4.0
        pire = (jetons * 1.25 + b["max_tokens"] * 5.0) / 1e6
        self.assertLess(pire, PX.maximum(b))
        self.assertGreater(PX.maximum(b), EM.maximum_arbitre(TERRA, corps()))
        self.assertTrue(all(t["entree_max"] >= t["prix"][0] for t in PX.TARIFS.values()))

    def test_arbitre_de_la_destination(self):
        q = Q2.COMPLEMENTS["eco_destination"]
        its = [ED.item_arbitre({**T.item(i), "id": f"f{i}"}, *list(q["options"])[:2]) for i in range(3)]
        b = PX.borner(ED.methode_arbitre(q).requete(TERRA, its, "low"))
        self.assertLess(PX.maximum(b), PX.maximum(PX.borner(corps())))

    def test_facture_controlee(self):
        b = PX.borner(corps())
        bon = {"provider": "OpenAI", "usage": {"cost": PX.maximum(b) / 2}}
        self.assertEqual(PX.anomalies(b, bon), [])
        self.assertIn("facturé", PX.anomalies(b, {**bon, "usage": {"cost": PX.maximum(b) * 1.01}})[0])
        self.assertIn("Azure", PX.anomalies(b, {**bon, "provider": "Azure"})[0])
        self.assertIn("coût absent", PX.anomalies(b, {"provider": "OpenAI", "usage": {}})[0])

    def test_devis_et_banc_sur_les_memes_prix(self):
        for config, prix in M.ARBITRES.items():
            self.assertEqual(PX.TARIFS[config.rsplit(":", 1)[0]]["prix"], prix)


class Simulation(unittest.TestCase):
    def test_toutes_les_fiches_arbitrees_sous_le_maximum(self):
        for m in (TERRA, MUSE):
            x = PX.simuler(ITEMS, m, 5.0, 1.0)
            self.assertEqual((x["en litige"], x["arbitrées"], x["appels"]), (24, 24, 3))
            self.assertLess(x["compté"], x["maximum de tous les appels"])
            self.assertLessEqual(x["maximum d'un appel"], M.ARBITRE_LOT[f"{m}:low"][1])

    def test_plafond_jamais_depasse(self):
        """Meme si le faux reseau facture chaque appel a son maximum."""
        def cher(req, delai, **k):
            r = PX.faux_reseau(req, delai, **k)
            r["usage"]["cost"] = PX.maximum(json.loads(req.data))
            return r
        un = PX.simuler(ITEMS, TERRA, 5.0, 1.0)["maximum d'un appel"]
        x = PX.simuler(ITEMS, TERRA, 2.2 * un, 1.0, cher)
        self.assertEqual((x["appels"], x["arrêts au plafond"]), (2, 1))
        self.assertLessEqual(x["compté"], 2.2 * un)

    def test_arret_au_premier_ecart_de_facture(self):
        def ailleurs(req, delai, **k):
            return {**PX.faux_reseau(req, delai, **k), "provider": "Autre"}
        x = PX.simuler(ITEMS, TERRA, 5.0, 1.0, ailleurs)
        self.assertEqual((x["appels"], x["arrêts sur facture"]), (1, 1))

    def test_aucune_offre_a_ce_prix(self):
        """OpenRouter refuse : rien n'est facture, la reservation est rendue, le lancement s'arrete."""
        with tempfile.TemporaryDirectory() as d:
            dep = EM.Depenses(Path(d) / "x.jsonl")
            ctx = {"depenses": dep, "phase": "p", "nom": "n", "plafond": 1.0, "cle_api": "k", "journal": None, "appel": mock.Mock(side_effect=ScoringAPIError("404 no endpoints"))}
            with self.assertRaises(ScoringAPIError):
                PX.envoyer(PX.borner(corps()), ctx, ["f1"])
            self.assertEqual(dep.total(), 0.0)
            with self.assertRaises(ValueError):   # sans borne, pas meme une reservation
                PX.envoyer(corps(), ctx, ["f1"])
            self.assertEqual((len(dep.lignes), ctx["appel"].call_count), (1, 1))

    def test_commande_sans_ecriture_ni_reference(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            R.ecrire_json(racine / R.PRIVE / "items.json", ITEMS)
            jeux = ("developpement", "difficulte", "confirmation")
            R.ecrire_json(racine / R.PRIVE / "tirage.json", {"fiches": {u: {"jeu": jeux[i % 3]} for i, u in enumerate(ITEMS)}})
            avant = {p: p.stat().st_mtime_ns for p in racine.rglob("*")}
            with mock.patch("sys.argv", ["x", "simuler", "--racine", d]), mock.patch.object(M, "references", side_effect=AssertionError("référence lue")), \
                    mock.patch("urllib.request.urlopen", side_effect=AssertionError("réseau")), contextlib.redirect_stdout(io.StringIO()) as s:
                self.assertEqual(PX.main(), 0)
            self.assertEqual({p: p.stat().st_mtime_ns for p in racine.rglob("*")}, avant)
            self.assertNotIn("m-inventee", s.getvalue())


if __name__ == "__main__":
    unittest.main()
