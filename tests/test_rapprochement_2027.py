import json
import sys
import tempfile
import copy
import unittest
from pathlib import Path
from unittest import mock

import base_2027 as B
import boussole_2027 as BO
import rapprochement_2027 as R
from test_base_2027 import data

SMIC = ("Hausse du SMIC", "Porter le SMIC à 1600 euros nets par mois dès le début du quinquennat.")
TEXTES = {
    "quasi": ("Hausse du SMIC", "Porter le SMIC à 1600 euros nets par mois dès le début du quinquennat !"),   # 1.0
    "precis": ("Hausse du SMIC à 1600 euros",
               "Porter le SMIC à 1600 euros nets par mois dès juillet 2027, puis l'indexer sur les prix."),  # 0.60
    "modif": ("Hausse du SMIC", "Porter le SMIC à 1400 euros nets par mois en fin de quinquennat."),           # 0.80
    "loin": ("Gratuité des cantines", "Rendre les cantines scolaires gratuites pour tous les élèves du primaire."),
}


def mesure(i, titre, description, doc="doc-a", seg="s001", start=0, cand="roussel", quote=None):
    return {"id": f"corpus-{i:024d}", "candidate_id": cand, "theme_id": "emploi", "title": titre,
            "description": description, "precision": "precis", "axes": {"eco": -60},
            "source_evidence": [{"document_id": doc, "segment_id": seg, "start": start, "end": start + 50,
                                 "quote": quote or f"citation {i} " + "x" * 50}]}


class SimilarityTests(unittest.TestCase):
    def test_scores_and_overlap(self):
        e = R.empreinte_texte(*SMIC)
        self.assertEqual(R.similarite(e, R.empreinte_texte(*TEXTES["quasi"])), 1.0)
        self.assertLess(R.similarite(e, R.empreinte_texte(*TEXTES["loin"])), R.SEUIL_DIFFERENTE)
        for k in ("precis", "modif"):
            self.assertTrue(R.SEUIL_DIFFERENTE <= R.similarite(e, R.empreinte_texte(*TEXTES[k])) < R.SEUIL_MEME, k)
        a = {"document_id": "d", "segment_id": "s1", "start": 10, "end": 60}
        self.assertTrue(R.citations_chevauchent(a, {**a, "start": 50, "end": 90}))
        self.assertFalse(R.citations_chevauchent(a, {**a, "start": 60, "end": 90}))
        self.assertFalse(R.citations_chevauchent(a, {**a, "segment_id": "s2"}))
        q = "une citation assez longue pour compter comme identique entre deux sources"
        self.assertTrue(R.citations_chevauchent({"quote": q}, {"quote": q.upper()}))

    def test_prefilter_keeps_best(self):
        pool = [(k, R.empreinte_texte(*t)) for k, t in TEXTES.items()]
        self.assertEqual(R.meilleurs(R.empreinte_texte(*SMIC), pool, k=2)[0][1], "quasi")


def base_initiale():
    base, _ = B.migrer(data(mesure(1, *SMIC, doc="doc-a", seg="s001"),
                            mesure(2, "Autre mesure", "Créer un pôle public du médicament.", doc="doc-a", seg="s002"),
                            mesure(3, "Hors document", "Interdire les licenciements boursiers.", doc="doc-b", seg="s009")))
    return base


class IntegrationTests(unittest.TestCase):
    def test_plan_and_integration_verdicts(self):
        base = base_initiale()
        uid_smic, uid_pole, uid_b = (m["uid"] for m in base["mesures"])
        export = data(
            mesure(1, *SMIC, doc="doc-a", seg="s001"),                                            # connue
            mesure(10, "Hausse du SMIC", "Porter le SMIC à 1600 euros nets, sans attendre.", doc="doc-a", seg="s001", start=20),  # citation : meme
            mesure(11, *TEXTES["precis"], doc="doc-c", seg="s100"),                                # a arbitrer -> precisee
            mesure(12, *TEXTES["loin"], doc="doc-c", seg="s101"),                                  # nouvelle
            mesure(13, *TEXTES["loin"], doc="doc-c", seg="s102", start=300),                       # redite du 12 dans l'export
        )
        pre = R.plan(base, export)
        self.assertEqual({k: v["verdict"] for k, v in pre.items()},
                         {export["proposals"][1]["id"]: "meme", export["proposals"][2]["id"]: "a_arbitrer",
                          export["proposals"][3]["id"]: "nouvelle", export["proposals"][4]["id"]: "meme"})
        self.assertEqual(pre[export["proposals"][1]["id"]]["methode"], "citation")
        self.assertIn("existante", pre[export["proposals"][2]["id"]]["paire"])
        verdicts = {export["proposals"][2]["id"]: {"verdict": "precisee", "confiance": .9, "note": "date ajoutée"}}
        rapport = R.integrer(base, export, pre, verdicts)
        self.assertEqual((rapport["connues"], rapport["meme"], rapport["precisee"], rapport["nouvelles"]), (1, 2, 1, 1))
        by = {m["uid"]: m for m in base["mesures"]}
        smic = by[uid_smic]
        self.assertEqual(len(smic["versions"]), 2)
        self.assertEqual(smic["versions"][-1]["nature"], "precisee")
        self.assertIn(export["proposals"][1]["id"], smic["historique"]["alias"])
        self.assertEqual(by[uid_pole]["statut"], "non_reprise")  # doc-a couvert, mesure absente
        self.assertEqual(by[uid_b]["statut"], "active")          # doc-b non couvert
        nouvelle = [m for m in base["mesures"] if m["historique"]["corpus_id"] == export["proposals"][3]["id"]][0]
        self.assertEqual(len(nouvelle["versions"][-1]["sources"]), 2)  # la redite a rejoint la nouvelle mesure
        vues = B.calculer(base, [])
        B.construire_file(base, vues, {})
        self.assertNotIn("mesure_modifiee", {f["motif"] for f in smic["file"]})  # precisee : pas de relecture
        # Les identifiants deja vus sont reconnus au run suivant : rien de nouveau.
        self.assertEqual(R.plan(base, export), {})

    def test_reextraction_garde_l_uid_et_adopte_les_textes_et_le_cadre(self):
        for adopter in (False, True):
            base = base_initiale()
            smic = base["mesures"][0]
            nouveau = mesure(30, "Hausse du SMIC pour lutter contre la pauvreté au travail",
                             "Porter le SMIC à 1600 euros nets pour lutter contre la pauvreté au travail.", doc="doc-a", seg="s001")
            nouveau["context"] = "Lutter contre la pauvreté au travail"
            pre = R.plan(base, data(nouveau))
            self.assertEqual(pre[nouveau["id"]]["verdict"], "meme")   # meme citation : meme mesure, uid conserve
            rapport = R.integrer(base, data(nouveau), pre, adopter_textes=adopter)
            self.assertEqual(len(base["mesures"]), 3)
            self.assertEqual(smic["proposition"]["context"], "Lutter contre la pauvreté au travail")   # cadre repris dans les deux cas
            if adopter:
                self.assertEqual((rapport["reecrites"], len(smic["versions"]), smic["versions"][-1]["nature"]), (1, 2, "reextraction"))
                self.assertIn("pauvreté", smic["proposition"]["description"])
                self.assertTrue(smic["a_annoter"])
                vues = B.calculer(base, [])
                B.construire_file(base, vues, {})
                self.assertNotIn("mesure_modifiee", {f["motif"] for f in smic["file"]})   # pas de relecture en bloc
                self.assertEqual(B.exporter(base, vues, {})["proposals"][0]["cx"], "Lutter contre la pauvreté au travail")
            else:
                self.assertEqual((rapport["reecrites"], len(smic["versions"])), (0, 1))
                self.assertEqual(smic["proposition"]["description"], SMIC[1])

    def test_document_redecoupe_ne_melange_pas_les_mesures(self):
        # incident du 2026-12-09 : document collecte de nouveau, « s001 » designe maintenant un autre passage
        ancien, voisin = mesure(1, *SMIC), mesure(2, *TEXTES["loin"], seg="s002", quote="cantines gratuites")
        for p, q in ((ancien, "SMIC à 1600 euros"), (voisin, "cantines gratuites")):
            p["source_evidence"][0].update(text_hash="avant", quote=q)
        base, _ = B.migrer(data(ancien, voisin))
        uid_smic, uid_cantines = (m["uid"] for m in base["mesures"])
        cantines = mesure(50, "Cantines gratuites", TEXTES["loin"][1], seg="s001", quote="cantines gratuites")
        smic = mesure(51, "Hausse du SMIC à 1600 euros", SMIC[1], seg="s002", quote="SMIC à 1600 euros")
        for p in (cantines, smic):
            p["source_evidence"][0]["text_hash"] = "apres"
        pre = R.plan(base, data(cantines, smic))
        verdicts = {c: {"verdict": "meme", "confiance": .95, "note": ""} for c in pre}
        R.integrer(base, data(cantines, smic), pre, verdicts, adopter_textes=True)
        by = {m["uid"]: m["versions"][-1]["description"] for m in base["mesures"]}
        self.assertEqual(by, {uid_smic: SMIC[1], uid_cantines: TEXTES["loin"][1]})

    def test_une_mesure_ne_prend_qu_un_texte(self):
        # deux engagements tires de la meme phrase : le plus proche garde la mesure, l'autre n'ecrase rien
        base = base_initiale()
        uid = base["mesures"][0]["uid"]
        proche = mesure(60, "Hausse du SMIC", SMIC[1] + " Dès 2027.")
        autre = mesure(61, "Fin des heures supplémentaires défiscalisées", "Supprimer la défiscalisation des heures supplémentaires.")
        for ordre in ((proche, autre), (autre, proche)):
            b = copy.deepcopy(base)
            pre = R.plan(b, data(*ordre))
            self.assertEqual((pre[proche["id"]]["verdict"], pre[autre["id"]]["verdict"]), ("meme", "a_arbitrer"))
            R.integrer(b, data(*ordre), pre, {autre["id"]: {"verdict": "differente", "confiance": .95, "note": ""}}, adopter_textes=True)
            m = next(m for m in b["mesures"] if m["uid"] == uid)
            self.assertEqual((m["proposition"]["title"], len(m["versions"])), ("Hausse du SMIC", 2))
            self.assertIn(autre["title"], {x["proposition"]["title"] for x in b["mesures"]})
            avant = [x["versions"][-1]["title"] for x in b["mesures"]]
            R.integrer(b, data(*ordre), R.plan(b, data(*ordre)), adopter_textes=True)   # relancer ne change rien
            self.assertEqual([x["versions"][-1]["title"] for x in b["mesures"]], avant)

    def test_un_identifiant_rattache_a_tort_ne_donne_pas_son_texte(self):
        base = base_initiale()
        smic = base["mesures"][0]
        intrus = mesure(20, *TEXTES["loin"], doc="doc-c", seg="s101")
        smic["historique"]["alias"] = [intrus["id"]]
        export = data(intrus, doc_b := mesure(3, "Hors document", "Interdire les licenciements boursiers.", doc="doc-b", seg="s009"))
        rapport = R.integrer(base, export, R.plan(base, export))
        self.assertEqual((len(smic["versions"]), len(smic["versions"][-1]["sources"])), (1, 1))
        self.assertEqual(smic["versions"][-1]["title"], SMIC[0])
        self.assertEqual([x["uid"] for x in rapport["alias_incoherents"]], [smic["uid"]])

    def test_un_identifiant_rattache_a_tort_ne_donne_pas_ses_preuves(self):
        # la proposition d'origine est la, l'intrus aussi : ses citations ne doivent pas rejoindre la mesure
        base = base_initiale()
        smic = base["mesures"][0]
        intrus = mesure(20, *TEXTES["loin"], doc="doc-c", seg="s101", quote="les cantines scolaires seront gratuites")
        reformulee = mesure(21, *TEXTES["precis"], doc="doc-c", seg="s102")           # texte proche : preuve reprise
        tranchee = mesure(22, "Salaire plancher", "Aucun emploi payé en dessous du seuil de dignité.", doc="doc-c", seg="s103")
        smic["historique"]["alias"] = [p["id"] for p in (intrus, reformulee, tranchee)]
        smic["rapprochements"] = [{"corpus_id": tranchee["id"], "methode": "arbitre", "verdict": "meme"}]
        export = data(mesure(1, *SMIC), intrus, reformulee, tranchee)
        rapport = R.integrer(base, export, R.plan(base, export))
        self.assertEqual({s["segment_id"] for s in smic["versions"][-1]["sources"]}, {"s001", "s102", "s103"})
        self.assertEqual((len(smic["versions"]), [x["corpus_id"] for x in rapport["alias_incoherents"]]), (1, [intrus["id"]]))

    def test_deux_propositions_identiques_ecartees_ne_font_qu_une_mesure(self):
        base = base_initiale()
        export = data(mesure(30, *TEXTES["precis"], doc="doc-c", seg="s100"),
                      mesure(31, *TEXTES["precis"], doc="doc-d", seg="s200", quote="une autre citation " + "y" * 50))
        smic = base["mesures"][0]["uid"]
        pre = {p["id"]: {"verdict": "a_arbitrer", "cible": smic, "score": .6, "methode": "texte"} for p in export["proposals"]}
        avis = {p["id"]: {"verdict": "differente", "confiance": .9, "note": ""} for p in export["proposals"]}
        rapport = R.integrer(base, export, pre, avis)
        self.assertEqual((rapport["nouvelles"], rapport["meme"]), (1, 1))
        self.assertEqual(len(base["mesures"]), 4)
        self.assertEqual(len(base["mesures"][-1]["versions"][-1]["sources"]), 2)

    def test_mesure_conservee_n_est_pas_repassee_en_non_reprise(self):
        base = base_initiale()
        autre = mesure(40, "Hausse de la prime d'activité", "Relever la prime d'activité de dix pour cent.", doc="doc-a", seg="s005")
        export = data(autre)   # n'a pas la citation du SMIC : la mesure du SMIC n'est pas retrouvée
        R.integrer(base, export, R.plan(base, export))
        smic = base["mesures"][0]
        self.assertEqual(smic["statut"], "non_reprise")
        self.assertEqual(R.conserver_non_reprises(base, [smic["uid"]], "2026-12-09"), 1)
        self.assertEqual((smic["statut"], smic["historique"]["conservee"]), ("active", "2026-12-09"))
        R.integrer(base, export, R.plan(base, export))   # même export : elle reste active
        self.assertEqual(smic["statut"], "active")

    def test_une_precision_ajoutee_a_la_main_survit_a_la_relecture_de_sa_source(self):
        base = base_initiale()
        m, export = base["mesures"][0], data(mesure(1, *SMIC, doc="doc-a", seg="s001"))
        v = m["versions"][-1]
        texte = v["description"] + " Dès 2027."
        m["versions"].append({**v, "n": 2, "description": texte, "empreinte": B.empreinte(v["title"], texte),
                              "nature": "precisee", "complete": v["empreinte"]})
        m["proposition"]["description"] = texte
        R.integrer(base, export, R.plan(base, export))
        B.migrer(export, base=base)
        self.assertEqual((len(m["versions"]), m["proposition"]["description"]), (2, texte))
        autre = data(mesure(1, SMIC[0], SMIC[1] + " En deux temps.", doc="doc-a", seg="s001"))   # la source a changé
        R.integrer(base, autre, R.plan(base, autre))
        self.assertEqual((len(m["versions"]), m["versions"][-1]["nature"]), (3, "texte"))
        self.assertEqual(m["proposition"]["description"], SMIC[1] + " En deux temps.")

    def test_uncertain_and_modified(self):
        base = base_initiale()
        uid_smic = base["mesures"][0]["uid"]
        export = data(mesure(20, *TEXTES["modif"], doc="doc-d", seg="s1"), mesure(21, *TEXTES["precis"], doc="doc-d", seg="s2"))
        pre = R.plan(base, export)
        cid_modif, cid_precis = (p["id"] for p in export["proposals"])
        verdicts = {cid_modif: {"verdict": "modifiee", "confiance": .95, "note": "montant change"},
                    cid_precis: {"verdict": "meme", "confiance": .5, "note": "hesitant"}}  # confiance basse
        R.integrer(base, export, pre, verdicts)
        by = {m["uid"]: m for m in base["mesures"]}
        incertaine = [m for m in base["mesures"] if m["historique"]["corpus_id"] == cid_precis][0]
        self.assertEqual(incertaine["rapprochement"]["etat"], "incertain")
        vues = B.calculer(base, [])
        precedent = {uid_smic: {"id": uid_smic, "c": "roussel", "t": "emploi", "title": "Hausse du SMIC", "v": {"eco": -60}}}
        B.construire_file(base, vues, precedent)
        self.assertIn("mesure_modifiee", {f["motif"] for f in by[uid_smic]["file"]})
        self.assertEqual({f["motif"] for f in incertaine["file"]} >= {"rapprochement_incertain"}, True)
        rows = {r["id"]: r for r in B.exporter(base, vues, precedent)["proposals"]}
        self.assertEqual(rows[uid_smic]["badge"], "en_revision")      # ancienne version publiee
        self.assertNotIn(incertaine["uid"], rows)                    # doublon possible : pas publie
        dec = []
        B.nouvelle_decision(dec, base, incertaine["uid"], "validation", date="2099-01-01T00:00:00+00:00")
        vues = B.calculer(base, dec)
        B.construire_file(base, vues, precedent)
        self.assertIn(incertaine["uid"], {r["id"] for r in B.exporter(base, vues, precedent)["proposals"]})

    def test_arbiter_budget_and_cache(self):
        paires = {f"p{i}": {"existante": {"title": "a"}, "nouvelle": {"title": str(i)}} for i in range(3)}
        appels = []

        def fake(req, timeout, **kw):
            lot = json.loads(json.loads(req.data)["messages"][0]["content"].split("\n")[-1])["paires"]
            appels.append(len(lot))
            content = json.dumps({"paires": [{"id": x["id"], "verdict": "meme", "confidence": .9, "note": "ok"} for x in lot]})
            return {"choices": [{"finish_reason": "stop", "message": {"content": content}}]}
        cache = {}
        out = R.arbitrer(paires, "m", "k", None, cache, max_cost=R.COUT_PAR_PAIRE * 2.5, taille_lot=2, appel=fake)
        self.assertEqual((appels, len(out)), ([2], 2))  # le second lot depasserait le plafond
        out = R.arbitrer(paires, "m", "k", None, cache, max_cost=1, taille_lot=2, appel=fake)
        self.assertEqual((appels, len(out)), ([2, 1], 3))  # seules les paires hors cache sont envoyees


LOGEMENT = {
    "deux": ("Gel des loyers et rénovation des logements",
             "Geler les loyers pendant trois ans et rénover un million de logements par an."),
    "loyers": ("Gel des loyers", "Geler les loyers pendant deux ans."),
    "loyers_bis": ("Gel des loyers", "Geler tous les loyers pendant deux ans."),           # 0.98 de « loyers »
    "renov": ("Rénovation des logements", "Rénover un million de logements par an."),      # 0.25 de « loyers »
    "loyers_precis": ("Gel des loyers et rénovation des logements", "Geler les loyers pendant trois ans, sauf dans le parc "
                      "neuf, et rénover un million de logements par an."),
    "reformule": ("Gel des loyers et logements rénovés",
                  "Pendant trois ans, geler les loyers ; chaque année, rénover un million de logements."),
}


class EcrasementTests(unittest.TestCase):
    """Dans une meme integration, une proposition n'en efface jamais une autre (2026-12-28)."""

    def integrer(self, avant, propositions, verdicts, adopter=False):
        """Base d'une seule mesure (ou vide) ; `verdicts` : ceux de l'arbitre, par texte. Rend la base, le rapport et les
        textes courants. Relancer la meme integration ne doit rien changer, dans aucun champ."""
        base, _ = B.migrer(data(*avant))
        export = data(*propositions)
        pre = R.plan(base, export)
        avis = {p["id"]: {"verdict": verdicts[p["title"], p["description"]], "confiance": .95, "note": ""}
                for p in export["proposals"] if (p["title"], p["description"]) in verdicts}
        rapport = R.integrer(base, export, pre, avis, adopter_textes=adopter)
        textes = self.textes(base)
        self.relancer(base, export, adopter)
        return base, rapport, textes

    def relancer(self, base, export, adopter=False):
        avant = copy.deepcopy((base["mesures"], base["compteurs"]))
        self.assertEqual(R.plan(base, export), {})
        R.integrer(base, export, {}, adopter_textes=adopter)
        self.assertEqual((base["mesures"], base["compteurs"]), avant)

    def textes(self, base):
        return sorted((m["versions"][-1]["title"], m["versions"][-1]["description"]) for m in base["mesures"]
                      if m["statut"] == "active")

    def test_deux_engagements_tires_d_une_meme_mesure_restent_tous_les_deux(self):
        # l'ancien texte en disait deux ; le document relu les separe : chacun est « modifiee » (ou « precisee ») de l'ancien
        ancien = mesure(1, *LOGEMENT["deux"])
        a, b = LOGEMENT["loyers"], LOGEMENT["renov"]
        for ordre in ((a, b), (b, a)):
            for va, vb in (("modifiee", "modifiee"), ("modifiee", "precisee"), ("precisee", "modifiee"), ("precisee", "precisee")):
                for adopter in (False, True):
                    with self.subTest(ordre=[x[0] for x in ordre], verdicts=(va, vb), adopter=adopter):
                        base, rapport, textes = self.integrer(
                            [ancien], [mesure(10 + i, *x, doc="doc-c", seg=f"s{i}") for i, x in enumerate(ordre)],
                            {a: va, b: vb}, adopter)
                        self.assertEqual(textes, sorted([a, b]))
                        self.assertEqual([len(m["versions"]) for m in base["mesures"]], [2, 1])   # le premier garde l'uid
                        self.assertEqual(rapport["nouvelles"], 1)

    def test_la_mesure_a_part_garde_sa_preuve_son_cadre_et_son_identifiant(self):
        origine = mesure(1, *LOGEMENT["deux"])
        a = mesure(10, *LOGEMENT["loyers"], doc="doc-c", seg="s1", quote="nous gèlerons les loyers pendant deux ans")
        b = mesure(11, *LOGEMENT["renov"], doc="doc-c", seg="s2", quote="un million de logements rénovés chaque année")
        a["context"], b["context"] = "Se loger moins cher", "Se loger mieux"
        for ordre in ((a, b), (b, a)):
            for adopter in (False, True):
                with self.subTest(premier=ordre[0]["title"], adopter=adopter):
                    base, _, _ = self.integrer([origine], ordre, {LOGEMENT["loyers"]: "modifiee", LOGEMENT["renov"]: "modifiee"}, adopter)
                    ancienne, a_part = base["mesures"]
                    connues = R._connues(base)
                    for m, p in zip((ancienne, a_part), ordre):   # chaque texte avec sa preuve, son cadre et son identifiant
                        v = m["versions"][-1]
                        self.assertEqual((v["title"], v["description"], v["sources"]), (p["title"], p["description"], p["source_evidence"]))
                        self.assertEqual((m["proposition"]["context"], m["proposition"]["source_evidence"]), (p["context"], p["source_evidence"]))
                        self.assertIs(connues[p["id"]], m)
                    self.assertEqual((a_part["historique"]["corpus_id"], a_part["rapprochement"]["cible"]), (ordre[1]["id"], ancienne["uid"]))
                    self.assertNotIn(ordre[1]["id"], ancienne["historique"]["alias"])
                    # une integration suivante qui n'a que cette proposition la retrouve a sa place
                    avant = copy.deepcopy(ancienne)
                    self.relancer(base, {**data(ordre[1]), "documents_relus": []}, adopter)
                    self.assertEqual(ancienne, avant)

    def test_relancer_une_integration_ne_donne_pas_a_la_mesure_le_texte_de_sa_redite(self):
        # « meme » : la mesure garde son texte, au second passage comme au premier (1 076 textes changes le 2026-12-25)
        redite = mesure(10, *LOGEMENT["reformule"], doc="doc-c")
        base, rapport, textes = self.integrer([mesure(1, *LOGEMENT["deux"])], [redite], {LOGEMENT["reformule"]: "meme"})
        self.assertEqual((textes, rapport["meme"]), ([LOGEMENT["deux"]], 1))
        self.assertEqual({s["document_id"] for s in base["mesures"][0]["versions"][-1]["sources"]}, {"doc-a", "doc-c"})
        base["mesures"][0]["statut"] = "non_reprise"   # relue : elle redevient active sans changer de texte
        R.integrer(base, data(redite), {})
        self.assertEqual((self.textes(base), len(base["mesures"][0]["versions"])), ([LOGEMENT["deux"]], 1))
        # une reextraction, elle, prend la nouvelle formulation
        R.integrer(base, data(redite), {}, adopter_textes=True)
        self.assertEqual(self.textes(base), [LOGEMENT["reformule"]])

    def test_une_mesure_qui_change_de_texte_garde_les_preuves_de_ses_redites(self):
        redite, precis = mesure(10, *LOGEMENT["reformule"], doc="doc-c"), mesure(11, *LOGEMENT["loyers_precis"], doc="doc-d")
        for ordre in ((redite, precis), (precis, redite)):
            base, _, textes = self.integrer([mesure(1, *LOGEMENT["deux"])], [mesure(1, *LOGEMENT["deux"]), *ordre],
                                            {LOGEMENT["reformule"]: "meme", LOGEMENT["loyers_precis"]: "precisee"})
            self.assertEqual(textes, [LOGEMENT["loyers_precis"]])
            sources = base["mesures"][0]["versions"][-1]["sources"]
            self.assertEqual((sources[0]["document_id"], {s["document_id"] for s in sources}), ("doc-d", {"doc-a", "doc-c", "doc-d"}))

    def test_une_proposition_qui_redit_l_ancien_texte_n_est_pas_effacee_par_une_modification(self):
        # « meme » que l'ancien texte d'un cote, « modifiee » de l'autre : les deux engagements restent, dans les deux ordres
        redite, modif = mesure(10, *LOGEMENT["reformule"], doc="doc-c"), mesure(11, *LOGEMENT["loyers"], doc="doc-d")
        for ordre in ((redite, modif), (modif, redite)):
            for adopter in (False, True):
                with self.subTest(premier=ordre[0]["title"], adopter=adopter):
                    _, _, textes = self.integrer([mesure(1, *LOGEMENT["deux"])], ordre,
                                                 {LOGEMENT["reformule"]: "meme", LOGEMENT["loyers"]: "modifiee"}, adopter)
                    self.assertIn(LOGEMENT["loyers"], textes)
                    self.assertEqual(len(textes), 2)
                    self.assertTrue(any("rénov" in d.casefold() for _, d in textes))

    def test_une_nouvelle_mesure_n_est_pas_effacee_par_une_modification(self):
        # l'engagement vient d'entrer dans la base : un autre passage du meme export qui le change est un autre engagement
        for ordre in (("deux", "renov"), ("renov", "deux")):
            with self.subTest(ordre=ordre):
                _, _, textes = self.integrer([], [mesure(10 + i, *LOGEMENT[k], doc="doc-c", seg=f"s{i}")
                                                  for i, k in enumerate(ordre)], {LOGEMENT[ordre[1]]: "modifiee"})
                self.assertEqual(textes, sorted(LOGEMENT[k] for k in ordre))

    def test_la_proposition_d_origine_ne_reprend_pas_la_place_du_document_nouveau(self):
        # la proposition d'origine est encore dans l'export : lue apres la nouvelle, elle remettait l'ancien texte
        origine, modif = mesure(1, *LOGEMENT["deux"]), mesure(10, *LOGEMENT["loyers"], doc="doc-c")
        for verdict in ("modifiee", "precisee"):
            vus = []
            for ordre in ((origine, modif), (modif, origine)):
                base, _, textes = self.integrer([origine], ordre, {LOGEMENT["loyers"]: verdict})
                self.assertEqual((len(base["mesures"]), len(base["mesures"][0]["versions"])), (1, 2))
                vus.append(textes)
            self.assertEqual(vus, [[LOGEMENT["loyers"]]] * 2)

    def test_un_document_nouveau_precise_toujours_une_mesure(self):
        # cas legitime : le second texte contient le premier, rien n'est perdu ; mesure ancienne, redite ou toute nouvelle
        precis = mesure(11, *LOGEMENT["loyers_precis"], doc="doc-d")
        for avant, autre in (([mesure(1, *LOGEMENT["deux"])], mesure(10, *LOGEMENT["reformule"], doc="doc-c")),
                             ([], mesure(10, *LOGEMENT["deux"], doc="doc-c"))):
            with self.subTest(base=len(avant)):
                base, rapport, textes = self.integrer(avant, [autre, precis],
                                                      {LOGEMENT["reformule"]: "meme", LOGEMENT["loyers_precis"]: "precisee"})
                self.assertEqual((textes, rapport["precisee"]), ([LOGEMENT["loyers_precis"]], 1))
                self.assertEqual((len(base["mesures"]), len(base["mesures"][0]["versions"])), (1, 2))
        # la meme precision dite deux fois : une source de plus, pas une mesure de plus
        base, _, textes = self.integrer([mesure(1, *LOGEMENT["deux"])],
                                        [precis, mesure(12, *LOGEMENT["reformule"], doc="doc-e")],
                                        {LOGEMENT["loyers_precis"]: "precisee", LOGEMENT["reformule"]: "precisee"})
        self.assertEqual(textes, [LOGEMENT["loyers_precis"]])

    def test_deux_nouvelles_propositions_de_la_meme_phrase(self):
        # second chemin : la seconde cite le meme passage qu'une mesure creee juste avant par le meme export ; prise pour sa
        # « principale », elle la reecrivait (reextraction) ou n'y laissait que sa citation
        cantines = ("Gratuité des cantines", "Rendre les cantines gratuites, dans le cadre du plan pour l'enfance et la jeunesse.")
        creches = ("Ouverture de crèches", "Ouvrir des crèches, dans le cadre du plan pour l'enfance et la jeunesse.")   # 0.53
        a, b = mesure(10, *cantines, start=0), mesure(11, *creches, start=30)
        for adopter in (False, True):
            for ordre in ((a, b), (b, a)):
                with self.subTest(adopter=adopter, premier=ordre[0]["title"]):
                    base, _ = B.migrer(data(mesure(1, *SMIC, doc="doc-z")))
                    pre = R.plan(base, data(*ordre))
                    second = pre[ordre[1]["id"]]
                    self.assertEqual((second["verdict"], second["cible"]), ("a_arbitrer", ordre[0]["id"]))
                    self.assertIn("existante", second["paire"])
                    sans_avis = copy.deepcopy(base)
                    R.integrer(sans_avis, data(*ordre), pre, adopter_textes=adopter)   # sans arbitre : en attente, rien d'efface
                    self.assertEqual(self.textes(sans_avis), sorted([SMIC, cantines, creches]))
                    self.assertEqual(sans_avis["mesures"][-1]["rapprochement"]["etat"], "incertain")
                    R.integrer(base, data(*ordre), pre, {ordre[1]["id"]: {"verdict": "differente", "confiance": .95, "note": ""}},
                               adopter_textes=adopter)
                    self.assertEqual(self.textes(base), sorted([SMIC, cantines, creches]))
                    self.assertTrue(all(len(m["versions"]) == 1 for m in base["mesures"]))
                    for x in (base, sans_avis):
                        self.relancer(x, data(*ordre), adopter)

    def test_le_texte_d_une_mesure_creee_n_est_pas_repris_par_sa_redite(self):
        base, _ = B.migrer(data(mesure(1, *SMIC, doc="doc-z")))
        export = data(mesure(10, *LOGEMENT["loyers"], start=0), mesure(11, *LOGEMENT["loyers_bis"], start=30))
        pre = R.plan(base, export)
        self.assertEqual((pre[export["proposals"][1]["id"]]["verdict"], pre[export["proposals"][1]["id"]]["principale"]), ("meme", False))
        rapport = R.integrer(base, export, pre, adopter_textes=True)
        self.assertEqual((rapport["reecrites"], self.textes(base)), (0, sorted([SMIC, LOGEMENT["loyers"]])))


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        B.ecrire_json(self.dir / "donnees" / "base_2027.json", base_initiale())
        self.export = self.dir / "export.json"
        self.export.write_text(json.dumps(data(mesure(30, *TEXTES["precis"], doc="doc-z", seg="s1"),
                                                mesure(31, *TEXTES["loin"], doc="doc-z", seg="s2"))), encoding="utf-8")

    def run_cli(self, *args):
        with mock.patch.object(sys, "argv", ["x", "--racine", str(self.dir), *args]), mock.patch("builtins.print"):
            return BO.main()

    def mesures(self):
        return B.lire_json(self.dir / "donnees" / "base_2027.json")["mesures"]

    def test_plan_then_no_budget_then_without_arbitration(self):
        self.assertEqual(self.run_cli("integrer", "--input", str(self.export), "--plan"), 0)
        self.assertEqual(len(self.mesures()), 3)
        self.assertEqual(self.run_cli("integrer", "--input", str(self.export)), 0)  # paire a arbitrer, pas de budget
        self.assertEqual(len(self.mesures()), 3)
        self.assertEqual(self.run_cli("integrer", "--input", str(self.export), "--sans-arbitrage"), 0)
        ms = self.mesures()
        self.assertEqual(len(ms), 5)
        self.assertEqual(sum((m.get("rapprochement") or {}).get("etat") == "incertain" for m in ms), 1)
        self.assertTrue(list((self.dir / "runs").glob("*.md")))

    def test_paid_arbitration_with_cap(self):
        def fake(req, timeout, **kw):
            lot = json.loads(json.loads(req.data)["messages"][0]["content"].split("\n")[-1])["paires"]
            content = json.dumps({"paires": [{"id": x["id"], "verdict": "precisee", "confidence": .9, "note": "ok"} for x in lot]})
            return {"choices": [{"finish_reason": "stop", "message": {"content": content}}]}
        with mock.patch("scoring_context_2027.request_json", side_effect=fake), \
                mock.patch("llm_logging_2027.LLMJournal") as journal, mock.patch("update_corpus_2027.journal_cost", return_value=0.0), \
                mock.patch("pipeline_scoring_2027.load_env_file"), mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": "t"}):
            journal.return_value.path = self.dir / "j.jsonl"
            self.assertEqual(self.run_cli("integrer", "--input", str(self.export), "--max-cost", "0.1"), 0)
        smic = self.mesures()[0]
        self.assertEqual((len(smic["versions"]), smic["versions"][-1]["nature"]), (2, "precisee"))
        self.assertTrue(B.lire_json(self.dir / "donnees" / "cache_rapprochement_2027.json"))


if __name__ == "__main__":
    unittest.main()
