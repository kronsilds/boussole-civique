#!/usr/bin/env python3
"""Confrontation des deux juges du referentiel Q2 v8 (protocole : docs/notes/referentiel_q2_v8_2027.md, section 7). Gratuit.

    python referentiel_confrontation_2027.py ouvrir   --racine DOSSIER pilote-01 RETOUR_DOT.json RETOUR_CLAUDE.json
    python referentiel_confrontation_2027.py avancer  --racine DOSSIER pilote-01 AVIS_DOT.json AVIS_CLAUDE.json
    python referentiel_confrontation_2027.py source   --racine DOSSIER pilote-01      # extrait etendu, apres les sceaux seulement
    python referentiel_confrontation_2027.py clore-developpement --racine DOSSIER

`ouvrir` refuse un retour qui ne correspond pas a son sceau. Les deux retours sont gardes tels quels ; chaque tour s'ajoute, rien
n'est reecrit. Une question d'un bloc n'est confrontee que lorsque le bloc est ouvert d'un commun accord ; l'avis scelle dans
`si_ouvert` sert alors. Deux tours au plus par point, puis « indetermine » : un consensus n'est jamais force.
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import questionnaire_2027 as Q1
import questionnaire_q2_2027 as Q2
import referentiel_q2_2027 as R
import referentiel_retour_2027 as RR

DOSSIER = R.SORTIE / "confrontation"
TOURS_MAX, PART_CONTROLE = 2, .10
CONSENSUS, DIALOGUE, INDETERMINE = "consensus initial", "consensus après dialogue", "indéterminé"
SANS_OBJET, OUVERT, ATTENTE = "sans objet", "à discuter", "en attente du bloc"
FAMILLES = {"ouverture": tuple(Q2.CONDITIONS), "sens": tuple(Q2.QUESTIONS_SENS), "portée": Q2.TAILLES, "degré": ("degre",),
            "revenus": (*Q1.CLASSES_REVENU, "statut_menages"), "dispositif": ("levier", "instrument", "cout", "financement", "chiffree")}
FAMILLES["descriptif"] = tuple(k for k in (*Q2.QUESTIONS, *Q2.COMPLEMENTS) if not any(k in v for v in FAMILLES.values()))
FAMILLE_DE = {k: f for f, ks in FAMILLES.items() for k in ks}


# --- Etat -----------------------------------------------------------------------------------------------------------------
def ouvrir(lot: dict[str, Any], q: dict[str, Any], retours: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Etat initial : avis scelles des deux juges, points de controle tires au sort parmi les accords."""
    avis = {j: {f["id"]: {**f["conditions"], **{k: x for k, x in (f.get("reponses") or {}).items() if k in RR.a_repondre(f, q)}} for f in r["fiches"]}
            for j, r in retours.items()}
    si = {j: {f["id"]: {k: x for k, x in (f.get("si_ouvert") or {}).items() if k in RR.a_repondre_si_ouvert(f, q)} for f in r["fiches"]}
          for j, r in retours.items()}
    e = {"lot": lot["lot"], "empreinte": lot["empreinte"], "juges": {j: r["modele"] for j, r in retours.items()}, "avis": avis, "si_ouvert": si,
         "fiches": {j: {f["id"]: {k: f[k] for k in ("extraction", "texte_suffisant", "auteur_reconnu", "remarque")} for f in r["fiches"]}
                    for j, r in retours.items()}, "tours": {}, "controles": [], "controles_tires": []}
    accords = defaultdict(list)
    for i in avis["dot"]:
        for k in (*q["conditions"], *q["questions"]):
            if point(e, q, i, k)[0] == CONSENSUS:
                accords["conditions" if k in q["conditions"] else "questions"].append(f"{i}|{k}")
    rng = random.Random(lot["empreinte"])   # connu d'avance, mais seulement une fois les deux retours scelles
    e["controles_tires"] = sorted(c for xs in accords.values() for c in rng.sample(sorted(xs), max(1, round(PART_CONTROLE * len(xs)))))
    e["controles"] = list(e["controles_tires"])
    return e


def elargir(e: dict[str, Any], q: dict[str, Any]) -> dict[str, Any]:
    """Plus d'un controle sur dix a change un accord : tous les accords des familles touchees sont rediscutes, une seule fois."""
    familles = bilan_controles(e, q)["familles_a_relire"]
    if not familles or e.get("elargi"):
        return e
    ajout = {f"{i}|{k}" for i in e["avis"]["dot"] for k in (*q["conditions"], *q["questions"])
             if FAMILLE_DE[k] in familles and not e["tours"].get(f"{i}|{k}") and point(e, q, i, k)[0] == CONSENSUS}
    return {**e, "controles": sorted({*e["controles"], *ajout}), "elargi": familles}


def avis_courant(e: dict[str, Any], j: str, i: str, k: str) -> dict[str, Any] | None:
    """Dernier avis d'un juge : revision, sinon reponse scellee, sinon reponse scellee « si ouvert »."""
    tours = e["tours"].get(f"{i}|{k}") or []
    x = tours[-1][j] if tours else e["avis"][j][i].get(k) or e["si_ouvert"][j][i].get(k)
    return x if isinstance(x, dict) and x.get("reponse") is not None else None


def point(e: dict[str, Any], q: dict[str, Any], i: str, k: str) -> tuple[str, str | None]:
    """(statut, valeur retenue) d'une condition ou d'une question pour une fiche."""
    if k in q["questions"]:
        x = q["questions"][k]
        blocs = [point(e, q, i, c) for c in x["si"]]
        if blocs and not any(v == RR.OUI for _, v in blocs):
            statuts = {s for s, _ in blocs}
            return (ATTENTE, None) if statuts & {OUVERT} else (INDETERMINE, None) if INDETERMINE in statuts else (SANS_OBJET, None)
        if x.get("et"):
            s, v = point(e, q, i, x["et"]["question"])
            if v not in x["et"]["dans"]:
                return (ATTENTE, None) if s in (OUVERT, ATTENTE) else (INDETERMINE, None) if s == INDETERMINE else (SANS_OBJET, None)
    cle = f"{i}|{k}"
    a, b, tours = (*(avis_courant(e, j, i, k) for j in RR.JUGES), len(e["tours"].get(cle) or []))
    if a and b and a["reponse"] == b["reponse"]:
        if a["reponse"] == RR.INDETERMINE:
            return INDETERMINE, None
        scelles = [avis_scelle(e, j, i, k) for j in RR.JUGES]
        inchange = all(s and s["reponse"] == a["reponse"] for s in scelles)
        if tours:
            return (CONSENSUS if inchange else DIALOGUE), a["reponse"]
        if cle not in e["controles"] and RR.CERTITUDES[2] not in (a.get("certitude"), b.get("certitude")):
            return CONSENSUS, a["reponse"]
    return (OUVERT, None) if tours < TOURS_MAX else (INDETERMINE, None)


def avis_scelle(e: dict[str, Any], j: str, i: str, k: str) -> dict[str, Any] | None:
    x = e["avis"][j][i].get(k) or e["si_ouvert"][j][i].get(k)
    return x if isinstance(x, dict) and x.get("reponse") is not None else None


def a_discuter(e: dict[str, Any], q: dict[str, Any]) -> list[dict[str, Any]]:
    """Points ouverts : avis scelles et arguments des tours precedents. Le tour en cours de l'autre juge n'y est jamais."""
    out = []
    for i in e["avis"]["dot"]:
        for k in (*q["conditions"], *q["questions"]):
            if point(e, q, i, k)[0] != OUVERT:
                continue
            cle, scelles = f"{i}|{k}", {j: avis_scelle(e, j, i, k) for j in RR.JUGES}
            meme = all(scelles.values()) and len({x["reponse"] for x in scelles.values()}) == 1
            out.append({"point": cle, "tour": len(e["tours"].get(cle) or []) + 1, "nature": "contrôle d'un accord" if cle in e["controles"] else
                        "accord incertain" if meme else "avis manquant : bloc fermé avec certitude" if not all(scelles.values()) else "désaccord",
                        "scelles": scelles, "tours": e["tours"].get(cle) or []})
    return out


def avancer(e: dict[str, Any], q: dict[str, Any], lot: dict[str, Any], avis: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Applique un tour. `avis[juge]` : point -> {reponse, certitude, appui, motif}, une reponse pour chaque point ouvert, meme
    maintenue. Un avis change doit citer la fiche ou dire pourquoi il s'abstient."""
    ouverts, textes, erreurs = {x["point"] for x in a_discuter(e, q)}, {f["id"]: f["texte"] for f in lot["fiches"]}, []
    for j in RR.JUGES:
        if set(avis[j]) != ouverts:
            erreurs.append(f"{j} : manquent {sorted(ouverts - set(avis[j]))[:5]}, en trop {sorted(set(avis[j]) - ouverts)[:5]}")
        for cle in ouverts & set(avis[j]):
            i, k = cle.split("|")
            options = {RR.OUI, RR.NON} if k in q["conditions"] else set(q["questions"][k]["options"])
            defaut = {RR.NON} if k in q["conditions"] else set(q["questions"][k]["par_defaut"])
            x = avis[j][cle]
            erreurs += [f"{j} · {cle} : {m}" for m in RR._case(x, options, defaut, textes[i], True)]
            if isinstance(x, dict) and not str(x.get("motif") or "").strip():
                erreurs.append(f"{j} · {cle} : motif manquant")
    if erreurs:
        raise ValueError("\n".join(erreurs[:40]))
    suite = json.loads(json.dumps(e))
    for cle in ouverts:
        suite["tours"].setdefault(cle, []).append({j: avis[j][cle] for j in RR.JUGES})
    return suite


# --- Reference et accord ----------------------------------------------------------------------------------------------------
def reference(e: dict[str, Any], q: dict[str, Any]) -> dict[str, Any]:
    """Reference d'un lot clos. `defendues` : toute reponse scellee par un juge ou donnee comme autre option possible, pour
    l'analyse tolerante. Les colonnes d'extraction restent a part."""
    if a_discuter(e, q):
        raise ValueError(f"{len(a_discuter(e, q))} points encore ouverts.")
    fiches = {}
    for i in e["avis"]["dot"]:
        rep = {}
        for k in (*q["conditions"], *q["questions"]):
            statut, valeur = point(e, q, i, k)
            scelles = [x for j in RR.JUGES if (x := avis_scelle(e, j, i, k))]
            defendues = {v for x in scelles for v in (x["reponse"], x.get("autre_possible")) if v and v != RR.INDETERMINE} | ({valeur} - {None})
            rep[k] = {"valeur": valeur, "statut": statut, "defendues": sorted(defendues),
                      "scelles": {j: (avis_scelle(e, j, i, k) or {}).get("reponse") for j in RR.JUGES}}
        fiches[i] = {"reponses": rep, "auteur_reconnu": any(e["fiches"][j][i]["auteur_reconnu"] for j in RR.JUGES),
                     "extraction": {j: e["fiches"][j][i]["extraction"] for j in RR.JUGES}, "texte_suffisant": {j: e["fiches"][j][i]["texte_suffisant"] for j in RR.JUGES},
                     "diagnostic_extraction": None}
    return {"lot": e["lot"], "empreinte": e["empreinte"], "juges": e["juges"], "fiches": fiches, "accord_initial": accord_initial([e], q),
            "controles": bilan_controles(e, q)}


def accord_initial(etats: list[dict[str, Any]], q: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Par famille, avant tout dialogue : points utiles (au moins un juge ouvre le bloc ou repond) et reponses identiques."""
    c: dict[str, Counter] = defaultdict(Counter)
    for e in etats:
        for i in e["avis"]["dot"]:
            for k in (*q["conditions"], *q["questions"]):
                a, b = ((e["avis"][j][i].get(k) or {}).get("reponse") for j in RR.JUGES)
                utile = RR.OUI in (a, b) if k in q["conditions"] else a is not None or b is not None
                if utile:
                    c[FAMILLE_DE[k]].update(utiles=1, identiques=a == b, un_seul=(a is None) != (b is None))
    return {f: {**dict(x), "taux": x["identiques"] / x["utiles"]} for f, x in c.items()}


def bilan_controles(e: dict[str, Any], q: dict[str, Any]) -> dict[str, Any]:
    changes = []
    for cle in e["controles_tires"]:
        i, k = cle.split("|")
        s = avis_scelle(e, "dot", i, k)
        if point(e, q, i, k) != (CONSENSUS, s["reponse"] if s else None):
            changes.append(FAMILLE_DE[k])
    return {"tires": len(e["controles_tires"]), "changes": len(changes),
            "familles_a_relire": sorted(set(changes)) if len(changes) > PART_CONTROLE * len(e["controles_tires"]) else []}


# --- Fichiers ---------------------------------------------------------------------------------------------------------------
def contexte(racine: Path, nom: str) -> tuple[dict[str, Any], dict[str, Any], Path]:
    partage = racine / R.PARTAGE
    return RR.lire(partage / "lots" / f"{nom}.json"), RR.lire(partage / "questionnaire.json"), racine / DOSSIER / nom


def deposer(dossier: Path, e: dict[str, Any], q: dict[str, Any]) -> str:
    n = max((len(t) for t in e["tours"].values()), default=0)
    if not a_discuter(e, q):
        e = elargir(e, q)
    version = len(list(dossier.glob("etat-*.json")))
    R.ecrire_json(dossier / f"etat-{version:02d}.json", e)
    points = a_discuter(e, q)
    if points:
        R.ecrire_json(dossier / f"a_discuter-{version:02d}.json", {"lot": e["lot"], "points": points})
        return f"{len(points)} points à discuter ({dict(Counter(x['nature'] for x in points))}), {n} tour(s) faits."
    R.ecrire_json(dossier / "reference.json", reference(e, q))
    return "Aucun point ouvert : référence écrite."


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("ouvrir", "avancer", "source", "clore-developpement"))
    p.add_argument("lot", nargs="?")
    p.add_argument("fichiers", nargs="*", type=Path, help="fichier de Dot, puis fichier de Claude")
    p.add_argument("--racine", required=True, type=Path)
    a = p.parse_args()
    if a.action == "clore-developpement":
        noms = R.lire_json(a.racine / R.PARTAGE / "manifeste.json")["jeux"]["developpement"]
        manquent = [n for n in noms if not (a.racine / DOSSIER / n / "reference.json").exists()]
        if manquent:
            raise SystemExit(f"Références manquantes : {', '.join(manquent)}")
        R.ecrire_json(a.racine / R.SORTIE / "developpement_clos.json", {n: R.sha(a.racine / DOSSIER / n / "reference.json") for n in noms})
        print("Développement clos : les lots de confirmation peuvent être publiés.")
        return 0
    if not a.lot or (a.action != "source" and len(a.fichiers) != 2):
        p.error("lot, puis fichier de Dot et fichier de Claude")
    lot, q, dossier = contexte(a.racine, a.lot)
    sceaux = {j: R.lire_json(a.racine / R.PARTAGE / "sceaux" / f"{a.lot}.{j}.json") for j in RR.JUGES}
    if not all(sceaux.values()):
        raise SystemExit("Les deux sceaux ne sont pas déposés : rien n'est ouvert.")
    if a.action == "ouvrir":
        if (dossier / "etat-00.json").exists():
            raise SystemExit("Confrontation déjà ouverte.")
        retours = {}
        for j, f in zip(RR.JUGES, a.fichiers):
            r = RR.lire(f)
            if not RR.conforme(f, sceaux[j]) or r.get("juge") != j:
                raise SystemExit(f"{f.name} : ne correspond pas au sceau de {j}.")
            erreurs = RR.verifier(r, lot, q)
            if erreurs:
                raise SystemExit("\n".join(erreurs[:20]))
            retours[j] = r
        dossier.mkdir(parents=True, exist_ok=True)
        for j, f in zip(RR.JUGES, a.fichiers):
            shutil.copyfile(f, dossier / f"brut-{j}.json")
        print(deposer(dossier, ouvrir(lot, q, retours), q))
        return 0
    etats = sorted(dossier.glob("etat-*.json"))
    if not etats:
        raise SystemExit("Confrontation pas encore ouverte.")
    e = R.lire_json(etats[-1])
    if a.action == "avancer":
        print(deposer(dossier, avancer(e, q, lot, {j: RR.lire(f) for j, f in zip(RR.JUGES, a.fichiers)}), q))
    else:
        print(f"{source_etendue(a.racine, e, dossier)} extraits étendus : colonne diagnostic, jamais la référence.")
    return 0


def source_etendue(racine: Path, e: dict[str, Any], dossier: Path, marge: int = 6000) -> int:
    """Texte autour de la citation, masque comme pour les lecteurs, pour les fiches qu'un juge a dites douteuses ou insuffisantes."""
    from commun_2027 import masquer_alias
    from texte_lecture_2027 import nettoyer
    cles = R.lire_json(racine / R.PRIVE / "correspondances.json")
    lignes, noms, out = R.lire_json(racine / R.PRIVE / "base_de_sondage.json")["lignes"], R.motif_noms(cles["noms"]), {}
    for i in e["avis"]["dot"]:
        if all(e["fiches"][j][i]["extraction"]["etat"] == "saine" and e["fiches"][j][i]["texte_suffisant"]["reponse"] == "oui" for j in RR.JUGES):
            continue
        doc, seg, debut = lignes[cles["fiches"][i]]["lieu"]
        segments = R.lire_json(racine / "corpus_programmes/texts" / f"{doc}.json")["segments"]
        n = next(n for n, s in enumerate(segments) if s["id"] == seg)
        avant = "\n".join(s["text"] for s in segments[max(0, n - 2):n])
        texte, centre = "\n".join([avant, *(s["text"] for s in segments[n:n + 3])]), len(avant) + 1 + (debut or 0)
        out[i] = noms.sub("[le candidat]", masquer_alias(nettoyer(texte[max(0, centre - marge):centre + marge])))
    R.ecrire_json(dossier / "source_etendue.json", out)
    return len(out)


if __name__ == "__main__":
    sys.exit(main())
