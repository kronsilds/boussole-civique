"""Texte envoyé aux lecteurs q2 : plus rien qui désigne l'auteur, et rien de plus d'effacé. Aucun appel."""
import copy
import unittest
from unittest import mock

import essai_q2_2027 as E
import masquage_2027 as MQ
from commun_2027 import blind_names

NOMS = blind_names([
    {"name": "Édouard Philippe", "first_name": "Édouard", "last_name": "Philippe", "party": "Horizons", "party_short": "HOR"},
    {"name": "Jean-Luc Mélenchon", "first_name": "Jean-Luc", "last_name": "Mélenchon", "party": "La France insoumise", "party_short": "LFI"},
    {"last_name": "Cazeneuve", "party": "La Convention"}, {"last_name": "Egger", "party": "Debout !"}, {"last_name": "Attal", "party": "Renaissance"},
    {"last_name": "Glucksmann", "party": "Place publique"}, {"last_name": "Zemmour", "party": "Reconquête"}, {"last_name": "Roussel", "party": "Parti communiste français", "party_short": "PCF"},
    {"last_name": "Tondelier", "party": "Les Écologistes"}, {"last_name": "Lisnard", "party": "Nouvelle Énergie"}])


def item(**k):
    return {"id": "melenchon-1", "theme": "eco", "title": "", "description": "", "quote": "", "passage": "", "reprise": 0, "lexique": {}, **k}


class MasquageTests(unittest.TestCase):
    def envoye(self, texte):
        it = MQ.item_envoye(item(passage=texte), NOMS)
        self.assertEqual(MQ.fuites(it, NOMS), [], texte)
        return it["passage"]

    def test_noms_sous_toutes_leurs_graphies(self):
        for t in ("ÉDOUARD PHILIPPE", "Edouard Philippe", "Édouard\nPhilippe", "Jean Luc Melenchon", "MÉLENCHON", "NOUVELLE\nENERGIE", "la France  Insoumise"):
            self.assertRegex(self.envoye(f"Avec {t}, nous agirons."), r"^Avec (la )?\[le candidat\], nous agirons\.$")

    def test_nom_coupe_en_fin_de_ligne(self):
        """Le nettoyage recolle les mots après le masquage de production : le nom réapparaissait dans le texte envoyé."""
        self.assertNotIn("lench", self.envoye("Le programme de Jean-Luc Mélen-\nchon prévoit une hausse des salaires.").lower())

    def test_mot_courant_garde_sans_majuscule(self):
        for t in ("la convention collective", "la Convention de Genève", "la Convention citoyenne", "la reconquête industrielle", "la renaissance d'Atos", "deux horizons distincts",
                  "rester debout", "sur la place publique", "une nouvelle énergie"):
            self.assertEqual(self.envoye(f"Nous citons {t} ici."), f"Nous citons {t} ici.")
        for t in ("La Convention", "Reconquête", "Renaissance", "Horizons", "Debout", "Place publique", "Nouvelle Énergie", "RENAISSANCE"):
            self.assertEqual(self.envoye(f"Le projet de {t} prévoit."), "Le projet de [le candidat] prévoit.")

    def test_adresses_et_comptes(self):
        for t in ("https://lesecologistes.fr/pages/7PG?x=1", "www.parti-reconquete.fr", "contact@horizonsleparti.fr", "@LesEcologistesFR", "https : //x.com/eelv", "lafranceinsoumise.fr/programme"):
            self.assertEqual(self.envoye(f"Voir {t}. Puis agir."), "Voir [adresse]. Puis agir.")
        self.assertEqual(self.envoye("2,5 % du PIB en 2030. Fin."), "2,5 % du PIB en 2030. Fin.")

    def test_le_parti_se_nomme_mais_l_adjectif_reste(self):
        self.assertEqual(self.envoye("Les communistes proposent un pôle public."), "Les [parti] proposent un pôle public.")
        self.assertEqual(self.envoye("Les députés écologistes ont voté."), "Les députés [parti] ont voté.")
        self.assertEqual(self.envoye("Une politique écologiste et une histoire communiste."), "Une politique écologiste et une histoire communiste.")
        self.assertEqual(self.envoye("Sandra Regol, députée, et le programme L'Avenir en commun."), "[personnalité], députée, et le programme L'[parti].")

    def test_indices_faibles_comptes_pas_masques(self):
        it = MQ.item_envoye(item(passage="Une politique écologiste. Au Havre, j'ai agi.", title="Bâtir la première République écologique"), NOMS)
        self.assertEqual(MQ.residuels(it), {"adjectif du courant", "fonction ou lieu", "slogan"})
        self.assertEqual(MQ.fuites(it, NOMS), [])

    def test_fuite_vue_dans_chaque_champ(self):
        for champ in ("title", "description", "quote", "passage"):
            self.assertEqual(MQ.fuites(item(**{champ: "Selon Melenchon"}), NOMS), ["nom"])
        self.assertEqual(MQ.fuites(item(lexique={"PCF": "le PCF"}), NOMS), ["nom"])
        self.assertEqual(MQ.fuites(item(), NOMS), [])   # l'identifiant porte le nom, mais n'est jamais envoyé
        self.assertNotIn("id", E.etat(item()))

    def test_ce_qui_part_est_exactement_ce_qui_est_verifie(self):
        brut = item(title="Avec\nÉdouard Philippe", passage="12\n\nUne poli-\ntique de reconquête. Voir www.horizonsleparti.fr\n\n13", quote="Nous,  Horizons, ferons cela.")
        avant = copy.deepcopy(brut)
        it = MQ.item_envoye(brut, NOMS)
        self.assertEqual(brut, avant)                    # la mesure de départ, donc la citation publiée, ne bouge pas
        self.assertEqual(MQ.item_envoye(it, NOMS), it)     # stable : nettoyer ou masquer à nouveau ne change rien
        e = E.etat(it)
        self.assertEqual({k: v for k, v in e.items() if k in it}, {k: it[k] for k in e if k in it})
        self.assertEqual(MQ.fuites(e, NOMS), [])

    def test_production_inchangee(self):
        """Le masquage des lectures déjà payées ne bouge pas : leurs clés de cache en dépendent."""
        from commun_2027 import masquer_alias
        from contexte_2027 import masqueur
        self.assertEqual(masqueur(NOMS)("la renaissance d'Atos"), "la [le candidat] d'Atos")
        self.assertEqual(masquer_alias("Les écologistes et le PS"), "Les [parti] et le [parti]")

    def test_un_nom_reste_visible_rien_ne_part(self):
        """Si le masquage manque un nom, la préparation des envois s'arrête et nomme la mesure, sans recopier le texte."""
        import renotation_q2_2027 as RQ
        from pathlib import Path
        base = {"candidates": [{"id": "roussel", "name": "Fabien Roussel", "party": "Parti communiste français"}]}
        brut = {"id": "00000001", "theme": "x", "title": "Mesure", "description": "Fabien Roussel propose un texte secret.", "quote": "Texte.", "passage": ""}
        c = {"lexique": Path("absent.json"), "corpus": Path("absent")}
        with mock.patch.object(RQ.CX, "item", return_value=brut), mock.patch.object(RQ.A, "reprises", return_value=None):
            (envoye,) = RQ.items_envoyes(c, base, [], [{"uid": "m-roussel-1"}])
            self.assertNotIn("Roussel", str(envoye))
            with mock.patch.object(RQ.MQ, "item_envoye", side_effect=lambda it, noms: it), self.assertRaisesRegex(ValueError, "m-roussel-1") as e:
                RQ.items_envoyes(c, base, [], [{"uid": "m-roussel-1"}])
        self.assertNotIn("secret", str(e.exception))


if __name__ == "__main__":
    unittest.main()
