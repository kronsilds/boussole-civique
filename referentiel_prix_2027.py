#!/usr/bin/env python3
"""Prix bornes des modeles de texte (OpenRouter) pour les bancs q2 : aucun appel ne part sans fournisseur fixe ni prix maximal.

OpenRouter propose un meme modele a des prix differents selon le fournisseur (Terra : de 0,5 a 2 dollars par million de jetons
d'entree). La reservation d'avant appel n'est un maximum que si la requete interdit les prix plus hauts. `borner` ajoute ces limites
sans toucher ni aux textes, ni aux options, ni a la cle de cache de `arbitrage_q2_2027` (gele) ; `maximum` les exige.

    python referentiel_prix_2027.py simuler --racine DOSSIER   # vrais textes, lectures et reponses inventees, faux reseau

`maximum` suppose au moins 2,5 octets par jeton (mesure : 4,0 a 4,4) ; `anomalies` verifie la facture recue apres chaque appel.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import arbitrage_q2_2027 as ARB
import essai_modeles_q2_v8_2027 as EM
import essai_q2_2027 as E
import referentiel_q2_2027 as R

URL = "https://openrouter.ai/api/v1/chat/completions"
# Dollars par million de jetons, releves le 25 decembre 2026. `prix` : entree et sortie, envoyes comme prix maximal. `entree_max` : le
# plus cher des tarifs d'entree. Terra facture l'ecriture en cache 1,25, meme sans l'avoir demandee (vu sur les 9 lots deja payes) ;
# `max_price` ne la filtre pas. `palier` : au-dela de ce nombre de jetons d'entree, le fournisseur change de tarif.
TARIFS: dict[str, dict[str, Any]] = {
    "openai/gpt-6.1-terra": {"fournisseur": "openai", "nom": "OpenAI", "prix": (1.0, 5.0), "entree_max": 1.25, "palier": 272000},
    "meta/muse-ember-1.1": {"fournisseur": "meta", "nom": "Meta", "prix": (.07, .35), "entree_max": .07},
    "mistralai/mistral-5-flash": {"fournisseur": "mistral/zdr", "nom": "Mistral", "prix": (.105, .30), "entree_max": .105},
    "deepseek/deepseek-v4.1-flash-1214": {"fournisseur": "deepinfra/fp8", "nom": "DeepInfra", "prix": (.098, .294), "entree_max": .098}}
EFFORT, TAILLE_LOT = "low", 10
SORTIE_PAR_FICHE = {"openai/gpt-6.1-terra": 150, "meta/muse-ember-1.1": 404}   # jetons, raisonnement compris : 9 lots payes
ECARTS = {"litiges attendus": .10, "toutes les fiches en litige": 1.0}   # part des reponses inventees qui different ; .10 : deux fiches sur trois


def _tarif(corps: dict[str, Any], tarif: dict[str, Any] | None = None) -> dict[str, Any]:
    t = tarif or TARIFS.get(corps.get("model", ""))
    if not t:
        raise ValueError(f"Aucun prix relevé pour {corps.get('model')} : pas d'appel.")
    return t


def bloc(t: dict[str, Any]) -> dict[str, Any]:
    """Preferences de fournisseur : un seul, au prix releve ou moins cher. Sans offre a ce prix, OpenRouter refuse et rien n'est facture."""
    return {**({"only": [t["fournisseur"]]} if t["fournisseur"] else {}), "require_parameters": True, "max_price": {"prompt": t["prix"][0], "completion": t["prix"][1]}}


def borner(corps: dict[str, Any], tarif: dict[str, Any] | None = None) -> dict[str, Any]:
    """La meme requete, avec fournisseur et prix maximal. Le reste du corps n'est pas modifie."""
    return {**corps, "provider": bloc(_tarif(corps, tarif))}


def maximum(corps: dict[str, Any], tarif: dict[str, Any] | None = None) -> float:
    """Cout que l'appel ne peut pas depasser. Refuse une requete qui ne porte pas elle-meme ses limites, ou dont le cout a une part
    non comptee ici (outils, recherche web, autres modeles, palier de prix)."""
    t = _tarif(corps, tarif)
    if corps.get("provider") != bloc(t):
        raise ValueError("Requête sans fournisseur fixé ni prix maximal : passer par `borner`.")
    if not isinstance(corps.get("max_tokens"), int) or corps["max_tokens"] <= 0:
        raise ValueError("Requête sans limite de sortie.")
    if autres := sorted({"tools", "plugins", "models", "web_search_options", "service_tier", "n"} & set(corps)):
        raise ValueError(f"Coût non borné : {', '.join(autres)}.")
    entree = EM.octets(corps) / EM.OCTETS["reserve"]
    if entree >= t.get("palier", float("inf")):
        raise ValueError("Requête au-delà du palier de prix : la découper.")
    return (entree * t["entree_max"] + corps["max_tokens"] * t["prix"][1]) / 1e6


def anomalies(corps: dict[str, Any], reponse: dict[str, Any], tarif: dict[str, Any] | None = None) -> list[str]:
    """Ce qui, dans une reponse recue, contredit la borne. Une seule suffit pour arreter le lancement ; la reponse payee est gardee."""
    t, cout, out = _tarif(corps, tarif), EM.cout_reel(corps["model"], reponse), []
    if cout is None:
        out.append("coût absent de la réponse : la réservation reste comptée en entier")
    elif cout > maximum(corps, tarif) + 1e-9:
        out.append(f"facturé {cout:.5f} $ pour un maximum de {maximum(corps, tarif):.5f} $")
    if t.get("nom") and reponse.get("provider") and reponse["provider"] != t["nom"]:
        out.append(f"fournisseur {reponse['provider']} au lieu de {t['nom']}")
    return out


def envoyer(corps: dict[str, Any], ctx: dict[str, Any], ids: list[str]) -> tuple[dict[str, Any], list[str]]:
    """Seul chemin d'un appel de texte du banc : reservation du maximum, appel, solde, controle de la facture."""
    reponse = EM.appeler(corps["model"], URL, corps, maximum(corps), ctx, ids)
    return reponse, anomalies(corps, reponse)


# --- Simulation locale ------------------------------------------------------------------------------------------------------
def lecture_inventee(rng: random.Random, base: dict[str, Any] | None = None, ecart: float = 0.0) -> dict[str, Any]:
    """Reponse brute d'un modele de decision au bon format, tiree au sort. `base` : reprise, sauf une part `ecart` des questions."""
    brut = {}
    for k, q in E.questions_decision().items():
        if base and rng.random() >= ecart:
            brut[k] = base[k]
        elif q["type"] == "noul":
            brut[k] = {"type": "noul", "noul": rng.choice((.1, .2, .3, .8))}
        else:
            n = rng.randrange(len(q["criteria"]))
            v = n if q["type"] == "score" else list(q["criteria"])[n]
            brut[k] = {"type": q["type"], q["type"]: v, "confidence": .8, "probabilities": {str(v): .8}}
    return brut


def litiges_inventes(items: dict[str, dict[str, Any]], ecart: float) -> list[dict[str, Any]]:
    """Fiches envoyees a l'arbitre, au format et sous l'identifiant neutre du banc. Aucune vraie lecture, aucune reference."""
    out = []
    for u, it in sorted(items.items()):
        rng = random.Random(f"{R.GRAINE}/prix/{u}")
        a = lecture_inventee(rng)
        lits = ARB.litiges(*(E.lire_decision({"answers": x}) for x in (a, lecture_inventee(rng, a, ecart))), u)
        if lits:
            out.append({**ARB.item(it, lits), "id": EM.neutre(u)})
    return out


def faux_reseau(req: Any, delai: float, **_: Any) -> dict[str, Any]:
    """Repond a chaque litige par sa premiere option permise et facture au tarif reel, au volume observe."""
    corps = json.loads(req.data)
    x = json.loads(corps["messages"][0]["content"][len(ARB.CONSIGNE) + 1:])
    rendu = [{"id": m["id"], "litiges": [{"litige": y["litige"], "confiance": .7, "raison": "Réponse inventée.",
                                          "reponses": [{"question": k, "reponse": next(iter(x["questions"][k]["options"]))} for k in y["questions"]]}
                                         for y in m["litiges"]]} for m in x["mesures"]]
    t, modele = TARIFS[corps["model"]], corps["model"]
    entree, sortie = EM.octets(corps) / EM.OCTETS["attendu"], SORTIE_PAR_FICHE[modele] * len(rendu)
    return {"provider": t["nom"], "choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"arbitrages": rendu}, ensure_ascii=False)}}],
            "usage": {"prompt_tokens": entree, "completion_tokens": sortie, "cost": (entree * t["entree_max"] + sortie * t["prix"][1]) / 1e6}}


def simuler(items: dict[str, dict[str, Any]], modele: str, plafond: float, ecart: float = ECARTS["litiges attendus"], reseau: Any = faux_reseau) -> dict[str, Any]:
    """Arbitrage d'un jeu de fiches par le vrai chemin (requete gelee, borne, reservation, solde, lecture) ; rien n'est garde."""
    file, bilan = litiges_inventes(items, ecart), Counter()
    with tempfile.TemporaryDirectory() as d:
        dep = EM.Depenses(Path(d) / "depenses.jsonl")
        ctx = {"depenses": dep, "phase": "simulation", "nom": modele, "plafond": plafond, "cle_api": "aucune", "journal": None, "appel": reseau}
        for i in range(0, len(file), TAILLE_LOT):
            lot = file[i:i + TAILLE_LOT]
            corps = borner(ARB.requete(modele, lot, EFFORT))
            bilan["maximum d'un appel"] = max(bilan["maximum d'un appel"], maximum(corps))
            bilan["maximum de tous les appels"] += maximum(corps)
            try:
                reponse, alertes = envoyer(corps, ctx, [x["id"] for x in lot])
            except EM.PlafondAtteint:
                bilan["arrêts au plafond"] += 1
                break
            bilan["appels"] += 1
            bilan["arbitrées"] += len(ARB.lire(reponse, lot))
            if alertes:
                bilan["arrêts sur facture"] += 1
                break
        bilan["compté"] = dep.total()
    return {"fiches": len(items), "en litige": len(file), "litiges": sum(len(x["litiges"]) for x in file), **bilan}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("simuler",))
    p.add_argument("--racine", required=True, type=Path)
    p.add_argument("--plafond", type=float, default=1.30, help="plafond fictif par modèle")
    a = p.parse_args()
    items, fiches = (R.lire_json(a.racine / R.PRIVE / f) for f in ("items.json", "tirage.json"))
    jeux = {" et ".join(js): {u: items[u] for u, x in fiches["fiches"].items() if x["jeu"] in js} for js in (("developpement", "difficulte"), ("confirmation",))}
    print("Simulation locale : vrais textes, lectures et réponses inventées, aucun appel. Une paire de lecteurs.")
    for modele in SORTIE_PAR_FICHE:
        for nom, d in jeux.items():
            for cas, ecart in ECARTS.items():
                print(f"{modele}, {nom}, {cas}\n  " + ", ".join(f"{k} {v:.4f} $" if isinstance(v, float) else f"{k} {v}" for k, v in simuler(d, modele, a.plafond, ecart).items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
