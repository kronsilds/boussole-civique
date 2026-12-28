"""Tri des textes avant la renotation : ce qui paraît, ce qui revient, et rien d'annoncé comme relu. Aucun appel."""
import hashlib
import importlib.util
import json
import tempfile
import types
import unittest
from pathlib import Path

import application_q2_2027 as AQ
import base_2027 as B
import boussole_2027 as BO
import rapprochement_2027 as RP
import recherche_semantique_2027 as RS
import sous_themes_2027 as ST
import tri_q3_2027 as TQ
from test_base_2027 import data, prop

U = [f"m-roussel-{i:04d}" for i in range(1, 7)]
DECISIONS = {U[0]: {"decision": "nouveau", "raison": "r"}, U[1]: {"decision": "ancien", "raison": "r", "relue": True}, U[2]: {"decision": "publier", "raison": "r"},
             U[3]: {"decision": "attente", "raison": "r"}, U[4]: {"decision": "relire", "raison": "r"}}


def tri(decisions=None, **k):   # la phrase de la 1 n'est plus citée : accepté
    return {"decisions": DECISIONS if decisions is None else decisions, "separees": [], "roles": {}, "lies": {}, "acceptes": {U[0]: "r"}, **k}


class TriTests(unittest.TestCase):
    """1, 2 et 5 : texte changé, le site montre l'ancien. 3 et 4 : cachées comme doublons possibles. 6 : ordinaire, rattachée à la 2."""
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.c = BO.chemins(types.SimpleNamespace(racine=str(self.dir)))
        base, _ = B.migrer(data(*(prop(i, title=f"Ancien titre {i}") for i in range(1, 7))))
        base["mesures"][0]["versions"][0]["sources"][0]["quote"] = base["mesures"][0]["proposition"]["source_evidence"][0]["quote"] = "Une phrase que la 1 est seule à citer"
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
        x, r = TQ.appliquer(self.c, tri()), self.lignes()
        self.assertEqual(x["faits"], {"nouveau": 1, "ancien": 1, "publier": 1})
        self.assertEqual({u: r[u]["title"] for u in r}, {U[0]: "Nouveau titre 1", U[1]: "Ancien titre 2", U[2]: "Ancien titre 3", U[4]: "Ancien titre 5", U[5]: "Ancien titre 6"})
        self.assertEqual(r[U[4]]["badge"], "en_revision")   # « à relire » : rien ne change
        for u in U[:3]:   # personne ne les a relues : ni date de validation, ni badge absent
            self.assertEqual(r[u]["badge"], "non_relue")
            self.assertNotIn("val", r[u].get("lec") or {})
        self.assertEqual((r[U[1]]["st"], r[U[5]].get("ro"), r[U[5]].get("rv")), ("s", "reprise", U[1]))   # sujet et rattachement suivent le texte revenu

    def test_journal_dit_qui_a_decide(self):
        TQ.appliquer(self.c, tri())
        self.assertEqual([(d["uid"], d["type"], d["valeur"], d["auteur"]) for d in B.lire_json(self.c["decisions"])],
                         [(U[0], "tri", "nouveau", "tri-q3"), (U[1], "tri", "ancien", "olivier"), (U[2], "tri", "publier", "tri-q3")])

    def test_texte_ecarte_reconnu_a_la_collecte_suivante(self):
        TQ.appliquer(self.c, tri())
        v = B.lire_json(self.c["base"])["mesures"][1]["versions"]
        self.assertEqual([x.get("nature") for x in v], [None, "texte", "retour"])
        self.assertTrue(B.texte_connu(v[-1], v[-2]["empreinte"]) and B.texte_connu(v[-1], v[0]["empreinte"]))

    def test_un_texte_nouveau_repasse_en_revision(self):
        TQ.appliquer(self.c, tri())
        base = B.lire_json(self.c["base"])
        RP._nouvelle_version(base["mesures"][0], prop(1, title="Troisième titre"), "texte", "2027-01-20")
        B.ecrire_json(self.c["base"], base)
        BO.executer(self.c, ["calculs", "file", "export"])
        self.assertEqual((self.lignes()[U[0]]["title"], self.lignes()[U[0]]["badge"]), ("Nouveau titre 1", "en_revision"))

    def test_plan_second_passage_et_annulation(self):
        avant = self.octets()
        self.assertEqual(TQ.appliquer(self.c, tri(), ecrire=False)["faits"]["publier"], 1)
        self.assertEqual(self.octets(), avant)
        B.ecrire_json(self.c["decisions"], [])
        avant = self.octets()
        TQ.appliquer(self.c, tri())
        with self.assertRaisesRegex(ValueError, "déjà appliqué"):
            TQ.appliquer(self.c, tri())
        TQ.annuler(self.c)
        self.assertEqual(self.octets(), avant)
        with self.assertRaises(ValueError):
            TQ.annuler(self.c)

    def test_annulation_refusee_si_la_base_a_bouge(self):
        B.ecrire_json(self.c["decisions"], [])
        TQ.appliquer(self.c, tri())
        base = B.lire_json(self.c["base"])
        base["mesures"][5]["theme_id"] = "autre"
        B.ecrire_json(self.c["base"], base)
        with self.assertRaisesRegex(ValueError, "perdrait"):
            TQ.annuler(self.c)

    def test_etat_change_refuse(self):
        for faux in ({U[5]: {"decision": "nouveau", "raison": "r"}}, {U[0]: {"decision": "publier", "raison": "r"}}, {"m-x-1": {"decision": "nouveau", "raison": "r"}}):
            avant = self.octets()
            with self.assertRaisesRegex(ValueError, "Refaire le tri"):
                TQ.appliquer(self.c, tri(faux))
            self.assertEqual(self.octets(), avant)

    def test_verification_refuse_un_changement_ailleurs(self):
        TQ.appliquer(self.c, tri())
        x = B.lire_json(self.c["export"])
        y = json.loads(json.dumps(x))
        next(r for r in y["proposals"] if r["id"] == U[5])["imp"] = 1
        with self.assertRaises(AQ.Ecarts):
            TQ.verifier(x, y, tri({}), B.lire_json(self.c["base"]))


    def separees(self):
        """La 5 porte deux textes de la même intégration : le second a écrasé le premier."""
        base = B.lire_json(self.c["base"])
        m = base["mesures"][4]
        for k, q in ((1, "Première phrase écrasée du programme"), (2, "Seconde phrase gardée du programme")):
            RP._nouvelle_version(m, {**prop(5, title=f"Texte {k}"), "source_evidence": [{"quote": q, "source_url": "https://x.fr/c", "start": 10, "end": 10 + len(q)}]}, "modifiee", "2026-12-25")
            m["historique"].setdefault("alias", []).append(f"c-{k}")
            m.setdefault("rapprochements", []).append({"corpus_id": f"c-{k}", "date": "2026-12-25", "verdict": "modifiee"})
        B.ecrire_json(self.c["base"], base)
        self.executer_reference()
        return m["versions"][-2]["n"]

    def test_une_version_ecrasee_redevient_une_fiche(self):
        n = self.separees()
        x = TQ.appliquer(self.c, tri(separees=[{"de": U[4], "version": n, "vu": None} | {"vu": self.vu(U[4])}]))
        neuve, = x["fiches_separees"]
        r, base = self.lignes()[neuve], {m["uid"]: m for m in B.lire_json(self.c["base"])["mesures"]}
        self.assertEqual((neuve, r["title"], r["quote"], r["url"], r["badge"]), ("m-roussel-0007", "Texte 1", "Première phrase écrasée du programme", "https://x.fr/c", "non_relue"))
        # l'identifiant du corpus suit l'engagement : la prochaine intégration la reconnaît et ne touche pas l'ancienne
        self.assertEqual((base[neuve]["historique"]["corpus_id"], base[U[4]]["historique"]["alias"], base[U[4]]["historique"]["alias_retires"]), ("c-1", ["c-2"], ["c-1"]))
        self.assertIs(RP._connues({"mesures": list(base.values())})["c-1"], base[neuve])
        self.assertTrue(base[neuve]["a_annoter"] and base[neuve]["annotation"] is None)

    def test_la_collecte_suivante_ne_reperd_pas_l_engagement(self):
        n = self.separees()
        neuve, = TQ.appliquer(self.c, tri(separees=[{"de": U[4], "version": n, "vu": self.vu(U[4])}]))["fiches_separees"]
        base = B.lire_json(self.c["base"])
        avant = {m["uid"]: (len(m["versions"]), m["versions"][-1]["title"]) for m in base["mesures"]}
        relues = [{**prop(5, title=f"Texte {k}"), "id": f"c-{k}", "source_evidence": m["versions"][-1]["sources"]}
                  for k, u in ((2, U[4]), (1, neuve)) for m in base["mesures"] if m["uid"] == u]
        for ordre in (relues, relues[::-1]):
            d = data(*ordre)
            RP.integrer(base, d, RP.plan(base, d))
            self.assertEqual({m["uid"]: (len(m["versions"]), m["versions"][-1]["title"]) for m in base["mesures"]}, avant)

    @unittest.skipUnless(hasattr(RP, "_deja_jugee_meme"), "demande la correction de l'intégration du 28 décembre (f40c52d)")
    def test_une_redite_relue_ne_remplace_pas_le_texte_retabli(self):
        base = B.lire_json(self.c["base"])
        m = next(m for m in base["mesures"] if m["uid"] == U[1])
        redite = {**prop(2, title="Ancien titre 2, dit autrement"), "id": "c-redite", "source_evidence": m["versions"][0]["sources"]}
        m["historique"]["alias"] = ["c-redite"]
        m["rapprochements"] = [{"methode": "texte", "score": .9, "date": "2026-12-10", "corpus_id": "c-redite", "verdict": "meme", "cible": U[1]}]
        B.ecrire_json(self.c["base"], base)
        TQ.appliquer(self.c, tri())
        base = B.lire_json(self.c["base"])
        RP.integrer(base, data(redite), RP.plan(base, data(redite)))
        self.assertEqual(next(m for m in base["mesures"] if m["uid"] == U[1])["versions"][-1]["title"], "Ancien titre 2")

    def vu(self, u):
        base = {m["uid"]: m for m in B.lire_json(self.c["base"])["mesures"]}
        return TQ._vu(base[u], self.lignes().get(u))

    def test_premiere_version_separee_l_ancienne_garde_l_identifiant_de_son_texte(self):
        self.separees()
        base = B.lire_json(self.c["base"])
        m = base["mesures"][4]
        premier = m["historique"]["corpus_id"]
        neuve = TQ.separer(base, {"de": U[4], "version": 1}, "2026-12-28")
        self.assertEqual((base["mesures"][-1]["uid"], base["mesures"][-1]["historique"]["corpus_id"]), (neuve, premier))
        self.assertEqual((m["historique"]["corpus_id"], m["historique"]["alias"]), ("c-2", ["c-1"]))

    def test_un_morceau_de_phrase_jamais_extrait_devient_une_fiche(self):
        self.separees()
        base = B.lire_json(self.c["base"])
        x = {"de": U[4], "texte": {"titre": "T", "resume": "R", "citation": "phrase gardée"}}
        TQ.separer(base, x, "2026-12-28")
        s, h = base["mesures"][-1]["versions"][0]["sources"][0], base["mesures"][-1]["historique"]
        self.assertEqual((s["quote"], s["start"], s["end"], s["source_url"]), ("phrase gardée", 18, 31, "https://x.fr/c"))
        self.assertEqual(h["conservee"], "2026-12-28")   # introuvable par une collecte : ne pas la croire retirée
        with self.assertRaisesRegex(ValueError, "aucune de ses citations"):
            TQ.separer(base, {**x, "texte": {**x["texte"], "citation": "jamais écrit"}}, "2026-12-28")

    def test_un_doublon_parait_rattache_sans_peser(self):
        roles = self.c["donnees"] / "roles_propositions_2027.json"
        avant = roles.read_bytes()
        d = {**DECISIONS, U[2]: {"decision": "rattacher", "raison": "r", "role": "reprise", "vers": [U[0]]}}
        x, r = TQ.appliquer(self.c, tri(d)), self.lignes()[U[2]]
        self.assertEqual((r["ro"], r["rv"], r["title"]), ("reprise", U[0], "Ancien titre 3"))
        self.assertEqual((x["comptent_avant"], x["comptent"]), (3, 3))   # une fiche de plus à lire, aucune de plus qui compte
        self.assertFalse(self.c["donnees"].joinpath("roles_tri.tmp").exists())
        TQ.annuler(self.c)
        self.assertEqual(roles.read_bytes(), avant)

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "numpy absent")
    def test_l_index_de_recherche_ne_change_qu_a_l_application(self):
        import numpy as np
        base, index = B.lire_json(self.c["base"]), self.c["donnees"] / RS.API.fichier_index
        cles = sorted({RS.cle(RS.texte_mesure({**m, "versions": m["versions"][:n]})) for m in base["mesures"] for n in (1, len(m["versions"]))})
        np.save(index.with_suffix(".npy"), np.random.default_rng(1).random((len(cles), RS.API.dim), dtype=np.float32).astype(np.float16))
        index.with_suffix(".json").write_text(json.dumps({"modele": RS.API.modele, "cles": cles}), encoding="utf-8")
        self.executer_reference()
        f = [self.c["donnees"] / f"{RS.INDEX_SITE}{s}" for s in (".npy", ".json")]
        lu = lambda: [(p.read_bytes(), p.stat().st_mtime_ns) for p in f]
        avant = lu()
        TQ.appliquer(self.c, tri(), ecrire=False)
        with self.assertRaises(AQ.Ecarts):
            TQ.appliquer(self.c, tri(acceptes={}))
        self.assertEqual(lu(), avant)   # ni un aperçu, ni un refus
        TQ.appliquer(self.c, tri())
        self.assertIn(U[2], json.loads(f[1].read_bytes())["uids"])
        TQ.annuler(self.c)
        self.assertEqual([x for x, _ in lu()], [x for x, _ in avant])

    def test_un_rattachement_tombe_se_voit_et_peut_etre_garde(self):
        f, base = self.c["donnees"] / "roles_propositions_2027.json", B.lire_json(self.c["base"])
        x = B.lire_json(f)   # la 6 renvoie à la 1, lue avant que son texte change
        x["roles"][U[5]].update(vers=[U[0]], textes={U[0]: "ancien", U[5]: x["roles"][U[5]]["textes"][U[5]]})
        B.ecrire_json(f, x)
        self.executer_reference()
        r = TQ.appliquer(self.c, tri(), ecrire=False)
        self.assertEqual((r["rattachements_tombes"], r["comptent"]), ({U[5]: f"texte changé : {U[0]}"}, 5))
        t = TQ.marquer(tri(roles={U[5]: {"role": "reprise", "vers": [U[0]], "raison": "toujours vrai"}}), base, B.lire_json(self.c["export"]))
        r = TQ.appliquer(self.c, t)
        self.assertEqual((r["rattachements_tombes"], r["comptent"], self.lignes()[U[5]]["rv"]), ({}, 4, U[0]))

    def test_rattachement_sans_fiche_qui_porte_l_engagement(self):
        roles = self.c["donnees"] / "roles_propositions_2027.json"
        avant = (roles.read_bytes(), self.octets())
        d = {**DECISIONS, U[2]: {"decision": "rattacher", "raison": "r", "role": "reprise", "vers": [U[3]]}}   # la 4 reste cachée
        with self.assertRaises(AQ.Ecarts):
            TQ.appliquer(self.c, tri(d))
        self.assertEqual((roles.read_bytes(), self.octets()), avant)

    def test_une_phrase_perdue_arrete_tout(self):
        avant = self.octets()
        with self.assertRaises(AQ.Ecarts) as e:
            TQ.appliquer(self.c, tri(acceptes={}))
        self.assertIn("plus citée nulle part", str(e.exception))
        self.assertEqual(self.octets(), avant)

    def test_retour_a_une_version_choisie(self):
        n = self.separees()
        TQ.appliquer(self.c, tri({**DECISIONS, U[4]: {"decision": "ancien", "raison": "r", "version": n}}, acceptes={U[0]: "r", U[4]: "r"}))
        self.assertEqual((self.lignes()[U[4]]["title"], self.lignes()[U[4]]["quote"]), ("Texte 1", "Première phrase écrasée du programme"))

    def test_apres_une_collecte_seules_les_fiches_changees_sont_a_reprendre(self):
        base, export = B.lire_json(self.c["base"]), B.lire_json(self.c["export"])
        t = TQ.marquer(tri(json.loads(json.dumps(DECISIONS))), base, export)
        self.assertEqual(TQ.etat(base, export, t), {"a_reprendre": {}, "jamais_triees": {}})
        RP._nouvelle_version(base["mesures"][0], prop(1, title="Arrivé avec la collecte"), "texte", "2026-12-29")
        del t["decisions"][U[3]]
        self.assertEqual(TQ.etat(base, export, t), {"a_reprendre": {U[0]: "le texte a changé"}, "jamais_triees": {U[3]: "Ancien titre 4"}})
        B.ecrire_json(self.c["base"], base)
        with self.assertRaisesRegex(ValueError, "Refaire le tri"):
            TQ.appliquer(self.c, t)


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

    def test_corrections_et_reponses(self):
        def corrige(choix, **k):
            return TQ.preparer(self.TRI, {"reponses": [{"id": "d", "choix": choix}]}, {"d": k})["d"]
        rattacher = {"decision": "rattacher", "role": "reprise", "vers": ["a"]}
        self.assertEqual(corrige("deja", **rattacher)["vers"], ["a"])   # « déjà dite » : rattachée à celle qui la dit
        with self.assertRaisesRegex(ValueError, "contredit"):
            corrige("publier", **rattacher)
        self.assertEqual(corrige("publier", **rattacher, a_confirmer="?")["a_confirmer"], "?")
        with self.assertRaisesRegex(ValueError, "impossible"):
            corrige("deja", decision="rattacher")
        with self.assertRaisesRegex(ValueError, "absentes"):
            TQ.preparer(self.TRI, None, {"z": rattacher})

    def test_texte_decoupe_et_morceaux_ensemble(self):
        self.assertEqual(self.lu(a="ancien"), {"a": "ancien", "b": "attente", "c": "ancien", "d": "deja"})
        with self.assertRaisesRegex(ValueError, "morceau"):
            self.lu(b="deja")


if __name__ == "__main__":
    unittest.main()
