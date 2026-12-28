"""Tirage cible de la relecture humaine (relecture_ciblee_q2_2027, --tirage ciblee). Aucun appel reseau."""
import json
import shutil
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

import questionnaire_q2_2027 as Q2
import relecture_aleatoire_q2_2027 as RA
import relecture_ciblee_q2_2027 as RC
from test_relecture_aleatoire_2027 import ECO, base_factice, reponses_q2

RACINE = Path(__file__).resolve().parents[1]
TITRES = {"salaries": "Hausse du SMIC", "fonctionnaires": "Payer les enseignants", "independants": "Aider les artisans",
          "agriculteurs": "Aider les agriculteurs", "retraites": "Petites retraites", "jeunes": "Bourses étudiantes",
          "familles": "Congé de naissance", "locataires": "Encadrer les loyers", "proprietaires": "Baisser la taxe foncière",
          "chomeurs_allocataires": "Assurance chômage", "tous": "Baisser la TVA"}


def base_ciblee():
    """Pour chaque statut 3 mesures disputees et 3 non ; 12 aides sans effet ; 6 mesures par sujet de societe."""
    base = base_factice()
    modele = base["mesures"][0]
    mesures, n = [], 0

    def ajouter(titre, arbitrage=(), **rep):
        nonlocal n
        n += 1
        m = json.loads(json.dumps(modele))
        cand = ("roussel", "attal", "lisnard")[n % 3]
        m.update(uid=f"m-{cand}-{n:04d}", candidate_id=cand)
        m["versions"][-1].update(title=titre, description="Description.")
        m["annotation"].update(reponses=reponses_q2(**rep), arbitrage=list(arbitrage))
        mesures.append(m)

    for titre in TITRES.values():
        for i in range(6):
            ajouter(titre, ["revenus"] if i % 2 else [], **{**ECO, RA.CLASSES[0]: "gagne"})
    for _ in range(12):
        ajouter("Supprimer l'AME", droits_statut="restreint")
    for titre in ("Dissoudre la BRAV-M et la BAC", "Supprimer les remises de peine", "Réseaux sociaux interdits avant 15 ans"):
        for _ in range(6):
            ajouter(titre)
    base["mesures"] = mesures
    return base


@mock.patch.object(Q2, "REVENUS_RETENUS", True)   # tirage du 2026-12-13, fait avant que q3 separe les revenus
class TirageCibleTests(unittest.TestCase):
    def setUp(self):
        self.base = base_ciblee()
        self.pop = RA.population(self.base, None)
        self.mesures = {m["uid"]: m for m in self.base["mesures"]}

    def test_statut_approche(self):
        for s, t in TITRES.items():
            self.assertEqual(RC.statut_approche(t), s, t)
        self.assertIsNone(RC.statut_approche("Aider les retraités et les étudiants"))
        self.assertEqual(RC.statut_approche("Pension alimentaire automatique"), "tous")

    def test_quarante_fiches_reparties(self):
        tires, j = RC.tirer(RC.cases(self.pop, self.mesures, set()))
        self.assertEqual((len(tires), j["taille_prevue"], len({x["uid"] for x in tires})), (40, 40, 40))
        c = Counter(x["strate"] for x in tires)
        self.assertEqual((c["aides"], c["societe|police"], c["societe|peines"], c["societe|en_ligne"]), (8, 4, 2, 4))
        self.assertTrue(all(c[f"menages|{s}|{d}"] == 1 for s in TITRES for d in ("dispute", "accord")))
        self.assertLessEqual(max(j["par_candidat"].values()) - min(j["par_candidat"].values()), 2)
        encore, _ = RC.tirer(RC.cases(list(reversed(self.pop)), self.mesures, set()))
        self.assertEqual([x["uid"] for x in tires], [x["uid"] for x in encore])

    def test_exclusion_et_case_vide(self):
        sans = {m["uid"] for m in self.base["mesures"] if m["versions"][-1]["title"] == TITRES["salaries"]
                and "revenus" in m["annotation"]["arbitrage"]}
        tires, j = RC.tirer(RC.cases(self.pop, self.mesures, sans))
        self.assertFalse(sans & {x["uid"] for x in tires})
        self.assertEqual(j["strates"]["menages|salaries|accord"]["fiches"], 2)   # la case voisine complete
        self.assertEqual(len(tires), 40)


class PreparerCibleTests(unittest.TestCase):
    def test_page_v8_neutre_et_a_part(self):
        with tempfile.TemporaryDirectory() as d:
            racine = Path(d)
            (racine / "donnees").mkdir()
            (racine / "donnees" / "base_2027.json").write_text(json.dumps(base_ciblee()), encoding="utf-8")
            shutil.copy(RACINE / RA.QUESTIONS_V8, racine / RA.QUESTIONS_V8)
            refs = lambda _r, uids: {u: {"publiee": reponses_q2(**ECO), "lecteur1": None, "lecteur2": None,  # noqa: E731
                                         "arbitrage": []} for u in uids}
            RA.preparer(racine, 12, 3, refs=refs)
            hasard = {f["uid"] for f in json.loads((racine / RA.DOSSIER / "tirage.json").read_text(encoding="utf-8"))["fiches"]}
            avant = {p.name: p.read_bytes() for p in (racine / RA.DOSSIER).iterdir()}
            j = RA.preparer(racine, refs=refs, tirage="ciblee")
            self.assertEqual(j["graine"], RC.GRAINE)
            self.assertEqual(avant, {p.name: p.read_bytes() for p in (racine / RA.DOSSIER).iterdir()})
            x = json.loads((racine / RA.DOSSIER_CIBLEE / "donnees.json").read_text(encoding="utf-8"))
            self.assertEqual((x["sorte"], x["questionnaire"]), ("ciblee", "v8"))
            self.assertIn("statut_menages", x["questions"])
            self.assertFalse(hasard & {f["uid"] for f in x["fiches"]})
            self.assertTrue(all(f["id"] == f"ciblee:{f['uid']}" for f in x["fiches"]))
            texte = json.dumps({"fiches": x["fiches"], "mesures": x["mesures"]})
            for cle in ('"axe"', '"strate"', "dispute", '"arbitree"'):
                self.assertNotIn(cle, texte)
            self.assertIn("<title>Relecture, troisième lot</title>",
                          (racine / RA.DOSSIER_CIBLEE / "relecture.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
