"""A15 : calibration des deux textes de a_eco. Fiches et reponses inventees, aucun reseau."""
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

import calibration_a_eco_2027 as C
import essai_q2_2027 as E
import etalons_a_eco_2027 as A15
import referentiel_q2_2027 as R
import referentiel_retour_2027 as RR
import test_referentiel_q2_2027 as T

PHRASES = {"resultat": "Améliorer le niveau en maths.", "tranche": "Défendre la protection sociale.", "argent": "Porter le budget à 3 milliards d'euros.",
           "cout": "Lancer un observatoire des forêts.", "gestion": "Nationaliser les autoroutes.", "temoin": "Organiser un référendum."}


def monde(n=600):
    lignes, textes = {}, {}
    for i in range(n):
        u, f = f"m-inventee-{i:04d}", C.FAMILLES[i % 6]
        textes[u] = {"title": f"Titre {i}", "description": PHRASES[f]}
        lignes[u] = {"candidat": f"c{i // 6 % 15}", "theme": "ecologie", "lieu": [f"doc{i // 40}", "s1", 1300 * (i % 40)],
                     "exclue": "deja_vue" if i % 25 == 0 else None, "grappe": u if i % 25 else None}
    return lignes, textes


class Tirage(unittest.TestCase):
    def test_familles(self):
        for f, d in PHRASES.items():
            self.assertEqual(C.famille("ecologie", {"title": "", "description": d}), f)
        self.assertIsNone(C.famille("sante", {"title": "", "description": PHRASES["argent"]}))

    def test_effectifs_et_exclusions(self):
        lignes, textes = monde()
        pris = {u for i, u in enumerate(lignes) if i % 7 == 1 and lignes[u]["exclue"] is None}
        voisine = next(u for u in lignes if u not in pris and lignes[u]["exclue"] is None)
        lignes[voisine]["grappe"] = next(iter(pris))
        x = C.tirer(lignes, textes, pris)
        a, b = (x["series"][s] for s in C.SERIES)
        self.assertEqual(Counter(a.values()), Counter({f: 4 for f in C.FAMILLES}))
        self.assertEqual(Counter(b.values()), Counter({f: 4 for f in C.FAMILLES}))
        self.assertFalse(set(a) & set(b) or (set(a) | set(b)) & (pris | {voisine}))
        self.assertTrue(all(lignes[u]["exclue"] is None for u in (*a, *b)))
        for f in C.FAMILLES:
            self.assertEqual(len({lignes[u]["candidat"] for s in (a, b) for u, y in s.items() if y == f}), 8)
        self.assertEqual(C.tirer(json.loads(json.dumps(lignes)), textes, pris), x)


class Textes(unittest.TestCase):
    def test_seuls_les_textes_amendes_changent(self):
        x = A15.lire()
        a, n = C.questionnaire("ancien", x), C.questionnaire("nouveau", x)
        q = R.questionnaire()
        g = E.gel_v8()
        self.assertEqual({k: a["conditions"]["a_eco"][k] for k in ("oui", "non")}, {k: g["conditions"]["a_eco"][k] for k in ("oui", "non")})
        self.assertIn("objectif seulement annoncé", a["conditions"]["a_eco"]["question"])
        # le questionnaire code est, mot pour mot, celui que les deux juges ont teste ; q3 a change `eco_marche` ensuite (test_grille_q3_2027)
        restent = [k for k in n["questions"] if k != "eco_marche"]
        self.assertEqual((n["conditions"]["a_eco"], [n["questions"][k] for k in restent]), (q["conditions"]["a_eco"], [q["questions"][k] for k in restent]))
        self.assertIn("eco_depense", restent)
        self.assertNotEqual(a["conditions"], n["conditions"])
        self.assertNotIn("objectif seulement annoncé", n["conditions"]["a_eco"]["question"])
        change = [(k, o) for k in a["questions"] for o, t in a["questions"][k]["options"].items() if n["questions"][k]["options"][o] != t]
        self.assertEqual(change, [("eco_depense", "inchange")])
        self.assertEqual(a["regles"], n["regles"])
        self.assertFalse([m for m in ("A15", "ancien", "nouveau") if m in json.dumps({k: v for k, v in n.items() if k not in ("conditions", "questions")})])

    def test_consignes(self):
        t = C.consignes()
        self.assertNotIn("13 conditions", t)
        self.assertIn("une condition, quatre questions", t)


class Mesures(unittest.TestCase):
    def test_direction(self):
        d = lambda **k: C.direction({"a_eco": "oui", "eco_depense": "augmente", "eco_marche": "inchange", "eco_transfert": "neutre", "eco_destination": "services_personnes", **k})  # noqa: E731
        self.assertEqual((d(), d(eco_destination="regalien"), d(eco_depense="reduit"), d(a_eco="non"), d(a_eco="indetermine"), d(eco_depense="indetermine")),
                         (-1, 0, 1, 0, 0, 0))

    def test_criteres(self):
        bon = {"accords": 21, "indeterminees": 1, "ecarts_de_note": 2}
        self.assertTrue(all(C.verdict({"ancien": {**bon, "accords": 20}, "nouveau": bon}).values()))
        for k, v in (("accords", 20), ("indeterminees", 2), ("ecarts_de_note", 3)):
            self.assertFalse(all(C.verdict({"ancien": {**bon, "accords": 10}, "nouveau": {**bon, k: v}}).values()))
        self.assertFalse(all(C.verdict({"ancien": {**bon, "accords": 22}, "nouveau": bon}).values()))


class Parcours(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.racine, self.base = Path(self.tmp.name) / "projet", Path(self.tmp.name) / "neutre"
        self.uids = {s: {f"m-inventee-{100 * int(s) + i:04d}": C.FAMILLES[i % 6] for i in range(24)} for s in C.SERIES}
        R.ecrire_json(self.racine / C.PRIVE / "tirage.json", {"series": self.uids})
        R.ecrire_json(self.racine / C.PRIVE / "items.json", {u: T.item(int(u[-4:])) for s in self.uids.values() for u in s})
        R.ecrire_json(self.racine / C.PRIVE / "noms.json", ["Dupont"])
        self.x = {**A15.lire(), "sens_valide": True, "redaction_arretee": True}

    def ouvrir(self, serie="1"):
        with mock.patch.object(C.A15, "lire", return_value=self.x):
            return C.ouvrir(self.racine, self.base, serie)

    def repondre(self, j, p, ouvertes):
        """Remplit le retour comme un juge ; `ouvertes` : nombre de fiches ou a_eco vaut oui."""
        lot = C.nom_lot("1", p)
        d = C.dossier_juge(self.base, j, lot)
        contenu, q = RR.lire(d / "lots" / f"{lot}.json"), RR.lire(d / "questionnaire.json")
        r = RR.gabarit(contenu, q)
        r.update(juge=j, modele="invente")
        sel = R.lire_json(self.racine / C.PRIVE / "envoi-1.json")["sels"][f"{lot}.{j}"]
        oui = {R.identifiant(sel, u) for u in list(self.uids["1"])[:ouvertes]}
        case = lambda v: {"reponse": v, "certitude": "sure", "autre_possible": None, "appui": "Nous créerons", "motif": "essai"}  # noqa: E731
        for f in r["fiches"]:
            f["conditions"]["a_eco"] = case("oui" if f["id"] in oui else "non")
            if f["id"] in oui:
                f["reponses"] = {k: case(v) for k, v in (("eco_depense", "augmente"), ("eco_marche", "inchange"), ("eco_transfert", "neutre"), ("eco_destination", "services_personnes"))}
            f.update(extraction={"etat": "saine", "motif": None}, texte_suffisant={"reponse": "oui", "manque": None}, auteur_reconnu=False)
        R.ecrire_json(d / "retour" / f"{lot}.json", r)
        x = subprocess.run([sys.executable, "-I", "-X", "utf8", "verifier.py", "sceller", f"lots/{lot}.json", f"retour/{lot}.json"], cwd=d,
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(x.returncode, 0, x.stdout + x.stderr)

    def test_rien_ne_s_ouvre_avant_la_redaction(self):
        self.x["redaction_arretee"] = False
        with self.assertRaises(SystemExit):
            self.ouvrir()
        self.assertFalse(self.base.exists())

    def test_dossiers_aveugles(self):
        dossiers = self.ouvrir()
        self.assertEqual(len(dossiers), 4)
        ordre = R.lire_json(self.racine / C.PRIVE / "envoi-1.json")["ordre"]
        self.assertEqual(ordre["dot"], ordre["claude"][::-1])
        ids = []
        for d in dossiers:
            self.assertEqual({p.name for p in d.iterdir()}, {"questionnaire.json", "lots", "verifier.py", "CONSIGNES.md", "A_COLLER.md", "retour", "sceaux"})
            t = "".join(p.read_text(encoding="utf-8") for p in d.rglob("*") if p.is_file())
            self.assertFalse([m for m in ("m-inventee", "A15", "ancien texte", "nouveau texte", "temoin") if m in t])
            ids += [f["id"] for f in RR.lire(next((d / "lots").iterdir()))["fiches"]]
        self.assertEqual(len(set(ids)), 96)   # aucun identifiant commun d'un dossier a l'autre
        with self.assertRaises(SystemExit):
            self.ouvrir("2")   # la reserve attend la premiere comparaison

    def test_comparaison(self):
        self.ouvrir()
        ordre = R.lire_json(self.racine / C.PRIVE / "envoi-1.json")["ordre"]
        ouvertes = {("dot", "ancien"): 12, ("claude", "ancien"): 6, ("dot", "nouveau"): 12, ("claude", "nouveau"): 10}
        for n, (j, p) in enumerate((j, p) for j in RR.JUGES for p in C.PASSES):
            if n == 3:
                with self.assertRaisesRegex(SystemExit, "Rien n'est lu"):
                    C.comparer(self.racine, self.base, "1")
            self.repondre(j, p, ouvertes[j, ordre[j][C.PASSES.index(p)]])
        x = C.comparer(self.racine, self.base, "1")
        self.assertEqual((x["versions"]["ancien"]["accords"], x["versions"]["nouveau"]["accords"]), (18, 22))
        self.assertEqual(x["versions"]["nouveau"]["ecarts_de_note"], 2)
        self.assertTrue(x["reussi"])
        self.assertNotIn("m-inventee", (self.racine / C.DOSSIER / "comparaison-1.json").read_text(encoding="utf-8"))
        d = C.dossier_juge(self.base, "dot", "calibration-1a")
        (d / "questionnaire.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "a changé"):
            C.comparer(self.racine, self.base, "1")


if __name__ == "__main__":
    unittest.main()
