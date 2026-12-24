"""Essai de l'arbitre (spec q2 v8, « l'arbitre, famille par famille ») : Terra (production) contre d'autres arbitres, sur les
desaccords des deux lecteurs de production, jugees sur la relecture humaine.

Les lectures sont celles de l'essai des modeles de decision du 20 decembre (`runs/essai_q2_v8_relecture/cache.json`, 108 fiches,
48 questions v8) : drex-max-v2 et pplx-decider-v1.2. Les litiges sont ceux que la production enverrait a l'arbitre
(`arbitrage_q2_2027.litiges`). Chaque arbitre recoit les memes litiges, par lots de `TAILLE_LOT` mesures. On compare, question
par question, les reponses du lecteur 1, du lecteur 2 et de chaque arbitre au premier relecteur, puis aux seules reponses ou
les humains sont d'accord. Rien n'est applique a la base. Plan sans `--max-cost` : aucun appel.

    python essai_arbitre_2027.py --racine <dossier> [--arbitres openai/gpt-6.1-terra google/gemini-4-hydrogen] [--max-cost X]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import arbitrage_q2_2027 as ARB
import contexte_2027 as CX
import decisions_2027 as DX
import essai_q2_2027 as E
import essai_q2_relecture_2027 as RL
import relecture_aleatoire_q2_2027 as RA
import types

LECTEURS = ("ci/drex-max-v2", "ci/pplx-decider-v1.2")
ARBITRES = ("openai/gpt-6.1-terra", "google/gemini-4-hydrogen")
EFFORT = "low"
TAILLE_LOT = 10
# Cout estime par mesure arbitree, en direct (le batch coute la moitie ; seul le nom du modele change). Hydrogen, 1,5 / 7,5 $ par
# million de jetons : un raisonnement plus long peut l'alourdir ; le cout reel du journal prime.
COUTS = {"openai/gpt-6.1-terra": .0036, "google/gemini-4-hydrogen": .0060, "meta/muse-ember-1.1": .0005,
         # 2 / 10 $ par million de jetons (OpenRouter, direct), le double de Terra : meme nombre de jetons que Terra (0,0024 $ reel) = 0,0048
         "openai/gpt-6.2-sol": .0048}
COUT_INCONNU = .006
SORTIE = RL.SORTIE


def methode() -> types.SimpleNamespace:
    return types.SimpleNamespace(requete=ARB.requete, lire=ARB.lire, cle=ARB.cle, ETAPE="essai_arbitre")


def litiges_par_fiche(donnees: dict[str, Any], fiches: list[dict[str, Any]], lectures: dict[str, dict[str, dict[str, Any]]]):
    """id de fiche -> item d'arbitrage (avec ses litiges), pour les fiches lues par les deux lecteurs et en desaccord."""
    out = {}
    for f in fiches:
        l1, l2 = (lectures[m].get(f["id"]) for m in LECTEURS)
        if not (l1 and l2):
            continue
        lits = ARB.litiges(l1, l2, f["uid"])
        if lits:
            out[f["id"]] = ARB.item(RL.item(donnees, f), lits)
    return out


def comparer(items: dict[str, dict[str, Any]], lectures: dict[str, dict[str, dict[str, Any]]], arbitrages: dict[str, dict[str, Any]],
             premiers: dict[str, dict[str, Any]], accords: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Par reference (premier relecteur, humains d'accord) et par famille : justes de chaque source sur les questions en
    litige. `arbitrages` : arbitre -> id de fiche -> arbitrage. Seules les fiches arbitrees par tous les arbitres comptent."""
    ids = [i for i in items if all(i in a for a in arbitrages.values())]
    justes: dict[str, dict[str, dict[str, Counter]]] = {"premier relecteur": defaultdict(lambda: defaultdict(Counter)),
                                                       "humains d'accord": defaultdict(lambda: defaultdict(Counter))}
    choix: dict[str, Counter] = {n: Counter() for n in arbitrages}
    for i in ids:
        r1, r2 = (E.reponses(lectures[m][i]) for m in LECTEURS)
        for lit in items[i]["litiges"]:
            for n, a in arbitrages.items():
                x = a[i]["litiges"][lit["litige"]]
                v = tuple(x["reponses"][k] for k in lit["questions"])
                choix[n]["lecteur1" if v == tuple(r1.get(k) for k in lit["questions"]) else
                         "lecteur2" if v == tuple(r2.get(k) for k in lit["questions"]) else "autre"] += 1
            for k in lit["questions"]:
                for ref, h in (("premier relecteur", premiers.get(i, {})), ("humains d'accord", accords.get(i, {}))):
                    if k not in h:
                        continue
                    fam = RL.famille(k, h[k])
                    lus = {"lecteur 1": r1.get(k), "lecteur 2": r2.get(k),
                           **{n: a[i]["litiges"][lit["litige"]]["reponses"][k] for n, a in arbitrages.items()}}
                    for fa in (fam, "tout"):
                        for n, v in lus.items():
                            c = justes[ref][fa][n]
                            c["n"] += 1
                            c["justes"] += RA.egales(k, v, h[k])
    return {"fiches": len(ids), "justes": justes, "choix": choix}


def markdown(res: dict[str, Any], noms: list[str], couts: dict[str, float], nb_litiges: int, nb_fiches: int) -> str:
    md = ["# Essai de l'arbitre : Terra contre d'autres arbitres", "",
          f"{nb_fiches} fiches avec au moins un litige, {nb_litiges} litiges envoyés à l'arbitre ; {res['fiches']} arbitrées par tous. "
          "Lectures de l'essai du 20 décembre (drex-max-v2, pplx-decider-v1.2). Rien n'est appliqué.", ""]
    if couts:
        md += ["Coût réel : " + ", ".join(f"{n} {c:.4f} $" for n, c in couts.items()) + ".", ""]
    sources = ["lecteur 1", "lecteur 2", *noms]
    for ref, familles in res["justes"].items():
        md += [f"## Réponses justes sur les questions en litige, référence : {ref}", "",
               "| Famille | n | " + " | ".join(sources) + " |", "|---|---|" + "---|" * len(sources)]
        for fam, d in familles.items():
            n = max(c["n"] for c in d.values())
            md.append(f"| {fam} | {n} | " + " | ".join(f"{d[s]['justes']}/{d[s]['n']}" for s in sources) + " |")
        md.append("")
    md += ["## Ce que chaque arbitre choisit", "", "| Arbitre | lecteur 1 | lecteur 2 | autre |", "|---|---|---|---|"]
    md += [f"| {n} | {c['lecteur1']} | {c['lecteur2']} | {c['autre']} |" for n, c in res["choix"].items()]
    return "\n".join(md) + "\n"


def executer(racine: Path, arbitres: tuple[str, ...], max_cost: float = 0.0, appel=None) -> dict[str, Any]:
    dossier, sortie = racine / RA.DOSSIER, racine / SORTIE
    donnees = json.loads((dossier / "donnees.json").read_text(encoding="utf-8"))
    saisies = json.loads((sortie / "reponses.json").read_text(encoding="utf-8"))
    premiers = {i: RL.humain(x["reponses"]) for i, x in saisies.items() if (x.get("reponses") or {}).get("a_particuliers")}
    fiches = [f for f in donnees["fiches"] if f["id"] in premiers]
    items_fiche = {f["id"]: RL.item(donnees, f) for f in fiches}
    cache = json.loads((sortie / "cache.json").read_text(encoding="utf-8"))
    lecteur = E.methode_decision(un_appel=True)
    lecteur.ETAPE = "essai_q2_relecture"
    lectures = {m: {i: cache[k] for i, it in items_fiche.items() if (k := lecteur.cle(m, it)) in cache} for m in LECTEURS}
    items = litiges_par_fiche(donnees, fiches, lectures)
    nb_litiges = sum(len(it["litiges"]) for it in items.values())
    arb_cache_path = sortie / "cache_arbitre.json"
    arb_cache: dict[str, Any] = json.loads(arb_cache_path.read_text(encoding="utf-8")) if arb_cache_path.exists() else {}
    m = methode()
    a_faire = {n: [it for it in items.values() if m.cle(n, it, EFFORT) not in arb_cache] for n in arbitres}
    cout = lambda n: COUTS.get(n, COUT_INCONNU)   # noqa: E731
    estimation = sum(len(v) * cout(n) for n, v in a_faire.items())
    familles = Counter(lit["litige"] for it in items.values() for lit in it["litiges"])
    print(f"{len(fiches)} fiches relues ; {len(items)} avec un desaccord, {nb_litiges} litiges : "
          + ", ".join(f"{k} {n}" for k, n in familles.most_common()) + ".")
    for n, v in a_faire.items():
        print(f"  {n} : {len(items) - len(v)} en cache, {len(v)} mesures a arbitrer, {len(v) * cout(n):.3f} $ environ.")
    print(f"Estimation : {estimation:.3f} $ (plafond {max_cost} $).")

    def ecrire(_: Any) -> None:
        tmp = arb_cache_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(arb_cache, ensure_ascii=False), encoding="utf-8")
        tmp.replace(arb_cache_path)

    couts: dict[str, float] = {}
    if max_cost <= 0:
        print("Aucun appel (--max-cost pour lancer) ; rapport sur les arbitrages deja en cache.")
    elif any(a_faire.values()):
        import comparer_modeles_2027 as CM
        import pipeline_scoring_2027 as ps
        from llm_logging_2027 import LLMJournal
        ps.load_env_file(racine / ".env")
        reste = max_cost
        for n, v in a_faire.items():
            if not v or reste <= 0:
                continue
            cle_api = os.getenv(DX.variable_cle(n), "").strip() if appel is None else "essai"
            if not cle_api:
                raise SystemExit(f"{DX.variable_cle(n)} manque ; aucun appel pour {n}.")
            journal = None if appel else LLMJournal(secrets=(cle_api,))
            try:
                stats = CX.relire_direct([v[i:i + TAILLE_LOT] for i in range(0, len(v), TAILLE_LOT)], n, EFFORT, cle_api, journal,
                                         arb_cache, reste, ecrire=ecrire, appel=appel, cout_estime=cout(n), methode=m)
            finally:
                if journal is not None:
                    journal.close()
            if journal is not None:
                depense = CM.usage(journal.path).get("cout", 0.0)
                reste -= depense
                couts[n] = depense
                print(f"  {n} : {stats}, cout reel {depense:.4f} $")
    arbitrages = {n: {i: arb_cache[k] for i, it in items.items() if (k := m.cle(n, it, EFFORT)) in arb_cache} for n in arbitres}
    arbitrages = {n: a for n, a in arbitrages.items() if a}
    if arbitrages:
        uids = json.loads((racine / RA.DOSSIER_DOUBLE / "site.json").read_text(encoding="utf-8"))["uids"]
        doubles = sortie / "volontaires" if (sortie / "volontaires").is_dir() else racine / RA.DOSSIER_DOUBLE / "lectures"
        autres = RL.volontaires(doubles, uids)
        par_uid = {f["id"]: f["uid"] for f in fiches}
        accords = {i: RL.consensus(h, autres.get(par_uid[i]) or [])[0] for i, h in premiers.items()}
        res = comparer(items, lectures, arbitrages, premiers, accords)
        (sortie / "bilan_arbitre.md").write_text(markdown(res, list(arbitrages), couts, nb_litiges, len(items)), encoding="utf-8")
        print(f"Rapport : {sortie / 'bilan_arbitre.md'}")
    return {"fiches": len(items), "litiges": nb_litiges, "estimation": estimation}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--racine", default=".")
    p.add_argument("--arbitres", nargs="+", default=list(ARBITRES), help="modeles OpenRouter (Terra et Hydrogen par defaut)")
    p.add_argument("--max-cost", type=float, default=0.0, help="plafond total de ce run ; 0 = plan, aucun appel")
    args = p.parse_args()
    executer(Path(args.racine), tuple(args.arbitres), args.max_cost)
    return 0


if __name__ == "__main__":
    sys.exit(main())
