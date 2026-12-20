import json
import unittest
from copy import deepcopy

import annotation_2027 as annotation
import contexte_2027 as contexte
import decisions_2027 as decisions
import essai_q2_2027 as essai
import programme_corpus_2027 as corpus
import reponses_sujets_2027 as sujets
from texte_lecture_2027 import nettoyer, presenter, lecture


class TestTexteLecture(unittest.TestCase):
    def test_graphies(self):
        for brut, attendu in [
            ("sécu- rité, entrepre-\nneurs, hôpi-\r\n taux", "sécurité, entrepreneurs, hôpitaux"),
            ("libre- échange, non- prolifération, pro- Frexit", "libre-échange, non-prolifération, pro-Frexit"),
            ("franco­allemande, crypto-­actifs, ﬁscal", "franco-allemande, crypto-actifs, fiscal"),
            ("ﬁnan- cement, créa- tions", "financement, créations"),
            ("vingt- dix, sous-do- tées", "vingt-dix, sous-dotées"),
            ("4 mil- liards → 2 mil- liards", "4 milliards → 2 milliards"),
        ]:
            self.assertEqual(nettoyer(brut), attendu)
            self.assertEqual(nettoyer(attendu), attendu)
        for brut in [None, "SMIC - 10 %, 2026-2027", "usages- agriculture", "éco- et socio-",
                     "sé-\n\ncurité", "arc-en-ciel", "terme- inconnu", "1\u202f600 €", "œuvre"]:
            self.assertEqual(nettoyer(brut), brut)

    def test_source_et_positions(self):
        brut = "Page 1. Améliorer la sécu- rité des entrepre- neurs. Suite"
        chunk = {"segments": [{"id": "p1:0", "text": brut, "offset": 0}]}
        original = deepcopy(chunk)
        self.assertIn("sécurité", lecture(chunk)["segments"][0]["text"])
        self.assertEqual(original, chunk)
        a, b = corpus.locate_quote("Améliorer la sécurité des entrepreneurs", brut)
        self.assertEqual(brut[a:b], "Améliorer la sécu- rité des entrepre- neurs")

    def test_requetes_et_cles(self):
        it = {"quote": "sécu- rité", "id": "hôpi- taux", "title": "ﬁscal",
              "passage": "envi- ronnement", "lexique": {"X": ["créa- tions"]}}
        avant = deepcopy(it)
        cle = contexte.cle("test", it, "medium")
        for module in (annotation, contexte, essai):
            contenu = module.requete("test", [it], "medium")["messages"][0]["content"]
            self.assertIn("sécurité", contenu)
            self.assertNotIn("sécu- rité", contenu)
        for module in (decisions, essai):
            etat = module.etat(it)
            self.assertEqual(etat["passage"], "environnement")
            self.assertEqual(etat["lexique"]["X"], ["créations"])
        self.assertEqual(it, avant)
        self.assertEqual(lecture(it)["id"], it["id"])
        self.assertEqual(contexte.cle("test", it, "medium"), cle)
        self.assertNotEqual(contexte.cle("test", lecture(it), "medium"), cle)

    def test_export_reversible(self):
        r = {"quote": "protec- tion", "title": "Une mesure", "ctx": ["mil- liards", ""]}
        avant = deepcopy(r)
        signature = sujets.empreinte_texte(r)
        presenter(r)
        self.assertEqual(r["quote"], "protection")
        self.assertEqual(r["ctx"], ["milliards", ""])
        self.assertEqual(r["original"]["quote"], avant["quote"])
        self.assertEqual(signature, sujets.empreinte_texte(r))
        self.assertEqual(json.dumps(r), json.dumps(presenter(r)))
        r["quote"] = "Autre mesure"
        self.assertNotEqual(signature, sujets.empreinte_texte(r))

    def test_a12_et_couts_sans_appel(self):
        import essai_destination_2027 as a12
        import essai_couts_llm_2027 as couts
        q = a12.question()
        lecteur = a12.methode_lecteur(q)
        it = {"id": "fiche", "quote": "créa- tions", "passage": "mil- liards"}
        brut = deepcopy(it)
        cle = lecteur.cle("test", it)
        self.assertEqual(lecteur.requetes("test", it)[0]["state"]["quote"], "créations")
        arb = a12.methode_arbitre(q)
        paire = a12.item_arbitre(it, "services_personnes", "autre")
        msg = arb.requete("test", [paire], "low")["messages"][0]["content"]
        self.assertIn("milliards", msg)
        self.assertEqual(it, brut)
        self.assertEqual(lecteur.cle("test", it), cle)
        qs = {k: {"options": [["non", "Non"]]} for k in ("cout", "financement")}
        fiche = {"id": "fiche", "citation": "fu- sionné", "point": {"avant": "mil- liards"}}
        msg = couts.requete_de(qs)("test", [fiche], "low")["messages"][0]["content"]
        self.assertIn("fusionné", msg)
        self.assertIn("milliards", msg)
        self.assertEqual(fiche["point"]["avant"], "mil- liards")
