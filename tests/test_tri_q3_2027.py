"""Tri des textes avant la renotation : ce qui paraît, ce qui revient, et rien d'annoncé comme relu. Aucun appel."""
import hashlib
import json
import tempfile
import types
import unittest
from pathlib import Path

import application_q2_2027 as AQ
import base_2027 as B
import boussole_2027 as BO
import rapprochement_2027 as RP
import sous_themes_2027 as ST
import tri_q3_2027 as TQ
from test_base_2027 import data, prop

U = [f"m-roussel-{i:04d}" for i in range(1, 7)]
DECISIONS = {U[0]: {"decision": "nouveau", "raison": "r"}, U[1]: {"decision": "ancien", "raison": "r", "relue": True}, U[2]: {"decision": "publier", "raison": "r"},
             U[3]: {"decision": "attente", "raison": "r"}, U[4]: {"decision": "relire", "raison": "r"}}


class TriTests(unittest.TestCase):
    """1, 2 et 5 : texte changé, le site montre l'ancien. 3 et 4 : cachées comme doublons possibles. 6 : ordinaire, rattachée à la 2."""
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.c = BO.chemins(types.SimpleNamespace(racine=str(self.dir)))
        base, _ = B.migrer(data(*(prop(i, title=f"Ancien titre {i}") for i in range(1, 7))))
        for i in (2, 3):
            base["mesures"][i]["rapprochement"] = {"etat": "incertain"}
        B.ecrire_json(self.c["base"], base)
        BO.executer(self.c, ["calculs", "file", "export"])
        base = B.lire_json(self.c["base"])
        for i in (0, 1, 4):
            m = base["mesures"][i]
            RP._nouvelle_version(m, {**prop(i + 1, title=f"Nouveau titre {i + 1}"), "source_evidence": [{"quote": "Autre", "source_url": "https://x.fr/b"}]}, "texte", "2026-12-09")
        self.c["donnees"].joinpath("sous_themes_2027.json").write_text(json.dumps({"regles": {"page_candidats_min": 1, "page_propositions_min": 1},
                                                                                   "sous_themes": [{"id": "s", "theme": "fiscalite", "label": "S"}]}), encoding="utf-8")
        B.ecrire_json(self.c["donnees"] / "classement_sous_themes_2027.json", {m["uid"]: ["s", ST.empreinte_texte(m)] for m in base["mesures"]})
        B.ecrire_json(self.c["donnees"] / "roles_propositions_2027.json", {"format": 1, "roles": {
            U[5]: {"role": "reprise", "vers": [U[1]], "textes": {u: ST.empreinte_texte(base["mesures"][U.index(u)]) for u in (U[5], U[1])}}}})
        B.ecrire_json(self.c["base"], base)
        self.executer_reference()

    def executer_reference(self):
        BO.executer(self.c, ["calculs", "file", "export"])
        base = B.lire_json(self.c["base"])
        for i in (2, 3):   # la file se recalcule : le motif doit venir de la base elle-même
            self.assertIn("rapprochement_incertain", {f["motif"] for f in base["mesures"][i]["file"]})

    def lignes(self):
        return {r["id"]: r for r in B.lire_json(self.c["export"])["proposals"]}

    def octets(self):
        return {x: hashlib.sha256(self.c[x].read_bytes()).hexdigest() for x in ("base", "export", "decisions") if self.c[x].exists()}

    def test_depart(self):
        r = self.lignes()
        self.assertEqual(set(r), {U[0], U[1], U[4], U[5]})
        self.assertEqual([r[u]["title"] for u in (U[0], U[1])], ["Ancien titre 1", "Ancien titre 2"])

    def test_application(self):
        x, r = TQ.appliquer(self.c, DECISIONS), self.lignes()
        self.assertEqual(x["faits"], {"nouveau": 1, "ancien": 1, "publier": 1})
        self.assertEqual({u: r[u]["title"] for u in r}, {U[0]: "Nouveau titre 1", U[1]: "Ancien titre 2", U[2]: "Ancien titre 3", U[4]: "Ancien titre 5", U[5]: "Ancien titre 6"})
        self.assertEqual(r[U[4]]["badge"], "en_revision")   # « à relire » : rien ne change
        for u in U[:3]:   # personne ne les a relues : ni date de validation, ni badge absent
            self.assertEqual(r[u]["badge"], "non_relue")
            self.assertNotIn("val", r[u].get("lec") or {})
        self.assertEqual((r[U[1]]["st"], r[U[5]].get("ro"), r[U[5]].get("rv")), ("s", "reprise", U[1]))   # sujet et rattachement suivent le texte revenu

    def test_journal_dit_qui_a_decide(self):
        TQ.appliquer(self.c, DECISIONS)
        self.assertEqual([(d["uid"], d["type"], d["valeur"], d["auteur"]) for d in B.lire_json(self.c["decisions"])],
                         [(U[0], "tri", "nouveau", "tri-q3"), (U[1], "tri", "ancien", "olivier"), (U[2], "tri", "publier", "tri-q3")])

    def test_texte_ecarte_reconnu_a_la_collecte_suivante(self):
        TQ.appliquer(self.c, DECISIONS)
        v = B.lire_json(self.c["base"])["mesures"][1]["versions"]
        self.assertEqual([x.get("nature") for x in v], [None, "texte", "retour"])
        self.assertTrue(B.texte_connu(v[-1], v[-2]["empreinte"]) and B.texte_connu(v[-1], v[0]["empreinte"]))

    def test_un_texte_nouveau_repasse_en_revision(self):
        TQ.appliquer(self.c, DECISIONS)
        base = B.lire_json(self.c["base"])
        RP._nouvelle_version(base["mesures"][0], prop(1, title="Troisième titre"), "texte", "2027-01-20")
        B.ecrire_json(self.c["base"], base)
        BO.executer(self.c, ["calculs", "file", "export"])
        self.assertEqual((self.lignes()[U[0]]["title"], self.lignes()[U[0]]["badge"]), ("Nouveau titre 1", "en_revision"))

    def test_plan_second_passage_et_annulation(self):
        avant = self.octets()
        self.assertEqual(TQ.appliquer(self.c, DECISIONS, ecrire=False)["faits"]["publier"], 1)
        self.assertEqual(self.octets(), avant)
        B.ecrire_json(self.c["decisions"], [])
        avant = self.octets()
        TQ.appliquer(self.c, DECISIONS)
        with self.assertRaisesRegex(ValueError, "déjà appliqué"):
            TQ.appliquer(self.c, DECISIONS)
        TQ.annuler(self.c)
        self.assertEqual(self.octets(), avant)
        with self.assertRaises(ValueError):
            TQ.annuler(self.c)

    def test_annulation_refusee_si_la_base_a_bouge(self):
        B.ecrire_json(self.c["decisions"], [])
        TQ.appliquer(self.c, DECISIONS)
        base = B.lire_json(self.c["base"])
        base["mesures"][5]["theme_id"] = "autre"
        B.ecrire_json(self.c["base"], base)
        with self.assertRaisesRegex(ValueError, "perdrait"):
            TQ.annuler(self.c)

    def test_etat_change_refuse(self):
        for faux in ({U[5]: {"decision": "nouveau", "raison": "r"}}, {U[0]: {"decision": "publier", "raison": "r"}}, {"m-x-1": {"decision": "nouveau", "raison": "r"}}):
            avant = self.octets()
            with self.assertRaisesRegex(ValueError, "Refaire le tri"):
                TQ.appliquer(self.c, faux)
            self.assertEqual(self.octets(), avant)

    def test_verification_refuse_un_changement_ailleurs(self):
        TQ.appliquer(self.c, DECISIONS)
        x = B.lire_json(self.c["export"])
        y = json.loads(json.dumps(x))
        next(r for r in y["proposals"] if r["id"] == U[5])["imp"] = 1
        with self.assertRaises(AQ.Ecarts):
            TQ.verifier(x, y, {}, B.lire_json(self.c["base"]))


class PreparerTests(unittest.TestCase):
    TRI = {"revision": [{"uid": "a", "avant": "x", "decision": "nouveau", "raison": "r", "paquet": ["b"]}, {"uid": "c", "avant": "x", "decision": "ancien", "raison": "r"}],
           "doublons": [{"uid": "b", "decision": "publier", "raison": "r"}, {"uid": "d", "decision": "deja", "raison": "r"}]}

    def lu(self, **choix):
        return {u: x["decision"] for u, x in TQ.preparer(self.TRI, {"reponses": [{"id": u, "choix": c} for u, c in choix.items()]}).items()}

    def test_reponses_d_olivier(self):
        self.assertEqual(self.lu(), {"a": "nouveau", "b": "publier", "c": "ancien", "d": "deja"})
        self.assertEqual(self.lu(c="nouveau", d="?")["c"], "nouveau")
        self.assertEqual((self.lu(c="egal")["c"], self.lu(d="?")["d"]), ("ancien", "attente"))
        with self.assertRaises(ValueError):
            self.lu(z="nouveau")
        with self.assertRaises(ValueError):
            self.lu(a="publier")

    def test_texte_decoupe_et_morceaux_ensemble(self):
        self.assertEqual(self.lu(a="ancien"), {"a": "ancien", "b": "attente", "c": "ancien", "d": "deja"})
        with self.assertRaisesRegex(ValueError, "morceau"):
            self.lu(b="deja")


if __name__ == "__main__":
    unittest.main()
