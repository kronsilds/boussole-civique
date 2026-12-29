"""Lecture du questionnaire q2 en production : deux modeles de decision lisent tout, un arbitre tranche leurs desaccords.

  python .\\boussole_2027.py annoter --q2                                # plan (gratuit)
  python .\\boussole_2027.py annoter --q2 --max-cost 12                  # lecteurs 1 et 2, puis arbitre et destination
  python .\\boussole_2027.py annoter --q2 --batch-submit --max-cost 10   # arbitre en batch (lecteurs 1 et 2 deja lus)
  python .\\boussole_2027.py annoter --q2 --batch-collect

Ordre de lecture (proposition du 2026-11-12, arbitrage revu le 2026-11-16, `docs/suivi/09_...`) :
1. lecteur 1 (drex-max, modele de decision) : toutes les mesures a lire ;
2. lecteur 2 (pplx-decider, modele de decision) : les memes, en seconde lecture ;
3. arbitre (Terra, effort bas, texte) : seulement les mesures ou `questionnaire_q2_2027.motifs_arbitrage` trouve un
   motif ; il recoit les questions disputees et les deux lectures, et choisit (arbitrage_q2_2027.py).

Les appels, leur registre et leurs plafonds : appels_2027.py et renotation_q2_2027.py ; l'ecriture dans la base :
application_q2_2027.py. Ici, les regles de lecture. `etat` et `resultats` relisent l'ancien cache JSON, pour les outils
de relecture seulement.

Combinaison (`combiner`) : sans motif, la lecture 1 ; avec motif, la reponse de l'arbitre sur chaque litige, les autres
questions de la lecture 1. Un arbitrage peu sur, une reponse qu'aucun lecteur n'avait donnee ou la correction d'une
reponse commune sont signales (`divergences`, file « lectures divergentes »).

v8 (docs/spec_q2_v8_2027.md, methode q3-v1, grille q3) : la redaction change pour les trois appels, donc une mesure est lue
en entier ou pas du tout (renotation complete). Les lectures payees avant restent lisibles par `ancienne` (cles aux
textes figes donnees/gel_q2_v7_2027.json et gel_q2_v5_2027.json), pour les pages et bilans de relecture.
Masquage enrichi (commun_2027.masquer_alias) pour toutes les lectures.
"""
from __future__ import annotations

import sys
from typing import Any

import arbitrage_q2_2027 as ARB
import modeles_2027 as M
import essai_q2_2027 as E
import questionnaire_2027 as Q1
import questionnaire_q2_2027 as Q2
from commun_2027 import masquer_alias
from scoring_context_2027 import digest

METHODE = E.METHODE
METHODE_CIBLE = "cible-q2-v7"   # passe ciblee d'avant la v8 : lue en cache, jamais relancee
# Lecteurs et arbitre : lus dans le .env (modeles_2027.py, BOUSSOLE_MODELE_LECTEUR1/2, BOUSSOLE_MODELE_ARBITRE et
# BOUSSOLE_EFFORT_ARBITRE), defauts identiques aux anciennes constantes. Un lecteur `ci/<modele>` est lu chez
# cheaperinference (cle CHEAPER_API_KEY). Lues a l'import : le .env est charge avant par boussole_2027.main.
LECTEUR1 = M.modele("lecteur1")
LECTEUR2 = M.modele("lecteur2")
LECTEURS = (LECTEUR1, LECTEUR2)
ARBITRE, EFFORT_ARBITRE = M.modele("arbitre"), M.modele("effort_arbitre")
# Couts par mesure, bornes prudentes ; le cout reel du journal prime. Renotation v5 (11 054 mesures, 3 appels chacun) :
# environ 10,8 $ pour les deux lecteurs. Arbitre : litiges seuls, pas tout le questionnaire. Un modele inconnu prend la borne du lecteur 1 (la plus haute) : l'estimation reste prudente.
COUT_PAR_MODELE = {"nace-ai/drex-max": .0015, "perplexity/pplx-decider-v1.2": .0006, "openai/gpt-6.1-terra": .005,
                   # cheaperinference facture les jetons lus : mesure du 2026-12-20 sur 107 mesures, questionnaire entier,
                   # 0,00056 $ (drex-max-v2) et 0,00028 $ (pplx-decider-v1.2) par mesure.
                   "ci/drex-max-v1.1": .0015, "ci/drex-max-v1.2": .0015, "ci/drex-max-v2": .0006, "ci/pplx-decider-v1.2": .0003,
                   "ci/pplx-decider-v1.3": .0006,
                   # Trio choisi pour q3 (Olivier, 2026-12-28), factures du banc : 0,0004 $ (jev) par mesure, 0,0003 $ (muse) par litige.
                   "ci/jev-1.16.0": .0006, "meta/muse-ember-1.1": .0005}
COUTS = {LECTEUR1: COUT_PAR_MODELE.get(LECTEUR1, .0015), LECTEUR2: COUT_PAR_MODELE.get(LECTEUR2, .0015),
         ARBITRE: COUT_PAR_MODELE.get(ARBITRE, .005)}
PART_ARBITRAGE = .42      # part des mesures envoyees a l'arbitre (573 mesures lues en essai-q2-v3 : 41,5 %)
PAUSES = E.PAUSE           # secondes entre deux appels (pplx-decider limite le debit)
TAILLE_LOT = 10            # arbitre : mesures par requete
CLASSES = tuple(Q1.CLASSES_REVENU)

def decision() -> Any:
    return E.methode_decision("score")


def item_lu(it: dict[str, Any]) -> dict[str, Any]:
    """Item d'une lecture nouvelle : masquage enrichi (sigles courts, adjectifs et proches des partis)."""
    return masquer_alias(it)


def meme_systeme(a: dict[str, Any]) -> bool:
    """Lue avec le questionnaire, les lecteurs et l'arbitre d'aujourd'hui (un effort non enregistre est celui d'aujourd'hui)."""
    lecteurs = a.get("lecteurs") or []
    return (a.get("version") == Q2.VERSION and a.get("methode") == METHODE and tuple(lecteurs[:2]) == LECTEURS
            and lecteurs[2:] in ([], [ARBITRE]) and (a.get("effort_arbitre") or EFFORT_ARBITRE) == EFFORT_ARBITRE)


def a_lire(base: dict[str, Any], decisions: list[dict[str, Any]], uids: set[str] | None = None,
           relues: bool = False) -> list[dict[str, Any]]:
    """Mesures a lire en q2 : actives ou non reprises, sans lecture q2 de leur version courante (texte modifie, nouvelle
    mesure, lecture d'une methode precedente ou d'autres modeles) ou avec un retraitement demande depuis. `uids` : seulement celles-ci
    (pilote). `relues` : aussi celles deja lues, pour recombiner leurs lectures en cache apres un changement de regle
    (sans appel)."""
    demandes: dict[str, str] = {}
    for d in decisions:
        if d["type"] == "retraiter":
            demandes[d["uid"]] = max(d["date"], demandes.get(d["uid"], ""))
    out = []
    for m in base["mesures"]:
        if m["statut"] not in ("active", "non_reprise") or (uids is not None and m["uid"] not in uids):
            continue
        a = m.get("annotation") or {}
        lue = meme_systeme(a) and a.get("version_mesure") == len(m["versions"]) and not m.get("a_annoter")
        if relues or not lue or demandes.get(m["uid"], "") > (a.get("date") or ""):
            out.append(m)
    return out


def _conf(lecture: dict[str, Any], k: str) -> float | None:
    return (lecture["assessments"].get(k) or {}).get("confidence")


def conf_accord(l1: dict[str, Any], l2: dict[str, Any], k: str) -> float | None:
    """Confiance d'une reponse donnee par les deux lecteurs : la plus haute des deux. L'accord de deux modeles
    independants est deja le controle ; la reponse n'est douteuse que si les deux hesitaient (premier run reel, 200
    mesures : 49 mesures sous 0,5 avec la plus basse des deux, 15 avec la plus haute, 33 avec la moyenne)."""
    return max((c for c in (_conf(l1, k), _conf(l2, k)) if c is not None), default=None)


def _cherche(caches: list[dict[str, Any]], k: str) -> Any:
    return next((c[k] for c in caches if k in c), None)


def ancienne(caches: list[dict[str, Any]], modele: str, it: dict[str, Any]) -> dict[str, Any] | None:
    """Lecture d'avant la v8 en cache : v7 (ou v6) complete, sinon v5 completee par la passe ciblee. Les cles se
    recalculent avec les textes figes ; None si la mesure n'a pas ete lue ainsi. Aucun appel."""
    lu = item_lu(it)
    x = _cherche(caches, E.cle_v7_decision(modele, lu))
    if x is not None:
        return x
    g = E.gel_v7()
    v5 = _cherche(caches, E.cle_v5_decision(modele, it))
    cible = _cherche(caches, digest({"methode": METHODE_CIBLE, "modele": modele, "item": lu, "regles": g["regles"],
                                     "questions": {k: g["questions_decision"][k] for k in g["questions_cible"]}}))
    if v5 is None or cible is None:
        return None
    x = E.lire_decision({"answers": {**v5["brut"], **cible["brut"]}}, textes=g)
    return {**x, "methode": f"{E.gel_v5()['methode']}+{METHODE_CIBLE}"}


def etat(items: list[dict[str, Any]], caches: list[dict[str, Any]]) -> dict[str, Any]:
    """Ou en sont les lectures. Par lecteur : `lues` (id court -> lecture complete), `completes` (items a lire). Puis
    l'arbitre : `arbitres` (id court -> (litiges, arbitrage)), `file` (items de l'arbitre a lire). Les items rendus
    sont ceux des lectures (item_lu)."""
    lus_items = {it["id"]: item_lu(it) for it in items}
    dec = decision()
    out: dict[str, Any] = {}
    for lecteur in LECTEURS:
        lues, completes = {}, []
        for it in items:
            lu = lus_items[it["id"]]
            x = _cherche(caches, dec.cle(lecteur, lu))
            if x is None:
                completes.append(lu)
            else:
                lues[it["id"]] = x
        out[lecteur] = {"lues": lues, "completes": completes}
    arbitres, file = {}, []
    for it in items:
        l1, l2 = out[LECTEUR1]["lues"].get(it["id"]), out[LECTEUR2]["lues"].get(it["id"])
        if not (l1 and l2):
            continue
        lits = ARB.litiges(l1, l2, it["id"])
        if not lits:
            continue
        ia = ARB.item(lus_items[it["id"]], lits)
        a = _cherche(caches, ARB.cle(ARBITRE, ia, EFFORT_ARBITRE))
        if a is None:
            file.append(ia)
        else:
            arbitres[it["id"]] = (lits, a)
    out.update(arbitres=arbitres, file=file)
    return out


def combiner(l1: dict[str, Any], l2: dict[str, Any], lits: list[dict[str, Any]] | None = None,
             arb: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Lectures (et arbitrage) -> reponses retenues. None tant que l'arbitre manque a une mesure qui en a besoin."""
    r1, r2 = E.reponses(l1), E.reponses(l2)
    reponses = dict(r1)
    confiances = {k: conf_accord(l1, l2, k) if r1[k] == r2.get(k) else _conf(l1, k) for k in r1}
    motifs, seul = Q2.motifs_arbitrage(r1, r2), Q2.un_seul_lecteur(r1, r2)
    marque = {"axes_un_lecteur": seul} if seul else {}
    if not motifs:
        return {"reponses": reponses, "confiances": confiances, "arbitrage": [], "divergences": [], "arbitrages": {}, **marque}
    if arb is None or lits is None:
        return None
    reps, confs, signalees, detail = ARB.appliquer_arbitrage(l1, l2, lits, arb)
    reponses.update(reps)
    confiances.update(confs)
    note = " ".join(f"{(Q2.QUESTIONS.get(k) or {}).get('libelle', 'Revenus')} : {d['raison']}" for k, d in detail.items()
                    if d["raison"])
    return {"reponses": reponses, "confiances": confiances, "arbitrage": motifs, "divergences": signalees,
            "arbitrages": detail, "note": note[:1200] or None, **marque}


def appliquer(m: dict[str, Any], resultat: dict[str, Any], date: str, campagne: str | None = None) -> None:
    """Annotation q2 : remplace la precedente (gardee entiere dans l'historique de la fiche)."""
    a = m.get("annotation") or {}
    recombinee = meme_systeme(a) and a.get("version_mesure") == len(m["versions"])
    if a.get("reponses") and not recombinee:   # memes lectures recombinees : rien a garder
        m.setdefault("historique", {}).setdefault("annotations_precedentes", []).append(a)
    lecteurs = [*LECTEURS, *([ARBITRE] if resultat["arbitrage"] else [])]
    destination = (a.get("destination") or {}) if a.get("version_mesure") == len(m["versions"]) else {}
    m["annotation"] = {"version": Q2.VERSION, "methode": METHODE, "modele": " + ".join(x.split("/")[-1] for x in lecteurs),
                       "lecteurs": lecteurs, "effort_arbitre": EFFORT_ARBITRE, "date": date, "version_mesure": len(m["versions"]),
                       "reponses": dict(resultat["reponses"]), "confiances": dict(resultat["confiances"]),
                       "arbitrage": resultat["arbitrage"], "divergences": resultat["divergences"],
                       "arbitrages": resultat.get("arbitrages") or {}, "note": resultat.get("note"),
                       **{k: resultat[k] for k in ("axes_un_lecteur",) if resultat.get(k)}, **({"campagne": campagne} if campagne else {})}
    k = "eco_destination"   # passe ciblee A12 (destination_q2_2027.py) : gardee tant que le texte de la mesure est le meme
    if (a.get("reponses") or {}).get(k) and destination.get("methode") == Q2.METHODE_DESTINATION:
        m["annotation"]["reponses"][k] = a["reponses"][k]
        m["annotation"]["confiances"][k] = (a.get("confiances") or {}).get(k)
        m["annotation"]["destination"] = destination
    m["a_annoter"] = False


def resultats(items: list[dict[str, Any]], et: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """id court -> reponses retenues, pour les mesures dont toutes les lectures necessaires sont la."""
    out = {}
    for it in items:
        l1, l2 = et[LECTEUR1]["lues"].get(it["id"]), et[LECTEUR2]["lues"].get(it["id"])
        if l1 and l2:
            lits, arb = et["arbitres"].get(it["id"], (None, None))
            r = combiner(l1, l2, lits, arb)
            if r:
                out[it["id"]] = r
    return out


def resume(base: dict[str, Any]) -> dict[str, Any]:
    """Etat de la base : mesures lues en q2, arbitrees, divergentes."""
    actives = [m for m in base["mesures"] if m["statut"] in ("active", "non_reprise")]
    q2 = [m["annotation"] for m in actives if (m.get("annotation") or {}).get("version") == Q2.VERSION]
    return {"actives": len(actives), "lues_q2": len(q2), "methode_courante": sum(a.get("methode") == METHODE for a in q2),
            "arbitrees": sum(bool(a.get("arbitrage")) for a in q2), "divergentes": sum(bool(a.get("divergences")) for a in q2)}


if __name__ == "__main__":
    print(__doc__)
    sys.exit(0)
