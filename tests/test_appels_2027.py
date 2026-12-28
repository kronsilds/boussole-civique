"""Registre des appels payants : plafonds, réserves, reprises. Aucune connexion extérieure : fournisseur en mémoire, ou serveur de ce PC (127.0.0.1)."""
import http.server
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from decimal import Decimal
from pathlib import Path

import appels_2027 as AP

RACINE = Path(__file__).resolve().parents[1]
ADRESSE = "https://exemple.invalid/v1/decisions"
CHAT = "https://exemple.invalid/v1/chat"
# Contrats inventés : ils ne disent rien des vrais prix. Un appel de décision réserve 4e-7 $ (contexte de 10 jetons à 0,04 $ le million).
DECISION = {"adresse": ADRESSE, "entree": .04, "sortie": 0, "par_appel": 0, "ecriture_cache": 1, "contexte": 10, "sortie_max": 0, "palier": "aucun",
            "verifie_par": "test", "preuve": "inventé", "valable_jusqu_au": "2100-01-01"}
TEXTE = {**DECISION, "adresse": CHAT, "entree": 1, "sortie": 5, "ecriture_cache": 1.25, "contexte": 1000, "sortie_max": 500, "max_tokens_borne_tout": True,
         "imposer": {"provider": {"only": ["un"], "max_price": {"prompt": 1, "completion": 5}}}}
CONTRATS = {"ci/lecteur": DECISION, "arbitre": TEXTE}


def rendu(cout=.0000003, **plus):
    return 200, json.dumps({"answers": {"q": 1}, "billing": {"billed_cost_usd": cout}, **plus}).encode()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.chemin = Path(self.tmp.name) / "appels.sqlite"
        self.R = AP.Registre(self.chemin, simulation=True, durable=False)
        self.partis = []

    def tearDown(self):
        try:
            etat = self.R.etat()
            self.assertTrue(etat["comptes_justes"])   # total tenu par passage = somme des lignes, après chaque test
            self.R.fermer()
        except sqlite3.ProgrammingError:
            pass   # registre déjà fermé par le test
        self.tmp.cleanup()

    def moteur(self, *reponses, plafond=1.0, campagne=None, contrats=CONTRATS, **k):
        """Fournisseur qui rend ces réponses dans l'ordre (la dernière se répète) ; une exception est levée."""
        suite = list(reponses) or [rendu()]

        def envoyer(adresse, corps, modele):
            self.partis.append(corps)
            r = suite.pop(0) if len(suite) > 1 else suite[0]
            if isinstance(r, BaseException):
                raise r
            return r
        return AP.Moteur(self.R, contrats, self.R.ouvrir_passage(AP.pico(plafond), campagne), envoyer, dormir=lambda s: None, **k)

    def envoi(self, m, texte="a", modele="ci/lecteur", **k):
        return m.preparer(modele, ADRESSE, {"model": modele, "input": texte}, "essai", [texte], **k)


class ContratTests(unittest.TestCase):
    def test_un_champ_inconnu_interdit_l_envoi(self):
        for k in (*AP.Contrat.NOMBRES, "palier", "adresse", "verifie_par", "preuve", "valable_jusqu_au"):
            for v in (None, "", float("nan"), -1, True):
                with self.assertRaises(AP.MaximumInconnu, msg=(k, v)):
                    AP.Contrat("m", {**DECISION, k: v})
        with self.assertRaises(AP.MaximumInconnu):
            AP.Contrat("m", None)
        with self.assertRaisesRegex(AP.MaximumInconnu, "périmé"):
            AP.Contrat("m", {**DECISION, "valable_jusqu_au": "2027-01-10"}, "2027-01-11")

    def test_maximum_au_prix_le_plus_cher(self):
        self.assertEqual(AP.Contrat("ci/m", DECISION).maximum({"input": "x" * 9999}, 9999), AP.pico("4e-7"))   # le contexte borne, pas la taille
        corps = {"messages": [], "max_tokens": 200, **TEXTE["imposer"]}
        c = AP.Contrat("m", TEXTE)
        self.assertEqual(c.maximum(corps, 5000), AP.pico(Decimal("1000") * Decimal("1.25e-6") + Decimal("200") * Decimal("5e-6")))
        sans = AP.Contrat("m", {**TEXTE, "max_tokens_borne_tout": None})   # le raisonnement peut dépasser max_tokens : sortie maximale du modèle
        self.assertEqual(sans.maximum(corps, 5000) - c.maximum(corps, 5000), AP.pico("0.0015"))
        serre = AP.Contrat("m", {**TEXTE, "jetons_hors_texte": 50})   # au plus un jeton par octet, plus l'enveloppe documentée
        self.assertEqual(c.maximum(corps, 100) - serre.maximum(corps, 100), AP.pico(Decimal("850") * Decimal("1.25e-6")))
        self.assertEqual(AP.Contrat("ci/m", {**DECISION, "par_appel": .01}).maximum({}, 1), AP.pico(".0100004"))

    def test_requete_sans_limite_refusee(self):
        c, bon = AP.Contrat("m", TEXTE), {"messages": [], "max_tokens": 200, **TEXTE["imposer"]}
        c.maximum(bon, 10)
        prov = bon["provider"]
        for mauvais in ({**bon, "provider": None}, {**bon, "provider": {**prov, "only": []}}, {**bon, "max_tokens": 0}, {**bon, "tools": []}, {**bon, "n": 2},
                        {**bon, "provider": {**prov, "max_price": {"prompt": 2, "completion": 5}}}, {k: v for k, v in bon.items() if k != "max_tokens"}):
            with self.assertRaises((AP.MaximumInconnu, ValueError)):
                c.maximum(mauvais, 10)
        with self.assertRaisesRegex(AP.MaximumInconnu, "palier"):
            AP.Contrat("m", {**TEXTE, "palier": 900}).maximum(bon, 10)

    def test_les_vrais_contrats_exigent_une_verification_en_cours(self):
        """Sans vérification, ou une fois sa date passée, aucun modèle ne peut partir pour de bon."""
        contrats = AP.lire_contrats(RACINE / "donnees" / "contrats_appels_2027.json")
        self.assertGreaterEqual(len(contrats), 8)
        for m, b in contrats.items():
            with self.assertRaises(AP.MaximumInconnu, msg=m):
                AP.Contrat(m, {**b, "verifie_par": None})
            with self.assertRaises(AP.MaximumInconnu, msg=m):
                AP.Contrat(m, b, "2100-01-01")

    def test_montants(self):
        self.assertEqual((AP.pico("1e-13"), AP.pico(0), AP.pico(.1 + .2)), (1, 0, 300000000001))   # toujours arrondi au-dessus
        for x in (None, True, "abc", float("nan"), float("inf"), -.1, {}):
            with self.assertRaises(ValueError):
                AP.pico(x)


class PlafondTests(Base):
    def test_contre_exemple_de_dot_cout_au_dessus_de_la_reserve(self):
        """Réserve 4e-7, plafond 4,4e-7, facture 8e-7 : le prototype l'acceptait en silence."""
        m = self.moteur(rendu(8e-7), plafond=4.4e-7)
        with self.assertRaisesRegex(AP.FactureDouteuse, "maximum"):
            m.demander(self.envoi(m))
        (x,) = self.R.lignes("SELECT * FROM appels")
        self.assertEqual((x["etat"], x["cout"], x["reserve"]), ("recu", AP.pico(8e-7), AP.pico(4e-7)))   # réponse et vraie facture gardées
        with self.assertRaises(AP.Arret):
            m.demander(self.envoi(m, "b"))
        self.assertEqual(len(self.partis), 1)
        with self.assertRaisesRegex(AP.FactureDouteuse, "appel 1"):   # un nouveau passage est refusé aussi
            self.moteur()
        self.R.rapprocher(1, 8e-7, "relevé")
        m = self.moteur()
        self.assertEqual(m.demander(self.envoi(m))["answers"], {"q": 1})   # la réponse payée sert, sans nouvel appel
        self.assertEqual(len(self.partis), 1)

    ATTENTE = {"billing": {"status": "pending", "billed_cost_usd": None}}

    def test_facture_en_attente_comptee_au_maximum(self):
        """Arrêt du 28 décembre 2026 : réponse complète, facture « pending ». La réserve compte et la lecture continue."""
        m = self.moteur(rendu(**self.ATTENTE), rendu())
        self.assertEqual(m.demander(self.envoi(m))["answers"], {"q": 1})
        m.demander(self.envoi(m, "b"))
        un, deux = self.R.lignes("SELECT * FROM appels ORDER BY id")
        self.assertEqual((un["etat"], un["cout"], un["douteux"], un["detail"]), ("recu", None, None, AP.ATTENTE))
        self.assertEqual(self.R.compte(m.passage), un["reserve"] + deux["cout"])
        self.assertEqual(self.R.etat()["factures_en_attente"], 1)
        m = self.moteur()
        m.demander(self.envoi(m))
        self.assertEqual(len(self.partis), 2)                       # la réponse gardée n'est pas rachetée
        self.R.rapprocher(1, .0000002, "relevé")                    # la vraie facture, quand elle est connue
        self.assertEqual((self.R.etat()["factures_en_attente"], self.R.lignes("SELECT cout FROM appels WHERE id = 1")[0][0]), (0, AP.pico(.0000002)))

    def test_factures_en_attente_bornees_par_le_plafond(self):
        """Un appel réserve 4e-7 $ : sous 1e-6 $, deux factures en attente passent, la troisième demande ne part pas."""
        m = self.moteur(rendu(**self.ATTENTE), plafond=1e-6)
        m.demander(self.envoi(m, "a"))
        m.demander(self.envoi(m, "b"))
        with self.assertRaises(AP.Arret):
            m.demander(self.envoi(m, "c"))
        self.assertEqual((len(self.partis), self.R.compte()), (2, AP.pico(8e-7)))

    def test_en_attente_ne_couvre_rien_d_autre(self):
        for i, b in enumerate(({"status": "settled", "billed_cost_usd": None}, {"billed_cost_usd": None}, {"status": "pending"}, {"status": "pending", "billed_cost_usd": 0},
                               {"status": "PENDING", "billed_cost_usd": None}, {"status": "pending", "billed_cost_usd": 8e-7})):
            with self.subTest(b=b):
                m = self.moteur(rendu(billing=b))
                with self.assertRaises(AP.FactureDouteuse):
                    m.demander(self.envoi(m, f"t{i}"))
                self.R.rapprocher(self.R.lignes("SELECT MAX(id) FROM appels")[0][0], .0000002, "relevé")
        self.assertFalse(AP.en_attente("arbitre", self.ATTENTE))    # OpenRouter ne connaît pas cet état

    def test_facture_absente_ou_impossible(self):
        for i, (cout, mot) in enumerate(((None, "absent"), ("abc", "illisible"), (-1, "impossible"), ("NaN", "impossible"), ("Infinity", "impossible"), (True, "illisible"), (0, "nul"))):
            with self.subTest(cout=cout):
                m = self.moteur(rendu(cout))
                with self.assertRaisesRegex(AP.FactureDouteuse, mot):
                    m.demander(self.envoi(m, f"t{i}"))
                x = self.R.lignes("SELECT * FROM appels ORDER BY id DESC LIMIT 1")[0]
                self.assertEqual((x["etat"], x["cout"]), ("recu", None))
                self.assertEqual(self.R.compte(m.passage), x["reserve"])        # sans facture, c'est le maximum qui compte
                self.R.rapprocher(x["id"], .0000002, "relevé")
                self.assertEqual(self.R.compte(m.passage), AP.pico(.0000002))

    def test_rien_ne_part_si_le_maximum_depasse_le_plafond(self):
        m = self.moteur(plafond=3.9e-7)
        with self.assertRaises(AP.PlafondAtteint):
            m.demander(self.envoi(m))
        self.assertEqual((self.partis, self.R.compte()), ([], 0))
        m = self.moteur(plafond=1e-6)   # 3e-7 facturés par appel, 4e-7 réservés : trois appels tiennent, pas quatre
        with self.assertRaises(AP.PlafondAtteint):
            m.demander_tous(self.envoi(m, str(i)) for i in range(9))
        self.assertEqual(len(self.partis), 3)
        self.assertLessEqual(self.R.compte(m.passage), AP.pico(1e-6))

    def test_apres_un_refus_un_envoi_moins_cher_ne_part_pas(self):
        """Trouvé par le constat « plafond » : l'envoi suivant, déjà dans la file, passait s'il tenait encore sous le plafond."""
        contrats = {"ci/lecteur": {**DECISION, "contexte": 10 ** 6, "jetons_hors_texte": 0}}
        m = self.moteur(plafond=8e-6, contrats=contrats)
        with self.assertRaises(AP.PlafondAtteint):
            m.demander_tous([self.envoi(m, "a"), self.envoi(m, "b" * 500), self.envoi(m, "c")])
        self.assertEqual(len(self.partis), 1)

    def test_contrat_non_etabli_rien_ne_part(self):
        m = self.moteur(contrats={"ci/lecteur": {**DECISION, "contexte": None}})
        with self.assertRaises(AP.MaximumInconnu):
            self.envoi(m)
        with self.assertRaisesRegex(AP.MaximumInconnu, "contrat établi pour"):
            self.moteur().preparer("ci/lecteur", "https://ailleurs.invalid", {}, "x", [])
        self.assertEqual(self.partis, [])

    def test_plafond_de_la_campagne_sur_plusieurs_passages(self):
        man, sys_ = {"mesures": {"a": 1}}, {"lecteurs": ["x"]}
        c = self.R.ouvrir_campagne(man, sys_, AP.pico(1e-6))
        m = self.moteur(plafond=8e-7, campagne=c)
        with self.assertRaises(AP.PlafondAtteint):
            m.demander_tous(self.envoi(m, str(i)) for i in range(9))
        self.assertEqual(len(self.partis), 2)
        m = self.moteur(plafond=1.0, campagne=c)   # plafond de passage large : c'est celui de la campagne qui arrête
        with self.assertRaisesRegex(AP.PlafondAtteint, "campagne"):
            m.demander_tous(self.envoi(m, str(i)) for i in range(9))
        self.assertEqual(len(self.partis), 3)
        with self.assertRaisesRegex(AP.Arret, "fixé"):
            self.R.ouvrir_campagne(man, sys_, AP.pico(5))

    def test_refus_et_attente_de_debit(self):
        m = self.moteur((429, b"{}"), (429, b"{}"), rendu())
        self.assertEqual(m.demander(self.envoi(m))["answers"], {"q": 1})
        self.assertEqual({x["etat"]: x["n"] for x in self.R.lignes("SELECT etat, COUNT(*) AS n FROM appels GROUP BY etat")}, {"recu": 1, "refuse": 2})
        self.assertEqual(self.R.compte(), 2 * AP.pico(4e-7) + AP.pico(.0000003))   # chaque reprise a sa réserve ; un refus sans facture la garde
        m = self.moteur((429, b"{}"))
        with self.assertRaisesRegex(AP.Arret, "débit"):
            m.demander(self.envoi(m, "b"))
        for statut in (400, 401, 402, 404, 422, 302):
            m = self.moteur((statut, b'{"error": "non"}'))
            with self.assertRaisesRegex(AP.Refus, str(statut)):
                m.demander(self.envoi(m, f"s{statut}"))
            with self.assertRaises(AP.Arret):
                m.demander(self.envoi(m, "autre"))


class RepriseTests(Base):
    def test_sans_reponse_jamais_redemande_seul(self):
        for panne in (TimeoutError("délai"), ConnectionResetError("coupé"), (503, b"x"), (408, b"x")):
            n = len(self.partis)
            m = self.moteur(panne)
            e = self.envoi(m, str(n))
            with self.assertRaises(AP.Incertain):
                m.demander(e)
            m = self.moteur()
            with self.assertRaises(AP.Incertain):
                m.demander(e)
            self.assertEqual(len(self.partis), n + 1)
        x = self.R.etat()["a_trancher"][0]
        self.assertEqual(self.R.compte(), 4 * AP.pico(4e-7))
        self.R.redemander(x["id"], "réponse perdue")          # décision humaine : second achat, le premier reste compté
        m = self.moteur()
        m.demander(self.envoi(m, "0"))
        self.assertEqual([(y["essai"], y["etat"]) for y in self.R.lignes("SELECT essai, etat FROM appels WHERE empreinte = ? ORDER BY essai", self.envoi(m, "0").empreinte)],
                         [(1, "abandonne"), (2, "recu")])
        with self.assertRaises(ValueError):
            self.R.redemander(x["id"], "deux fois")

    def test_non_parti_ne_coute_rien(self):
        m = self.moteur(AP.NonParti("refusé"))
        with self.assertRaises(AP.Arret):
            m.demander(self.envoi(m))
        self.assertEqual(self.R.compte(), 0)
        m = self.moteur()
        m.demander(self.envoi(m))

    def test_cinq_sans_reponse_arretent_le_passage(self):
        m = self.moteur(TimeoutError("délai"))
        with self.assertRaisesRegex(AP.Arret, "ne répond plus"):
            m.demander_tous(self.envoi(m, str(i)) for i in range(50))
        self.assertEqual(len(self.partis), AP.INCERTAINS_MAX)

    def test_un_envoi_deja_paye_n_est_pas_rachete(self):
        m = self.moteur()
        for _ in range(3):
            m.demander(self.envoi(m))
        m2 = self.moteur()
        m2.demander(self.envoi(m2))
        self.assertEqual(len(self.partis), 1)
        for autre in ({"model": "ci/lecteur", "input": "a", "temperature": 1}, {"input": "a", "model": "ci/lecteur"}, {"model": "ci/lecteur-v2", "input": "a"}):
            m2.demander(m2.preparer("ci/lecteur", ADRESSE, autre, "essai", []))   # paramètre, ordre ou version : un autre envoi
        self.assertEqual(len(self.partis), 4)
        self.assertNotEqual(AP.empreinte(ADRESSE, b"x"), AP.empreinte(CHAT, b"x"))   # fournisseur

    def test_reponse_illisible_un_second_essai_puis_une_personne(self):
        def controler(r):
            if r["answers"]["q"] != 2:
                raise ValueError("non")
        m = self.moteur(rendu(), rendu(answers={"q": 2}))
        self.assertEqual(m.demander(self.envoi(m, controler=controler))["answers"], {"q": 2})
        self.assertEqual(self.R.compte(), 2 * AP.pico(.0000003))
        m = self.moteur(rendu())
        with self.assertRaises(AP.Epuise):
            m.demander(self.envoi(m, "b", controler=controler))
        self.assertEqual(len(self.partis), 4)
        m = self.moteur(rendu())
        with self.assertRaises(AP.Epuise):
            m.demander(self.envoi(m, "b", controler=controler))
        self.assertEqual(len(self.partis), 4)

    def test_reponse_qui_n_est_pas_du_json(self):
        m = self.moteur((200, b"<html>"))
        with self.assertRaisesRegex(AP.FactureDouteuse, "sans facture lisible"):
            m.demander(self.envoi(m))
        import zlib
        self.assertEqual(zlib.decompress(self.R.lignes("SELECT reponse FROM appels")[0][0]), b"<html>")   # gardée telle quelle

    def test_autre_modele_ou_autre_hebergeur_que_prevu(self):
        contrats = {"ci/lecteur": {**DECISION, "modeles_rendus": ["lecteur"], "hebergeurs_rendus": ["un"]}}
        m = self.moteur(rendu(model="lecteur", provider="deux"), contrats=contrats)
        with self.assertRaisesRegex(AP.FactureDouteuse, "provider rendu : 'deux'"):
            m.demander(self.envoi(m))
        self.assertIsNone(self.R.reponse(self.envoi(m).empreinte))   # payée, gardée, mais jamais utilisée
        self.R.rapprocher(1, .0000003, "vu")
        m = self.moteur(rendu(model="lecteur", provider="un"), contrats=contrats)
        m.demander(self.envoi(m))

    def test_defaut_de_notre_code_pendant_un_envoi(self):
        m = self.moteur(RuntimeError("défaut"))
        with self.assertRaisesRegex(AP.Arret, "défaut"):
            m.demander(self.envoi(m))
        self.assertEqual(self.R.etat()["appels"], {"incertain": 1})   # peut-être parti : compté, jamais redemandé seul

    def test_journal_des_depenses(self):
        """La chaîne additionne son journal : réserves sans facture, coûts CheaperInference et reprises y sont, au même total que le registre."""
        from llm_logging_2027 import LLMJournal
        from update_corpus_2027 import journal_cost
        j = LLMJournal(Path(self.tmp.name) / "j.jsonl")
        m = self.moteur(rendu(), (429, b"{}"), rendu(), TimeoutError("délai"), rendu(.0000001, model="x"), journal=j)
        for t in "abcd":
            try:
                m.demander(self.envoi(m, t))
            except AP.Incertain:
                pass
        j.close()
        self.assertAlmostEqual(journal_cost(j.path), AP.dollars(self.R.compte()), places=12)
        self.assertGreater(journal_cost(j.path), 4e-7 * 2)


class RegistreTests(Base):
    def test_une_reponse_recue_ne_se_reecrit_ni_ne_s_efface(self):
        m = self.moteur()
        m.demander(self.envoi(m))
        c = sqlite3.connect(self.chemin, isolation_level=None)
        for ordre in ("DELETE FROM appels", "UPDATE appels SET reponse = NULL", "UPDATE appels SET reserve = 1", "DELETE FROM evenements"):
            if "evenements" in ordre:
                self.R.ouvrir_campagne({}, {})
                self.R.clore_campagne(self.R.campagne_ouverte()["id"], "annulee")
            with self.assertRaises(sqlite3.IntegrityError, msg=ordre):
                c.execute(ordre)
        c.close()
        with self.assertRaises(RuntimeError):
            self.R.conclure(1, "recu")

    def test_registre_simule_et_reel_ne_se_melangent_pas(self):
        with self.assertRaisesRegex(AP.Arret, "simulé"):
            AP.Registre(self.chemin)
        reel = Path(self.tmp.name) / "reel.sqlite"
        r = AP.Registre(reel)
        self.assertEqual(r.lignes("PRAGMA synchronous")[0][0], 2)   # FULL : vidé sur le disque à chaque validation
        self.assertEqual(r.lignes("PRAGMA journal_mode")[0][0], "wal")
        r.fermer()
        with self.assertRaisesRegex(AP.Arret, "réel"):
            AP.Registre(reel, simulation=True)
        with self.assertRaises(ValueError):
            AP.Registre(reel, durable=False)

    def test_campagne_figee(self):
        a = {"mesures": {"m1": "x", "m2": "y"}}
        c = self.R.ouvrir_campagne(a, {"lecteurs": ["d", "p"]})
        self.assertEqual(self.R.ouvrir_campagne(a, {"lecteurs": ["d", "p"]}), c)
        for autre, systeme, mot in ((a, {"lecteurs": ["j", "p"]}, "système"), ({"mesures": {"m1": "z", "m2": "y"}}, {"lecteurs": ["d", "p"]}, "1 mesures au texte changé \\(m1\\)"),
                                    ({"mesures": {"m1": "x"}}, {"lecteurs": ["d", "p"]}, "en moins")):
            with self.assertRaisesRegex(AP.Arret, mot):
                self.R.ouvrir_campagne(autre, systeme)
        d = self.R.ouvrir_campagne(a, {"lecteurs": ["j", "p"]}, remplacer=True)
        self.assertEqual([(x["id"], x["etat"]) for x in self.R.lignes("SELECT id, etat FROM campagnes ORDER BY id")], [(c, "remplacee"), (d, "ouverte")])

    def test_mesure_dans_un_lot_sans_reponse_bloquee_partout(self):
        m = self.moteur(TimeoutError("délai"), rendu())
        with self.assertRaises(AP.Incertain):
            m.demander(self.envoi(m, "lot1", fiches=("f1", "f2")))
        with self.assertRaises(AP.Incertain):   # autre lot, donc autre empreinte, mais même mesure
            m.demander(self.envoi(m, "lot2", fiches=("f2", "f3")))
        m.demander(self.envoi(m, "lot3", fiches=("f3",)))
        self.assertEqual(len(self.partis), 2)
        self.assertEqual([e for e, _ in self.R.de_fiche("f2")], ["incertain"])


class ConcurrenceTests(Base):
    def test_fils_simultanes_plafond_et_doublons(self):
        self.R.fermer()
        self.R = AP.Registre(self.chemin, simulation=True, durable=False)
        verrou, en_vol, plus = threading.Lock(), [0], [0]

        def envoyer(adresse, corps, modele):
            with verrou:
                en_vol[0] += 1
                plus[0] = max(plus[0], en_vol[0])
                self.partis.append(corps)
            time.sleep(.01)
            with verrou:
                en_vol[0] -= 1
            return rendu()
        m = AP.Moteur(self.R, CONTRATS, self.R.ouvrir_passage(AP.pico(1)), envoyer, dormir=lambda s: time.sleep(.001))
        m.demander_tous([self.envoi(m, str(i % 40)) for i in range(120)], simultanes=12)   # chaque envoi demandé trois fois
        self.assertEqual((len(self.partis), len(set(self.partis))), (40, 40))
        self.assertGreater(plus[0], 4)
        m = AP.Moteur(self.R, CONTRATS, self.R.ouvrir_passage(AP.pico(4e-6)), envoyer, dormir=lambda s: None)
        with self.assertRaises(AP.PlafondAtteint):
            m.demander_tous([self.envoi(m, f"n{i}") for i in range(100)], simultanes=12)
        self.assertLessEqual(self.R.compte(m.passage), AP.pico(4e-6))
        self.assertEqual(self.R.etat()["appels"], {"recu": len(self.partis)})   # les appels en route ont fini et sont gardés

    ENFANT = """
import sys, json, time
sys.path[:0] = [{racine!r}, {tests!r}]
import appels_2027 as AP
from test_appels_2027 import ADRESSE, CONTRATS, rendu
R = AP.Registre({chemin!r}, simulation=True)
journal = open({partis!r}, "ab", 0)
def envoyer(a, corps, modele):
    journal.write(corps + b"\\n")
    if b'"tuer"' in corps:
        import os; os._exit(9)
    time.sleep(.005)
    return rendu()
m = AP.Moteur(R, CONTRATS, R.ouvrir_passage(AP.pico(1), {campagne!r}), envoyer, dormir=lambda s: time.sleep(.01))
try:
    m.demander_tous([m.preparer("ci/lecteur", ADRESSE, {{"model": "ci/lecteur", "input": t}}, "essai", [t]) for t in {textes!r}], 4)
except AP.PlafondAtteint:
    pass
R.fermer()
"""

    def lancer(self, textes, campagne=None):
        self.partis_f = Path(self.tmp.name) / "partis"
        code = self.ENFANT.format(racine=str(RACINE), tests=str(RACINE / "tests"), chemin=str(self.chemin), partis=str(self.partis_f), textes=textes, campagne=campagne)
        return subprocess.Popen([sys.executable, "-X", "utf8", "-c", code], stderr=subprocess.PIPE)

    def finir(self, *ps):
        for p in ps:
            _, err = p.communicate(timeout=60)
            self.assertIn(p.returncode, (0, 9), err.decode("utf-8", "replace"))

    def test_deux_programmes_a_la_fois(self):
        """Vrais programmes, même registre vidé sur le disque : aucun envoi en double, plafond commun tenu."""
        c = self.R.ouvrir_campagne({}, {}, AP.pico(6.1e-6))
        textes = [str(i) for i in range(30)]
        self.finir(self.lancer(textes, c), self.lancer(list(reversed(textes)), c))
        partis = self.partis_f.read_bytes().splitlines()
        self.assertEqual(len(partis), len(set(partis)))
        self.assertLessEqual(self.R.compte(), AP.pico(6.1e-6))
        self.assertGreaterEqual(len(partis), 17)   # 0,3 facturé, 0,4 réservé : au moins dix-sept appels tiennent, réserves en vol comprises

    def test_programme_tue_pendant_un_appel(self):
        self.finir(self.lancer(["tuer"]))
        self.assertEqual(self.R.etat()["appels"].get("parti"), 1)      # réservé avant l'envoi, sur le disque
        m = self.moteur()
        etats = self.R.etat()["appels"]
        self.assertEqual((etats.get("parti"), etats["incertain"]), (None, 1))
        with self.assertRaises(AP.Incertain):
            m.demander(self.envoi(m, "tuer"))
        self.assertEqual(self.partis, [])
        self.assertGreaterEqual(self.R.compte(), AP.pico(4e-7))

    def test_un_programme_vivant_garde_ses_appels(self):
        autre = AP.Registre(self.chemin, simulation=True, durable=False)
        p = autre.ouvrir_passage(AP.pico(1))
        m = self.moteur()
        autre.reserver([self.envoi(m)], p)
        self.moteur()   # nouveau passage : l'autre programme tient encore son verrou
        self.assertEqual(self.R.etat()["appels"], {"parti": 1})
        with self.assertRaises(AP.EnCours):
            self.R.reserver([self.envoi(m)], m.passage)
        autre.presence.lacher()   # comme un programme tué
        self.moteur()
        self.assertEqual(self.R.etat()["appels"], {"incertain": 1})
        autre._c.close()


class ArretGlobalTests(Base):
    """Une facture douteuse, un passage fermé ou une campagne close arrêtent tout le registre, pas seulement le moteur qui l'a vu."""

    def setUp(self):
        super().setUp()
        self.R2 = AP.Registre(self.chemin, simulation=True, durable=False)   # une autre connexion, comme un autre programme

    def tearDown(self):
        self.R2.fermer()
        super().tearDown()

    def sur(self, registre, *reponses, plafond=2e-6, campagne=None, **k):
        """Moteur sur cette connexion ; mêmes réponses que `moteur`."""
        garde, self.R = self.R, registre
        try:
            return self.moteur(*reponses, plafond=plafond, campagne=campagne, **k)
        finally:
            self.R = garde

    def textes(self):
        return [json.loads(c)["input"] for c in self.partis]

    def douter(self, registre=None):
        """Une facture au-dessus de sa réserve, vue par un passage à part. Cet envoi n'est pas compté dans `partis`."""
        r = registre or self.R2
        p = r.ouvrir_passage(AP.pico(1))
        e = self.envoi(AP.Moteur(r, CONTRATS, p, None), f"bad {p}")
        (i,) = r.reserver([e], p)
        r.conclure(i, "recu", AP.pico(8e-7), rendu(8e-7)[1], douteux="facturé 0.000001 $ pour un maximum de 0.000000 $")
        return i

    def test_contre_exemple_de_dot_facture_douteuse_dans_un_autre_passage(self):
        m1, m2 = self.sur(self.R, rendu(.0000008)), self.sur(self.R2, rendu(.0000003))   # ouverts tous les deux avant l'anomalie
        with self.assertRaises(AP.FactureDouteuse):
            m1.demander(self.envoi(m1, "bad"))
        with self.assertRaisesRegex(AP.FactureDouteuse, "appel 1"):
            m2.demander(self.envoi(m2, "after"))
        self.assertEqual(self.textes(), ["bad"])
        self.assertEqual(self.R.etat()["appels"], {"recu": 1})   # rien n'est réservé non plus
        relu = AP.Moteur(self.R2, CONTRATS, m2.passage, m2.envoyer)
        self.assertEqual(relu.demander(self.envoi(relu, "bad"))["billing"]["billed_cost_usd"], 8e-7)   # relire ce qui est payé n'achète rien
        self.assertEqual(self.textes(), ["bad"])

    def test_contre_exemple_de_dot_passage_ferme(self):
        m = self.sur(self.R2)
        m.demander(self.envoi(m, "avant"))
        self.R2.fermer_passage(m.passage)
        self.assertEqual(m.demander(self.envoi(m, "avant"))["answers"], {"q": 1})   # relire une réponse déjà payée reste permis
        with self.assertRaisesRegex(AP.Arret, "fermé"):
            m.demander(self.envoi(m, "after"))
        neuf = AP.Moteur(self.R, CONTRATS, m.passage, m.envoyer)   # un autre moteur sur le même passage, par l'autre connexion
        with self.assertRaisesRegex(AP.Arret, "fermé"):
            neuf.deposer_batch([self.envoi(neuf, "lot 1"), self.envoi(neuf, "lot 2")], ADRESSE, "ci/lecteur")
        with self.assertRaisesRegex(AP.Arret, "inconnu"):
            AP.Moteur(self.R, CONTRATS, 999, m.envoyer).demander(self.envoi(m, "after"))
        self.assertEqual((self.textes(), self.R.etat()["appels"]), (["avant"], {"recu": 1}))

    def test_campagne_close_ou_remplacee(self):
        for fin in ("appliquee", "remplacee"):
            avant = len(self.partis)
            c = self.R.ouvrir_campagne({"n": fin}, {}, AP.pico(1))
            m = self.sur(self.R2, campagne=c)
            m.demander(self.envoi(m, fin + " 1"))
            if fin == "appliquee":
                self.R.clore_campagne(c, fin)
            else:
                self.R.ouvrir_campagne({"n": "suivante"}, {}, AP.pico(1), remplacer=True)
            with self.assertRaisesRegex(AP.Arret, fin):
                m.demander(self.envoi(m, fin + " 2"))
            with self.assertRaisesRegex(AP.Arret, fin):
                self.R2.ouvrir_passage(AP.pico(1), c)
            with self.assertRaises(AP.Arret):
                self.R.clore_campagne(c, "annulee")   # une campagne finie ne change plus d'état
            self.assertEqual(len(self.partis), avant + 1)

    def test_le_controle_global_ne_relit_pas_tout_le_registre(self):
        """Deux fois par appel, sur une centaine de milliers de lignes : il lui faut son index."""
        plan = " ".join(x["detail"] for x in self.R.lignes("EXPLAIN QUERY PLAN SELECT id, douteux FROM appels WHERE douteux IS NOT NULL AND rapproche IS NULL ORDER BY id LIMIT 5"))
        self.assertIn("a_rapprocher", plan)

    def test_registre_d_un_autre_format_refuse(self):
        f = Path(self.tmp.name) / "ancien.sqlite"
        r = AP.Registre(f, simulation=True, durable=False)
        r._c.execute("UPDATE reglages SET valeur = '1' WHERE nom = 'schema'")
        r.fermer()
        with self.assertRaisesRegex(AP.Arret, "format 1"):
            AP.Registre(f, simulation=True, durable=False)

    def test_file_en_attente_de_son_tour(self):
        """Débit limité : le deuxième et le troisième attendent quand l'anomalie arrive par l'autre connexion. Ils n'ont rien réservé, rien ne part."""
        m = self.sur(self.R, pauses={"ci/lecteur": 5})
        m.dormir = lambda s: self.partis and self.R.lignes("SELECT 1 FROM appels WHERE douteux IS NOT NULL") or self.douter()
        with self.assertRaises(AP.FactureDouteuse):
            m.demander_tous([self.envoi(m, x) for x in ("un", "deux", "trois")])
        self.assertEqual(self.textes(), ["un"])
        self.assertEqual(self.R.lignes("SELECT COUNT(*) FROM appels WHERE passage = ?", m.passage)[0][0], 1)
        self.assertEqual(self.R.compte(m.passage), AP.pico(3e-7))

    def test_reserve_mais_pas_encore_parti_est_annule(self):
        """L'anomalie tombe entre la réservation et la connexion : annulé pour 0 $, sans décision humaine à prendre ensuite."""
        m, vrai = self.sur(self.R), self.R.reserver

        def reserver(envois, passage, batch=None):
            r = vrai(envois, passage, batch)
            self.R.reserver = vrai
            self.douteux = self.douter()
            return r
        self.R.reserver = reserver
        with self.assertRaises(AP.FactureDouteuse):
            m.demander(self.envoi(m, "retenu"))
        self.assertEqual((self.partis, self.R.compte(m.passage)), ([], 0))
        self.assertEqual(self.R.etat()["appels"], {"annule": 1, "recu": 1})
        self.R.rapprocher(self.douteux, 8e-7, "relevé")
        m = self.sur(self.R)
        m.demander(self.envoi(m, "retenu"))
        self.assertEqual(self.textes(), ["retenu"])

    def test_batch_annule_avant_son_depot(self):
        m, vrai = self.sur(self.R), self.R.reserver

        def reserver(envois, passage, batch=None):
            r = vrai(envois, passage, batch)
            self.R.reserver = vrai
            self.douter()
            return r
        self.R.reserver = reserver
        with self.assertRaises(AP.FactureDouteuse):
            m.deposer_batch([self.envoi(m, "a"), self.envoi(m, "b")], ADRESSE, "ci/lecteur")
        self.assertEqual((self.partis, self.R.compte(m.passage), self.R.etat()["appels"]), ([], 0, {"annule": 2, "recu": 1}))

    def test_batch_d_une_requete_deja_recue(self):
        m = self.sur(self.R)
        m.demander(self.envoi(m, "a"))
        with self.assertRaises(AP.EnCours):
            m.deposer_batch([self.envoi(m, "a")], ADRESSE, "ci/lecteur")
        self.assertEqual(self.textes(), ["a"])

    def test_deja_engage_finit_et_reste_compte(self):
        """La fenêtre irréductible : la requête est chez le fournisseur quand l'anomalie arrive. Sa réponse est gardée, ou sa réserve comptée."""
        for fin, etat, compte in ((rendu(), "recu", 3e-7), (TimeoutError("délai"), "incertain", 4e-7)):
            m = self.sur(self.R)

            def envoyer(adresse, corps, modele, fin=fin):
                self.partis.append(corps)
                self.douteux = self.douter()
                self.R2.fermer_passage(m.passage)
                if isinstance(fin, Exception):
                    raise fin
                return fin
            m.envoyer, texte = envoyer, f"engagé {etat}"
            if etat == "recu":
                self.assertEqual(m.demander(self.envoi(m, texte))["answers"], {"q": 1})
            else:
                with self.assertRaises(AP.Incertain):
                    m.demander(self.envoi(m, texte))
            (x,) = self.R.lignes("SELECT * FROM appels WHERE passage = ?", m.passage)
            self.assertEqual((x["etat"], self.R.compte(m.passage)), (etat, AP.pico(compte)))
            n = len(self.partis)
            with self.assertRaises(AP.Arret):
                m.demander(self.envoi(m, texte + " suite"))
            self.assertEqual(len(self.partis), n)
            self.R.rapprocher(self.douteux, 8e-7, "relevé")   # pour ouvrir le passage du second cas

    def test_plafond_et_preuves_apres_rapprochement(self):
        """Rapprocher ou redemander ne rend jamais d'argent sans montant prouvé, garde toutes les preuves, et le plafond suit la campagne."""
        c = self.R.ouvrir_campagne({}, {}, AP.pico(2e-6))
        m = self.sur(self.R, (200, b'{"answers": {"q": 1}}'), campagne=c, plafond=1)
        with self.assertRaises(AP.FactureDouteuse):
            m.demander(self.envoi(m, "sans facture"))
        self.assertEqual(self.R.compte(), AP.pico(4e-7))   # facture inconnue : la réserve, pas zéro
        for cout, preuve in ((None, "relevé"), (float("nan"), "relevé"), (-1, "relevé"), (0, ""), (0, None), (0, "  ")):
            with self.assertRaises(ValueError, msg=(cout, preuve)):
                self.R.rapprocher(1, cout, preuve)
        self.assertEqual((self.R.compte(), self.R.lignes("SELECT cout, rapproche FROM appels")[0][:]), (AP.pico(4e-7), (None, None)))
        with self.assertRaises(AP.FactureDouteuse):
            self.R2.ouvrir_passage(AP.pico(1), c)
        self.R2.rapprocher(1, 9e-7, "relevé du 2")
        self.R2.rapprocher(1, 1.1e-6, "relevé corrigé du 3")
        self.assertEqual(self.R.compte(), AP.pico(1.1e-6))
        m = self.sur(self.R2, TimeoutError("délai"), campagne=c, plafond=1)   # autre passage, autre connexion, même campagne
        with self.assertRaises(AP.Incertain):
            m.demander(self.envoi(m, "perdu"))
        self.assertEqual(self.R.compte(), AP.pico(1.5e-6))
        for preuve in (None, ""):
            with self.assertRaises(ValueError):
                self.R.redemander(2, preuve)
        self.R.redemander(2, "absent du relevé du 4")
        self.assertEqual(self.R.compte(), AP.pico(1.5e-6))   # redemandé : toujours compté pour son maximum
        m = self.sur(self.R, campagne=c, plafond=1)
        m.demander(self.envoi(m, "perdu"))                    # 1,8e-6 : le suivant dépasserait 2e-6
        n = len(self.partis)
        with self.assertRaisesRegex(AP.PlafondAtteint, "campagne"):
            m.demander(self.envoi(m, "de trop"))
        m = self.sur(self.R2, campagne=c, plafond=1)
        with self.assertRaisesRegex(AP.PlafondAtteint, "campagne"):
            m.demander(self.envoi(m, "de trop"))
        self.assertEqual((len(self.partis), self.R.compte()), (n, AP.pico(1.8e-6)))
        preuves = " | ".join(x["detail"] for x in self.R.etat()["decisions"])
        for mot in ("relevé du 2", "relevé corrigé du 3", "absent du relevé du 4"):
            self.assertIn(mot, preuves)
        with self.assertRaises(sqlite3.IntegrityError):
            self.R._c.execute("DELETE FROM evenements")

    PROGRAMME = """
import sys, time
from pathlib import Path
sys.path[:0] = [{racine!r}, {tests!r}]
import appels_2027 as AP
from test_appels_2027 import ADRESSE, CONTRATS, rendu
qui, D = sys.argv[1], Path({dossier!r})
def dire(x): (D / x).write_text("")
def attendre(x):
    fin = time.monotonic() + 30
    while not (D / x).exists():
        if time.monotonic() > fin: raise SystemExit(f"{{qui}} : {{x}} jamais venu")
        time.sleep(.01)
def envoyer(a, corps, modele):
    with open(D / "partis", "ab", 0) as f: f.write(corps + b"\\n")
    if b"engage" in corps:
        dire("engage"); attendre("douteux")
    return rendu(.0000008 if b"bad" in corps else .0000003)
R = AP.Registre(D / "appels.sqlite", simulation=True)
m = AP.Moteur(R, CONTRATS, R.ouvrir_passage(AP.pico(2e-6)), envoyer)
envoi = lambda t: m.preparer("ci/lecteur", ADRESSE, {{"model": "ci/lecteur", "input": t}}, "essai", [t])
dire("pret " + qui)
if qui == "a":
    attendre("pret b"); attendre("engage")
    try: m.demander(envoi("bad"))
    except AP.FactureDouteuse: dire("douteux")
else:
    m.demander(envoi("engage"))          # parti avant l'anomalie, fini après
    try: m.demander(envoi("after"))
    except AP.FactureDouteuse: dire("refuse")
R.fermer()
"""

    def test_deux_programmes_facture_douteuse_chez_l_un(self):
        """Vrais programmes : b a ouvert son passage et engagé un appel avant l'anomalie de a. L'appel engagé finit et compte ; le suivant ne part pas."""
        d = Path(self.tmp.name)
        code = self.PROGRAMME.format(racine=str(RACINE), tests=str(RACINE / "tests"), dossier=str(d))
        ps = [subprocess.Popen([sys.executable, "-X", "utf8", "-c", code, x], stderr=subprocess.PIPE) for x in "ab"]
        for p in ps:
            _, err = p.communicate(timeout=60)
            self.assertEqual(p.returncode, 0, err.decode("utf-8", "replace"))
        partis = [json.loads(x)["input"] for x in (d / "partis").read_bytes().splitlines()]
        self.assertEqual(partis, ["engage", "bad"])
        self.assertTrue((d / "refuse").exists())
        self.assertEqual((self.R.etat()["appels"], self.R.compte()), ({"recu": 2}, AP.pico(1.1e-6)))


class PanneTests(Base):
    """Une panne d'écriture à chaque transition : jamais de réponse payée perdue en silence, jamais d'envoi non réservé."""

    def test_panne_du_registre(self):
        m = self.moteur()
        vrai = self.R._transaction
        for quand, partis, etats in ((1, 0, {}), (2, 1, {"parti": 1})):   # 1 : la réservation échoue ; 2 : la conclusion échoue
            n = [0]

            def transaction(quand=quand, n=n):
                n[0] += 1
                if n[0] == quand:
                    raise sqlite3.OperationalError("disk I/O error")
                return vrai()
            self.partis.clear()
            self.R._transaction = transaction
            with self.assertRaises(sqlite3.OperationalError):
                m.demander(self.envoi(m, f"p{quand}"))
            self.R._transaction = vrai
            self.assertEqual((len(self.partis), self.R.etat()["appels"]), (partis, etats))


class BatchTests(Base):
    CONTRATS = {**CONTRATS, "arbitre (batch)": {**TEXTE, "entree": .5, "sortie": 2.5, "imposer": {"provider": {"only": ["un"], "max_price": {"prompt": .5, "completion": 2.5}}}}}

    def lots(self, m, n=3):
        return [m.preparer("arbitre", CHAT, {"model": "arbitre", "messages": [{"role": "user", "content": str(i)}], "max_tokens": 200}, "arbitrage", [str(i)], (f"f{i}",),
                           tarif="arbitre (batch)") for i in range(n)]

    def reponse(self, m, ids, total=.0009, rate=()):
        return 200, json.dumps({"id": "b1", "status": "completed", "usage": {"cost": total}, "results": [
            {"custom_id": f"appel-{i}", "error": "x" if i in rate else None, "response": {"body": {"choices": [], "n": i}}} for i in ids]}).encode()

    def test_refuse_si_le_maximum_depasse_le_plafond(self):
        """Un lot vaut au plus 0,001125 $ : trois lots ne tiennent pas sous 0,003 $, même s'ils coûteraient bien moins."""
        m = self.moteur(plafond=.003, contrats=self.CONTRATS)
        with self.assertRaises(AP.PlafondAtteint):
            m.deposer_batch(self.lots(m), "https://exemple.invalid/batches", "arbitre")
        self.assertEqual((self.partis, self.R.compte()), ([], 0))

    def test_depot_puis_recolte(self):
        m = self.moteur((200, b'{"id": "b1"}'), contrats=self.CONTRATS)
        self.assertEqual(m.deposer_batch(self.lots(m), "https://exemple.invalid/batches", "arbitre"), "b1")
        self.assertEqual(self.R.compte(), 3 * AP.pico(".001125"))
        with self.assertRaises(AP.EnCours):       # une mesure déposée ne repart pas en direct
            self.R.reserver([m.preparer("arbitre", CHAT, {"model": "arbitre", "messages": [], "max_tokens": 9}, "arbitrage", [], ("f1",))], m.passage)
        attente = lambda a, c, k: (200, b'{"status": "in_progress"}')   # noqa: E731
        self.assertEqual(AP.recueillir_batch(self.R, "b1", attente, "https://exemple.invalid/batches")["status"], "in_progress")
        x = AP.recueillir_batch(self.R, "b1", lambda a, c, k: self.reponse(m, (1, 2, 3), rate=(3,)), "https://exemple.invalid/batches")
        self.assertEqual((x["recues"], x["sans_reponse"]), (2, 1))
        self.assertEqual(self.R.compte(), AP.pico(".0009"))        # le total du batch, réparti
        self.assertEqual([(e, r and r["n"]) for e, r in self.R.de_fiche("f0")], [("recu", 1)])
        with self.assertRaises(ValueError):
            AP.recueillir_batch(self.R, "b1", attente, "https://exemple.invalid/batches")

    def test_depot_sans_reponse_jamais_refait(self):
        m = self.moteur(TimeoutError("délai"), contrats=self.CONTRATS)
        with self.assertRaises(AP.Incertain):
            m.deposer_batch(self.lots(m), "https://exemple.invalid/batches", "arbitre")
        m = self.moteur((200, b'{"id": "b2"}'), contrats=self.CONTRATS)
        with self.assertRaises(AP.Incertain):
            m.deposer_batch(self.lots(m), "https://exemple.invalid/batches", "arbitre")
        self.assertEqual(len(self.partis), 1)

    def test_batch_sans_facture_bloque_la_suite(self):
        m = self.moteur((200, b'{"id": "b1"}'), contrats=self.CONTRATS)
        m.deposer_batch(self.lots(m), "https://exemple.invalid/batches", "arbitre")
        AP.recueillir_batch(self.R, "b1", lambda a, c, k: self.reponse(m, (1, 2, 3), total=None), "https://exemple.invalid/batches")
        self.assertEqual(self.R.compte(), 3 * AP.pico(".001125"))
        with self.assertRaises(AP.FactureDouteuse):
            self.moteur()


class ConnexionTests(unittest.TestCase):
    """La vraie connexion HTTP, contre un serveur de ce PC seulement."""

    def setUp(self):
        class Main(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                mode = self.path[1:]
                if mode == "lent":
                    time.sleep(1.5)
                if mode == "coupe":
                    self.send_response(200)
                    self.send_header("Content-Length", "100")
                    self.end_headers()
                    self.wfile.write(b"{")
                    return
                self.send_response({"redirige": 302, "refuse": 402, "panne": 500}.get(mode, 200))
                if mode == "redirige":
                    self.send_header("Location", "/ok")
                corps = json.dumps({"cle": self.headers["Authorization"]}).encode()
                self.send_header("Content-Length", str(len(corps)))
                self.end_headers()
                try:
                    self.wfile.write(corps)
                except OSError:
                    pass

            def log_message(self, *a):
                pass
        self.serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Main)
        self.adresse = f"http://127.0.0.1:{self.serveur.server_port}"
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()

    def tearDown(self):
        self.serveur.shutdown()
        self.serveur.server_close()

    def test_statuts_delai_et_coupure(self):
        self.assertEqual(AP.envoyer_http(self.adresse + "/ok", b"{}", "essai"), (200, b'{"cle": "Bearer essai"}'))
        self.assertEqual([AP.envoyer_http(f"{self.adresse}/{x}", b"{}", "essai")[0] for x in ("refuse", "panne")], [402, 500])
        self.assertEqual(AP.envoyer_http(self.adresse + "/redirige", b"{}", "essai")[0], 302)   # non suivie : la clé ne part pas ailleurs
        with self.assertRaises(OSError) as x:
            AP.envoyer_http(self.adresse + "/lent", b"{}", "essai", delai=.3)
        self.assertNotIsInstance(x.exception, AP.NonParti)
        with self.assertRaises(http.client.HTTPException):
            AP.envoyer_http(self.adresse + "/coupe", b"{}", "essai")

    def test_connexion_impossible(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        with self.assertRaises(AP.NonParti):
            AP.envoyer_http(f"http://127.0.0.1:{port}/", b"{}", "essai", delai=5)


if __name__ == "__main__":
    unittest.main()
