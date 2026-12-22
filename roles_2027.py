"""Rôle de chaque proposition publiée et catégorie de son sujet (décisions du 2026-12-22, docs/notes/audit_grille_2027).

donnees/roles_propositions_2027.json (versionné) : uid -> {"role", "vers", "textes"}.
  - reprise : même mesure qu'une autre fiche du candidat (`vers` : la fiche de référence) ;
  - incluse : contenue dans une fiche plus large (`vers` : celles qui portent le poids) ;
  - sans_mesure : principe ou constat, aucune mesure énoncée.
`textes` garde l'empreinte des textes lus. Si l'un d'eux change, la décision ne s'applique plus et l'étape « controle »
demande de la relire. Une fiche avec un rôle reste publiée avec sa source, mais ne pèse pas.

La présence du fichier active la migration : dans l'export, `t` devient la catégorie du sujet principal. L'ancien thème
reste dans la base (`theme_id`). Sans ce fichier, l'export ne change pas. Aucun appel, aucune écriture dans la base.

Champs de l'export : `ro` (rôle, absent si la proposition compte) et `rv` (fiche vers laquelle elle renvoie). Une
proposition sans sujet a `t` vide et le rôle « a_classer » : l'ancien thème ne lui sert jamais de repli.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import base_2027 as B

FICHIER = "roles_propositions_2027.json"
ROLES = ("reprise", "incluse", "sans_mesure")
A_CLASSER = "a_classer"


def charger(donnees: Path) -> dict[str, dict[str, Any]] | None:
    """None sans fichier : la migration n'est pas activée."""
    brut = B.lire_json(donnees / FICHIER)
    if brut is None:
        return None
    if brut.get("format") != 1 or not isinstance(brut.get("roles"), dict):
        raise ValueError(f"{FICHIER} : format inconnu.")
    roles = brut["roles"]
    for uid, r in roles.items():
        vers = r.get("vers") or []
        if r.get("role") not in ROLES or bool(vers) != (r["role"] != "sans_mesure") or uid in vers \
                or set(r.get("textes") or {}) != {uid, *vers}:
            raise ValueError(f"{FICHIER} : décision invalide pour {uid}.")
        # une chaîne reprise -> incluse -> large est permise, une boucle ferait disparaître une mesure
        vus, file = set(), list(vers)
        while file:
            x = file.pop()
            if x == uid:
                raise ValueError(f"{FICHIER} : boucle autour de {uid}.")
            if x not in vus:
                vus.add(x)
                file += (roles.get(x) or {}).get("vers") or []
    return roles


def valables(roles: dict[str, dict[str, Any]], base: dict[str, Any], publiees: set[str] | None = None
             ) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    """Décisions encore vraies, et motif de relecture des autres. `publiees` : une fiche ne peut renvoyer que vers une
    fiche publiée, sinon la mesure ne pèserait plus nulle part."""
    from sous_themes_2027 import empreinte_texte
    mesures = {m["uid"]: m for m in base["mesures"] if m.get("statut", "active") in ("active", "non_reprise")}
    bons, a_relire = {}, {}
    for uid, r in roles.items():
        if uid not in mesures or (publiees is not None and uid not in publiees):
            continue  # fiche retirée : plus rien à décider
        absentes = [u for u in r.get("vers") or [] if u not in mesures or (publiees is not None and u not in publiees)]
        changees = [u for u, e in r["textes"].items() if u in mesures and empreinte_texte(mesures[u]) != e]
        if absentes:
            a_relire[uid] = "fiche visée absente : " + ", ".join(absentes)
        elif changees:
            a_relire[uid] = "texte changé : " + ", ".join(changees)
        else:
            bons[uid] = r
    return bons, a_relire


def poser_roles(export: dict[str, Any], base: dict[str, Any], donnees: Path) -> bool:
    """`ro` et `rv`, avant le classement et les rapprochements, qui ne comptent que les propositions qui pèsent.
    Renvoie False, sans rien poser, tant que la migration n'est pas activée."""
    rows = export.get("proposals") or []
    for r in rows:  # une ligne reprise de l'export précédent peut porter un ancien rôle
        r.pop("ro", None)
        r.pop("rv", None)
    roles = charger(donnees)
    if roles is None:
        return False
    bons, _ = valables(roles, base, {r["id"] for r in rows})
    for r in rows:
        d = bons.get(r["id"])
        if d:
            r["ro"] = d["role"]
            if d.get("vers"):
                r["rv"] = d["vers"][0]
    return True


def poser_categories(export: dict[str, Any], base: dict[str, Any] | None = None) -> dict[str, int]:
    """Après le classement : `t` est la catégorie du sujet. À n'appeler que si poser_roles a renvoyé True.
    Avec la base, le journal et le nombre publié de chaque document suivent les seules propositions qui comptent."""
    categories = {s["id"]: s["t"] for s in export.get("sous_themes") or []}
    if not categories:
        raise ValueError("Migration activée sans classement par sujet : aucune proposition n'aurait de catégorie.")
    for r in export["proposals"]:
        r["t"] = categories.get(r.get("st"))
        if r["t"] is None and "ro" not in r:
            r["ro"] = A_CLASSER
    if base is not None:
        comptent = {r["id"] for r in export["proposals"] if "ro" not in r}
        export["journal"] = B.journal(base, comptent)
        par_doc = Counter((doc, m["candidate_id"]) for m in base["mesures"] if m["uid"] in comptent
                          for doc in {s.get("document_id") for s in m["versions"][-1]["sources"]})
        for d in export.get("sources") or []:
            d["n"] = par_doc[(d["id"], d["c"])]
    bilan = Counter(r.get("ro") or "compte" for r in export["proposals"])
    export["meta"]["roles"] = dict(sorted(bilan.items()))
    return export["meta"]["roles"]


def pour_tableau_de_bord(base: dict[str, Any], donnees: Path) -> dict[str, dict[str, Any]] | None:
    """uid -> {"t": catégorie du sujet ou None, "role": rôle encore valable, "vers": fiche visée}. None avant la migration."""
    roles = charger(donnees)
    if roles is None:
        return None
    from sous_themes_2027 import empreinte_texte
    lus = B.lire_json(donnees / "classement_sous_themes_2027.json", {})
    categories = {s["id"]: s["theme"] for s in (B.lire_json(donnees / "sous_themes_2027.json") or {}).get("sous_themes") or []}
    bons, _ = valables(roles, base)
    out = {}
    for m in base["mesures"]:
        sujet, marque = lus.get(m["uid"]) or (None, None)
        r = bons.get(m["uid"]) or {}
        out[m["uid"]] = {"t": categories.get(sujet) if marque == empreinte_texte(m) else None, "role": r.get("role"),
                         "vers": (r.get("vers") or [None])[0]}
    return out
