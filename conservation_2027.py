"""Engagements qui cessent d'être cités entre deux exports. Lecture seule, aucun appel (28 décembre 2026).

Une fiche peut changer de texte, être rattachée ou disparaître : sa phrase doit rester citée par une fiche du même candidat, tant qu'elle est dans
ses documents. Sinon un engagement a peut-être quitté le site sans que personne l'ait décidé (défaut trouvé dans l'intégration du 25 décembre et dans
le premier tri de Q3). La phrase est coupée à la ponctuation ; un morceau de moins de quatre mots n'est cherché que s'il est toute la citation.
Une phrase absente des documents n'est pas une perte : le candidat l'a retirée. Le contrôle signale, une personne juge.

    python conservation_2027.py AVANT.json APRES.json --corpus corpus_programmes      # exports (donnees_interface_2027.json)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import base_2027 as B

COUPE = re.compile(r"[;:.!?,()«»•–]|\s-\s")


def lisse(texte: Any) -> str:
    """Mots seuls, en minuscules : ni ponctuation, ni ligature, ni forme d'apostrophe."""
    t = str(texte or "").lower().replace("ﬁ", "fi").replace("ﬂ", "fl")
    return " ".join(re.findall(r"\w+", t))


def morceaux(citation: Any) -> list[str]:
    longs = [x for x in map(lisse, COUPE.split(str(citation or ""))) if len(x.split()) >= 4]
    return longs or [x for x in [lisse(citation)] if x]


def _textes(o: Any) -> Any:
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "text" and isinstance(v, str):
                yield v
            else:
                yield from _textes(v)
    elif isinstance(o, list):
        for v in o:
            yield from _textes(v)


def programmes(corpus: Path, candidats: set[str]) -> dict[str, str]:
    """Texte actuel de tous les documents de chaque candidat."""
    documents = (B.lire_json(corpus / "manifest.json") or {}).get("documents") or []
    out: dict[str, list[str]] = {c: [] for c in candidats}
    for d in documents.values() if isinstance(documents, dict) else documents:
        siens = {b.get("candidate_id") for b in d.get("bindings") or []} & candidats
        f = corpus / str(d.get("text_path") or "").replace("\\", "/")
        if siens and f.is_file():
            t = lisse(" ".join(_textes(B.lire_json(f))))
            for c in siens:
                out[c].append(t)
    return {c: " | ".join(x) for c, x in out.items()}


def signaler_citations(export: dict[str, Any], corpus: Path) -> None:
    """Vérifier la citation entière de la fiche affichée, indépendamment du statut de l’extraction."""
    lignes = [r for r in export["proposals"] if r.get("badge") == "non_reprise"]
    if not lignes:
        return
    textes = {c: f" {t} " for c, t in programmes(corpus, {r["c"] for r in lignes}).items() if t}
    for r in lignes:
        r.pop("citation_presente", None)
        citation = lisse(B.original(r, "quote"))
        if citation and r["c"] in textes:
            r["citation_presente"] = f" {citation} " in textes[r["c"]]


def pertes(avant: dict[str, Any], apres: dict[str, Any], textes: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Fiches publiées avant dont une partie de la citation n'est plus citée après. `present` : ce qui en reste dans les documents (None sans `textes`)."""
    par: dict[str, list[str]] = defaultdict(list)
    lignes = {r["id"]: r for r in apres["proposals"]}
    for r in apres["proposals"]:
        par[r["c"]].append(lisse(B.original(r, "quote")))
    cites, out = {c: "|".join(x) for c, x in par.items()}, []
    for r in avant["proposals"]:
        manque = [x for x in morceaux(B.original(r, "quote")) if f" {x} " not in f" {cites.get(r['c'], '')} ".replace("|", " | ")]
        if manque:
            present = None if textes is None else [x for x in manque if f" {x} " in f" {textes.get(r['c'], '')} "]
            out.append({"uid": r["id"], "candidat": r["c"], "titre": B.original(r, "title"), "manque": manque, "present": present,
                        "etat": "absente" if r["id"] not in lignes else "texte changé"})
    return out


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("avant", type=Path)
    p.add_argument("apres", type=Path)
    p.add_argument("--corpus", type=Path, help="dossier corpus_programmes : écarte les phrases que le candidat a retirées")
    p.add_argument("--json", type=Path, help="liste complète dans ce fichier")
    a = p.parse_args(argv)
    avant, apres = B.lire_json(a.avant), B.lire_json(a.apres)
    x = pertes(avant, apres, programmes(a.corpus, {r["c"] for r in avant["proposals"]}) if a.corpus else None)
    if a.json:
        a.json.write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8")
    encore = [r for r in x if r["present"] is None or r["present"]]
    print(f"{len(x)} fiches dont une partie de la phrase n'est plus citée ; {len(encore)} à lire" + (" (phrase toujours dans les documents)." if a.corpus else "."))
    print(json.dumps(dict(Counter((r["candidat"]) for r in encore).most_common()), ensure_ascii=False))
    for r in encore[:0 if a.json else None]:
        print(f"{r['uid']} [{r['etat']}] {r['titre']}\n    {' / '.join(r['present'] or r['manque'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
