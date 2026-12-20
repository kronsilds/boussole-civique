#!/usr/bin/env python3
"""Essai des modeles de decision en q2 v8 sur les fiches relues par un humain (relecture au hasard).

Chaque modele recoit la fiche masquee que le relecteur a vue (titre, resume, citation, passage, lexique) et les 48
questions v8. Ses reponses sont comparees a celles du premier relecteur, puis aux seules reponses ou les humains sont
d'accord (premier relecteur et volontaires de la seconde lecture). Rien n'est applique a la base. Plan sans --max-cost ;
les lectures payees sont gardees dans `runs/essai_q2_v8_relecture/cache.json`.

  python essai_q2_relecture_2027.py --racine DOSSIER --modeles ci/drex-max-v2 ci/pplx-decider-v1.3 [--limite N] [--max-cost X]
"""

from __future__ import annotations

import argparse
import json
import os
from collections import Counter, defaultdict
from datetime import datetime
from itertools import combinations
from pathlib import Path
from typing import Any

import decisions_2027 as DX
import essai_q2_2027 as E
import questionnaire_q2_2027 as Q2
import relecture_aleatoire_q2_2027 as RA

SORTIE = Path("runs") / "essai_q2_v8_relecture"
IGNOREES = ("blocs", "fidelite", "portee")   # portee : reponse d'avant la v8, calculee depuis les tailles en v8
# Cout par mesure avant le premier appel (borne prudente) ; le cout reel du journal prime ensuite.
COUT = {"ci/drex-max-v1.2": .0008, "ci/drex-max-v2": .001, "ci/pplx-decider-v1.2": .0005, "ci/pplx-decider-v1.3": .0005, "ci/gemini-decision-2": .0022}
CONDITIONS_EN_PLUS = tuple(c for c in Q2.CONDITIONS if c not in RA.BLOCS and c != "a_dispositif")   # publics (v8)


def item(donnees: dict[str, Any], f: dict[str, Any]) -> dict[str, Any]:
    """La fiche telle que le relecteur la voit, sous les noms de champs envoyes aux modeles de decision."""
    m = donnees["mesures"][f["uid"]]
    champs = {"theme": "theme", "title": "titre", "description": "description", "quote": "citation",
              "passage": "passage", "lexique": "lexique"}
    return {"id": f["id"], **{k: m[v] for k, v in champs.items() if m.get(v)}}


def humain(saisie: dict[str, Any]) -> dict[str, Any]:
    """`RA.humain` (questions communes avec la v7) plus les questions nouvelles de la v8."""
    out = {k: v for k, v in RA.humain(saisie).items() if k not in IGNOREES}
    ouverts = set(saisie.get("blocs") or ())
    for k, v in saisie.items():
        if k in out or k in IGNOREES or k in RA.CLASSES or v in (None, RA.NSP):
            continue
        if k in CONDITIONS_EN_PLUS:
            out[k] = v == "oui"
        elif k in Q2.QUESTIONS:
            q = Q2.QUESTIONS[k]
            conditions = set(Q2.conditions_de(q))
            if conditions & set(RA.BLOCS) and not conditions & ouverts:   # bloc decoche apres coup
                continue
            if any(c in CONDITIONS_EN_PLUS and saisie.get(c) != "oui" for c in conditions):
                continue
            out[k] = None if v == RA.SANS_OBJET else v
    return out


def valeur(lecture: dict[str, Any], k: str) -> Any:
    r = E.reponses(lecture)
    if k in CONDITIONS_EN_PLUS:
        return lecture["conditions"][k] >= E.SEUIL
    if k in RA.BLOCS or k == "a_dispositif":
        return RA.bloc_ouvert(r, k)
    return r.get(k)


def famille(k: str, v: Any) -> str:
    if k == "a_dispositif":
        return "dispositif"
    if k in RA.BLOCS:
        return "bloc touché" if v else "bloc non touché"
    if k in RA.CLASSES:
        return "revenus"
    if k in Q2.QUESTIONS_SENS:
        return "sens"
    if k == "degre":
        return "degré"
    return "nouveautés v8"


def consensus(premier: dict[str, Any], autres: list[dict[str, Any]]) -> tuple[dict[str, Any], set[str]]:
    """(reponses ou le premier relecteur et au moins un volontaire sont tous d'accord, questions contestees)."""
    accord, conteste = {}, set()
    for k, v in premier.items():
        vus = [a[k] for a in autres if k in a]
        if not vus:
            continue
        if all(RA.egales(k, v, x) for x in vus):
            accord[k] = v
        else:
            conteste.add(k)
    return accord, conteste


def volontaires(dossier: Path, uids: list[str]) -> dict[str, list[dict[str, Any]]]:
    """uid -> saisies des volontaires (fichiers du site `vNN.json`, fiches f01... dans l'ordre de site.json)."""
    out: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for f in sorted(dossier.glob("v*.json")):
        for fid, x in (json.loads(f.read_text(encoding="utf-8")).get("reponses") or {}).items():
            if fid[1:].isdigit() and 0 < int(fid[1:]) <= len(uids) and x.get("reponses"):
                out[uids[int(fid[1:]) - 1]].append(humain(x["reponses"]))
    return out


def bilan(fiches: list[dict[str, Any]], premiers: dict[str, dict[str, Any]], autres: dict[str, list[dict[str, Any]]],
          lectures: dict[str, dict[str, dict[str, Any]]]) -> dict[str, Any]:
    """`lectures` : modele -> {id fiche: lecture}. Seules les fiches lues par tous les modeles comptent."""
    communes = [f for f in fiches if f["id"] in premiers and all(f["id"] in x for x in lectures.values())]
    justes: dict[str, dict[str, dict[str, Counter]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(Counter)))
    ensemble: dict[str, Counter] = defaultdict(Counter)   # paire de modeles -> erreurs communes
    for f in communes:
        h = premiers[f["id"]]
        accord, _ = consensus(h, autres.get(f["uid"]) or [])
        for ref, rep in (("premier relecteur", h), ("humains d'accord", accord)):
            for k, v in rep.items():
                for n, lus in lectures.items():
                    ok = RA.egales(k, valeur(lus[f["id"]], k), v)
                    for fam in (famille(k, v), "tout"):
                        c = justes[ref][fam][n]
                        c["n"] += 1
                        c["justes"] += ok
        for a, b in combinations(lectures, 2):
            for k, v in h.items():
                ea, eb = (not RA.egales(k, valeur(lectures[x][f["id"]], k), v) for x in (a, b))
                c = ensemble[f"{a} / {b}"]
                c.update(n=1, a=ea, b=eb, deux=ea and eb)
    return {"fiches": len(communes), "justes": justes, "erreurs_communes": ensemble}


def markdown(b: dict[str, Any], noms: list[str], couts: dict[str, Any]) -> str:
    md = [f"# Essai q2 v8 sur les fiches relues ({b['fiches']} fiches lues par tous les modèles)", ""]
    if couts:
        md += ["Coût réel : " + ", ".join(f"{n} {c.get('cout', 0):.4f} $" for n, c in couts.items()) + ".", ""]
    for ref, familles in b["justes"].items():
        md += [f"## Réponses justes, référence : {ref}", "", "| Famille | n | " + " | ".join(noms) + " |",
               "|---|---|" + "---|" * len(noms)]
        for fam, d in familles.items():
            n = max(c["n"] for c in d.values())
            md.append(f"| {fam} | {n} | " + " | ".join(f"{100 * d[x]['justes'] / d[x]['n']:.0f} %" for x in noms) + " |")
        md.append("")
    md += ["## Erreurs communes (référence : premier relecteur)", "",
           "| Paire | Les deux faux | Attendu si indépendants |", "|---|---|---|"]
    for p, c in b["erreurs_communes"].items():
        md.append(f"| {p} | {100 * c['deux'] / c['n']:.1f} % | {100 * c['a'] / c['n'] * c['b'] / c['n']:.1f} % |")
    return "\n".join(md) + "\n"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--racine", default=".")
    p.add_argument("--modeles", nargs="+", required=True, help="identifiants de modeles de decision (ci/... : cheaperinference)")
    p.add_argument("--limite", type=int, default=0, help="ne lire que les N premieres fiches (essai de format)")
    p.add_argument("--max-cost", type=float, default=0.0, help="plafond total de ce run ; 0 = plan, aucun appel")
    args = p.parse_args()
    racine = Path(args.racine)
    dossier, sortie = racine / RA.DOSSIER, racine / SORTIE
    donnees = json.loads((dossier / "donnees.json").read_text(encoding="utf-8"))
    instantane = sortie / "reponses.json"   # reponses du premier relecteur, figees pour l'essai
    saisies = json.loads(instantane.read_text(encoding="utf-8")) if instantane.exists() else RA.lire_reponses(dossier)
    # Une fiche relue avant la v8 et pas completee n'a pas les questions nouvelles : ecartee.
    premiers = {i: humain(x["reponses"]) for i, x in saisies.items() if (x.get("reponses") or {}).get("a_particuliers")}
    fiches = [f for f in donnees["fiches"] if f["id"] in premiers]
    if args.limite:
        fiches = fiches[:args.limite]
    items = {f["id"]: item(donnees, f) for f in fiches}
    methode = E.methode_decision(un_appel=True)
    methode.ETAPE = "essai_q2_relecture"
    cache_path = sortie / "cache.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    a_lire = {m: [it for it in items.values() if methode.cle(m, it) not in cache] for m in args.modeles}
    estimation = sum(len(v) * COUT.get(m, .002) for m, v in a_lire.items())
    print(f"{len(fiches)} fiches relues et completes.")
    for m, v in a_lire.items():
        print(f"  {m} : {len(items) - len(v)} en cache, {len(v)} a lire.")
    print(f"Estimation prudente : {estimation:.2f} $ (plafond {args.max_cost} $).")
    couts_path = sortie / "couts.json"
    couts = json.loads(couts_path.read_text(encoding="utf-8")) if couts_path.exists() else {}
    if any(a_lire.values()) and args.max_cost <= 0:
        print("Aucun appel (--max-cost pour lancer).")
    elif any(a_lire.values()):
        import comparer_modeles_2027 as CM
        import pipeline_scoring_2027 as ps
        from llm_logging_2027 import LLMJournal
        ps.load_env_file(racine / ".env")
        manque = sorted({DX.variable_cle(m) for m, v in a_lire.items() if v and not os.getenv(DX.variable_cle(m), "").strip()})
        if manque:
            raise SystemExit(f"{', '.join(manque)} manque ; aucun appel lance.")
        sortie.mkdir(parents=True, exist_ok=True)

        def ecrire(tmp: dict[str, Any]) -> None:
            cache.update(tmp)
            temporaire = cache_path.with_suffix(".tmp")
            temporaire.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
            temporaire.replace(cache_path)

        reste, stamp = args.max_cost, datetime.now().strftime("%Y%m%d_%H%M%S")
        for m, v in a_lire.items():
            if not v or reste <= 0:
                continue
            cle_api = os.getenv(DX.variable_cle(m), "").strip()
            journal = LLMJournal(racine / "logs" / f"llm_essai_v8_{stamp}_{m.split('/')[-1]}.jsonl", secrets=(cle_api,))
            try:
                stats = DX.lire_direct(v, m, cle_api, journal, reste, ecrire, cout_estime=COUT.get(m, .002),
                                       methode=methode, appel=E.appel_patient())
            finally:
                journal.close()
            u = CM.usage(journal.path)
            reste -= u.get("cout", 0.0)
            prec = couts.get(m, {})
            couts[m] = {k: round(prec.get(k, 0) + x, 6) for k, x in
                        {**u, "lues": stats["lues"], "echecs": stats["echecs"]}.items()}
            couts_path.write_text(json.dumps(couts, indent=1), encoding="utf-8")
            print(f"  {m} : {stats['lues']} lues, {stats['echecs']} echecs, cout reel {u.get('cout', 0):.4f} $")
    lectures = {m: {i: cache[k] for i, it in items.items() if (k := methode.cle(m, it)) in cache} for m in args.modeles}
    lectures = {m: x for m, x in lectures.items() if x}
    if not lectures:
        return 0
    uids = json.loads((racine / RA.DOSSIER_DOUBLE / "site.json").read_text(encoding="utf-8"))["uids"]
    doubles = sortie / "volontaires" if (sortie / "volontaires").is_dir() else racine / RA.DOSSIER_DOUBLE / "lectures"
    b = bilan(fiches, premiers, volontaires(doubles, uids), lectures)
    md = markdown(b, list(lectures), {m: c for m, c in couts.items() if m in lectures})
    sortie.mkdir(parents=True, exist_ok=True)
    (sortie / "bilan.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
