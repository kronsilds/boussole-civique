"""Application des lectures : ce qui peut changer, et rien d'autre. Aucun appel."""
import copy
import os
import stat
import tempfile
import unittest
from pathlib import Path

import application_q2_2027 as APP
import base_2027 as B
import boussole_2027 as BO
import lecture_q2_2027 as L
import questionnaire_q2_2027 as Q2
from test_base_2027 import data, prop

ANCIENNE = {"version": "q2", "methode": "essai-q2-v7", "modele": "a", "lecteurs": ["x/a", "x/b"], "version_mesure": 1, "date": "d", "reponses": {"degre": "notable"},
            "confiances": {}, "arbitrage": ["degre"], "arbitrages": {"degre": {"raison": "R"}}, "divergences": [], "note": "R"}
RESULTAT = {"reponses": {**dict.fromkeys(Q2.QUESTIONS), "chiffree": "non", "degre": "rupture"}, "confiances": {"degre": .9}, "arbitrage": [], "divergences": [], "arbitrages": {}}


def base(n=4):
    b, _ = B.migrer(data(*(prop(i) for i in range(1, n + 1))))
    for m in b["mesures"]:
        m.update(annotation=copy.deepcopy(ANCIENNE), calculs={"a": 1}, a_annoter=False,
                 file=[{"motif": "mesure_modifiee", "priorite": 1, "depuis": "2026-12-01"}, {"motif": "confiance_basse", "priorite": 3, "depuis": "2026-12-01"}])
        m["historique"]["annotations_precedentes"] = [{"version": "q1", "reponses": {}}]
    return b


class InvariantsTests(unittest.TestCase):
    def setUp(self):
        self.avant = base()
        self.uids = [m["uid"] for m in self.avant["mesures"]]
        self.relues = set(self.uids[:2])
        self.apres = copy.deepcopy(self.avant)
        for m in self.apres["mesures"][:2]:
            L.appliquer(m, copy.deepcopy(RESULTAT), "2027-01-02", "c001")
            m["calculs"], m["file"] = {"a": 2}, m["file"][:1]

    def ecarts(self, f=None):
        b = copy.deepcopy(self.apres)
        if f:
            f(b)
        return APP.invariants(self.avant, b, self.relues)

    def test_application_conforme(self):
        self.assertEqual(self.ecarts(), [])

    def test_contre_exemple_de_dot_uid_en_double(self):
        """Une copie identique d'une mesure, ajoutée à la fin : le prototype passait par un dictionnaire et ne la voyait pas."""
        for i in (0, 3):
            self.assertRegex(" ; ".join(self.ecarts(lambda b, i=i: b["mesures"].append(copy.deepcopy(b["mesures"][i])))), "en double après .*4 lignes avant, 5 après")

    def test_contre_exemple_de_dot_calculs_effaces(self):
        """`calculs` vidé sur une mesure non relue."""
        self.assertEqual(self.ecarts(lambda b: b["mesures"][3].update(calculs={})), [f"{self.uids[3]} (non relue) : calculs a changé"])

    def test_mesure_non_relue_strictement_egale(self):
        for k, v in {"a_annoter": True, "file": [], "calculs": {"a": 2}, "annotation": None, "statut": "rejetee", "versions": [], "historique": {}, "affichage": {}, "neuf": 1}.items():
            self.assertTrue(self.ecarts(lambda b, k=k, v=v: b["mesures"][2].update({k: v})), k)
        self.assertTrue(self.ecarts(lambda b: b["mesures"][2].pop("a_annoter")))   # champ disparu

    def test_mesure_relue_champs_permis_seulement(self):
        for k, v in {"statut": "rejetee", "versions": [], "theme_id": "autre", "affichage": {}, "proposition": {}, "nouvelle": True, "rapprochement": {}, "neuf": 1, "ajoutee_le": "x"}.items():
            self.assertTrue(any(f": {k} a changé" in e for e in self.ecarts(lambda b, k=k, v=v: b["mesures"][0].update({k: v}))), k)

    def test_anciennes_annotations_et_historique(self):
        def h(b):
            return b["mesures"][0]["historique"]
        self.assertTrue(self.ecarts(lambda b: h(b)["annotations_precedentes"].pop(0)))
        self.assertTrue(self.ecarts(lambda b: h(b)["annotations_precedentes"].pop()))
        self.assertTrue(self.ecarts(lambda b: h(b)["annotations_precedentes"][-1].pop("arbitrages")))   # l'ancienne version de `appliquer` les perdait
        self.assertTrue(self.ecarts(lambda b: h(b).update(corpus_id="autre")))

    def test_validations_et_attente(self):
        self.assertTrue(any("motifs de validation" in e for e in self.ecarts(lambda b: b["mesures"][0].update(file=[]))))
        self.assertTrue(any("motifs de validation" in e for e in self.ecarts(lambda b: b["mesures"][0]["file"][0].update(depuis="2027-01-01"))))
        self.assertTrue(self.ecarts(lambda b: b["mesures"][0].update(a_annoter=True)))

    def test_lecture_incomplete_ou_d_un_autre_systeme(self):
        def a(b):
            return b["mesures"][0]["annotation"]
        self.assertTrue(self.ecarts(lambda b: a(b)["reponses"].pop("degre")))
        self.assertTrue(self.ecarts(lambda b: a(b).update(lecteurs=["x/a", "x/b"])))
        self.assertTrue(self.ecarts(lambda b: a(b).update(version_mesure=9)))

    def test_ordre_perte_et_reste_du_fichier(self):
        self.assertIn("ordre changé", " ".join(self.ecarts(lambda b: b["mesures"].reverse())))
        self.assertIn("perdues", " ".join(self.ecarts(lambda b: b["mesures"].pop())))
        self.assertTrue(self.ecarts(lambda b: b["candidates"].pop()))
        self.assertTrue(self.ecarts(lambda b: b["meta"].update(documents_integres=[])))
        self.assertEqual(self.ecarts(lambda b: b["meta"].update(questionnaire="q2", calcule_le="x")), [])


class ExportTests(unittest.TestCase):
    def setUp(self):
        def ligne(i, **k):
            return {"id": f"m{i}", "title": f"T{i}", "quote": "Q", "url": "u", "v": {"eco": 1}, "lec": {"m": 1, "arb": 1, "val": "2026-12-01"}, "votes": [{"id": i}], "st": "s", **k}
        self.avant = {"meta": {"lecture": {"m": ["a", "b"], "arb": "t"}, "genere_le": "1", "themes": 3}, "sources": [1], "proposals": [ligne(1), ligne(2, badge="en_revision"), ligne(3)]}
        self.apres = copy.deepcopy(self.avant)
        self.apres["meta"].update(lecture={"m": ["c", "d"], "arb": "z"}, genere_le="2")
        a, b, c = self.apres["proposals"]
        a.update(v={"eco": 50}, badge="non_relue")
        for x in (b, c):   # pas relue, ou en révision : garde ses vrais lecteurs, écrits en toutes lettres
            x["lec"].update(m=["a", "b"], arb="t")

    def ecarts(self, f=None):
        e = copy.deepcopy(self.apres)
        if f:
            f(e["proposals"], e)
        return APP.invariants_export(self.avant, e, {"m1", "m2"})

    def test_conforme(self):
        self.assertEqual(self.ecarts(), [])

    def test_lecteurs_attribues_a_tort(self):
        """Une ligne en révision recopiée avec « comme meta.lecture » se retrouvait attribuée aux nouveaux lecteurs."""
        self.assertTrue(self.ecarts(lambda r, e: r[1]["lec"].update(m=1, arb=1)))

    def test_ce_qui_ne_doit_pas_bouger(self):
        for f in (lambda r, e: r[0].update(quote="autre"), lambda r, e: r[0].update(votes=[]), lambda r, e: r[0]["lec"].pop("val"), lambda r, e: r[0].update(st="x"),
                  lambda r, e: r[0].update(url="x"), lambda r, e: r[1].update(v={}), lambda r, e: r[1].pop("badge"), lambda r, e: r[2].update(v={}), lambda r, e: r.pop(),
                  lambda r, e: r.append(dict(r[0])), lambda r, e: r.reverse(), lambda r, e: e.update(sources=[]), lambda r, e: e["meta"].update(themes=4)):
            self.assertTrue(self.ecarts(f))

    def passage(self, f=None, relues=("m1", "m2"), statut="active", avec_base=True):
        """m2, en révision avec son ancien texte, passe au texte courant de la base."""
        m = {"uid": "m2", "statut": statut, "file": [{"motif": "mesure_modifiee"}],
             "versions": [{"title": "T2", "description": "D", "sources": [{"quote": "Q"}]}, {"title": "Nouveau", "description": "D2", "sources": [{"quote": "Q2"}]}]}
        e = copy.deepcopy(self.apres)
        r = e["proposals"][1]
        r.pop("badge")
        r["lec"].pop("val")
        r.update(title="Nouveau", desc="D2", quote="Q2", url="u2", revision=True, v={"eco": 9})
        if statut == "non_reprise":
            r["badge"] = "non_reprise"
        if f:
            f(e["proposals"], m)
        return APP.invariants_export(self.avant, e, set(relues), {"mesures": [m]} if avec_base else None), APP.compte({"mesures": [m]}, e)

    def test_en_revision_passe_au_texte_courant(self):
        for statut in ("active", "non_reprise"):
            ecarts, compte = self.passage(statut=statut)
            self.assertEqual(ecarts, [])
            self.assertEqual(compte, APP.compte({"mesures": [{}]}, self.avant))   # toujours comptée en révision

    def test_en_revision_tout_autre_changement_est_refuse(self):
        for nom, f in {"autre titre": lambda r, m: r[1].update(title="Inventé"), "ancien titre": lambda r, m: r[1].update(title="T2"), "autre résumé": lambda r, m: r[1].update(desc="x"),
                       "citation d'une autre version": lambda r, m: r[1].update(quote="Q"), "mention perdue": lambda r, m: r[1].pop("revision"),
                       "validée sans personne": lambda r, m: r[1]["lec"].update(val="2027-01-01"), "sujet": lambda r, m: r[1].update(st="x"), "votes": lambda r, m: r[1].update(votes=[]),
                       "rôle": lambda r, m: r[1].update(ro="reprise"), "badge faux": lambda r, m: r[1].update(badge="non_reprise"), "champ inconnu": lambda r, m: r[1].update(neuf=1),
                       "demande de validation effacée": lambda r, m: m.update(file=[]), "rapprochement incertain": lambda r, m: m["file"].append({"motif": "rapprochement_incertain"}),
                       "texte d'une autre ligne": lambda r, m: r[0].update(title="Nouveau", revision=True)}.items():
            self.assertTrue(self.passage(f)[0], nom)
        self.assertTrue(self.passage(relues=("m1",))[0])        # pas relue dans cette campagne
        self.assertTrue(self.passage(avec_base=False)[0])       # rien à quoi comparer le texte

    def test_voisins_quand_une_fiche_devient_non_reprise(self):
        self.avant["proposals"][2]["px"] = ["a", "m2", "b"]
        for px, admis in ((["a", "b"], True), (["a", "c", "b"], True), (["b", "a"], False), (["a"], False), (["a", "m2", "c"], False)):
            self.assertEqual(self.passage(lambda r, m, px=px: r[2].update(px=px), statut="non_reprise")[0] == [], admis, px)
        self.assertTrue(self.passage(lambda r, m: r[2].update(px=["a", "b"]))[0])   # m2 toujours proposable : rien ne devait bouger

    def test_export_precedent_garde_les_vrais_lecteurs(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "e.json"
            B.ecrire_json(f, self.avant)
            lignes = BO.export_precedent({"export": f}, {"mesures": []})
        self.assertEqual((lignes["m2"]["lec"]["m"], lignes["m2"]["lec"]["arb"]), (["a", "b"], "t"))


class InstantaneTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.c = {"donnees": d, "sauvegardes": d / "s", **{k: d / f"{k}.json" for k in APP.FICHIERS}}
        self.base = base()
        B.ecrire_json(self.c["base"], self.base)
        for k in ("export", "nouveautes", "decisions"):
            B.ecrire_json(self.c[k], {"proposals": [], "meta": {}, "quoi": k})

    def tearDown(self):
        for f in Path(self.tmp.name).rglob("*"):
            os.chmod(f, 0o700)
        self.tmp.cleanup()

    def test_fige_controle_et_jamais_reecrit(self):
        d = APP.instantane(self.c, "c1")
        self.assertFalse((d / "base.json").stat().st_mode & stat.S_IWRITE)
        self.assertEqual(APP.instantane(self.c, "c1"), d)            # même base : le même
        B.ecrire_json(self.c["base"], {"mesures": [], "x": 1})
        self.assertEqual(APP.instantane(self.c, "c1").name, "c1-2")   # base changée : un autre, le premier reste
        for i in range(8):                                             # la rotation des copies datées n'y touche pas
            B.ecrire_json(self.c["base"], {"mesures": [], "x": i}, self.c["sauvegardes"])
        self.assertEqual(B.lire_json(d / "base.json"), self.base)

    def test_instantane_abime_refuse(self):
        d = APP.instantane(self.c, "c1")
        os.chmod(d / "base.json", 0o600)
        (d / "base.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "empreinte"):
            APP.retour(self.c)
        self.assertEqual(B.lire_json(self.c["base"]), self.base)

    def test_retour_refuse_si_des_mesures_sont_arrivees(self):
        APP.instantane(self.c, "c1")
        b = copy.deepcopy(self.base)
        b["mesures"][0]["versions"].append({**b["mesures"][0]["versions"][0], "empreinte": "neuve"})
        B.ecrire_json(self.c["base"], b)
        with self.assertRaisesRegex(ValueError, "1 mesures ajoutées ou modifiées"):
            APP.retour(self.c)
        self.assertEqual(B.lire_json(self.c["base"]), b)

    def test_retour_garde_les_decisions_et_l_etat_quitte(self):
        APP.instantane(self.c, "c1")
        b = copy.deepcopy(self.base)
        b["mesures"][0]["calculs"] = {"a": 9}
        B.ecrire_json(self.c["base"], b)
        B.ecrire_json(self.c["decisions"], {"decision": "prise depuis"})
        x = APP.retour(self.c)
        self.assertEqual(B.lire_json(self.c["base"]), self.base)
        self.assertEqual(B.lire_json(self.c["decisions"]), {"decision": "prise depuis"})
        self.assertTrue(x["decisions_prises_depuis"])
        self.assertEqual(B.lire_json(APP.dossier(self.c) / x["etat_quitte"] / "base.json"), b)

    def test_un_ecart_et_rien_n_est_ecrit(self):
        """Un défaut de calcul touche une mesure non relue : la vérification lève avant toute écriture."""
        avant = {k: self.c[k].read_bytes() for k in APP.FICHIERS}

        def executer(c, etapes, rapport, changement_methode, base, verifier):
            base["mesures"][3]["calculs"] = {}
            verifier(base, B.lire_json(c["export"]))
            B.ecrire_json(c["base"], base)
        with self.assertRaises(APP.Ecarts) as x:
            APP.appliquer(self.c, executer, {self.base["mesures"][0]["uid"]: (copy.deepcopy(RESULTAT), None)}, "c1", {})
        self.assertTrue(any("calculs" in e for e in x.exception.ecarts))
        self.assertEqual({k: self.c[k].read_bytes() for k in APP.FICHIERS}, avant)


class DiversTests(unittest.TestCase):
    def test_rotation_ne_compte_pas_les_copies_mises_de_cote(self):
        with tempfile.TemporaryDirectory() as t:
            s, f = Path(t) / "s", Path(t) / "x.json"
            s.mkdir()
            for nom in ("x_avant_a.json", "x_avant_b.json", *(f"x_2025010{i}_000000.json" for i in range(1, 6))):
                (s / nom).write_text("{}", encoding="utf-8")
            f.write_text("{}", encoding="utf-8")
            B.ecrire_json(f, {}, s)
            noms = sorted(p.name for p in s.iterdir())
        self.assertEqual(len([n for n in noms if "avant" in n]), 2)
        self.assertEqual(len(noms), 7)
        self.assertNotIn("x_20250101_000000.json", noms)

    def test_verrou_exclusif(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / ".lock"
            with BO.Verrou(f), self.assertRaisesRegex(RuntimeError, "semble en cours"):
                BO.Verrou(f).__enter__()
            self.assertFalse(f.exists())

    def test_autre_systeme_a_relire(self):
        m = {"uid": "u", "statut": "active", "versions": [{}], "annotation": {}}
        L.appliquer(m, copy.deepcopy(RESULTAT), "d")
        self.assertEqual(L.a_lire({"mesures": [m]}, []), [])
        for k, v in {"lecteurs": ["x/a", L.LECTEUR2], "methode": "essai-q2-v7", "effort_arbitre": "autre"}.items():
            autre = {**m, "annotation": {**m["annotation"], k: v}}
            self.assertEqual(L.a_lire({"mesures": [autre]}, []), [autre], k)

    def test_motifs_retires_pour_les_seules_mesures_relues(self):
        b, _ = B.migrer(data(prop(1), prop(2)))
        vues = B.calculer(b, [])
        precedent = {m["uid"]: {"v": {k: 99 if x is not None else 5 for k, x in m["calculs"]["axes"].items()}} for m in b["mesures"]}
        B.construire_file(b, vues, precedent, changement_methode={b["mesures"][0]["uid"]})
        motifs = [{f["motif"] for f in m["file"]} & {"deplacement_fort", "axe_perdu_ou_gagne"} for m in b["mesures"]]
        self.assertEqual((motifs[0], bool(motifs[1])), (set(), True))


if __name__ == "__main__":
    unittest.main()
