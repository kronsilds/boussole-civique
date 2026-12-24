"""Passe ciblee A12 en production : destination de l'argent (`eco_destination`, spec q2 v8, A12, regle A du 2026-12-21).

La question (questionnaire_q2_2027.COMPLEMENTS) est lue seule, par les deux lecteurs de production, sur les mesures
actives lues en q2 dont le budget public augmente ou reduit (`eco_depense`, corrections humaines comprises) ; l'arbitre
tranche leurs desaccords. La reponse est rangee dans les reponses de la mesure (`eco_destination`) et lue par
`Q2.calculer` : une depense dont le premier beneficiaire est une entreprise ou le regalien ne compte pas dans
`eco_depense`. Les cles de lecture sont celles de l'essai (essai_destination_2027.py) : ses lectures deja payees sont
reprises, jamais reecrites.

    python boussole_2027.py annoter --q2 --destination [--appliquer | --max-cost X]     (plan gratuit sans option)

Une mesure est a lire tant qu'elle n'a pas de destination pour la version courante de son texte et la methode courante ;
une relecture complete (`lecture_q2_2027.appliquer`) garde la destination d'un texte inchange.
"""
from __future__ import annotations

import sys
from typing import Any

import annotation_2027 as A
import base_2027 as B
import contexte_2027 as CX
import decisions_2027 as DX
import essai_destination_2027 as ED
import questionnaire_q2_2027 as Q2
from commun_2027 import blind_names, masquer_alias

K = ED.K
METHODE = ED.METHODE            # meme cle que l'essai : ses lectures payees servent (= Q2.METHODE_DESTINATION)
CONCERNEES = ("augmente", "reduit")


def question() -> dict[str, Any]:
    """La question sous la forme de l'essai (sans `famille`) : l'arbitre en met le dictionnaire dans sa cle, et ses
    arbitrages payes ne se retrouveraient plus avec un champ de plus."""
    return {k: Q2.COMPLEMENTS[K][k] for k in ("type", "libelle", "condition", "question", "options")}


def reponses_de(m: dict[str, Any], par: dict[str, list]) -> dict[str, Any]:
    """Reponses courantes d'une mesure : lecture q2 et corrections humaines."""
    a = m.get("annotation") or {}
    return {**(a.get("reponses") or {}), **B.vue(m, par.get(m["uid"], []))[1]["corrections"]}


def a_lire(base: dict[str, Any], decisions: list[dict[str, Any]], uids: set[str] | None = None,
           toutes: bool = False) -> list[dict[str, Any]]:
    """Mesures dont la destination est a lire : actives, lues en q2, budget public qui augmente ou reduit, sans destination
    de la methode courante pour la version courante du texte. `toutes` : aussi celles deja faites (recombiner sans appel)."""
    par = B.decisions_par_mesure(decisions)
    out = []
    for m in base["mesures"]:
        a = m.get("annotation") or {}
        if m.get("statut") != "active" or a.get("version") != Q2.VERSION or not a.get("reponses"):
            continue
        if uids is not None and m["uid"] not in uids:
            continue
        r = reponses_de(m, par)
        if not r.get("degre") or r.get("eco_depense") not in CONCERNEES:
            continue
        d = a.get("destination") or {}
        faite = bool(a["reponses"].get(K)) and d.get("methode") == METHODE and d.get("version_mesure") == len(m["versions"])
        if toutes or not faite:
            out.append(m)
    return out


def items(c: dict[str, Any], base: dict[str, Any], decisions: list[dict[str, Any]], mesures: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Items masques des mesures, construits comme ceux de l'essai (memes cles de lecture)."""
    noms = blind_names(base.get("candidates") or [])
    lexique, masque = B.lire_json(c["lexique"], {}), CX.masqueur(noms)
    out = [masquer_alias(CX.item(m, noms, c["corpus"] / "texts", lexique, masque, A.reprises(m, decisions))) for m in mesures]
    if len({i["id"] for i in out}) != len(out):
        raise ValueError("Identifiants courts en collision.")
    return out


def _cherche(caches: list[dict[str, Any]], k: str) -> Any:
    return next((c[k] for c in caches if k in c), None)


def etat(its: list[dict[str, Any]], caches: list[dict[str, Any]], lecteurs: tuple[str, ...], arbitre: str,
         effort: str) -> dict[str, Any]:
    """Lectures en cache : par mesure (id court), les reponses des lecteurs, la reponse retenue (accord, sinon arbitre)
    et les litiges encore sans arbitre."""
    q = question()
    lecteur, juge = ED.methode_lecteur(q), ED.methode_arbitre(q)
    lues: dict[str, dict[str, dict[str, Any]]] = {}
    finales: dict[str, dict[str, Any]] = {}
    file: list[dict[str, Any]] = []
    for it in its:
        v = {m: x for m in lecteurs if (x := _cherche(caches, lecteur.cle(m, it))) is not None}
        if v:
            lues[it["id"]] = v
        if len(v) < len(lecteurs):
            continue
        r1, r2 = (v[m]["value"] for m in lecteurs)
        if r1 == r2:
            finales[it["id"]] = {"valeur": r1, "confiance": round(sum(v[m]["confidence"] for m in lecteurs) / len(lecteurs), 2),
                                 "arbitre": False}
            continue
        litige = ED.item_arbitre(it, r1, r2)
        x = _cherche(caches, juge.cle(arbitre, litige, effort))
        if x is None:
            file.append(litige)
        else:
            finales[it["id"]] = {"valeur": x["value"], "confiance": round(float(x.get("confidence") or 0.0), 2), "arbitre": True}
    return {"lues": lues, "finales": finales, "file": file}


def cout_de(modele: str) -> float:
    return ED.COUTS.get(modele, ED.COUT_INCONNU)


def plan(its: list[dict[str, Any]], et: dict[str, Any], lecteurs: tuple[str, ...], arbitre: str) -> dict[str, Any]:
    """Ce qui reste a lire et son cout estime au plus (le desaccord compte pour une part fixe des mesures encore inconnues)."""
    a_lire_par = {m: sum(1 for it in its if m not in et["lues"].get(it["id"], {})) for m in lecteurs}
    inconnues = sum(len(et["lues"].get(it["id"], {})) < len(lecteurs) for it in its)
    arbitrage = len(et["file"]) + round(ED.PART_DESACCORD * inconnues)
    cout = sum(n * cout_de(m) for m, n in a_lire_par.items()) + arbitrage * cout_de(arbitre)
    return {"mesures": len(its), "reponses_deja_la": len(et["finales"]), "a_lire": a_lire_par,
            "litiges_sans_arbitre": len(et["file"]), "arbitrage_estime": arbitrage, "cout_estime": round(cout, 4)}


def lire(its: list[dict[str, Any]], caches: list[dict[str, Any]], ecrire, cle_de, journal: Any, max_cost: float,
         lecteurs: tuple[str, ...], arbitre: str, effort: str, appel=None) -> dict[str, Any]:
    """Lecteurs puis arbitre, en direct, sous plafond. `ecrire(dict)` : nouvelles lectures a ranger dans le cache de
    production (le premier de `caches`) ; `cle_de(modele)` : cle API du modele. Rend les statistiques de chaque appel."""
    q = question()
    lecteur, juge = ED.methode_lecteur(q), ED.methode_arbitre(q)
    stats: dict[str, Any] = {}
    for m in lecteurs:
        a_faire = [it for it in its if _cherche(caches, lecteur.cle(m, it)) is None]
        if a_faire:
            stats[m] = DX.lire_direct(a_faire, m, cle_de(m), journal, max_cost, ecrire, cout_estime=cout_de(m),
                                      methode=lecteur, appel=appel or ED.E_appel(m))
    file = etat(its, caches, lecteurs, arbitre, effort)["file"]
    if file:
        lots = [file[i:i + ED.TAILLE_LOT] for i in range(0, len(file), ED.TAILLE_LOT)]
        stats[arbitre] = CX.relire_direct(lots, arbitre, effort, cle_de(arbitre), journal, caches[0], max_cost,
                                          ecrire=ecrire, appel=appel, cout_estime=cout_de(arbitre), methode=juge)
    return stats


def appliquer(m: dict[str, Any], x: dict[str, Any], lecteurs: tuple[str, ...], arbitre: str, date: str) -> None:
    """Range la destination dans l'annotation q2 de la mesure (reponse, confiance, trace de la lecture)."""
    a = m["annotation"]
    a["reponses"][K] = x["valeur"]
    a.setdefault("confiances", {})[K] = x["confiance"]
    a["destination"] = {"methode": METHODE, "date": date, "version_mesure": len(m["versions"]),
                        "lecteurs": [*lecteurs, *([arbitre] if x["arbitre"] else [])], "arbitre": x["arbitre"]}


def resume(base: dict[str, Any]) -> dict[str, Any]:
    """Etat de la base : mesures concernees, destinations lues, mesures neutralisees par la regle A."""
    concernees = lues = neutres = 0
    for m in base["mesures"]:
        a = m.get("annotation") or {}
        if m.get("statut") != "active" or a.get("version") != Q2.VERSION or not a.get("reponses"):
            continue
        r = a["reponses"]
        if r.get("eco_depense") not in CONCERNEES:
            continue
        concernees += 1
        lues += bool(r.get(K))
        neutres += r.get(K) in Q2.DESTINATIONS_SANS_SENS
    return {"concernees": concernees, "destination_lue": lues, "neutralisees": neutres}


if __name__ == "__main__":
    print(__doc__)
    sys.exit(0)
