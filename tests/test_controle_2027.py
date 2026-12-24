import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import base_2027 as B
import boussole_2027 as BO
import controle_2027 as K
from test_base_2027 import data, prop

SMIC = ("Hausser le salaire minimum", "Porter le SMIC à 1600 euros net par mois.")
PRISONS = ("Construire des prisons", "Accélérer la construction de 15 000 places de détention.")


def preuve(quote, **plus):
    return {"quote": quote, **plus}


def mesure(uid, *versions, candidat="roussel", statut="active"):
    """versions : (titre, description, [citations ou preuves], nature) ; les deux derniers champs sont facultatifs."""
    out = []
    for n, v in enumerate(versions, 1):
        titre, description, sources, nature = (*v, *(None, None))[:4]
        sources = [e if isinstance(e, dict) else preuve(e) for e in (sources if sources is not None else [description])]
        out.append({"n": n, "title": titre, "description": description, "sources": sources,
                    **({"nature": nature} if nature else {})})
    return {"uid": uid, "candidate_id": candidat, "statut": statut, "versions": out}


def signales(mesures, genre):
    return [x["uids"] for x in K.controler({"mesures": mesures}) if x["genre"] == genre]


class DeriveTests(unittest.TestCase):
    def test_text_of_another_engagement_is_flagged(self):
        m = mesure("m-1", SMIC, (*PRISONS, None, "texte"))
        self.assertEqual(signales([m], "derive"), [["m-1"]])
        self.assertEqual(signales([mesure("m-1", SMIC, PRISONS, statut="non_reprise")], "derive"), [["m-1"]])
        self.assertEqual(signales([mesure("m-1", SMIC, PRISONS, statut="remplacee")], "derive"), [])
        self.assertEqual(signales([mesure("m-1", PRISONS)], "derive"), [])

    def test_rewording_is_not_flagged(self):
        m = mesure("m-1", SMIC, ("Augmenter les salaires au minimum", "Le SMIC passe à 1600 euros.", None, "reextraction"))
        self.assertEqual(signales([m], "derive"), [])
        # textes sans mot commun, mais la meme phrase citee
        m = mesure("m-1", (*SMIC, ["Nous le ferons dès l'été."]), (*PRISONS, ["Nous le ferons dès l'été."]))
        self.assertEqual(signales([m], "derive"), [])

    def test_repair_is_not_a_drift_and_becomes_the_reference(self):
        abimee = [SMIC, (*PRISONS, None, "texte")]
        self.assertEqual(signales([mesure("m-1", *abimee, (*SMIC, None, "reparation"))], "derive"), [])
        # reparee avec un texte eloigne de la premiere version (reprise d'une jumelle) : voulu
        repare = [SMIC, (*PRISONS, None, "reparation")]
        self.assertEqual(signales([mesure("m-1", *repare)], "derive"), [])
        # une nouvelle derive apres la reparation reste signalee
        self.assertEqual(signales([mesure("m-1", *repare, (*SMIC, None, "texte"))], "derive"), [["m-1"]])


class CitationTests(unittest.TestCase):
    def test_quote_without_common_word(self):
        etrangere = "Aucun nouvel impôt pendant cinq ans"
        m = mesure("m-1", (*SMIC, [SMIC[1], etrangere, etrangere]))
        self.assertEqual(signales([m], "citation"), [["m-1"]])   # une fois par citation, meme repetee

    def test_plural_and_apostrophe_are_not_flagged(self):
        m = mesure("m-1", ("Apprentissage dès l'école", "Former à l'IA.", ["L’apprentissage à l’école"]))
        self.assertEqual(signales([m], "citation"), [])
        m = mesure("m-1", (*PRISONS, ["Des prisons en plus"]))
        self.assertEqual(signales([m], "citation"), [])

    def test_detailed_page_followed_by_old_quotes(self):
        """Le texte d'une fiche remplace celui de la mesure ; ses preuves suivies des anciennes sont voulues."""
        fiche = ("Réforme de la détention", "Plan carcéral pluriannuel.",
                 [preuve("Un constat sans aucun rapport lexical", fiche=True), preuve("15 000 places de détention")], "fiche")
        self.assertEqual(signales([mesure("m-1", PRISONS, fiche)], "citation"), [])


class DoublonTests(unittest.TestCase):
    def test_identical_description_between_active_measures_of_one_candidate(self):
        ms = [mesure("m-1", SMIC), mesure("m-2", ("Autre titre", SMIC[1].upper())), mesure("m-3", SMIC, candidat="le-pen"),
              mesure("m-4", SMIC, statut="non_reprise"), mesure("m-5", SMIC, statut="remplacee"), mesure("m-6", PRISONS)]
        self.assertEqual(signales(ms, "doublon"), [["m-1", "m-2"]])


class PassageTests(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.etat, self.fichier = d / "donnees" / "controle.json", d / "runs" / "controle.md"

    def passer(self, mesures, date, depuis=None):
        base = {"mesures": mesures}
        avant = copy.deepcopy(base)
        out = K.passer(base, self.etat, self.fichier, depuis=depuis, date=date)
        self.assertEqual(base, avant)   # signale sans rien modifier
        return out

    def test_only_new_cases_are_put_forward(self):
        ms = [mesure("m-1", SMIC, PRISONS), mesure("m-2", PRISONS, candidat="le-pen")]
        r = self.passer(ms, "2026-12-01T00:00:00+00:00")
        self.assertEqual((r["total"], r["nouveaux"], r["premier_passage"]), (1, 1, True))
        r = self.passer(ms, "2026-12-02T00:00:00+00:00")
        self.assertEqual((r["total"], r["nouveaux"], r["a_voir"], r["premier_passage"]), (1, 0, [], False))
        self.assertIn("`m-1`", self.fichier.read_text(encoding="utf-8"))   # les anciens restent dans le rapport
        ms.append(mesure("m-3", SMIC, PRISONS))
        r = self.passer(ms, "2026-12-03T00:00:00+00:00")
        self.assertEqual(r["cas"], {"derive": 2, "citation": 0, "doublon": 1, "role": 0})
        self.assertEqual(r["nouveaux"], 2)   # la derive de m-3 et le doublon m-1 / m-3
        ms.append(mesure("m-4", PRISONS))
        r = self.passer(ms, "2026-12-04T00:00:00+00:00")
        self.assertEqual(r["nouveaux"], 1)   # le groupe de doublons s'est agrandi
        del ms[-1]
        self.assertEqual(self.passer(ms, "2026-12-05T00:00:00+00:00")["nouveaux"], 0)   # il a retreci

    def test_cases_of_an_earlier_pass_of_the_same_run_stay_new(self):
        ms = [mesure("m-1", SMIC, PRISONS)]
        self.passer(ms, "2026-12-01T00:00:00+00:00")
        ms.append(mesure("m-2", SMIC, PRISONS, candidat="le-pen"))
        debut = "2026-12-02T00:00:00+00:00"
        self.passer(ms, "2026-12-02T00:00:05+00:00")
        r = self.passer(ms, "2026-12-02T00:01:00+00:00", depuis=debut)
        self.assertEqual((r["total"], r["nouveaux"]), (2, 1))


class MiseAJourTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def run_cli(self, *args):
        with mock.patch.object(sys, "argv", ["x", "--racine", str(self.dir), *args]), mock.patch("builtins.print"):
            return BO.main()

    def test_count_in_the_run_report(self):
        autre = prop(3, cand="le-pen")
        autre["source_evidence"] = [{"quote": "Aucun nouvel impôt → pendant cinq ans ﬁn"}]
        base, _ = B.migrer(data(prop(1), prop(2), autre))   # deux descriptions identiques, une citation etrangere
        chemin = self.dir / "donnees" / "base_2027.json"
        B.ecrire_json(chemin, base)
        sortie = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")   # console Windows
        with mock.patch.object(sys, "argv", ["x", "--racine", str(self.dir), "mise-a-jour"]), redirect_stdout(sortie):
            self.assertEqual(BO.main(), 0)
        runs = self.dir / "runs"
        bilan = json.loads(sorted(runs.glob("*.json"))[-1].read_text(encoding="utf-8"))
        self.assertEqual(bilan["controle"], {"cas": {"derive": 0, "citation": 1, "doublon": 1, "role": 0}, "total": 2, "nouveaux": 2})
        md = sorted(runs.glob("*.json"))[-1].with_suffix(".md").read_text(encoding="utf-8")
        self.assertIn("Contrôle de la base : 2 cas à relire", md)
        self.assertIn("m-roussel-0001", md)
        self.assertEqual(len(list(runs.glob("controle_*.md"))), 1)
        self.assertEqual(self.run_cli("mise-a-jour"), 0)
        bilan = json.loads(sorted(runs.glob("*.json"))[-1].read_text(encoding="utf-8"))
        self.assertEqual((bilan["controle"]["total"], bilan["controle"]["nouveaux"]), (2, 0))
        apres = json.loads(chemin.read_text(encoding="utf-8"))["mesures"]
        self.assertEqual([m["versions"] for m in apres], [m["versions"] for m in base["mesures"]])


if __name__ == "__main__":
    unittest.main()
