import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import base_2027 as B
import fiches_2027 as F
import programme_corpus_2027 as pc
import rapprochement_2027 as R

HOTE = "https://exemple.org"
FICHE = f"{HOTE}/programme/mesures/former"
LISTE = f"{HOTE}/programme"

CONSTAT = "L'intelligence artificielle arrive dans les entreprises plus vite que la formation de ceux qui y travaillent."
DETAIL = ("Alex Martin fixe un objectif national : former vingt millions de salariés à l'IA, y compris dans les TPE. "
          "La maîtrise de l'outil entre aussi à l'école.")
ACTU = "Lors d'un salon, Alex Martin a dévoilé un plan de deux cents milliards d'euros pour la puissance de calcul."

PAGE = f"""<html><head><title>x</title>
<meta name="description" content="Alex Martin propose de former 20 millions de salariés à l&#x27;IA. Découvrez la mesure."/>
</head><body><main><h1>Former tous les salariés à l&#x27;IA</h1>
<p>{CONSTAT}</p><h2>Un plan national</h2><p>{DETAIL}</p><h2>La mesure dans l'actualité</h2><p>{ACTU}</p></main></body></html>"""
PAGE_LISTE = f"""<html><body><p>Toutes les mesures annoncées, chantier par chantier, avec une page détaillée pour chacune.</p><ul><li><a href="/programme/mesures/former"><span>Former tous les salariés à l&#x27;IA d&#x27;ici 2030</span></a></li></ul></body></html>"""


def liaison(url):
    return [{"candidate_id": "test", "candidate_name": "Alex Martin", "role": "thematic", "theme_id": "numerique",
             "title": "Chantier", "source_url": url, "page_range": None, "format": "page_web", "published_date": None}]


def mesure(uid, titre, citation, url=LISTE):
    preuve = {"document_id": "d-liste", "content_hash": "ancien", "segment_id": "s00001", "quote": citation,
              "source_url": url, "position": {"document_id": "d-liste", "segment_index": 1, "segment_total": 10}}
    return {"uid": uid, "candidate_id": "test", "theme_id": "numerique", "statut": "active", "file": [],
            "versions": [{"n": 1, "date": "2026-01-01", "title": titre, "description": citation + ".",
                          "empreinte": B.empreinte(titre, citation + "."), "sources": [preuve]}],
            "historique": {"corpus_id": "corpus-" + uid}, "annotation": None,
            "affichage": {"selection": "n8", "precision": None, "precision_llm": None},
            "proposition": {"id": "corpus-" + uid, "candidate_id": "test", "theme_id": "numerique", "title": titre,
                            "description": citation + ".", "source_url": url, "source_evidence": [preuve]}}


class FichesTests(unittest.TestCase):
    def setUp(self):
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        self.root = Path(temporaire.name)
        self.manifeste = pc.load_manifest(self.root)
        for i, (url, page) in enumerate([(FICHE, PAGE), (LISTE, PAGE_LISTE)]):
            doc = {"id": f"d{i}", "url": url, "status": "ready", "bindings": liaison(url), "format": "html",
                   "content_hash": f"h{i}", "downloaded_at": "2026-12-14T00:00:00+00:00", "raw_path": f"documents/h{i}.bin"}
            (self.root / "documents").mkdir(exist_ok=True)
            (self.root / doc["raw_path"]).write_text(page, encoding="utf-8")
            segments = pc.extract_text(page.encode("utf-8"), "text/html", "utf-8")
            pc.store_text(self.root, doc, "html", segments[1] if isinstance(segments, tuple) else segments)
            self.manifeste["documents"][doc["id"]] = doc
        self.manifeste["documents"]["d0"]["fiche"] = LISTE
        self.base = {"meta": {}, "compteurs": {"test": 2}, "mesures": [
            mesure("m-test-0001", "Former les salariés à l'IA", "Former tous les salariés à l'IA d'ici 2030"),
            mesure("m-test-0002", "Puissance de calcul", "Multiplier la puissance de calcul")]}

    def plan(self, choix=None, base=None):
        base = base or self.base
        fiches, illisibles = F.fiches_du_corpus(self.root, self.manifeste)
        self.assertEqual(illisibles, [])
        titres = F.titres_de_liens(self.root, self.manifeste, base, fiches)
        return fiches, F.planifier(base, fiches, titres, choix or {})

    def test_la_fiche_est_lue_sans_les_actualites(self):
        fiches, _ = self.plan()
        f = fiches[FICHE]
        self.assertEqual(f["titre"], "Former tous les salariés à l'IA")
        self.assertEqual(f["description"], "Former 20 millions de salariés à l'IA.")
        self.assertEqual((f["preuve"]["quote"], f["contexte"]), (DETAIL, CONSTAT))
        self.assertTrue(f["preuve"]["fiche"])

    def test_rattachement_par_le_lien_puis_rien_a_refaire(self):
        fiches, plan = self.plan()
        self.assertEqual((plan[FICHE]["action"], plan[FICHE]["uid"], plan[FICHE]["methode"]),
                         ("rattacher", "m-test-0001", "lien"))
        self.assertEqual(F.appliquer(self.base, fiches, plan), {"rattachees": 1, "creees": 0})
        m = self.base["mesures"][0]
        self.assertEqual((m["versions"][-1]["nature"], m["versions"][-1]["title"], m["a_annoter"]),
                         ("fiche", "Former les salariés à l'IA", True))
        self.assertEqual([s["source_url"] for s in m["versions"][-1]["sources"]], [FICHE, LISTE])
        self.assertEqual(m["proposition"]["source_url"], FICHE)
        self.assertEqual(self.plan()[1][FICHE]["action"], "a_jour")

    def test_sans_lien_sur_la_fiche_attend_un_choix(self):
        self.base["mesures"] = self.base["mesures"][1:]
        _, plan = self.plan()
        self.assertEqual((plan[FICHE]["action"], plan[FICHE]["proches"]), ("en_attente", ["m-test-0002"]))
        fiches, plan = self.plan({FICHE: {"creer": "numerique"}})
        self.assertEqual(F.appliquer(self.base, fiches, plan), {"rattachees": 0, "creees": 1})
        self.assertEqual(self.base["mesures"][-1]["uid"], "m-test-0003")
        self.assertEqual(self.plan()[1][FICHE]["action"], "a_jour")
        with self.assertRaises(ValueError):
            self.plan({FICHE: {"uid": "m-test-9999"}}, base={"mesures": [], "compteurs": {}, "meta": {}})

    def test_une_page_de_liste_ne_remplace_pas_le_texte_de_la_fiche(self):
        fiches, plan = self.plan()
        F.appliquer(self.base, fiches, plan)
        m = self.base["mesures"][0]
        texte = m["versions"][-1]["description"]
        preuve = {"document_id": "d-nouveau", "segment_id": "s1", "quote": "Former les salariés", "source_url": LISTE}
        connue = {"id": "corpus-m-test-0001", "candidate_id": "test", "theme_id": "numerique", "title": "Former",
                  "description": "Autre texte.", "source_evidence": [preuve]}
        autre = {**connue, "id": "corpus-neuf"}
        for p, prerapport in ((connue, {}), (autre, {"corpus-neuf": {"verdict": "modifiee", "cible": m["uid"]}})):
            base = copy.deepcopy(self.base)
            R.integrer(base, {"proposals": [p]}, prerapport)
            self.assertEqual(base["mesures"][0]["versions"][-1]["description"], texte)
            self.assertEqual(base["mesures"][0]["proposition"]["source_url"], FICHE)
        base, _ = B.migrer({"proposals": [connue]}, base=copy.deepcopy(self.base))
        self.assertEqual(base["mesures"][0]["versions"][-1]["description"], texte)
        self.assertEqual(base["mesures"][0]["proposition"]["source_url"], FICHE)

    def test_les_fiches_ne_sont_pas_envoyees_a_l_extraction(self):
        import update_corpus_2027 as uc
        self.assertEqual(sum(uc.pending_chunks(self.root, self.manifeste, ["d0"], {}, "modele").values()), 0)
        self.assertGreater(sum(uc.pending_chunks(self.root, self.manifeste, ["d1"], {}, "modele").values()), 0)


if __name__ == "__main__":
    unittest.main()
