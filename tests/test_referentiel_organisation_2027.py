"""Referentiel Q2 v8 : conduite des lots, dossiers isoles des juges. Reponses inventees, aucun reseau."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import referentiel_confrontation_2027 as CF
import referentiel_organisation_2027 as O
import referentiel_q2_2027 as R
import referentiel_retour_2027 as RR
import test_referentiel_q2_2027 as T

NOTES = Path(__file__).resolve().parent.parent / "docs/notes/referentiel_q2_v8_2027"


class Lots(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.racine, self.base = Path(self.tmp.name) / "projet", Path(self.tmp.name) / "neutre"
        self.q, self.lots = R.questionnaire(), {}
        jeux = {"pilote": ["pilote-01"], "developpement": ["lot-01", "lot-02", "lot-03"], "difficulte": ["difficulte-01"], "confirmation_scellee": ["lot-11"]}
        for n, nom in enumerate(x for v in jeux.values() for x in v):
            items = {f"m-inventee-{100 * n + i:04d}": T.item(100 * n + i) for i in range(2)}
            self.lots[nom] = R.fabriquer_lot(nom, list(items), items, T.SEL, self.q["empreinte"])
            R.ecrire_json(self.racine / R.PRIVE / "lots" / f"{nom}.json", self.lots[nom])
        R.ecrire_json(self.racine / R.PARTAGE / "questionnaire.json", self.q)
        R.ecrire_json(self.racine / R.PARTAGE / "manifeste.json", {"jeux": jeux, "lots": {n: {"empreinte": x["empreinte"]} for n, x in self.lots.items()}})

    def etape(self, lot):
        return O.situation(self.racine, self.base, lot)["etape"]

    def annoter(self, lot, j, choix=None):
        """Comme un juge : ecrit son retour dans son dossier et le scelle avec le verificateur qu'il a recu."""
        d = O.dossier_juge(self.base, j, lot)
        r = T.remplir(self.lots[lot], self.q, ("a_eco",), choix or {"eco_depense": "augmente"})
        r["juge"] = j
        R.ecrire_json(d / "retour" / f"{lot}.json", r)
        x = subprocess.run([sys.executable, "-I", "-X", "utf8", "verifier.py", "sceller", f"lots/{lot}.json", f"retour/{lot}.json"], cwd=d,
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(x.returncode, 0, x.stdout + x.stderr)

    def discuter(self, lot):
        """Chaque juge maintient sa reponse a tous les points du tour."""
        n = O.situation(self.racine, self.base, lot)["tour"]
        for j in RR.JUGES:
            d = O.dossier_juge(self.base, j, lot)
            points = R.lire_json(d / f"tour-{n}" / "a_discuter.json")["points"]
            R.ecrire_json(d / f"tour-{n}" / "avis.json", {x["point"]: {"reponse": x["scelles"][j]["reponse"], "certitude": "sure", "autre_possible": None,
                                                                      "appui": "Nous créerons", "motif": "maintenu"} for x in points})
            x = subprocess.run([sys.executable, "-I", "-X", "utf8", "verifier.py", "avis", f"lots/{lot}.json", f"tour-{n}/avis.json", "--points",
                                f"tour-{n}/a_discuter.json"], cwd=d, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(x.returncode, 0, x.stdout + x.stderr)

    def clore(self, lot):
        for j in RR.JUGES:
            self.annoter(lot, j)
        O.avancer(self.racine, self.base)
        while self.etape(lot) != "clos":
            self.discuter(lot)
            O.avancer(self.racine, self.base)

    def test_dossier_isole(self):
        O.ouvrir(self.racine, self.base, "lot-01")
        for j in RR.JUGES:
            d = O.dossier_juge(self.base, j, "lot-01")
            self.assertEqual({str(p.relative_to(d)).replace("\\", "/") for p in d.rglob("*") if p.is_file()},
                             {"CONSIGNES.md", "A_COLLER.md", "questionnaire.json", "verifier.py", "lots/lot-01.json"})
            tout = "".join(p.read_text(encoding="utf-8") for p in d.rglob("*") if p.is_file())
            self.assertNotIn("lot-02", tout)
            self.assertIsNone(R.UID.search(tout))
            self.assertIsNone(R.MODELES.search((d / "CONSIGNES.md").read_text(encoding="utf-8") + (d / "A_COLLER.md").read_text(encoding="utf-8")))
        (self.base / "CLAUDE.md").write_text("x", encoding="utf-8")
        with self.assertRaises(SystemExit):
            R.isole(self.base / "juge-x" / "lot-02")

    def test_ordre_et_nombre_de_lots_ouverts(self):
        for lot in ("lot-02", "lot-11", "inconnu"):
            with self.assertRaises(SystemExit):
                O.ouvrir(self.racine, self.base, lot)
        O.ouvrir(self.racine, self.base, "lot-01")
        with self.assertRaises(SystemExit):
            O.ouvrir(self.racine, self.base, "lot-01")
        self.annoter("lot-01", "dot")
        self.assertIn("pas encore scellé", O.avancer(self.racine, self.base)[-1])   # un seul sceau : rien ne bouge
        self.assertEqual((self.etape("lot-01"), self.etape("lot-02")), ("annotation", "pas ouvert"))
        self.annoter("lot-01", "claude")
        O.avancer(self.racine, self.base)
        self.assertEqual((self.etape("lot-01"), self.etape("lot-02")), ("discussion", "annotation"))
        for j in RR.JUGES:
            self.annoter("lot-02", j)
        self.assertIn("lots en cours", O.avancer(self.racine, self.base)[-1])
        self.discuter("lot-01")
        O.avancer(self.racine, self.base)
        self.assertEqual((self.etape("lot-01"), self.etape("lot-03")), ("clos", "annotation"))

    def test_tout_le_parcours_puis_confirmation(self):
        O.ouvrir(self.racine, self.base, "lot-01")
        with self.assertRaises(SystemExit):
            CF.clore_developpement(self.racine)
        for lot in ("lot-01", "lot-02", "lot-03", "difficulte-01"):
            self.clore(lot)
        self.assertEqual(self.etape("lot-11"), "pas ouvert")
        self.assertIn("confirmation scellee", O.avancer(self.racine, self.base)[-1])
        self.assertFalse(O.dossier_juge(self.base, "dot", "lot-11").exists())
        CF.clore_developpement(self.racine)
        O.avancer(self.racine, self.base)
        self.assertEqual(self.etape("lot-11"), "annotation")
        self.assertTrue((self.racine / CF.DOSSIER / "lot-01" / "avis-dot-01.json").exists())

    def test_retour_modifie_apres_le_sceau(self):
        O.ouvrir(self.racine, self.base, "lot-01")
        for j in RR.JUGES:
            self.annoter("lot-01", j)
        f = O.dossier_juge(self.base, "dot", "lot-01") / "retour" / "lot-01.json"
        f.write_text(f.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            O.avancer(self.racine, self.base)
        self.assertFalse((self.racine / CF.DOSSIER / "lot-01").exists())

    def test_regle_d_arret(self):
        def reference(n_flous):
            cases = lambda flou: {c: {"statut": CF.INDETERMINE if flou and c == "a_eco" else CF.CONSENSUS} for c in self.q["conditions"]}   # noqa: E731
            return {"fiches": {f"F{i}": {"reponses": cases(i < n_flous)} for i in range(12)}}
        for lot, n in (("lot-01", 2), ("lot-02", 2)):
            R.ecrire_json(self.racine / CF.DOSSIER / lot / "reference.json", reference(n))
        self.assertIsNone(O.alerte(self.racine))   # trop tot : 24 fiches
        R.ecrire_json(self.racine / CF.DOSSIER / "lot-03" / "reference.json", reference(0))
        self.assertIn("a_eco (4 fiches sur 36)", O.alerte(self.racine))
        R.ecrire_json(self.racine / CF.DOSSIER / "lot-02" / "reference.json", reference(1))
        self.assertIsNone(O.alerte(self.racine))   # 3 sur 36

    def test_avancer_sans_ouvrir(self):
        """Le lot scelle est compare et discute jusqu'a sa cloture ; le lot suivant ne s'ouvre a aucun moment."""
        O.ouvrir(self.racine, self.base, "lot-01")
        self.annoter("lot-01", "dot")
        O.avancer(self.racine, self.base, sans_ouvrir=True)
        self.assertEqual(self.etape("lot-01"), "annotation")   # un seul sceau : rien ne bouge
        self.annoter("lot-01", "claude", {"eco_depense": "reduit"})
        self.assertIn("lot-02 : laissé fermé.", O.avancer(self.racine, self.base, sans_ouvrir=True))
        self.assertEqual(self.etape("lot-01"), "discussion")
        while self.etape("lot-01") != "clos":
            self.discuter("lot-01")
            O.avancer(self.racine, self.base, sans_ouvrir=True)
        self.assertEqual(self.etape("lot-02"), "pas ouvert")
        self.assertFalse((self.racine / R.PARTAGE / "lots" / "lot-02.json").exists())
        O.avancer(self.racine, self.base)   # sans l'option, le lot suivant s'ouvre comme avant
        self.assertEqual(self.etape("lot-02"), "annotation")

    def test_suspension(self):
        O.ouvrir(self.racine, self.base, "lot-01")
        d = O.dossier_juge(self.base, "dot", "lot-01")
        (d / "retour" / "lot-01.json").write_text("{}", encoding="utf-8")   # un juge a commence : rien n'est retire
        with self.assertRaises(SystemExit):
            O.suspendre(self.racine, self.base, "essai")
        self.assertTrue((d / "questionnaire.json").exists())
        (d / "retour" / "lot-01.json").unlink()
        self.assertEqual(O.suspendre(self.racine, self.base, "essai"), ["lot-01"])
        self.assertFalse(d.exists() or (self.racine / R.PARTAGE / "lots" / "lot-01.json").exists())
        self.assertTrue((self.racine / R.PRIVE / "lots" / "lot-01.json").exists())
        self.assertIn("SUSPENDU", O.avancer(self.racine, self.base)[-1])
        self.assertIn("SUSPENDU", O.tableau(self.racine, self.base)[0])
        (self.racine / R.SORTIE / "suspension.json").unlink()
        O.ouvrir(self.racine, self.base, "lot-01")
        self.assertEqual(self.etape("lot-01"), "annotation")

    def test_etat_sans_reponse(self):
        O.ouvrir(self.racine, self.base, "lot-01")
        for j in RR.JUGES:
            self.annoter("lot-01", j)
        texte = "\n".join([*O.avancer(self.racine, self.base), *O.tableau(self.racine, self.base)])
        self.assertNotIn("eco", texte)
        self.assertNotRegex(texte, "|".join(f["id"] for f in self.lots["lot-01"]["fiches"]))


class Consignes(unittest.TestCase):
    def test_memes_regles_de_jugement_que_le_pilote(self):
        """Seul le mode d'emploi change apres le pilote : la partie qui dit comment juger est la meme, au caractere pres."""
        def jugement(nom):
            return re.search(r"## Ce que tu juges.*?(?=## Rendre et sceller)", (NOTES / nom).read_text(encoding="utf-8"), re.S)[0]
        self.assertEqual(jugement("CONSIGNES.md"), jugement("CONSIGNES_LOTS.md"))
        self.assertGreater(len(jugement("CONSIGNES.md")), 2000)

    def test_squelette_accepte(self):
        x = json.loads(re.findall(r"```json\n(.*?)```", (NOTES / "CONSIGNES_LOTS.md").read_text(encoding="utf-8"), re.S)[-1])
        g = RR.gabarit({"lot": "x", "empreinte": "y", "fiches": [{"id": "z"}]}, R.questionnaire())
        self.assertEqual((set(x), set(x["fiches"][0])), (set(g), set(g["fiches"][0])))


if __name__ == "__main__":
    unittest.main()
