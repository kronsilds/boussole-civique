"""Phrases coupées par un changement de page (aucun appel)."""
import json
import tempfile
import unittest
from pathlib import Path

import pages_candidats_2027 as PC
import pages_visibles_2027 as PV
import relecture_aleatoire_q2_2027 as RA
import relecture_llm_q2_2027 as RL
import suites_citations_2027 as SC

PIED = " CommunisteS spécial 40 e Congrès à Lille (volume 2) / (1095) • 15 juillet 2026p. {} 40e CONGRÈS"
DEFENSE = "Par la reconstruction d’une politique et d’un outil de défense nationale et populaire indépendante"


def document(*textes, premiere=30):
    return SC.Document([{"id": f"s{i:05d}", "page": premiere + i, "text": t} for i, t in enumerate(textes)])


def fin(avant, apres, citation, **k):
    return SC.chercher(document(avant, apres, **k), "s00000", citation).get("fin")


def debut(avant, apres, citation, **k):
    return SC.chercher(document(avant, apres, **k), "s00001", citation).get("debut")


class Chercher(unittest.TestCase):
    def test_cas_signale(self):
        """m-roussel-0345 : le pied de page 30 s'intercale avant la fin de la phrase."""
        a = "L’Union européenne d’ici 2028. µ " + DEFENSE + ", placée sous" + PIED.format(30)
        b = "contrôle exclusif du Parlement et du peuple. Il s’agit de construire un nou- veau lien." + PIED.format(31)
        self.assertEqual(fin(a, b, DEFENSE + ", placée sous"), {"texte": "contrôle exclusif du Parlement et du peuple.", "page": 31})
        self.assertEqual(fin(a, b, DEFENSE), {"texte": ", placée sous contrôle exclusif du Parlement et du peuple.", "page": 31})

    def test_debut_page_precedente_et_mot_coupe(self):
        a = "Autre idée. Il faut défendre les droits des journalistes et de garan-"
        b = "tir le développement d’un service public de l’information."
        self.assertEqual(debut(a, b, "le développement d’un service public de l’information"),
                         {"texte": "Il faut défendre les droits des journalistes et de garantir", "page": 30})
        # une citation qui commence ou finit au milieu d'un mot ne se raccorde pas sans changer ce mot
        self.assertIsNone(debut(a, b, "tir le développement d’un service public de l’information"))
        self.assertIsNone(fin(a, b, "défendre les droits des journalistes et de garan-"))

    def test_phrase_finie_ou_nouveau_paragraphe(self):
        for a, b in (("Rouvrir les petites lignes.", "de nouvelles gares seront créées."),
                     ("Rouvrir les petites lignes", "Créer un pôle public du médicament."),
                     ("Rouvrir les petites lignes en 2030", "de nouvelles gares seront créées."),
                     ("Rouvrir les petites lignes", "notre UNE SOCIÉTÉ DES LIENS PLUTÔT QUE DES BIENS"),
                     ("Rouvrir les petites lignes et", "20 21 1 UNE SOCIÉTÉ DES LIENS")):
            self.assertIsNone(fin(a, b, a), (a, b))

    def test_moitie_de_mot_refusee(self):
        """« pen-/sions, permettent » après la légende d'un graphique : « sions » n'est pas un mot."""
        self.assertIsNone(debut("Les comptes publics en part du PIB", "sions, permettent d’effacer le bilan", "permettent d’effacer le bilan"))

    def test_mot_qui_en_appelle_un_autre(self):
        self.assertEqual(fin("Un malus à 1300 kg pour les thermiques et", "1600 kg pour les électriques. Suite", "Un malus à 1300 kg pour les thermiques et"),
                         {"texte": "1600 kg pour les électriques.", "page": 31})

    def test_entete_repete_retire(self):
        tete = "Partie 3 Les mois suivants LES TRANSFORMATIONS "
        doc = document("Assurer la prise en charge", tete + "médicale des victimes. • Autre", tete + "• Un", tete + "• La prise en charge médicale")
        self.assertEqual(SC.chercher(doc, "s00000", "Assurer la prise en charge")["fin"]["texte"], "médicale des victimes.")

    def test_debut_de_titre_repete_n_est_pas_un_entete(self):
        """« 1.3 Pour » ouvre plusieurs pages, mais c'est le début d'un titre."""
        doc = document("Créer une filière globale", "1.3 Pour rompre l’isolement et rétablir une vie", "2.1 Pour un maillage", "2.2 Pour rompre avec tout")
        self.assertEqual(SC.chercher(doc, "s00000", "Créer une filière globale"), {})

    def test_s_arrete_a_la_puce_et_au_numero(self):
        for b in ("toute sécurité • Mettre en place", "toute sécurité 14 Favoriser le logement", "toute sécurité 2. Rénover"):
            self.assertEqual(fin("Réaliser sa mission en", b, "Réaliser sa mission en")["texte"], "toute sécurité")

    def test_choix_de_l_extraction_respecte(self):
        """Une citation arrêtée bien avant le bas de la page n'a pas été coupée par la page."""
        a = "Réformer les institutions afin qu’elles concourent au développement des biens communs"
        self.assertIsNone(fin(a, "de l’humanité et de l’emploi.", "Réformer les institutions"))

    def test_pages_non_voisines_et_pages_web(self):
        doc = SC.Document([{"id": "a", "page": 3, "text": "Porter l’EPS à 4 heures pour les"}, {"id": "b", "page": 5, "text": "élèves."}])
        self.assertEqual(SC.chercher(doc, "a", "Porter l’EPS à 4 heures pour les"), {})
        doc = SC.Document([{"id": "a", "page": None, "text": "Porter l’EPS à 4 heures pour les"}, {"id": "b", "page": None, "text": "élèves."}])
        self.assertEqual(SC.chercher(doc, "a", "Porter l’EPS à 4 heures pour les"), {})


class Export(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.dossier = Path(self.d.name)
        self.source = {"quote": DEFENSE, "page": 30, "content_hash": "c1", "segment_id": "s00000"}
        self.base = {"mesures": [{"uid": "m-x-0001", "statut": "active", "versions": [{"sources": [self.source]}], "proposition": {}}]}

    def ecrire(self, **contenu):
        (self.dossier / SC.FICHIER).write_text(json.dumps({"format": 1, "documents": {}, **contenu}), encoding="utf-8")

    def ligne(self, **k):
        row = {"id": "m-x-0001", "quote": DEFENSE, "page": 30, **k}
        n = SC.completer_export({"proposals": [row]}, self.base, self.dossier)
        return n, row

    def suite(self):
        return {"segment": "s00000", "citation": PV.signature(DEFENSE), "fin": {"texte": ", placée sous contrôle.", "page": 31}}

    def test_sans_fichier_rien_ne_change(self):
        self.assertEqual(self.ligne(), (0, {"id": "m-x-0001", "quote": DEFENSE, "page": 30}))

    def test_suite_jointe_sans_toucher_la_citation(self):
        self.ecrire(documents={"c1": {"lues": "", "suites": [self.suite()]}})
        n, row = self.ligne(qd=["ancien", 29])   # ligne gardée d'un export précédent
        self.assertEqual((n, row), (1, {"id": "m-x-0001", "quote": DEFENSE, "page": 30, "qs": [", placée sous contrôle.", 31]}))

    def test_page_corrigee_ou_tableau(self):
        self.ecrire(documents={"c1": {"lues": "", "suites": [self.suite()]}})
        self.assertEqual(self.ligne(page=12)[0], 0)
        self.assertEqual(self.ligne(tb=[{"t": "x", "r": "citation"}])[0], 0)

    def test_ajout_a_la_main(self):
        self.ecrire(ajouts=[{"contenu": "c1", **self.suite()}])
        self.assertEqual(self.ligne()[1]["qs"][1], 31)

    def test_refus_et_controle(self):
        textes = self.dossier / "texts"
        textes.mkdir()
        segs = [{"id": "s00000", "page": 30, "text": DEFENSE + ", placée sous"}, {"id": "s00001", "page": 31, "text": "un contrôle exclusif."}]
        (textes / "c1.json").write_text(json.dumps({"segments": segs}), encoding="utf-8")
        docs = SC.controler(self.base, textes, [])
        self.assertEqual(docs["c1"]["suites"][0]["fin"], {"texte": ", placée sous un contrôle exclusif.", "page": 31})
        refus = [{"contenu": "c1", "segment": "s00000", "citation": PV.signature(DEFENSE), "motif": "essai"}]
        self.assertNotIn("suites", SC.controler(self.base, textes, refus)["c1"])
        self.assertEqual(SC.a_controler(self.base, self.dossier), 1)
        self.ecrire(documents=docs)
        self.assertEqual(SC.a_controler(self.base, self.dossier), 0)
        self.source["quote"] = "Par la reconstruction d’une politique"
        self.assertEqual(SC.a_controler(self.base, self.dossier), 1)


class FichierVersionne(unittest.TestCase):
    def test_lisible_et_ajouts_complets(self):
        brut = SC.lire(Path(SC.__file__).with_name("donnees"))
        self.assertTrue(SC.charger(Path(SC.__file__).with_name("donnees")))
        for x in brut["ajouts"]:
            self.assertTrue(x["contenu"] and x["segment"] and x["citation"] and x["fin"]["texte"] and x["fin"]["page"])
        for d in brut["documents"].values():
            for x in d.get("suites") or []:
                for champ in ("fin", "debut"):
                    if champ in x:
                        self.assertLessEqual(len(x[champ]["texte"]), SC.LONGUEUR_MAX + SC.RESTE_MAX + 1)
                        self.assertNotRegex(x[champ]["texte"], r"CONGRÈS$|Marine Le Pen|Joursheureux|\n")


class Affichage(unittest.TestCase):
    def test_pages_fixes(self):
        p = {"quote": DEFENSE, "page": 30, "qs": [", placée sous contrôle.", 31]}
        self.assertEqual(PC.phrase(p), DEFENSE + ", placée sous contrôle.")
        self.assertEqual(PC.pages_de(p), ", p. 30-31")
        self.assertEqual(PC.phrase({"quote": "la fin", "page": 5, "qd": ["Le début et", 4]}), "Le début et la fin")
        self.assertEqual(PC.pages_de({"quote": "la fin", "page": 5, "qd": ["Le début et", 4]}), ", p. 4-5")
        self.assertEqual((PC.phrase({"quote": "Seule"}), PC.pages_de({"quote": "Seule"}), PC.pages_de({"page": 7})), ("Seule", "", ", p. 7"))

    def test_page_de_relecture(self):
        """La suite s'ajoute à la fiche montrée, jamais à ce que lisent les modèles (clés de cache)."""
        passage = "Avant. µ " + DEFENSE + ", placée sous" + PIED.format(30) + "\ncontrôle exclusif du Parlement et du peuple. Il s’agit de construire."
        m = {"titre": "T", "citation": DEFENSE + ", placée sous", "passage": passage}
        donnees = {"mesures": {"m-x-0001": m}}
        avant = RL.item(donnees, {"id": "a", "uid": "m-x-0001"})
        RA.ajouter_points(donnees)
        self.assertEqual(m["suite"], "contrôle exclusif du Parlement et du peuple.")
        self.assertNotIn("CommunisteS", json.dumps(m["point"], ensure_ascii=False))
        self.assertEqual(RL.item(donnees, {"id": "a", "uid": "m-x-0001"}), avant)
        # sans pied de page reconnu, un saut de ligne peut séparer deux éléments d'une liste
        self.assertIsNone(SC.dans_passage("Aider les\nfemmes seules.", "Aider les"))


if __name__ == "__main__":
    unittest.main()
