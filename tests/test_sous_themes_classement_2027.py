"""Classement en sous-themes : requete a l'aveugle, lecture stricte, echantillon, plafond et cache (aucun appel reel)."""
import json
import unittest

import sous_themes_2027 as S

LISTE = {"regles": {"page_candidats_min": 3, "page_propositions_min": 15},
         "sous_themes": [{"id": "loyers", "theme": "logement", "label": "Loyers", "indice": "encadrement"},
                         {"id": "nucleaire", "theme": "energie", "label": "Nucléaire", "indice": ""}]}


def mesure(i: int, theme: str = "logement", cand: str = "roussel") -> dict:
    return {"uid": f"m-{cand}-{i:04d}", "candidate_id": cand, "theme_id": theme, "statut": "active",
            "historique": {"corpus_id": f"corpus-{cand}-{i:08d}"},
            "versions": [{"title": f"Titre {i} de Roussel", "description": f"Description {i}"}]}


def reponse(contenu: dict) -> dict:
    return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(contenu)}}]}


class Classement(unittest.TestCase):
    def test_l_item_ne_contient_ni_le_nom_ni_l_identifiant_de_la_mesure(self):
        it = S.item(mesure(7), {"Roussel"})
        texte = json.dumps(it, ensure_ascii=False)
        self.assertNotIn("Roussel", texte)
        self.assertNotIn("m-roussel-0007", texte)
        self.assertNotIn("quote", it)

    def test_la_requete_est_stricte_et_liste_tous_les_sous_themes(self):
        req = S.requete("m", [S.item(mesure(1), set())], "low", LISTE)
        enum = req["response_format"]["json_schema"]["schema"]["properties"]["classements"]["items"]["properties"]["sous_theme"]["enum"]
        self.assertEqual(enum, ["loyers", "nucleaire", None])
        self.assertTrue(req["response_format"]["json_schema"]["strict"])
        self.assertIn("loyers", req["messages"][0]["content"])

    def test_lecture_ecarte_une_reponse_hors_liste_ou_sans_confiance(self):
        lot = [{"id": "a"}, {"id": "b"}, {"id": "c"}, {"id": "d"}]
        res = S.lire(reponse({"classements": [
            {"id": "a", "sous_theme": "loyers", "confiance": .9},
            {"id": "b", "sous_theme": "inconnu", "confiance": .9},
            {"id": "c", "sous_theme": None, "confiance": 1.2},
            {"id": "d", "sous_theme": None, "confiance": .4}]}), lot, LISTE)
        self.assertEqual(res, {"a": {"sous_theme": "loyers", "confiance": .9}, "d": {"sous_theme": None, "confiance": .4}})
        with self.assertRaises(ValueError):
            S.lire(reponse({"classements": [{"id": "zz", "sous_theme": "loyers", "confiance": .5}]}), lot, LISTE)

    def test_echantillon_reparti_et_reproductible(self):
        mesures = [mesure(i, "logement") for i in range(50)] + [mesure(i, "energie", "attal") for i in range(50, 53)]
        a, b = S.echantillon(mesures, 10, 3), S.echantillon(mesures, 10, 3)
        self.assertEqual([m["uid"] for m in a], [m["uid"] for m in b])
        self.assertEqual(len(a), 10)
        self.assertEqual(sum(m["theme_id"] == "energie" for m in a), 3)   # le petit theme entier d'abord

    def test_plafond_cache_et_aucun_nouvel_appel(self):
        cache, appels = {}, []
        lots = S.lots([S.item(mesure(i), set()) for i in range(40)])
        self.assertEqual([len(x) for x in lots], [20, 20])

        def faux(req, delai, **_):
            appels.append(1)
            lot = json.loads(req.data)["messages"][0]["content"].rsplit("\n", 1)[1]
            ids = [p["id"] for p in json.loads(lot)["propositions"]]
            return reponse({"classements": [{"id": i, "sous_theme": "loyers", "confiance": .8} for i in ids]})
        stats = S.classer_direct(lots, "m", "low", LISTE, "cle", None, cache, max_cost=0.05, cout_lot=0.03, appel=faux)
        self.assertEqual((stats["lots"], stats["classees"], stats["arret_plafond"], len(appels)), (1, 20, 1, 1))
        todo = S.a_classer([mesure(i) for i in range(40)], set(), "m", "low", LISTE, cache)
        self.assertEqual(len(todo), 20)   # le cache evite de repayer les 20 premieres
        self.assertEqual(S.a_classer([mesure(i) for i in range(20)], set(), "m", "autre", LISTE, cache).__len__(), 20)


if __name__ == "__main__":
    unittest.main()
