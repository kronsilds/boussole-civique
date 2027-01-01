import hashlib
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import paquet_constellation_2027 as P

PAGE = '<link rel="canonical" href="https://exemple.fr/"><h2>Mentions légales</h2><p>Hébergeur : exemple</p>'


def exemple():
    return {"meta": {"genere_le": "2026-11-23T21:16:00+00:00"},
            "schema": {k: {"label": k, "range": [-100, 100], "low_label": "bas", "high_label": "haut"}
                       for k in P.presse.AXES},
            "candidates": [{"id": "a", "name": "A", "status": "declare"}],
            "themes": [{"id": "sante", "label": "Santé"}],
            "proposals": [{"id": "m", "c": "a", "t": "sante", "title": "=test", "quote": "extrait privé",
                           "v": {"eco": -13, "soc": 0}, "desc": "Santé ; soins", "lec": {"arb": 1}}]}


CAPTURES = {"captures_le": "2026-12-24", "corpus": "2026-12-23T21:42:57+00:00",
            "video": {"secondes": 88, "legendes": [[0.0, "La carte"], [65.4, "Vérifier <la source>"]]}}


class PaquetTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        for f, texte in (("serveur_constellation_2027.py", "# s"), ("contributions_2027.py", "# c"), ("relecture_site_2027.py", "# r"), ("pages_candidats_2027.py", "# p"), ("recherche_semantique_2027.py", "# q"), ("mesure_2027.py", "# m"), ("programmes_site_2027.py", "# g"),
                         ("web/constellation_2027.html", PAGE), ("web/partage_2027.png", "png"),
                         ("donnees/donnees_interface_2027.json", json.dumps(exemple())),
                         *((f, "exemple") for f in P.presse.ENTREES), (P.presse.CAPTURES, json.dumps(CAPTURES)),
                         ("donnees/sources_2027.json", json.dumps({"ajouts": [{"url": "https://exemple.fr/a", "note": "interne"},
                                                                              {"url": "file:///D:/depot.pdf"}]})),
                         (".env", "SECRET=1"), *((f, "/* a */") for f in P.ANNEXES + P.ANNEXES_PAGES), ("donnees/base_2027.json", "{}"), ("donnees/cache_lecture_q2_2027.json", "{}")):
            (self.dir / f).parent.mkdir(parents=True, exist_ok=True)
            (self.dir / f).write_text(texte, encoding="utf-8")

    def test_only_listed_files_are_packaged(self):
        self.assertEqual(P.controler(self.dir), [])
        sortie = self.dir / P.SORTIE
        (sortie).mkdir(parents=True)
        (sortie / "ancien.txt").write_text("x", encoding="utf-8")
        publies = P.construire(self.dir, sortie)
        trouves = sorted(f.relative_to(sortie).as_posix() for f in sortie.rglob("*") if f.is_file())
        self.assertEqual(trouves, sorted([*publies, "SHA256SUMS"]))
        self.assertEqual(json.loads((sortie / P.SOURCES).read_text(encoding="utf-8")), {"ajouts": [{"url": "https://exemple.fr/a"}]})
        lignes = (sortie / "SHA256SUMS").read_bytes().decode("ascii").splitlines()
        self.assertEqual(len(lignes), len(publies))
        for ligne in lignes:
            empreinte, f = ligne.split("  ")
            self.assertEqual(hashlib.sha256((sortie / f).read_bytes()).hexdigest(), empreinte)

    def test_donnees_de_l_extension_sur_demande_et_du_meme_export(self):
        import gzip
        sortie, dossier = self.dir / P.SORTIE, self.dir / "ext"
        (dossier / "1").mkdir(parents=True)
        lot = gzip.compress(b'{"schema": 1}')
        dit = {"sha256": hashlib.sha256(lot).hexdigest(), "taille": len(lot), "instantane": hashlib.sha256((self.dir / P.FICHIERS[3]).read_bytes()).hexdigest()}
        ecrire = lambda d, l=lot: ((dossier / "1/lot.json.gz").write_bytes(l), (dossier / "1/manifeste.json").write_text(json.dumps(d)))
        ecrire(dit)
        self.assertEqual(P.controler_extension(self.dir, dossier), [])
        self.assertFalse([f for f in P.construire(self.dir, sortie) if "extension" in f])   # jamais sans l'avoir demande
        self.assertEqual([f for f in P.construire(self.dir, sortie, extension=dossier) if "extension" in f], list(P.DONNEES_EXTENSION))
        self.assertEqual((sortie / P.DONNEES_EXTENSION[0]).read_bytes(), lot)
        ecrire({**dit, "instantane": "0" * 64})
        self.assertIn("autre export", P.controler_extension(self.dir, dossier)[0])
        ecrire(dit, lot + b"x")
        self.assertIn("ne decrit pas", P.controler_extension(self.dir, dossier)[0])
        fuite = gzip.compress(b"file:///D:/x")
        ecrire({**dit, "sha256": hashlib.sha256(fuite).hexdigest(), "taille": len(fuite)}, fuite)
        self.assertIn("chemin local", P.controler_extension(self.dir, dossier)[0])
        self.assertIn("illisibles", P.controler_extension(self.dir, self.dir / "absent")[0])

    def test_le_serveur_demarre_avec_les_seuls_modules_du_paquet(self):
        """Un module du serveur qui en importe un autre, absent du paquet, empecherait le site de demarrer."""
        racine = Path(P.__file__).resolve().parent
        with tempfile.TemporaryDirectory() as seul:
            for f in P.FICHIERS:
                if f.endswith(".py"):
                    shutil.copyfile(racine / f, Path(seul) / f)
            r = subprocess.run([sys.executable, "-B", "-E", "-c", "import serveur_constellation_2027"], cwd=seul,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-600:])

    def test_review_files_are_optional_and_go_together(self):
        self.assertNotIn(P.RELECTURE[0], P.construire(self.dir, self.dir / P.SORTIE))
        (self.dir / P.RELECTURE[0]).write_text("<p>relecture</p>", encoding="utf-8")
        self.assertTrue(any("Relecture incomplete" in e for e in P.controler(self.dir)))
        (self.dir / P.RELECTURE[1]).write_text("{}", encoding="utf-8")
        (self.dir / "donnees/relecture_liens_2027.json").write_text("{}", encoding="utf-8")
        self.assertEqual(P.controler(self.dir), [])
        publies = P.construire(self.dir, self.dir / P.SORTIE)
        self.assertLessEqual(set(P.RELECTURE), set(publies))
        self.assertFalse((self.dir / P.SORTIE / "donnees/relecture_liens_2027.json").exists())

    def test_search_index_is_sent_only_when_the_server_has_another(self):
        self.assertNotIn(P.INDEX_RECHERCHE[0], P.construire(self.dir, self.dir / P.SORTIE))
        for f in P.INDEX_RECHERCHE:
            (self.dir / f).write_text("index", encoding="utf-8")
        self.assertLessEqual(set(P.INDEX_RECHERCHE), set(P.construire(self.dir, self.dir / P.SORTIE)))
        meme = hashlib.sha256(b"index").hexdigest()
        self.assertNotIn(P.INDEX_RECHERCHE[0], P.construire(self.dir, self.dir / P.SORTIE, meme))

    def test_robots_and_sitemap_follow_canonical_address(self):
        sortie = self.dir / P.SORTIE
        self.assertIn(P.PLAN_SITE, P.construire(self.dir, sortie))
        self.assertIn("Sitemap: https://exemple.fr/sitemap.xml", (sortie / P.ROBOTS).read_text(encoding="utf-8"))
        self.assertIn("<loc>https://exemple.fr/</loc><lastmod>2026-11-23</lastmod>",
                      (sortie / P.PLAN_SITE).read_text(encoding="utf-8"))

    def test_sitemap_lists_candidate_pages(self):
        export = exemple()
        (self.dir / "donnees/donnees_interface_2027.json").write_text(json.dumps(export), encoding="utf-8")
        P.construire(self.dir, self.dir / P.SORTIE)
        plan = (self.dir / P.SORTIE / P.PLAN_SITE).read_text(encoding="utf-8")
        for chemin in ("presse", "candidats/", "candidats/a", "candidats/a/sante", "themes/", "themes/sante"):
            self.assertIn(f"<loc>https://exemple.fr/{chemin}</loc>", plan)

    def test_presse_fiches_sans_poids_propre(self):
        """Toutes les fiches restent dans les fichiers ouverts, avec leur role ; les chiffres ne comptent que les principales."""
        d = exemple()
        d["proposals"] += [{**d["proposals"][0], "id": "r", "ro": "reprise", "rv": "m"},
                           {**d["proposals"][0], "id": "s", "ro": "sans_mesure", "t": None}]
        (self.dir / P.FICHIERS[3]).write_text(json.dumps(d), encoding="utf-8")
        P.construire(self.dir, self.dir / P.SORTIE)
        js = json.loads((self.dir / P.SORTIE / "diffusion-atlas/presse/atlas-2027.json").read_bytes())
        self.assertEqual((js["meta"]["propositions"], js["meta"]["lignes"], js["meta"]["fiches_rattachees"],
                          js["meta"]["fiches_sans_mesure"], sum(js["meta"]["etats_publication"].values())), (1, 3, 1, 1, 1))
        m, r, s = js["propositions"]
        self.assertEqual([(x["role"], x["compte_avec"], x["theme"]) for x in (m, r, s)],
                         [("principale", None, "Santé"), ("reprise", "m", "Santé"), ("sans_mesure", None, None)])
        self.assertEqual([x["url_fiche"].split("exemple.fr/")[1] for x in (m, r, s)],
                         ["candidats/a/sante#m", "candidats/a/sante#r", "candidats/a#s"])
        self.assertLessEqual(set(m), set(js["champs"]))

    def test_presse_meme_instantane_et_relecture(self):
        sortie = self.dir / P.SORTIE
        pr = self.dir / "diffusion-atlas"
        pr.mkdir()
        (pr / "brouillon.md").write_text("interne")
        (self.dir / P.presse.MODELE).write_text("$version $validations_humaines_datees $en_revision")
        publies = P.construire(self.dir, sortie)
        self.assertEqual(set(P.presse.publics()), {f for f in publies if f.startswith("diffusion-atlas/")})
        fichiers = sortie / "diffusion-atlas/presse"
        js = json.loads((fichiers / "atlas-2027.json").read_bytes())
        manifeste = json.loads((fichiers / "manifest.json").read_bytes())
        self.assertEqual(js["meta"], manifeste["meta"])
        for nom, info in manifeste["fichiers"].items():
            self.assertEqual(P.presse.empreinte(fichiers / nom), info["sha256"])
        ligne = js["propositions"][0]
        self.assertNotIn("extrait privé", str(js))
        self.assertEqual(ligne["url_fiche"], "https://exemple.fr/candidats/a/sante#m")
        self.assertEqual(ligne["etat_publication"], "sans_badge")
        self.assertIsNone(ligne["date_validation_humaine"])
        with (fichiers / "atlas-2027.csv").open(encoding="utf-8-sig", newline="") as f:
            row, = csv.DictReader(f, delimiter=";")
        self.assertEqual(list(row), list(ligne))
        self.assertEqual([row[k] for k in ("titre", "resume", "axe_eco", "axe_soc", "axe_inst")],
                         ["'=test", "Santé ; soins", "-13", "0", ""])
        self.assertEqual(ligne["titre"], "=test")
        self.assertEqual(row["version"], js["meta"]["version"])
        d = exemple()
        d["proposals"][0].update(badge="en_revision", lec={"val": "2026-11-21"})
        (self.dir / P.FICHIERS[3]).write_text(json.dumps(d))
        P.construire(self.dir, sortie)
        maj = json.loads((fichiers / "atlas-2027.json").read_bytes())
        self.assertNotEqual(maj["meta"]["version"], row["version"])
        self.assertEqual(maj["propositions"][0]["date_validation_humaine"], "2026-11-21")
        self.assertEqual((fichiers.parent / "presse.html").read_text(), maj["meta"]["version"] + " 1 1")
        d["proposals"] *= 2
        with self.assertRaises(ValueError):
            list(P.presse.lignes(d, "https://exemple.fr/", "v"))

    def test_schema_3_revenus_experimentaux_q3_et_compatibilite(self):
        d = exemple()
        d["meta"]["formules_q2"] = {"revenus": "deux_lecteurs"}
        d["meta"]["methodes"] = {"q3-v1": 1}
        d["proposals"][0]["v"].update(revenu_position=-30, revenu_effet=0, revenu_redistrib=None)
        (self.dir / P.FICHIERS[3]).write_text(json.dumps(d), encoding="utf-8")
        P.construire(self.dir, self.dir / P.SORTIE)
        fichiers = self.dir / P.SORTIE / "diffusion-atlas/presse"
        js = json.loads((fichiers / "atlas-2027.json").read_bytes())
        manifeste = json.loads((fichiers / "manifest.json").read_bytes())
        clefs = ["axe_" + a for a in P.presse.AXES_REVENUS]
        self.assertEqual(js["meta"]["schema"], 3)
        self.assertEqual(js["meta"]["axes_experimentaux"], clefs)
        self.assertEqual(js["meta"]["revenus_mode"], "deux_lecteurs")
        ligne = js["propositions"][0]
        self.assertEqual(list(ligne)[-3:], clefs)  # colonnes ajoutées à la fin, sans renommer les précédentes
        self.assertEqual([ligne[k] for k in clefs], [-30, 0, None])
        with (fichiers / "atlas-2027.csv").open(encoding="utf-8-sig", newline="") as f:
            row, = csv.DictReader(f, delimiter=";")
        self.assertEqual(list(row), list(ligne))
        self.assertEqual([row[k] for k in clefs], ["-30", "0", ""])
        for k in clefs:
            self.assertIn("axe expérimental Q3", js["champs"][k])
            self.assertIn("ce n’est pas une preuve d’absence d’effet", js["champs"][k])
        self.assertEqual(manifeste["meta"], js["meta"])
        self.assertIn("Le schéma 3 conserve toutes les colonnes du schéma 2", (fichiers / "LISEZ-MOI.txt").read_text(encoding="utf-8"))
        # Un export d'une grille antérieure reste convertible, sans attribuer ses anciens résultats à Q3.
        d["meta"].pop("formules_q2")
        ancien = next(P.presse.lignes(d, "https://exemple.fr/", "v"))
        self.assertEqual([ancien[k] for k in clefs], [None, None, None])
        for a in P.presse.AXES_REVENUS:
            d["schema"].pop(a)
        self.assertEqual(list(P.presse.dictionnaire(d["schema"]))[-3:], clefs)

    def test_page_presse_reelle(self):
        """La vraie page, avec ses médias : aucun champ oublié, aucun lien vers un fichier que le serveur ne publie pas."""
        racine = Path(__file__).resolve().parents[1]
        shutil.copyfile(racine / P.presse.MODELE, self.dir / P.presse.MODELE)
        d = exemple()
        d["meta"]["relecture_aleatoire"] = {"publiable": True, "relues": 120, "global": {"justes": 258, "lues": 466},
                                            "fidelite": {"fideles": 116, "lues": 120}}
        (self.dir / P.FICHIERS[3]).write_text(json.dumps(d))
        P.construire(self.dir, self.dir / P.SORTIE)
        page = (self.dir / P.SORTIE / "diffusion-atlas/presse.html").read_text(encoding="utf-8")
        cites = set(re.findall(r'(?:src|href|poster)="presse/([^"]+)"', page)) | set(re.findall(r'/presse/([\w.-]+)"', page))
        self.assertEqual(cites, set(P.presse.RESSOURCES_PRESSE))
        self.assertNotRegex(page, r"\$\w")
        for texte in ("enregistrée le 24 décembre 2026", "données du 23 décembre 2026", "Démonstration, 1\u00a0min 28\u00a0s, sans son",
                      "<span>1:05</span> Vérifier &lt;la source&gt;"):
            self.assertIn(texte, page, texte)
        self.assertIn("contrôles historiques", page)
        self.assertNotIn("258 cas sur 466", page)
        self.assertNotIn("55\u00a0%", page)
        d["meta"]["formules_q2"] = {"revenus": "deux_lecteurs"}
        texte_q3 = P.presse.relecture_au_hasard(d)
        self.assertIn("25 cas sur 28", texte_q3)
        self.assertIn("Aucun taux de fiabilité général n’est établi pour Q3", texte_q3)
        self.assertNotIn("258 cas sur 466", texte_q3)
        self.assertNotIn("55\u00a0%", texte_q3)
        self.assertIn('preload="none"', page)   # la vidéo n'est chargée qu'à la demande
        d["meta"]["relecture_aleatoire"]["publiable"] = False
        self.assertIn("25 cas sur 28", P.presse.relecture_au_hasard(d))
        self.assertNotIn("contrôles historiques", P.presse.relecture_au_hasard(d))

    def test_medias_versionnes_et_dates(self):
        racine = Path(__file__).resolve().parents[1]
        fiche = json.loads((racine / P.presse.CAPTURES).read_text(encoding="utf-8"))
        self.assertTrue(all((racine / f).is_file() for f in P.presse.ENTREES))
        self.assertTrue(P.presse.PC.date_fr(fiche["captures_le"]) and P.presse.PC.date_fr(fiche["corpus"]))
        self.assertTrue(60 <= fiche["video"]["secondes"] <= 120 and fiche["video"]["legendes"])

    def test_canonical_address_is_required_except_for_a_trial(self):
        (self.dir / "web/constellation_2027.html").write_text(PAGE.split(">", 1)[1], encoding="utf-8")
        self.assertTrue(any("canonique" in e for e in P.controler(self.dir)))
        self.assertEqual(P.controler(self.dir, essai=True), [])
        self.assertNotIn(P.ROBOTS, P.construire(self.dir, self.dir / P.SORTIE))

    def test_legal_notice_is_required_except_for_a_trial(self):
        (self.dir / "web/constellation_2027.html").write_text("<p>page</p>", encoding="utf-8")
        self.assertTrue(any("Mentions legales" in e for e in P.controler(self.dir)))
        self.assertEqual(P.controler(self.dir, essai=True), [])

    def test_unfilled_legal_notice_is_refused(self):
        (self.dir / "web/constellation_2027.html").write_text(PAGE + "<p>[À COMPLÉTER : contact]</p>", encoding="utf-8")
        self.assertTrue(any("incompletes" in e for e in P.controler(self.dir)))
        self.assertEqual(P.controler(self.dir, essai=True), [])

    def test_secrets_local_paths_and_empty_export_are_refused(self):
        export = self.dir / "donnees/donnees_interface_2027.json"
        for contenu, attendu in (({"proposals": [{"url": "file:///D:/x.pdf"}], "candidates": [1]}, "file://"),
                                 ({"proposals": [{"k": "sk-or-v1-abcdef1234"}], "candidates": [1]}, "cle OpenRouter"),
                                 ({"proposals": [], "candidates": []}, "Export vide")):
            export.write_text(json.dumps(contenu), encoding="utf-8")
            with self.subTest(attendu):
                self.assertTrue(any(attendu in e for e in P.controler(self.dir)))
        export.write_text("{", encoding="utf-8")
        self.assertTrue(any("illisible" in e for e in P.controler(self.dir)))
        export.unlink()
        self.assertTrue(any("manquant" in e for e in P.controler(self.dir)))


if __name__ == "__main__":
    unittest.main()
