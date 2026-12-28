#!/usr/bin/env python3
"""A15, amendement de `a_eco` (docs/notes/referentiel_q2_v8_2027/a15/) : controle des etalons et de leurs effets. Gratuit.

    python etalons_a_eco_2027.py [--racine DOSSIER]    # controle, puis tableau ; --racine verifie aussi que les cas sont hors du tirage

Les textes sont ceux du questionnaire (questionnaire_q2_2027.py) ; un test verifie qu'ils restent identiques a ceux de `proposition.json`,
que les deux juges ont testes. Aucun module ne lit ce fichier pour travailler.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import questionnaire_q2_2027 as Q2

ICI = Path(__file__).resolve().parent
PROPOSITION = ICI / "docs/notes/referentiel_q2_v8_2027/a15/proposition.json"
QUESTIONS = (*Q2.POIDS_ECO, "eco_destination")
MOTS = {"augmente": "augmente", "inchange": "inchangé", "reduit": "réduit", "encadre": "encadre", "liberalise": "libéralise", "neutre": "neutre",
        "services_personnes": "services", "entreprises_filieres": "filières", "regalien": "régalien", "prelevement": "impôt", "autre": "autre", None: "–"}


def lire() -> dict[str, Any]:
    return json.loads(PROPOSITION.read_text(encoding="utf-8"))


def part(attendu: dict[str, Any]) -> float | None:
    """Direction sur l'axe economique, avant force et ampleur : formule et regle A12 du code. None : aucune note."""
    if attendu["a_eco"] != Q2.OUI:
        return None
    r = Q2.regle_destination(attendu)
    s = sum(p * Q2.sens(q, r[q]) for q, p in Q2.POIDS_ECO.items())
    return s if any(Q2.sens(q, r[q]) for q in Q2.POIDS_ECO) else None


def effet(attendu: dict[str, Any]) -> str:
    s = part(attendu)
    return "aucune note" if s is None else f"{'gauche' if s < 0 else 'droite' if s > 0 else 'centre'} ({s:+.2f})".replace(".", ",").replace("-", "−")


def erreurs(x: dict[str, Any], valides: dict[str, dict[str, Any]], tires: set[str] = frozenset()) -> list[str]:
    """Cles connues, sous-reponses coherentes avec le bloc, accord avec les etalons deja valides, cas hors du tirage."""
    out = []
    for e in x["etalons"]:
        a = e["attendu"]
        if a["a_eco"] == Q2.OUI:
            out += [f"{e['id']} · {q} : {a[q]!r}" for q in Q2.POIDS_ECO if a[q] not in Q2.QUESTIONS[q]["options"]]
            bouge = a["eco_depense"] in ("augmente", "reduit")
            if bouge != (a["eco_destination"] in Q2.COMPLEMENTS["eco_destination"]["options"]):
                out.append(f"{e['id']} · eco_destination : {a['eco_destination']!r}")
        elif any(a[q] is not None for q in QUESTIONS):
            out.append(f"{e['id']} : bloc fermé avec des réponses")
        for k, v in valides.get(e["source"], {}).items():
            accepte = [Q2.OUI if v else Q2.NON] if isinstance(v, bool) else v
            if k in a and a[k] is not None and a[k] not in accepte:
                out.append(f"{e['id']} · {k} : {a[k]} contredit un étalon validé ({accepte})")
        if e["source"] in tires:
            out.append(f"{e['id']} : fiche du tirage")
    return out


def deja_valides() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for f in sorted((ICI / "donnees").glob("etalons_q2*_2027.json")):
        for u, e in json.loads(f.read_text(encoding="utf-8"))["etalons"].items():
            if isinstance(e.get("attendu"), dict):
                out.setdefault(u, {}).update(e["attendu"])
    return out


def tableau(x: dict[str, Any]) -> str:
    lignes = ["| | Cas | Texte actuel | `a_eco` proposé | Budget | Règles, propriété | Qui gagne | Destination | Axe économique |", "|---|---|---|---|---|---|---|---|---|"]
    famille = None
    for e in x["etalons"]:
        if e["famille"] != famille:
            famille = e["famille"]
            lignes.append(f"| | **{famille}** | | | | | | | |")
        a = e["attendu"]
        marque = "".join(f" {m}" for m in ([e["decision"]] if e["decision"] else []))
        lignes.append(f"| {e['id']}{marque} | {e['titre']}. {e['pourquoi']} | {e['redaction_actuelle']} | **{a['a_eco']}** | " + " | ".join(MOTS[a[q]] for q in QUESTIONS) + f" | {effet(a)} |")
    return "\n".join(lignes)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--racine", type=Path)
    a = p.parse_args()
    tires = set(json.loads((a.racine / "runs/referentiel_q2_v8/prive_ne_pas_ouvrir/tirage.json").read_text(encoding="utf-8"))["fiches"]) if a.racine else set()
    x = lire()
    if e := erreurs(x, deja_valides(), tires):
        print("\n".join(e))
        return 1
    print(tableau(x))
    return 0


if __name__ == "__main__":
    sys.exit(main())
