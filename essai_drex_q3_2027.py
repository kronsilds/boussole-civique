#!/usr/bin/env python3
"""PPLX + Drex contre PPLX + Jev, meme arbitre (Muse), grille q3 inchangee, sur des fiches qui ont deja une reponse humaine. Rien n'est
applique a la base, a l'export ni au registre : tout reste dans `runs/essai_drex_q3_2027/`. Note : docs/notes/definitions_apres_q3_2027.md.

    python essai_drex_q3_2027.py plan    --racine .                  # gratuit
    python essai_drex_q3_2027.py simuler --racine .                  # gratuit : vrais textes, reponses inventees, aucun reseau
    python essai_drex_q3_2027.py lancer  --racine . --max-cost X     # PAYANT, plafond commun a tous les lancements
    python essai_drex_q3_2027.py mesurer --racine .                  # gratuit

Deja paye et relu tel quel : les lectures de PPLX (registre) et les reponses finales de PPLX + Jev (base). Paye ici : Drex, trois appels par
fiche, puis Muse sur les desaccords. La destination de l'argent n'est pas posee : elle ne touche ni l'ouverture ni le sens lus ici.

Regle, fixee avant le premier appel. Note d'un trio : moyenne de l'ouverture des axes, VP / (VP + FP + FN), et des sens justes.
1. Sur le tirage au hasard, un trio l'emporte avec au moins 3 points de plus, sans erreur de sens oppose en plus, si l'ensemble des fiches
   ne donne pas l'avantage a l'autre.
2. Sinon, egalite : le trio actuel (PPLX + Jev) reste."""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import tempfile
import types
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any

SORTIE, PHASE, PLAFOND = Path("runs") / "essai_drex_q3_2027", "drex_q3", .40   # accord d'Olivier du 2026-12-29
AXES = {"a_eco": ("eco_depense", "eco_marche", "eco_transfert"), "a_soc": ("soc_autorite", "soc_libertes"), "a_sov": ("sov_niveau",), "a_immigration": ("ouv_sens",),
        "a_droits": ("droits_statut",), "a_ecolo": ("env_sens",), "a_institutions": ("inst_objet", "inst_direct", "inst_controle"), "a_alliances": ("int_alliances",), "a_defense": ("def_effort",)}


def ouvert(r: dict[str, Any], axe: str) -> bool:
    return any(r.get(k) is not None for k in AXES[axe])


def juger(r: dict[str, Any] | None, attendu: dict[str, Any]) -> Counter:
    """Comptes d'une fiche. `attendu` : condition -> booleen, question de sens -> liste de reponses justes. Une fiche illisible est fausse."""
    import questionnaire_q2_2027 as Q2
    c, r = Counter(), r or {}
    for k, voulu in attendu.items():
        if k in AXES:
            o = ouvert(r, k)
            c["vp" if o and voulu else "fp" if o else "fn" if voulu else "vn"] += 1
        else:
            c["sens"] += 1
            v = r.get(k)
            c["sens_justes"] += v in voulu
            if v is not None and all(x is not None and Q2.sens(k, v) * Q2.sens(k, x) < 0 for x in voulu):
                c["opposes"] += 1
    return c


def note(c: Counter) -> dict[str, float | None]:
    n = c["vp"] + c["fp"] + c["fn"]
    o, s = c["vp"] / n if n else None, c["sens_justes"] / c["sens"] if c["sens"] else None
    return {"ouverture": o, "sens": s, "note": (o + s) / 2 if o is not None and s is not None else o if s is None else s}


def ecart(paires: list[tuple[Counter, Counter]], tirages: int = 2000) -> dict[str, Any]:
    """Drex moins Jev, en points, avec l'intervalle a 95 % (reechantillonnage des fiches)."""
    def d(ps: list[tuple[Counter, Counter]]) -> float | None:
        a, b = (note(sum((p[i] for p in ps), Counter()))["note"] for i in (0, 1))
        return None if a is None or b is None else 100 * (a - b)
    rnd = random.Random(20261229)
    xs = sorted(x for x in (d(rnd.choices(paires, k=len(paires))) for _ in range(tirages)) if x is not None)
    v = d(paires)
    return {"ecart": None if v is None else round(v, 1), "intervalle": [round(xs[int(.025 * len(xs))], 1), round(xs[int(.975 * len(xs))], 1)] if xs else None}


def attendus(racine: Path, mesures: dict[str, dict[str, Any]]) -> tuple[dict[str, dict[str, dict[str, Any]]], Counter]:
    """Source -> uid -> attendu. Une mesure reformulee depuis la relecture est gardee (choix fait avant tout appel)."""
    import base_2027 as B
    import essai_q3_2027 as EQ
    import questionnaire_q2_2027 as Q2
    import relecture_aleatoire_q2_2027 as RA
    ecartees: Counter = Counter()
    sens = {k for ks in AXES.values() for k in ks if k in Q2.QUESTIONS_SENS}
    out: dict[str, dict[str, dict[str, Any]]] = {"hasard": {}, "societe": {}, "etalons": {}}
    d = racine / "runs" / "relecture_q2_2027" / "aleatoire"
    donnees, saisies = B.lire_json(d / "donnees.json"), {}
    for f in (racine / "runs" / "relecture_q2_2027").rglob("reponses/*.json"):
        x = B.lire_json(f)
        if str(x.get("fiche")).startswith("aleatoire:") and x.get("reponses") and x.get("date", "") >= (saisies.get(x["fiche"]) or {}).get("date", ""):
            saisies[x["fiche"]] = x
    for f in donnees["fiches"]:
        u, x, m = f["uid"], saisies.get(f["id"]), mesures.get(f["uid"])
        if not x or not m or m["statut"] != "active":
            ecartees["hasard, absente ou inactive"] += 1
            continue
        if m["versions"][-1]["title"] != donnees["mesures"][u]["titre"]:
            ecartees["(gardées) hasard, reformulées depuis la relecture"] += 1   # meme mesure, resume refait ; les deux trios lisent le meme texte
        h = RA.humain(x["reponses"])
        out["hasard"][u] = {k: v if k in AXES else [v] for k, v in h.items() if k in AXES or k in sens}
    import controle_societe_2027 as CS
    d = racine / "runs" / "controle_societe_2027"
    rep = CS.lire_reponses((d / "reponses_olivier_2026-12-29.txt").read_text(encoding="utf-8"))
    for i, x in enumerate(B.lire_json(d / "cle.json"), 1):
        if rep[i][0] != "?":
            out["societe"][x["uid"]] = {"a_soc": rep[i][0] == "o"}
    for u, x in EQ.etalons().items():
        att = {k: v for k, v in x["attendu"].items() if k in AXES or k in sens}
        if u in EQ.PERIMES or u not in mesures or not att:
            ecartees["étalon périmé, absent ou sans axe"] += 1
            continue
        out["etalons"][u] = att
    return out, ecartees


def preparer(racine: Path) -> dict[str, Any]:
    import modeles_2027
    modeles_2027.charger_env(racine)   # avant lecture_q2_2027
    import appels_2027 as AP
    import base_2027 as B
    import boussole_2027 as BO
    import essai_modeles_q2_v8_2027 as EM
    import lecture_q2_2027 as L
    import renotation_q2_2027 as RQ
    c = BO.chemins(types.SimpleNamespace(racine=str(racine)))
    base = B.lire_json(c["base"])
    mesures = {m["uid"]: m for m in base["mesures"]}
    att, ecartees = attendus(racine, mesures)
    uids = sorted({u for d in att.values() for u in d if (mesures[u].get("annotation") or {}).get("methode") == L.METHODE}, key=EM.neutre)
    items = RQ.items_envoyes(c, base, B.lire_json(c["decisions"], []), [mesures[u] for u in uids])
    passe = RQ.Passe(RQ.grille(), [], AP.Registre(c["appels"]), AP.lire_contrats(c["contrats"]))
    assert L.LECTEUR1 == "ci/pplx-decider-v1.2"
    recues, fiches, pplx = passe.R.recues(), [], {}
    for u, it in zip(uids, items, strict=True):
        lu = passe._lecture(L.LECTEUR1, it, recues)
        if lu is None:
            ecartees["PPLX non retrouvé"] += 1
            continue
        f = {"id": EM.neutre(u), "uid": u, "item": it}
        fiches.append(f)
        pplx[f["id"]] = lu
    return {"attendus": att, "ecartees": ecartees, "fiches": fiches, "pplx": pplx, "jev": {f["id"]: mesures[f["uid"]]["annotation"]["reponses"] for f in fiches}}


def derouler(b: Any, p: dict[str, Any]) -> dict[str, Any] | None:
    """id -> reponses de Drex + PPLX arbitrees par Muse. None : il manque des appels."""
    import arbitrage_q2_2027 as ARB
    import decisions_2027 as DX
    import essai_modeles_q2_v8_2027 as EM
    import essai_q2_2027 as E
    import lecture_q2_2027 as L
    import referentiel_banc_2027 as RB
    import referentiel_prix_2027 as PX

    def lire(f: dict[str, Any]) -> Any:
        xs = [b.demander("drex", "lecture", url, envoi, [f["id"]]) for url, envoi in RB.requetes("drex", f)[:-1]]
        if not all(xs):
            return None
        try:
            return E.lire_decision({"answers": {k: v for x in xs for k, v in DX._answers(DX.reponse_ci(x["reponse"])).items()}})
        except (ValueError, KeyError, TypeError):
            return False   # illisible
    premier = lire(p["fiches"][0])
    if premier is False and b.ctx is not None:
        raise SystemExit("Drex : première fiche illisible, arrêt.")
    with ThreadPoolExecutor(max_workers=RB.PARALLELES) as pool:
        lus = dict(zip([f["id"] for f in p["fiches"]], [premier, *pool.map(lire, p["fiches"][1:])]))
    if any(x is None for x in lus.values()):
        return None
    lits = {f["id"]: ARB.litiges(lus[f["id"]], p["pplx"][f["id"]], f["uid"]) for f in p["fiches"] if lus[f["id"]]}
    items = [ARB.item(RB.anonyme(f), lits[f["id"]]) for f in p["fiches"] if lits.get(f["id"])]
    rendus, _ = RB._par_lots(b, "muse", "arbitrage", items, PX.TAILLE_LOT, ARB.requete, ARB.lire)
    if rendus.get("incomplet"):
        return None
    out = {}
    for f in p["fiches"]:
        i = f["id"]
        r = L.combiner(lus[i], p["pplx"][i], lits[i] or None, rendus.get(EM.neutre(f["uid"]))) if lus[i] else None
        out[i] = r and {**r["reponses"], "_un_lecteur": r.get("axes_un_lecteur") or []}
    return {"reponses": out, "litiges": len(items), "illisibles": sum(r is None for r in out.values())}


def main(argv: list[str] | None = None) -> int:
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("plan", "simuler", "lancer", "mesurer"))
    ap.add_argument("--racine", required=True, type=Path)
    ap.add_argument("--max-cost", type=float, default=0.0)
    a = ap.parse_args(argv)
    racine = a.racine.resolve()
    p = preparer(racine)
    import essai_modeles_q2_v8_2027 as EM
    import essai_q2_2027 as E
    import referentiel_banc_2027 as RB
    if a.action == "plan":
        x = [RB.requetes("drex", f)[:-1] for f in p["fiches"]]
        print(json.dumps({"fiches": len(p["fiches"]), "par_source": {k: len(v) for k, v in p["attendus"].items()}, "ecartees": p["ecartees"], "appels_drex": sum(map(len, x)),
                          "drex_attendu": round(sum(RB.cout_lecteur("drex", e, "attendu") for r in x for _, e in r), 3), "drex_haut": round(sum(RB.cout_lecteur("drex", e, "haut") for r in x for _, e in r), 3),
                          "prix_du_jour": RB.prix_du_jour() or "inchangés"}, ensure_ascii=False, indent=1))
        return 0
    if a.action == "simuler":
        import referentiel_simulation_2027 as S
        with tempfile.TemporaryDirectory() as t:
            d, reseau = Path(t), S.Reseau(panne=(7,))
            derouler(RB.Banc(d, S.contexte(d, PHASE, PLAFOND, reseau)), p)
            x = derouler(RB.Banc(d, S.contexte(d, PHASE, PLAFOND, reseau)), p)
            print(f"Simulation : complète {x is not None}, relue à l'identique {derouler(RB.Banc(d), p) == x}, {reseau.n} envois, doubles {sum(v > 1 for v in reseau.envois.values())}, "
                  f"{EM.Depenses(d / 'depenses.jsonl').total(PHASE):.4f} $ inventés, {x and x['litiges']} litiges.")
        return 0
    d = racine / SORTIE
    if a.action == "lancer":
        if not 0 < a.max_cost <= PLAFOND:
            raise SystemExit(f"Aucun appel : --max-cost attendu, au plus {PLAFOND:.2f} $.")
        if chers := RB.prix_du_jour():
            raise SystemExit("Aucun appel, prix à revoir : " + " ; ".join(chers))
        import decisions_2027 as DX
        from llm_logging_2027 import LLMJournal
        cles = {v: os.getenv(v, "").strip() for v in {DX.variable_cle(m) for m in (RB.LECTEURS["drex"], RB.ARBITRES["muse"])}}
        if absentes := [v for v, c in cles.items() if not c]:
            raise SystemExit(f"Aucun appel : {', '.join(absentes)} manque.")
        ctx = {"main_mise": RB.seul_a_lancer(d), "depenses": EM.Depenses(d / "depenses.jsonl"), "phase": PHASE, "plafond": a.max_cost, "cles": cles,
               "journal": LLMJournal(d / "journaux" / f"{datetime.now():%Y%m%d_%H%M%S}.jsonl", secrets=tuple(cles.values())), "reseau": lambda m: E.appel_patient(E.PAUSE.get(m, 0.0))}
        b = RB.Banc(d, ctx)
        x = derouler(b, p)
        print("Incomplet : relancer reprend sans repayer." if x is None else f"Complet, {x['litiges']} fiches arbitrées.")
        return RB.rendre_compte(b, PHASE, a.max_cost)
    x = derouler(RB.Banc(d), p)
    if x is None:
        raise SystemExit("Il manque des réponses : reprendre `lancer`. Aucune mesure partielle.")
    par = {f["uid"]: (x["reponses"][f["id"]], p["jev"][f["id"]]) for f in p["fiches"]}
    out: dict[str, Any] = {"litiges": x["litiges"], "illisibles": x["illisibles"], "ecartees": p["ecartees"], "sources": {}}
    jug = {s: {u: tuple(juger(r, att) for r in par[u]) for u, att in v.items() if u in par} for s, v in p["attendus"].items()}
    tous = {(s, u): c for s, v in jug.items() for u, c in v.items()}
    for s, ps in {**{k: list(v.values()) for k, v in jug.items()}, "ensemble": list(tous.values())}.items():
        t = [sum((q[i] for q in ps), Counter()) for i in (0, 1)]
        out["sources"][s] = {"fiches": len(ps), "drex": {**note(t[0]), **t[0]}, "jev": {**note(t[1]), **t[1]}, "drex_moins_jev": ecart(ps)}
    out["par_axe"] = {axe: [dict(sum((juger(par[u][i], {axe: v[axe]}) for d_ in p["attendus"].values() for u, v in d_.items() if u in par and axe in v), Counter())) for i in (0, 1)] for axe in AXES}
    h, e = out["sources"]["hasard"], out["sources"]["ensemble"]
    g, ge = h["drex_moins_jev"]["ecart"], e["drex_moins_jev"]["ecart"]
    plus = h["drex"].get("opposes", 0) - h["jev"].get("opposes", 0)
    out["decision"] = "drex" if g >= 3 and plus <= 0 and ge >= 0 else "jev" if g <= -3 and plus >= 0 and ge <= 0 else "egalite : le trio actuel reste"
    (d / "bilan.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
