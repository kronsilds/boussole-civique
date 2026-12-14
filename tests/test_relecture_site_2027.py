"""Seconde lecture sur le site (relecture_site_2027) : liens, aveugle, enregistrement. Serveur local seulement."""
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

import contributions_2027 as CT
import relecture_aleatoire_q2_2027 as RA
import relecture_site_2027 as RS
import serveur_constellation_2027 as SC

RACINE = Path(__file__).resolve().parents[1]
UIDS = ["m-dupont-0007", "m-martin-0002", "m-dupont-0001"]
DATE = "2026-12-13T10:00:00.000Z"


def racine_factice() -> Path:
    d = Path(tempfile.mkdtemp())
    for x in ("web", "donnees", RS.DOUBLE):
        (d / x).mkdir(parents=True, exist_ok=True)
    (d / "web/constellation").mkdir()
    for f in ("relecture_aleatoire_q2_2027.html", "constellation_2027.html", "constellation/polices.css"):
        (d / "web" / f).write_bytes((RACINE / "web" / f).read_bytes())
    (d / "donnees" / "donnees_interface_2027.json").write_text('{"proposals": []}', encoding="utf-8")
    v8 = RA.definitions_v8(RACINE)
    CT.ecrire_json(d / RS.DOUBLE / "donnees.json", {
        "version": 1, "sorte": "double", "graine": 1, "nsp": RA.NSP, "sans_objet": RA.SANS_OBJET, "questions": RA.questions_page_v8(v8),
        "mesures": {u: {"titre": f"Mesure {i}", "citation": "texte"} for i, u in enumerate(UIDS)},
        "fiches": [{"id": f"double:{u}", "uid": u} for u in UIDS]})
    return d


class RelectureSiteTests(unittest.TestCase):
    def setUp(self):
        self.dir = racine_factice()
        RS.preparer(self.dir, 3)
        self.jetons = {v["id"]: v["jeton"] for v in json.loads((self.dir / RS.LIENS).read_text(encoding="utf-8"))["volontaires"]}
        self.srv = None
        self.servir()

    def servir(self, contributions=True):
        if self.srv:
            self.srv.shutdown()
            self.srv.server_close()
        self.srv = SC.Serveur(("127.0.0.1", 0), SC.fabriquer_handler(self.dir, contributions))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def appel(self, jeton=None, corps=None, chemin="/api/relecture", entetes=None):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1])
        h = {"X-Boussole": "1", **({"X-Relecture": jeton} if jeton else {}), **({"Content-Type": "application/json"} if corps is not None else {})}
        c.request("POST" if corps is not None else "GET", chemin, body=None if corps is None else json.dumps(corps).encode("utf-8"),
                  headers=h if entetes is None else entetes)
        r = c.getresponse()
        brut = r.read()
        c.close()
        try:
            return r.status, json.loads(brut)
        except ValueError:
            return r.status, brut

    def fiche(self, fiche="f01", **extra):
        return {"fiche": fiche, "reponses": {"fidelite": "fidele", "blocs": ["a_eco"], "degre": RA.NSP},
                "commentaires": {"fiche": "note"}, "date": DATE, **extra}

    def test_nothing_is_given_without_a_link(self):
        for jeton in (None, "x" * 22, "v01", RS.empreinte(self.jetons["v01"])):
            status, x = self.appel(jeton)
            self.assertEqual((status, x["lien"]), (403, False))
            self.assertEqual(self.appel(jeton, self.fiche())[0], 403)
        self.assertEqual(self.appel(entetes={"X-Relecture": self.jetons["v01"]})[0], 403)   # pas d'en-tete de la page
        for chemin in ("/donnees/relecture_2027.json", "/donnees/relecture_liens_2027.json", "/donnees/relectures/v01.json"):
            self.assertEqual(self.appel(chemin=chemin)[0], 404)
        self.assertFalse((self.dir / RS.LECTURES).exists())

    def test_volunteers_are_separate_and_last_answer_wins(self):
        a, b = self.jetons["v01"], self.jetons["v02"]
        self.assertEqual(self.appel(a)[1]["reponses"], {})
        self.assertEqual(self.appel(a, self.fiche())[1], {"ok": True, "relues": 1})
        self.appel(a, self.fiche("f02"))
        self.appel(a, self.fiche(reponses={"fidelite": "hypothese"}, commentaires={}))
        x = self.appel(a)[1]
        self.assertEqual((x["volontaire"], set(x["reponses"])), ("v01", {"f01", "f02"}))
        self.assertEqual((x["reponses"]["f01"]["reponses"], x["reponses"]["f01"]["commentaires"]), ({"fidelite": "hypothese"}, {}))
        self.assertEqual(self.appel(b)[1]["reponses"], {})
        enregistre = json.loads((self.dir / RS.LECTURES / "v01.json").read_text(encoding="utf-8"))
        self.assertEqual(set(enregistre), {"volontaire", "reponses"})
        self.assertEqual(set(enregistre["reponses"]["f01"]), {"fiche", "reponses", "commentaires", "date", "recue_le"})

    def test_only_known_answers_are_stored(self):
        j = self.jetons["v01"]
        for mauvais in ({"fiche": "f99"}, {"fiche": ["f01"]}, {"reponses": {}}, {"reponses": {"inconnue": "oui"}},
                        {"reponses": {"fidelite": "n'importe quoi"}}, {"reponses": {"fidelite": ["fidele"]}},
                        {"reponses": {"blocs": "a_eco"}}, {"reponses": {"blocs": ["a_eco", "a_eco"]}}, {"reponses": {"blocs": [{}]}},
                        {"commentaires": {"fiche": "x" * (RS.COMMENTAIRE_MAX + 1)}}, {"commentaires": ["x"]}, {"date": "hier"}):
            with self.subTest(mauvais):
                self.assertEqual(self.appel(j, self.fiche(**mauvais))[0], 400)
        self.assertEqual(self.appel(j)[1]["reponses"], {})

    def test_every_question_of_the_page_is_accepted(self):
        donnees = self.appel(self.jetons["v01"])[1]["donnees"]
        rep = {k: ([b["k"] for b in q["blocs"]] if k == "blocs" else q["options"][0][0]) for k, q in donnees["questions"].items() if k != "revenus"}
        rep.update({c["k"]: RA.NSP for c in donnees["questions"]["revenus"]["classes"]})
        corps = self.fiche(reponses=rep, commentaires={"fiche": "é\n" * (RS.COMMENTAIRE_MAX // 2 - 1)})
        self.assertLess(len(json.dumps(corps, ensure_ascii=False).encode("utf-8")), SC.TAILLE_MAX)   # la page envoie de l'UTF-8
        self.assertEqual(self.appel(self.jetons["v01"], self.fiche(reponses=rep))[0], 200)

    def test_closed_review_and_read_only_server(self):
        j = self.jetons["v01"]
        RS.fermer(self.dir)
        self.assertEqual(self.appel(j)[0], 410)
        self.assertEqual(self.appel(j, self.fiche())[0], 410)
        RS.preparer(self.dir, 3)
        self.assertEqual(self.appel(j)[0], 200)
        self.servir(contributions=False)
        self.assertEqual((self.appel(j)[0], self.appel(j, self.fiche())[0]), (404, 404))

    def test_page_and_data_do_not_name_candidates_nor_call_outside(self):
        page = (self.dir / RS.PAGE_SITE).read_text(encoding="utf-8")
        publie = (self.dir / RS.FICHES).read_text(encoding="utf-8")
        for texte in (page, publie):
            for interdit in ("m-dupont", "m-martin", "fonts.googleapis", *self.jetons.values()):
                self.assertNotIn(interdit, texte)
        self.assertNotIn("Mesure 0", page)
        self.assertIn('data-site="1"', page)
        self.assertIn('content="noindex"', page)
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1])
        c.request("GET", "/relecture")
        r = c.getresponse()
        self.assertEqual(r.status, 200)
        self.assertIn("default-src 'none'", r.getheader("Content-Security-Policy"))
        self.assertIn("Atlas des programmes", r.read().decode("utf-8"))
        c.close()

    def test_links_never_change_and_readings_come_back_by_measure(self):
        RS.preparer(self.dir, 5)
        liens = json.loads((self.dir / RS.LIENS).read_text(encoding="utf-8"))["volontaires"]
        self.assertEqual({v["id"]: v["jeton"] for v in liens[:3]}, self.jetons)
        self.assertEqual((len(liens), len({v["jeton"] for v in liens})), (5, 5))
        self.appel(self.jetons["v02"], self.fiche("f02"))
        recues = self.dir / RS.DOUBLE / "lectures"
        recues.mkdir()
        (recues / "v02.json").write_bytes((self.dir / RS.LECTURES / "v02.json").read_bytes())
        lues = RS.lire_lectures(self.dir)
        self.assertEqual({v: set(x) for v, x in lues.items()}, {"v02": {UIDS[1]}})

    def test_changed_draw_is_refused(self):
        f = self.dir / RS.DOUBLE / "donnees.json"
        d = json.loads(f.read_text(encoding="utf-8"))
        d["fiches"].reverse()
        f.write_text(json.dumps(d), encoding="utf-8")
        with self.assertRaises(ValueError):
            RS.preparer(self.dir, 3)

    def test_rate_is_limited_by_volunteer(self):
        avant, RS.DEBIT = RS.DEBIT, (3600, 2)
        try:
            codes = [self.appel(self.jetons["v01"], self.fiche())[0] for _ in range(3)]
            self.assertEqual((codes, self.appel(self.jetons["v02"], self.fiche())[0]), ([200, 200, 429], 200))
        finally:
            RS.DEBIT = avant


if __name__ == "__main__":
    unittest.main()
