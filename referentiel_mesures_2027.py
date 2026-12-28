#!/usr/bin/env python3
"""Mesures d'un systeme de lecture q2 contre le referentiel a deux juges (protocole : docs/notes/referentiel_q2_v8_2027.md,
section 8). Aucun appel, aucune ecriture : des fonctions pures sur des lectures deja faites, et le devis.

    python referentiel_mesures_2027.py devis --racine DOSSIER

Un systeme est juge comme la chaine entiere : `systeme[fiche]` = reponses retenues (question -> option ou null), None si la
lecture est invalide. Un bloc ferme a tort perd ses sous-reponses, et elles comptent comme perdues. Un bloc est ouvert quand une
de ses questions a une reponse : c'est ce que garde la production, ou l'arbitre peut rouvrir un bloc sans dire sa condition.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable

import decisions_2027 as DX
import essai_q2_2027 as E
import questionnaire_2027 as Q1
import questionnaire_q2_2027 as Q2
import referentiel_confrontation_2027 as CF
import referentiel_q2_2027 as R

TIRAGES, SEUIL_SIGNE = 2000, 15
HORS_TIRAGE = "difficulte"   # 12 textes defectueux, sans probabilite de tirage : lus et comptes a part (protocole, section 4)
GAIN_MIN, PERTE_MAX, ACCORD_MIN, REPONSES_MIN, FICHES_MIN = .03, .05, .60, 30, 15
BLOCS = {c: tuple(k for k, q in {**Q2.QUESTIONS, **Q2.COMPLEMENTS}.items() if c in Q2.conditions_de(q)) for c in Q2.CONDITIONS}
AXES = {"eco": (*Q2.POIDS_ECO, "eco_destination"), "soc": ("soc_autorite", "soc_libertes", "soc_egalite"), "sov": ("sov_niveau",),
        "ouverture": ("ouv_sens", "droits_statut"), "ecolo": ("env_sens",), "inst": ("inst_objet", "inst_controle"), "inter": ("int_alliances",),
        "defense": ("def_effort",)}
COMMUNES = ("a_dispositif", "levier", "degre")   # force et ampleur de toute note
ECHELLES = {"degre": tuple(Q2.QUESTIONS["degre"]["options"]), "cout": Q2.COUTS}
Compte = Counter
Systeme = dict[str, dict[str, Any] | None]


# --- Une fiche --------------------------------------------------------------------------------------------------------------
def ouvert(r: dict[str, Any], c: str) -> bool:
    return any(r.get(k) is not None for k in BLOCS[c])


def compter(ref: dict[str, dict[str, Any]], r: dict[str, Any] | None, tolerant: bool = False, statuts: tuple[str, ...] | None = None) -> Compte:
    """Comptes d'une fiche. `ref` : cle -> {valeur, statut, defendues}. `tolerant` : toute reponse defendue par un juge est
    acceptee. `statuts` : statuts gardes (par exemple le consensus initial seul). Une reference indeterminee est exclue et comptee."""
    c, invalide = Counter(), r is None
    r = r or {}
    c["invalides"] += invalide
    garde = {k: x for k, x in ref.items() if statuts is None or x["statut"] in (*statuts, CF.SANS_OBJET)}
    for k, x in garde.items():
        if x["statut"] == CF.INDETERMINE:
            c["indeterminees"] += 1
        elif k in Q2.CONDITIONS:
            if tolerant and len(x["defendues"]) > 1:
                continue
            a, b = x["valeur"] == "oui", ouvert(r, k)
            etat = "vp" if a and b else "fn" if a else "fp" if b else "vn"
            c[f"ouverture.{etat}"] += 1
            c[f"ouverture.{k}.{etat}"] += 1
        elif x["valeur"] is not None:
            m, f = r.get(k), CF.FAMILLE_DE[k]
            juste = m == x["valeur"] or (tolerant and m in x["defendues"])
            for n in (f, k):
                c[f"{n}.utiles"] += 1
                c[f"{n}.justes"] += juste
                c[f"{n}.{'perdues' if m is None else 'repondues'}"] += 1
            if k in ECHELLES and m in ECHELLES[k] and x["valeur"] in ECHELLES[k]:
                c[f"{k}.crans"] += abs(ECHELLES[k].index(m) - ECHELLES[k].index(x["valeur"]))
                c[f"{k}.sur_echelle"] += 1
        elif r.get(k) is not None:
            c[f"{CF.FAMILLE_DE[k]}.en_trop"] += 1
    if statuts is None:
        _axes(c, ref, r)
    c["fiches"] = 1
    return c


def _axes(c: Compte, ref: dict[str, dict[str, Any]], r: dict[str, Any]) -> None:
    """Notes refaites par la formule publique, des deux cotes ; un axe dont une reponse necessaire est indeterminee est saute."""
    flou = {k for k, x in ref.items() if x["statut"] == CF.INDETERMINE}
    vraie = {k: x["valeur"] for k, x in ref.items() if k not in Q2.CONDITIONS}
    if not vraie.get("degre"):
        c["axes.non_jugeables"] += len(AXES)
        return
    attendu, lu = Q2.calculer(vraie)[0], Q2.calculer(r)[0] if r.get("degre") else {}
    touche = any(attendu.get(a) is not None for a in AXES)
    for a, ks in AXES.items():
        besoins = {*ks, *COMMUNES, *(x for k in ks for x in Q2.conditions_de({**Q2.QUESTIONS, **Q2.COMPLEMENTS}[k]))}
        besoins |= set(Q2.TAILLES) if a in Q2.AXES_PORTEE else set()
        if besoins & flou:
            c["axes.non_jugeables"] += 1
            continue
        x, y = attendu.get(a), lu.get(a)
        c["axes.notes_attendues"] += x is not None
        if x is not None and y is not None:
            c["axes.ecart"] += abs(x - y)
            c["axes.comparees"] += 1
            if x * y < 0 and min(abs(x), abs(y)) >= SEUIL_SIGNE:
                c["critiques.signe_oppose"] += 1
        elif x is not None:
            c["axes.manquantes"] += 1
        elif y is not None:
            c["axes.en_trop"] += 1
            if not touche and not flou and abs(y) >= SEUIL_SIGNE:
                c["critiques.axe_invente"] += 1
    for k in Q1.CLASSES_REVENU:
        a, b = (str(v or "") for v in (vraie.get(k), r.get(k)))
        c["critiques.gain_pour_perte"] += (a.startswith("gagne") and b.startswith("perd")) or (a.startswith("perd") and b.startswith("gagne"))
    c["critiques"] = sum(c[f"critiques.{n}"] for n in ("signe_oppose", "axe_invente", "gain_pour_perte"))


# --- Statistiques et intervalles ------------------------------------------------------------------------------------------
def _taux(a: float, b: float) -> float | None:
    return a / b if b else None


def _ouverture(vp: float, fp: float, fn: float) -> float | None:
    rappel, precision = _taux(vp, vp + fn), _taux(vp, vp + fp)
    return None if rappel is None else (rappel + (precision or 0.0)) / 2


STATS: dict[str, tuple[tuple[str, ...], Callable[..., float | None]]] = {
    "ouverture": (("ouverture.vp", "ouverture.fp", "ouverture.fn"), _ouverture),
    **{f: ((f"{f}.justes", f"{f}.utiles"), _taux) for f in CF.FAMILLES if f != "ouverture"},
    **{f"{f} (bloc ouvert)": ((f"{f}.justes", f"{f}.repondues"), _taux) for f in CF.FAMILLES if f != "ouverture"},
    "erreurs critiques par fiche": (("critiques", "fiches"), _taux)}


def comptes(refs: dict[str, dict[str, Any]], s: Systeme, **options: Any) -> dict[str, Compte]:
    out = {i: compter(x["reponses"], s.get(i), **options) for i, x in refs.items()}
    for i, x in refs.items():
        if x.get("composante") == HORS_TIRAGE:   # la marque suit les comptes : `choisir` ne voit pas les references
            out[i]["hors_tirage"] = 1
    return out


def du_tirage(refs: dict[str, dict[str, Any]], ids: Any = None) -> None:
    """Refuse une fiche sans probabilite de tirage la ou l'on choisit, repondere ou decide."""
    if sans := [i for i in (refs if ids is None else ids) if refs[i].get("composante") == HORS_TIRAGE or not refs[i].get("pi")]:
        raise ValueError(f"{len(sans)} fiches hors du tirage : `decrire`, jamais un choix, un total repondéré ou une décision.")


def contre_un_juge(refs: dict[str, dict[str, Any]], j: str) -> dict[str, dict[str, Any]]:
    """Les memes fiches, jugees par les seules reponses scellees d'un juge, avant tout dialogue. Sert a voir si un modele n'est bon
    que face au juge de sa famille (Terra et Dot viennent d'OpenAI)."""
    out = {}
    for i, f in refs.items():
        s = {k: x["scelles"][j] for k, x in f["reponses"].items()}
        rep = {}
        for k in s:
            q = {**Q2.QUESTIONS, **Q2.COMPLEMENTS}.get(k)
            pose = q is None or not Q2.conditions_de(q) or any(s[c] == "oui" for c in Q2.conditions_de(q))
            v = s[k] if pose else None
            flou = v == "indetermine" or (q is not None and any(s[c] == "indetermine" for c in Q2.conditions_de(q)))
            rep[k] = {"valeur": None if flou else v, "statut": CF.INDETERMINE if flou else CF.CONSENSUS if v else CF.SANS_OBJET, "defendues": [v] if v else []}
        out[i] = {**f, "reponses": rep}
    return out


def _strates(ids: list[str], strate: dict[str, str]) -> list[list[str]]:
    out = defaultdict(list)
    for i in ids:
        out[strate.get(i, "")].append(i)
    return list(out.values())


def mesurer(a: dict[str, Compte], stat: str, b: dict[str, Compte] | None = None, poids: dict[str, float] | None = None,
            strate: dict[str, str] | None = None, tirages: int = TIRAGES, graine: int = R.GRAINE) -> dict[str, Any]:
    """Valeur de `stat`, ou ecart apparie a - b sur les memes fiches. Intervalle a 95 % : fiches retirees avec remise, dans
    chaque strate. `p` : part bilaterale des tirages de l'autre cote de zero, pour l'ecart seulement."""
    cles, f = STATS[stat]
    ids = [i for i in a if b is None or i in b]
    n = len(cles)
    vecteurs = {i: tuple((poids or {}).get(i, 1.0) * x[k] for x in ((a[i],) if b is None else (a[i], b[i])) for k in cles) for i in ids}

    def valeur(choix: list[str]) -> float | None:
        s = [sum(col) for col in zip(*(vecteurs[i] for i in choix))] if choix else [0.0] * n
        x = f(*s[:n])
        if b is None or x is None:
            return x
        y = f(*s[n:])
        return None if y is None else x - y

    rng, groupes, vals = random.Random(graine), _strates(ids, strate or {}), []
    for _ in range(tirages if len(ids) > 1 else 0):
        v = valeur([i for g in groupes for i in rng.choices(g, k=len(g))])
        if v is not None:
            vals.append(v)
    vals.sort()
    out = {"valeur": valeur(ids), "fiches": len(ids), "ic": None}
    if vals:
        out["ic"] = [vals[int(.025 * len(vals))], vals[min(len(vals) - 1, int(.975 * len(vals)))]]
        out["erreur_type"] = math.sqrt(sum((v - sum(vals) / len(vals)) ** 2 for v in vals) / len(vals))
        if b is not None:
            out["p"] = min(1.0, 2 * min(sum(v <= 0 for v in vals), sum(v >= 0 for v in vals)) / len(vals))
    return out


def references(racine: Path, jeu: str) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """(id aveugle -> reference avec composante, probabilite de tirage et uid, accord initial des juges) d'un jeu entier et clos.
    Le lot difficile n'est pas issu du tirage : `pi` y est nul, et seul `decrire` l'accepte."""
    noms, cles = R.lire_json(racine / R.PARTAGE / "manifeste.json")["jeux"][jeu], R.lire_json(racine / R.PRIVE / "correspondances.json")["fiches"]
    tirage, refs, accord = R.lire_json(racine / R.PRIVE / "tirage.json")["fiches"], {}, defaultdict(Counter)
    for n in noms:
        x = R.lire_json(racine / CF.DOSSIER / n / "reference.json")
        if not x:
            raise SystemExit(f"{n} : référence pas encore close, aucune mesure.")
        refs.update({i: {**f, "uid": cles[i], **{k: tirage[cles[i]].get(k) for k in ("composante", "domaine", "pi")}} for i, f in x["fiches"].items()})
        for f, c in x["accord_initial"].items():
            accord[f].update({k: c[k] for k in ("utiles", "identiques")})
    if jeu != HORS_TIRAGE:
        du_tirage(refs)
    elif melees := [i for i, x in refs.items() if x["composante"] != HORS_TIRAGE or x["pi"] is not None]:
        raise ValueError(f"{len(melees)} fiches du tirage dans le lot difficile.")
    return refs, {f: {**c, "taux": _taux(c["identiques"], c["utiles"])} for f, c in accord.items()}


def par_composante(refs: dict[str, dict[str, Any]], a: dict[str, Compte], stat: str, b: dict[str, Compte] | None = None) -> dict[str, Any]:
    """P et E toujours a part ; le total est repondere par l'inverse de la probabilite de tirage."""
    du_tirage(refs, a)
    out = {c: mesurer({i: x for i, x in a.items() if refs[i]["composante"] == c}, stat, b) for c in ("P", "E")}
    out["total"] = mesurer(a, stat, b, {i: 1 / refs[i]["pi"] for i in a}, {i: refs[i]["composante"] for i in a})
    return out


def suffisance(refs: dict[str, dict[str, Any]], accord: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Familles decisives ou seulement descriptives : assez de reponses, assez de fiches, assez d'accord initial des juges."""
    du_tirage(refs)
    out = {}
    for f, ks in CF.FAMILLES.items():
        bons = [i for i, x in refs.items() for k in ks if x["reponses"][k]["valeur"] == "oui" or (f != "ouverture" and x["reponses"][k]["valeur"] is not None)]
        taux = (accord.get(f) or {}).get("taux")
        out[f] = {"reponses": len(bons), "fiches": len(set(bons)), "accord_initial": taux,
                  "decisive": len(bons) >= REPONSES_MIN and len(set(bons)) >= FICHES_MIN and taux is not None and taux >= ACCORD_MIN}
    return out


def decrire(refs: dict[str, dict[str, Any]], systemes: dict[str, Systeme]) -> dict[str, Any]:
    """Lot difficile : comptes bruts et taux de chaque systeme, cote a cote. Ni ponderation, ni intervalle, ni ecart, ni probabilite :
    12 textes choisis pour leurs defauts ne disent rien d'une population et ne departagent rien."""
    if melees := [i for i, x in refs.items() if x.get("composante") != HORS_TIRAGE]:
        raise ValueError(f"{len(melees)} fiches du tirage : elles se mesurent avec `par_composante`.")
    out: dict[str, Any] = {"jeu": HORS_TIRAGE, "fiches": len(refs), "decisif": False, "systemes": {}}
    for nom, s in systemes.items():
        t = sum(comptes(refs, s).values(), Counter())
        out["systemes"][nom] = {k: {"taux": f(*(t[c] for c in cles)), **{c.rsplit(".", 1)[-1]: t[c] for c in cles}} for k, (cles, f) in STATS.items()}
        out["systemes"][nom]["lectures invalides"] = t["invalides"]
    return out


SENSIBILITES: dict[str, tuple[dict[str, Any], Callable[[dict[str, Any]], bool]]] = {
    "consensus initial seul": ({"statuts": (CF.CONSENSUS,)}, lambda x: True),
    "toute réponse défendue acceptée": ({"tolerant": True}, lambda x: True),
    "sans fiches douteuses": ({}, lambda x: all(e["etat"] == "saine" for e in x["extraction"].values())),
    "sans auteurs reconnus": ({}, lambda x: not x["auteur_reconnu"])}


# --- Routage par famille ----------------------------------------------------------------------------------------------------
def distribution(ans: dict[str, Any], k: str) -> dict[str, float]:
    """Probabilite de chaque option d'une reponse brute ; une reponse sans probabilites donne tout a son option."""
    if k in Q2.CONDITIONS or Q2.QUESTIONS[k]["type"] == "oui_non":
        p = E._proba(ans, k)
        return {Q2.OUI: p, Q2.NON: 1 - p}
    options, probs = list(Q2.QUESTIONS[k]["options"]), ans.get("probabilities") or {}
    if not probs:
        return {E._option(ans, k)[0]: 1.0}
    echelle = ans.get("type") == "score" or "score" in ans
    return {(options[int(round(float(a)))] if echelle else a): float(p) for a, p in probs.items()}


def router(lectures: dict[str, dict[str, Any]], plan: dict[str, tuple[str, ...]], seuil: float = E.SEUIL) -> dict[str, Any]:
    """Reponses d'une fiche quand chaque famille a sa source. `plan[famille]` : un lecteur, ou plusieurs dont on moyenne les
    probabilites. L'ouverture du plan decide seule quels blocs s'ouvrent ; les autres lecteurs ont deja repondu a tout, meme
    aux questions d'un bloc qu'ils fermaient, donc aucune reponse n'est repayee."""
    def tirer(k: str, sources: tuple[str, ...]) -> dict[str, float]:
        out: Counter = Counter()
        for s in sources:
            for v, p in distribution(lectures[s]["brut"][k], k).items():
                out[v] += p / len(sources)
        return out
    cond = {c: tirer(c, plan["ouverture"])[Q2.OUI] >= seuil for c in Q2.CONDITIONS}
    return {k: max(d, key=d.get) if Q2.ouverte(q, cond.get) and (d := tirer(k, plan[CF.FAMILLE_DE[k]])) else None for k, q in Q2.QUESTIONS.items()}


def plis(ids: list[str], n: int = 10) -> list[list[str]]:
    """Plis fixes par l'empreinte des identifiants : le meme decoupage pour tous les systemes."""
    tries = sorted(ids, key=lambda i: hashlib.sha256(f"{R.GRAINE}:{i}".encode()).hexdigest())
    return [tries[j::n] for j in range(n)]


def choisir(candidats: dict[str, dict[str, Compte]], stat: str, ordre: list[str], n: int = 10) -> dict[str, Any]:
    """Source d'une famille par validation croisee. `ordre` : du plus simple au plus complexe ; a moins d'une erreur type du
    meilleur, le plus simple gagne. `hors_echantillon` : score des fiches jugees par un choix fait sans elles."""
    if any(c["hors_tirage"] for s in candidats.values() for c in s.values()):
        raise ValueError("Fiches du lot difficile dans un choix : elles se décrivent à part.")
    ids = list(next(iter(candidats.values())))

    def meilleur(dans: list[str]) -> str:
        m = {s: mesurer({i: candidats[s][i] for i in dans}, stat, tirages=0)["valeur"] for s in ordre}
        lus = {s: v for s, v in m.items() if v is not None}
        if not lus:
            return ordre[0]
        tete = max(lus, key=lus.get)
        for s in ordre:
            if s == tete:
                return s
            e = mesurer({i: candidats[tete][i] for i in dans}, stat, {i: candidats[s][i] for i in dans}, tirages=200)
            if s in lus and e["valeur"] <= e.get("erreur_type", 0.0):
                return s
        return tete

    tenus = {i: candidats[s][i] for pli in plis(ids, n) if pli for s in [meilleur([i for i in ids if i not in set(pli)])] for i in pli}
    return {"choix": meilleur(ids), "hors_echantillon": mesurer(tenus, stat)}


# --- Decision ---------------------------------------------------------------------------------------------------------------
def decider(refs: dict[str, dict[str, Any]], temoin: Systeme, systemes: dict[str, Systeme], accord: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Regle fixee avant toute mesure, sur la confirmation. Deux systemes au plus ; Holm sur leurs meilleurs gains."""
    if not 1 <= len(systemes) <= 2:
        raise ValueError("Un ou deux systèmes à confirmer, pas plus.")
    t, decisives, out = comptes(refs, temoin), suffisance(refs, accord), {}
    for nom, s in systemes.items():
        c = comptes(refs, s)
        e = {k: par_composante(refs, c, k, t) for k in ("ouverture", "sens", "erreurs critiques par fiche")}
        gagnes = [k for k in ("ouverture", "sens") if decisives[k]["decisive"] and (e[k]["total"]["valeur"] or 0) >= GAIN_MIN and e[k]["total"]["ic"][0] > 0
                  and all((e[k][x]["valeur"] or 0) > 0 for x in ("P", "E"))]
        out[nom] = {"ecarts": e, "gagnes": gagnes, "p": min((e[k]["total"]["p"] for k in gagnes), default=1.0),
                    "sans_perte": all(e[k]["total"]["ic"] and e[k]["total"]["ic"][0] >= -PERTE_MAX for k in ("ouverture", "sens")),
                    "critiques_ok": sum(x["critiques"] for x in c.values()) <= sum(x["critiques"] for x in t.values())}
    rangs = sorted(out, key=lambda n: out[n]["p"])
    passe = True
    for j, nom in enumerate(rangs):   # Holm : le plus petit p contre alpha / m, puis alpha / (m - 1), arret au premier echec
        passe = passe and out[nom]["p"] <= .05 / (len(rangs) - j)
        out[nom]["remplace_le_temoin"] = bool(passe and out[nom]["gagnes"] and out[nom]["sans_perte"] and out[nom]["critiques_ok"])
    return {"systemes": out, "familles": decisives}


# --- Devis ------------------------------------------------------------------------------------------------------------------
# Dollars par million de jetons, sans remise (releve du 25 decembre 2026) ; a relire dans le catalogue avant tout accord.
LECTEURS = {"ci/drex-max-v2": .04, "ci/pplx-decider-v1.2": .02, "ci/jev-1.16.0": .042, "ci/solon-1.0": .021}
ARBITRES = {"openai/gpt-6.1-terra:low": (1.0, 5.0), "meta/muse-ember-1.1:low": (.07, .35)}
OCTETS = {"attendu": 4.0, "maximum": 2.5}               # octets par jeton : mesure 4,0 a 4,4 ; reserve avant l'appel
PART_LITIGES = {"attendu": .75, "maximum": 1.0}         # fiches envoyees a l'arbitre (essais v8 : 53 sur 72)
# Par lot de 10 : cout mesure, puis reserve d'un appel borne par `referentiel_prix_2027` (pire cas simule, toutes les fiches en litige).
ARBITRE_LOT = {"openai/gpt-6.1-terra:low": (.0245, .111), "meta/muse-ember-1.1:low": (.0023, .0071)}


def octets(corps: dict[str, Any]) -> int:
    return len(json.dumps(DX.corps_fournisseur(corps)[1], ensure_ascii=False).encode("utf-8"))


def devis(items: dict[str, dict[str, Any]], paires: int = 3) -> dict[str, Any]:
    """Cout des lectures a partir des octets reels des requetes. Pilote exclu : il ne sert a comparer aucun modele."""
    q = Q2.COMPLEMENTS["eco_destination"]
    formats = {"3 appels (production)": E.methode_decision("score"), "1 appel (essais)": E.methode_decision("score", un_appel=True)}
    out: dict[str, Any] = {"fiches": len(items), "lecteurs": {}, "arbitres": {}}
    for nom, m in formats.items():
        n = sum(octets(c) for it in items.values() for c in m.requetes("ci/x", it))
        out["lecteurs"][nom] = {"jetons_par_fiche": round(n / len(items) / OCTETS["attendu"]),
                                **{x: {b: n / d * prix / 1e6 for b, d in OCTETS.items()} for x, prix in LECTEURS.items()}}
    comp = sum(octets({"model": "ci/x", "state": E.etat(it), "questions": {"eco_destination": {"type": "choice", "instructions": E.PREFIXE + q["question"],
                                                                                              "criteria": dict(q["options"])}}}) for it in items.values())
    out["destination"] = {"attendu": .35 * comp / OCTETS["attendu"] * sum(LECTEURS.values()) / 1e6, "maximum": comp / OCTETS["maximum"] * sum(LECTEURS.values()) / 1e6}
    for a, (mesure, reserve) in ARBITRE_LOT.items():
        out["arbitres"][a] = {b: paires * math.ceil(len(items) * PART_LITIGES[b] / 10) * (mesure if b == "attendu" else reserve) for b in OCTETS}
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("devis",))
    p.add_argument("--racine", required=True, type=Path)
    a = p.parse_args()
    items = R.lire_json(a.racine / R.PRIVE / "items.json")
    fiches = R.lire_json(a.racine / R.PRIVE / "tirage.json")["fiches"]
    jeux = {j: {u: items[u] for u, x in fiches.items() if x["jeu"] == j} for j in ("developpement", "difficulte", "confirmation")}
    for nom, d in (("développement + difficulté", devis({**jeux["developpement"], **jeux["difficulte"]})), ("confirmation", devis(jeux["confirmation"]))):
        print(json.dumps({nom: d}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
