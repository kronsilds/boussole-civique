#!/usr/bin/env python3
"""Cloture du referentiel Q2 v8 (A15) : les 16 references sont refaites depuis les retours scelles, puis engagees par leur empreinte.
Gratuit, sans modele, sans reseau. Rien de ce qui est affiche ou ecrit ne dit une reponse : empreintes, comptes et taux d'accord.

    python referentiel_cloture_2027.py verifier --racine DOSSIER            # refait tout, n'ecrit rien
    python referentiel_cloture_2027.py verifier --racine DOSSIER --ecrire   # ecrit a15/cloture.json (versionne), une seule fois

`exiger` est le controle rapide que le banc fait avant chaque lancement et chaque mesure : memes references, meme code, meme
questionnaire qu'a la cloture.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import referentiel_confrontation_2027 as CF
import referentiel_mesures_2027 as M
import referentiel_q2_2027 as R
import referentiel_retour_2027 as RR

CLOTURE = R.ICI / "docs/notes/referentiel_q2_v8_2027/a15/cloture.json"
JEUX = ("developpement", "difficulte", "confirmation_scellee")
ATTENDUS = {"developpement": 120, "difficulte": 12, "confirmation_scellee": 60}


def _json(x: Any) -> Any:
    return json.loads(json.dumps(x))


def rejouer(racine: Path, nom: str) -> list[str]:
    """Refait un lot depuis les deux retours bruts et les avis de chaque tour. Rend les ecarts, sans jamais citer un contenu."""
    lot, q, d = CF.contexte(racine, nom)
    ecarts = [] if RR.empreinte_lot(lot) == lot["empreinte"] == R.lire_json(racine / R.PARTAGE / "manifeste.json")["lots"][nom]["empreinte"] else ["lot modifié"]
    sceaux, retours = CF.lire_sceaux(racine, nom), {}
    for j in RR.JUGES:
        f = d / f"brut-{j}.json"
        if not RR.conforme(f, sceaux[j]):
            ecarts.append(f"retour de {j} différent de son sceau")
        retours[j] = RR.lire(f)
        if RR.verifier(retours[j], lot, q):
            ecarts.append(f"retour de {j} mal formé")
    if ecarts:
        return ecarts
    e, n, etats = CF.ouvrir(lot, q, retours), 0, sorted(d.glob("etat-*.json"))
    while True:
        if not CF.a_discuter(e, q):
            e = CF.elargir(e, q)
        if n >= len(etats) or _json(e) != R.lire_json(etats[n]):
            return [f"l'état {n} ne se refait pas"]
        if not CF.a_discuter(e, q):
            break
        n += 1
        if not all((d / f"avis-{j}-{n:02d}.json").exists() for j in RR.JUGES):
            return [f"avis du tour {n} absents"]
        e = CF.avancer(e, q, lot, {j: RR.lire(d / f"avis-{j}-{n:02d}.json") for j in RR.JUGES})
    ref = R.lire_json(d / "reference.json")
    if n + 1 != len(etats) or _json(CF.reference(e, q)) != ref:
        ecarts.append("la référence ne se refait pas")
    if set(ref["fiches"]) != {f["id"] for f in lot["fiches"]}:
        ecarts.append("fiches différentes du lot")
    return ecarts


def agregats(racine: Path, jeu: str) -> dict[str, Any]:
    """Comptes d'un jeu. Pour la confirmation, seulement ce qui ne dit rien des reponses : accord, points indetermines, familles
    assez fournies pour decider (oui ou non)."""
    refs, accord = M.references(racine, jeu)
    noms = R.lire_json(racine / R.PARTAGE / "manifeste.json")["jeux"][jeu]
    lots = [R.lire_json(racine / CF.DOSSIER / n / "reference.json") for n in noms]
    statuts: dict[str, Counter] = defaultdict(Counter)
    for x in refs.values():
        for k, r in x["reponses"].items():
            statuts[CF.FAMILLE_DE[k]][r["statut"]] += r["statut"] != CF.SANS_OBJET
    ferme = jeu == "confirmation_scellee"
    decisives = {} if jeu == M.HORS_TIRAGE else M.suffisance(refs, accord)
    out: dict[str, Any] = {"lots": len(noms), "fiches": len(refs), "composantes": dict(sorted(Counter(x["composante"] for x in refs.values()).items())), "familles": {}}
    for f in CF.FAMILLES:
        x: dict[str, Any] = {"accord_initial": None if accord.get(f, {}).get("taux") is None else round(accord[f]["taux"], 3), "indeterminees": statuts[f][CF.INDETERMINE]}
        if not ferme:
            x.update(consensus_initial=statuts[f][CF.CONSENSUS], apres_dialogue=statuts[f][CF.DIALOGUE])
        if decisives:
            x["peut_decider"] = decisives[f]["decisive"]
        out["familles"][f] = x
    out["controles"] = {k: sum(x["controles"][k] for x in lots) for k in ("tires", "changes")}
    out["auteur_reconnu"] = sum(x["auteur_reconnu"] for x in refs.values())
    out["extraction_douteuse"] = sum(any(e["etat"] != "saine" for e in x["extraction"].values()) for x in refs.values())
    return out


def etablir(racine: Path) -> dict[str, Any]:
    """Refait les 16 references et rend le manifeste de cloture. S'arrete au premier lot qui ne se refait pas."""
    m = R.lire_json(racine / R.PARTAGE / "manifeste.json")
    lots = [n for j in JEUX for n in m["jeux"][j]]
    if ecarts := [f"{n} : {x}" for n in lots for x in rejouer(racine, n)]:
        raise SystemExit("\n".join(ecarts) + f"\n{len(ecarts)} écart(s), rien n'est écrit.")
    refs = {n: R.sha(racine / CF.DOSSIER / n / "reference.json") for n in lots}
    clos = racine / R.SORTIE / "developpement_clos.json"
    if (avant := R.lire_json(clos)) != {n: refs[n] for j in JEUX[:2] for n in m["jeux"][j]}:
        raise SystemExit(f"Références du développement différentes de celles closes avant la confirmation ({len(avant or {})} engagées).")
    x = {"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "methode": m["methode"], "questionnaire": m["questionnaire"], "manifeste": R.sha(racine / R.PARTAGE / "manifeste.json"),
         "references": refs, "sceaux": {n: {j: s["sha256"] for j, s in CF.lire_sceaux(racine, n).items()} for n in lots}, "developpement_clos": R.sha(clos),
         "confirmation_ouverte_apres_cloture": all((racine / R.SORTIE / "envois" / f"{n}.json").stat().st_mtime > clos.stat().st_mtime for n in m["jeux"][JEUX[2]]),
         "code": m["code"], "bilan": {j: agregats(racine, j) for j in JEUX}}
    if (vus := {j: x["bilan"][j]["fiches"] for j in JEUX}) != ATTENDUS:
        raise SystemExit(f"Nombre de fiches inattendu : {vus}")
    exiger(racine, x)
    return x


def exiger(racine: Path, cloture: dict[str, Any] | None = None) -> dict[str, Any]:
    """Controle rapide : references, code gele et questionnaire sont ceux de la cloture."""
    x = cloture or R.lire_json(CLOTURE)
    if not x:
        raise SystemExit("Pas de manifeste de clôture : referentiel_cloture_2027.py verifier --ecrire.")
    ecarts = [f"référence modifiée : {n}" for n, s in x["references"].items() if not (p := racine / CF.DOSSIER / n / "reference.json").exists() or R.sha(p) != s]
    ecarts += [f"code gelé modifié : {f}" for f, s in x["code"].items() if R.sha(R.ICI / f) != s]
    if R.questionnaire()["empreinte"] != x["questionnaire"]:
        ecarts.append("questionnaire différent du gel")
    if R.sha(racine / R.PARTAGE / "manifeste.json") != x["manifeste"]:
        ecarts.append("manifeste des lots modifié")
    if ecarts:
        raise SystemExit("Refusé, le référentiel a changé depuis sa clôture :\n" + "\n".join(ecarts))
    return x


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("verifier",))
    p.add_argument("--racine", required=True, type=Path)
    p.add_argument("--ecrire", action="store_true")
    a = p.parse_args()
    x = etablir(a.racine)
    print(f"{len(x['references'])} références refaites à l'identique depuis les retours scellés.")
    print(json.dumps(x["bilan"], ensure_ascii=False, indent=1))
    if a.ecrire:
        if CLOTURE.exists():
            raise SystemExit("Clôture déjà écrite : elle ne se remplace pas.")
        R.ecrire_json(CLOTURE, x)
        print(f"Écrit : {CLOTURE.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
