"""Textes effaces par une autre proposition de la meme integration (gratuit, lecture seule : rien n'est ecrit ni repare).

Jusqu'au 2026-12-28, `rapprochement_2027.integrer` pouvait donner deux textes de suite a la meme mesure dans une seule
integration : le second devenait le texte courant, le premier disparaissait du site. La trace est dans la base : deux versions
qui se suivent avec le meme horodatage et des citations differentes. Cette commande les liste, pour information :

    python versions_effacees_2027.py [--racine DOSSIER] [--toutes] [--json]

Trois groupes, du plus au moins genant :
- « absente » : la citation du texte efface n'est plus affichee par aucune mesure du candidat ;
- « ailleurs » : une autre mesure, ou la meme aujourd'hui, l'affiche encore ;
- « precision » : la mesure venait d'etre creee et le second texte la precise ; il contient en principe le premier.
Seul le premier groupe est detaille sans `--toutes`. A lire a la main dans les deux sens : un engagement dont la citation est
absente peut etre dit ailleurs avec d'autres mots, ou avoir quitte le programme depuis ; une citation encore affichee peut
porter plusieurs engagements, dont celui qui a ete efface.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from typing import Any

import base_2027 as B
import rapprochement_2027 as R

GROUPES = {"absente": "citation qui n'est plus affichée", "ailleurs": "citation encore affichée",
           "precision": "précision d'une mesure tout juste créée"}
PUBLIEES = ("active", "non_reprise")


def _citation(version: dict[str, Any]) -> str:
    return R.normaliser(((version.get("sources") or [{}])[0]).get("quote"))


def _memes(q1: str, q2: str) -> bool:
    return bool(q1 and q2) and (q1 in q2 or q2 in q1)


def effacees(base: dict[str, Any]) -> list[dict[str, Any]]:
    """Versions remplacees par une autre de meme horodatage et de citation principale differente. La base n'est pas modifiee."""
    affichees: dict[str, list[tuple[str, str]]] = {}   # candidat -> citations du texte courant de ses mesures actives
    for m in base["mesures"]:
        if m["statut"] == "active":
            affichees.setdefault(m["candidate_id"], []).extend(
                (R.normaliser(s.get("quote")), m["uid"]) for s in m["versions"][-1].get("sources") or [])
    out = []
    for m in base["mesures"]:
        if m["statut"] not in PUBLIEES:
            continue
        for v, w in zip(m["versions"], m["versions"][1:]):
            q = _citation(v)
            if v.get("date") != w.get("date") or not q or _memes(q, _citation(w)):
                continue
            ailleurs = list(dict.fromkeys(u for z, u in affichees.get(m["candidate_id"], ()) if _memes(q, z)))
            precision = v.get("n") == 1 and w.get("nature") == "precisee"
            out.append({"uid": m["uid"], "statut": m["statut"], "date": v["date"], "version": v.get("n"),
                        "groupe": "ailleurs" if ailleurs else "precision" if precision else "absente", "ailleurs": ailleurs,
                        "nature": v.get("nature") or "creation", "titre": v.get("title"), "description": v.get("description"),
                        "citation": v["sources"][0]["quote"],
                        "remplacee_par": {"version": w.get("n"), "nature": w.get("nature"), "titre": w.get("title")}})
    return out


def rapport(cas: list[dict[str, Any]], toutes: bool = False) -> str:
    lignes = [f"{len(cas)} textes effacés par une autre proposition de la même intégration."]
    lignes += [f"- {nom} : {sum(x['groupe'] == g for x in cas)}" for g, nom in GROUPES.items()]
    par_date = Counter((x["date"][:16], x["groupe"]) for x in cas)
    lignes += ["", "Par intégration (" + " / ".join(GROUPES) + ") :"]
    lignes += [f"- {d} : " + " / ".join(str(par_date[d, g]) for g in GROUPES) for d in sorted({d for d, _ in par_date})]
    for g, nom in GROUPES.items():
        groupe = [x for x in cas if x["groupe"] == g]
        if not groupe or g != "absente" and not toutes:
            continue
        lignes += ["", f"## {nom[0].upper()}{nom[1:]} ({len(groupe)})"]
        for x in groupe:
            suite = f" ; encore chez {', '.join(x['ailleurs'][:3])}" if x["ailleurs"] else ""
            lignes.append(f"- {x['uid']}, version {x['version']} ({x['date'][:10]}, {x['nature']}) : « {x['titre']} » ; "
                          f"remplacée par « {x['remplacee_par']['titre']} » ({x['remplacee_par']['nature']}){suite}\n"
                          f"  « {' '.join(str(x['citation']).split())[:300]} »")
    return "\n".join(lignes)


def main(argv: list[str] | None = None) -> int:
    import boussole_2027 as BO
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--racine", default=".", help="Dossier du projet dont lire la base")
    parser.add_argument("--toutes", action="store_true", help="Détailler aussi les deux autres groupes")
    parser.add_argument("--json", action="store_true", help="Liste complète en JSON")
    args = parser.parse_args(argv)
    base = B.lire_json(BO.chemins(args)["base"])
    if base is None:
        print("Base introuvable : donner le dossier du projet avec --racine.", file=sys.stderr)
        return 2
    if hasattr(sys.stdout, "reconfigure"):   # console Windows en cp1252 : les textes y perdraient leurs caracteres
        sys.stdout.reconfigure(encoding="utf-8")
    cas = effacees(base)
    print(json.dumps(cas, ensure_ascii=False, indent=1) if args.json else rapport(cas, args.toutes))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
