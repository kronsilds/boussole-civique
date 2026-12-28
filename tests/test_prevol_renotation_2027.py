"""Prévol de la renotation : garde, réserve avant l'appel, reprise, invariants. Racine jouet, réponses inventées, aucun appel."""
import copy
import http.client
import json
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

import base_2027 as B
import decisions_2027 as DX
import essai_q2_2027 as E
import prevol_renotation_2027 as P
import questionnaire_q2_2027 as Q2
from test_base_2027 import data, prop

SCELLE = "système scellé pplx+jev@muse"
TEMOIN = "témoin, configuration en service, arbitre direct"


class Bac(unittest.TestCase):
    """Un dossier de sortie permis, et une racine jouet hors de ce dossier : elle doit rester telle quelle."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.racine, self.sortie = Path(tmp.name) / "racine", Path(tmp.name) / "sortie"
        (self.racine / "donnees").mkdir(parents=True)
        self.sortie.mkdir()

    def base(self, n=6):
        base, _ = B.migrer(data(*(prop(i, cand="roussel" if i % 2 else "le-pen", title=f"Mesure numéro {i}") for i in range(1, n + 1))))
        for m in base["mesures"]:
            m["annotation"] = {"version": "q2", "methode": "essai-q2-v7", "modele": "x", "lecteurs": ["a", "b"], "date": "2026-11-16", "version_mesure": 1,
                               "reponses": {"degre": "notable"}, "confiances": {"degre": .7}, "arbitrage": ["degre"], "divergences": [],
                               "arbitrages": {"degre": {"choix": "lecteur1"}}, "note": "ancienne"}
            m["a_annoter"] = False
        chemin = self.racine / "donnees" / "base_2027.json"
        chemin.write_text(json.dumps(base, ensure_ascii=False), encoding="utf-8")
        return base

    def contenu(self):
        return {str(p.relative_to(self.racine)): P.sha(p.read_bytes()) for p in sorted(self.racine.rglob("*")) if p.is_file()}


class DevisTests(unittest.TestCase):
    def test_les_octets_comptes_sont_ceux_de_la_requete(self):
        """Constante + texte de la mesure = corps exact, pour les deux formats et les trois appels."""
        it = {"title": "Créer 10 000 places « d’accueil »", "description": "Ligne 1\nligne 2 \"citée\"", "quote": "é", "passage": "x" * 300}
        fixe, etat = P.fixes(), E.etat(it)
        tailles = {"openrouter": P.octets(etat), "ci": P.octets(json.dumps(etat, ensure_ascii=False))}
        for fmt, modele in (("openrouter", "nace-ai/drex-max"), ("ci", "ci/drex-max-v2")):
            vrais = [P.octets(DX.corps_fournisseur(c)[1]) for c in E.methode_decision().requetes(modele, it)]
            self.assertEqual(vrais, [f + tailles[fmt] for f in fixe[fmt][:-1]])

    def test_scenarios_ordonnes_et_preuve_partout(self):
        etats, fixes = [{"openrouter": 1500, "ci": 1600}] * 2000, P.fixes()   # assez de mesures pour que l'arrondi au centime ne confonde pas deux cas
        with mock.patch.object(Q2, "REVENUS_RETENUS", True):
            avec = P.devis(etats, fixes)
        for nom, cas in P.devis(etats, fixes).items():
            self.assertLess(cas["central"]["arbitre"], avec[nom]["central"]["arbitre"], nom)   # q3 : l'arbitre ne juge plus les revenus
            self.assertEqual(cas["central"]["lecteur1"], avec[nom]["central"]["lecteur1"], nom)   # les lecteurs repondent aux memes questions
            self.assertLess(cas["bas"]["total"], cas["central"]["total"], nom)
            self.assertLess(cas["central"]["total"], cas["haut"]["total"], nom)
        for t in P.TARIFS.values():
            self.assertIn(t["preuve"], ("facture", "catalogue"))
            self.assertRegex(t["date"], r"^2026-\d\d-\d\d$")
            self.assertLessEqual(t["vu"][0], t["plein"][0])

    def test_familles_couvrent_toutes_les_questions(self):
        poids = P.poids_familles()
        self.assertAlmostEqual(sum(poids.values()), 1, places=2)
        self.assertTrue(all(poids.values()))

    def test_lots_complets_sans_doublon_et_stables(self):
        etats = [{"uid": f"m-x-{i:04d}"} for i in range(4500)]
        lots = P.lots(etats)
        self.assertEqual([len(x) for x in lots], [200, 2000, 2000, 300])
        self.assertEqual(sorted(u for x in lots for u in x), sorted(e["uid"] for e in etats))
        self.assertEqual(lots, P.lots(etats[::-1]))


class InventaireTests(Bac):
    def test_inventaire_ne_touche_pas_la_racine(self):
        self.base()
        avant = self.contenu()
        with P.Garde(self.sortie):
            r = P.inventaire(self.racine, self.sortie)
        self.assertEqual((r["a_lire"]["total"], r["a_lire"]["usage"]), (6, {"en attente, non publiée": 6}))   # pas d'export : rien de publié
        self.assertEqual(sum(r["lots"]), 6)
        self.assertEqual(len((self.sortie / "manifeste.csv").read_text(encoding="utf-8").splitlines()), 7)
        self.assertEqual(self.contenu(), avant)


class EtatsTests(unittest.TestCase):
    def test_les_absences_de_direction_ne_se_confondent_pas(self):
        import questionnaire_q2_2027 as Q2
        self.assertEqual(set(P.QUESTIONS_AXE), set(Q2.AXES))
        vide = {**dict.fromkeys(Q2.QUESTIONS), "degre": "notable", "levier": "depense_ou_service"}
        milieu = {"eco_depense": "inchange", "eco_marche": "inchange", "eco_transfert": "neutre", "sov_niveau": "equilibre"}
        mesures = [{"annotation": None}, *({"annotation": {"reponses": r}} for r in (vide, {**vide, **milieu}, {**vide, **milieu, "eco_depense": "augmente"}))]
        etats = P.etats_reponses(mesures)
        self.assertEqual(etats["eco"], {"non lue": 1, "hors sujet": 1, "sans note": 1, "orientée": 1})
        self.assertEqual(etats["sov"], {"non lue": 1, "hors sujet": 1, "neutre": 2})


class ComparaisonTests(unittest.TestCase):
    def export(self, a, b, badge="q2"):
        return {"meta": {}, "proposals": [{"id": f"{c}{i}", "c": c, "badge": badge, "v": {"eco": v, "importance": 50}} for c, v in (("a", a), ("b", b)) for i in range(10)]
                + [{"id": "r", "c": "a", "ro": "reprise", "badge": badge, "v": {"eco": -100, "importance": 50}}]}

    def test_ecarts_inversions_et_lignes_figees(self):
        r = P.comparer(self.export(-40, 10), self.export(20, 10, "en_revision"))
        self.assertEqual((r["axes"]["eco"]["ecart_max"], r["axes"]["eco"]["inversions"], r["axes"]["eco"]["candidats"]), (60, 1, 2))   # la reprise ne pèse pas
        self.assertEqual(r["gardees_avec_leur_ancienne_note"], 21)
        self.assertEqual((r["propositions"]["perdues"], r["axes"]["soc"]["candidats"]), (0, 0))


class ConstatsTests(Bac):
    def test_les_seize_garanties_sont_tenues(self):
        """2 sur 16 au premier passage. Une garantie perdue fait échouer ce test, avec son nom."""
        with P.Garde(self.sortie):
            rs = P.constats(self.sortie)
        self.assertEqual(len({r["propriete"] for r in rs}), 16)
        self.assertEqual([r["propriete"] for r in rs if not r["tenu"]], [])
        for r in rs:
            self.assertRegex(r["ou"], r"_2027\.")

    def test_sortie_hors_du_dossier_prevu_refusee(self):
        with self.assertRaises(P.sortie_isolee.__globals__["Interdit"]), mock.patch.object(P, "SORTIE", self.sortie):
            P.main(["constats", "--sortie", str(self.racine / "donnees")])


if __name__ == "__main__":
    unittest.main()
