#!/usr/bin/env python3
"""Trois duos de lecteurs (PPLX + Jev, en service ; PPLX + Drex ; Drex + Jev), meme arbitre (Muse), grille q3 inchangee, sur des fiches qui ont deja une reponse humaine. Rien n'est
applique a la base, a l'export ni au registre : tout reste dans `runs/essai_drex_q3_2027/`. Note : docs/notes/definitions_apres_q3_2027.md.

    python essai_drex_q3_2027.py plan    --racine .                  # gratuit
    python essai_drex_q3_2027.py simuler --racine .                  # gratuit : vrais textes, reponses inventees, aucun reseau
    python essai_drex_q3_2027.py lancer  --racine . --max-cost X     # PAYANT, plafond commun a tous les lancements
    python essai_drex_q3_2027.py mesurer --racine .                  # gratuit
    python essai_drex_q3_2027.py page    --racine .                  # gratuit : cas contradictoires du tirage neuf, a juger a l'aveugle
    python essai_drex_q3_2027.py bilan   --racine . --reponses TEXTE # gratuit
    (plan, simuler, lancer) --tirage                                 # les memes, sur 220 propositions neuves tirees au hasard

Tirage neuf : quand les deux trios donnent la meme position, une reponse humaine ne peut pas les departager. Ne juger que leurs
contradictions suffit donc a mesurer leur ecart sur tout le tirage. Position lue : le signe de chaque axe, regle « deux lecteurs »
de l'axe Societe comprise. Drex + Jev a ete ajoute a la demande d'Olivier, avant tout jugement d'un cas neuf : la page porte sur tout cas
ou les trois ne sont pas d'accord. Decision, fixee avant les reponses : un challenger remplace le trio en service si le test des signes,
sur les cas ou un seul des deux a raison, donne p < 0,025 (deux comparaisons). Sinon, le trio en service reste.

Deja paye et relu tel quel : les lectures de PPLX (registre) et les reponses finales de PPLX + Jev (base). Paye ici : Drex, trois appels par
fiche, puis Muse sur les desaccords. Destination de l'argent : elle ne touche pas la comparaison sur les fiches deja jugees (reponses brutes),
mais elle change la position en economie. Sur le tirage neuf, la meme reponse vaut donc pour les trois duos : celle de la base, sinon celle
de Drex (`destinations`). Oubliee dans la premiere page de 51 cas, retiree avant toute reponse.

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


TIRAGE, GRAINE, CAS_MAX = 220, 20261230, 60


def tirer(racine: Path, export: dict[str, Any], deja: set[str]) -> list[str]:
    """Propositions publiees, au hasard, hors de tout ce qui a deja servi. Le tirage ne se refait pas."""
    import re
    f = racine / SORTIE / "tirage.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))["uids"]
    exclus = deja | set(re.findall(r"m-[\w-]+-\d{4}", (racine / SORTIE / "exclus.txt").read_text(encoding="utf-8")))
    uids = random.Random(GRAINE).sample(sorted(r["id"] for r in export["proposals"] if not r.get("ro") and r.get("badge") != "en_revision" and r["id"] not in exclus), TIRAGE)
    f.write_text(json.dumps({"graine": GRAINE, "exclus": len(exclus), "uids": uids}, indent=1), encoding="utf-8")
    return uids


def preparer(racine: Path, tirage: bool = False) -> dict[str, Any]:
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
    if tirage:
        neufs = tirer(racine, B.lire_json(c["export"]), {u for d in att.values() for u in d})
        att, ecartees = {"tirage": {u: {} for u in neufs}}, Counter()
    uids = sorted({u for d in att.values() for u in d if (mesures[u].get("annotation") or {}).get("methode") == L.METHODE}, key=EM.neutre)
    items = RQ.items_envoyes(c, base, B.lire_json(c["decisions"], []), [mesures[u] for u in uids])
    passe = RQ.Passe(RQ.grille(), [], AP.Registre(c["appels"]), AP.lire_contrats(c["contrats"]))
    assert (L.LECTEUR1, L.LECTEUR2) == ("ci/pplx-decider-v1.2", "ci/jev-1.16.0")
    recues, fiches, pplx, jevl = passe.R.recues(), [], {}, {}
    for u, it in zip(uids, items, strict=True):
        lu, lj = passe._lecture(L.LECTEUR1, it, recues), passe._lecture(L.LECTEUR2, it, recues)
        if lu is None or lj is None:
            ecartees["lecture non retrouvée"] += 1
            continue
        f = {"id": EM.neutre(u), "uid": u, "item": it}
        fiches.append(f)
        pplx[f["id"]], jevl[f["id"]] = lu, lj
    return {"attendus": att, "ecartees": ecartees, "fiches": fiches, "pplx": pplx, "jev_lu": jevl, "jev": {f["id"]: mesures[f["uid"]]["annotation"]["reponses"] for f in fiches},
            "jev_seul": {f["id"]: mesures[f["uid"]]["annotation"].get("axes_un_lecteur") or [] for f in fiches}, "mesures": {f["uid"]: mesures[f["uid"]] for f in fiches}, "noms": base.get("candidates") or []}


def derouler(b: Any, p: dict[str, Any]) -> dict[str, Any] | None:
    """Reponses des deux duos avec Drex, arbitrees par Muse. None : il manque des appels."""
    x = duo(b, p, "pplx")
    y = duo(b, p, "jev_lu") if x else None
    out = x and y and {"drex+pplx": x, "drex+jev": y}
    return out if not out or "tirage" not in p["attendus"] or destinations(b, p, out) else None


def destinations(b: Any, p: dict[str, Any], x: dict[str, Any]) -> bool:
    """Pose `eco_destination` dans les reponses des duos avec Drex. False : il manque un appel."""
    import decisions_2027 as DX
    import destination_q2_2027 as DE
    import essai_destination_2027 as ED
    import referentiel_banc_2027 as RB
    complet = True
    for f in p["fiches"]:
        rs = [r for t in TRIOS[1:] if (r := x[t]["reponses"][f["id"]]) and r.get("eco_depense") in DE.CONCERNEES]
        if not rs:
            continue
        v = p["jev"][f["id"]].get(DE.K)
        if not v:
            url, envoi = RB.requetes("drex", f)[-1]
            rep = b.demander("drex", "destination", url, envoi, [f["id"]])
            if rep is None:
                complet = False
                continue
            v = ED.methode_lecteur(DE.question()).lire(DX.reponse_ci(rep["reponse"]))["value"]
        for r in rs:
            r[DE.K] = v
    return complet

def duo(b: Any, p: dict[str, Any], autre: str) -> dict[str, Any] | None:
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
    lits = {f["id"]: ARB.litiges(lus[f["id"]], p[autre][f["id"]], f["uid"]) for f in p["fiches"] if lus[f["id"]]}
    items = [ARB.item(RB.anonyme(f), lits[f["id"]]) for f in p["fiches"] if lits.get(f["id"])]
    rendus, _ = RB._par_lots(b, "muse", "arbitrage", items, PX.TAILLE_LOT, ARB.requete, ARB.lire)
    if rendus.get("incomplet"):
        return None
    out = {}
    for f in p["fiches"]:
        i = f["id"]
        r = L.combiner(lus[i], p[autre][i], lits[i] or None, rendus.get(EM.neutre(f["uid"]))) if lus[i] else None
        out[i] = r and {**r["reponses"], "_un_lecteur": r.get("axes_un_lecteur") or []}
    return {"reponses": out, "litiges": len(items), "illisibles": sum(r is None for r in out.values())}


def positions(r: dict[str, Any] | None, seul: list[str]) -> dict[str, int]:
    """Axe -> -1, 0 (pas de position) ou 1, calcule comme en production."""
    import questionnaire_q2_2027 as Q2
    if not r:
        return dict.fromkeys(Q2.AXES, 0)
    v, _ = Q2.calculer(Q2.reponses_retenues({"reponses": {k: x for k, x in r.items() if not k.startswith("_")}, "axes_un_lecteur": seul}, {}))
    return {a: 0 if not v.get(a) else 1 if v[a] > 0 else -1 for a in Q2.AXES}


TRIOS = ("pplx+jev", "drex+pplx", "drex+jev")   # le premier est en service


def contradictions(p: dict[str, Any], x: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for f in p["fiches"]:
        i = f["id"]
        pos = {TRIOS[0]: positions(p["jev"][i], p["jev_seul"][i])}
        pos.update({t: positions(x[t]["reponses"][i], (x[t]["reponses"][i] or {}).get("_un_lecteur") or []) for t in TRIOS[1:]})
        out += [{"uid": f["uid"], "axe": k, **{t: pos[t][k] for t in TRIOS}} for k in pos[TRIOS[0]] if len({pos[t][k] for t in TRIOS}) > 1]
    return out


def signes(pour: int, contre: int) -> float:
    """Test des signes, bilateral."""
    from math import comb
    n = pour + contre
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(pour, contre) + 1)) / 2 ** n) if n else 1.0


def regles() -> dict[str, list[list[str]]]:
    """Texte exact de la grille, par axe : [titre, texte]."""
    import questionnaire_q2_2027 as Q2
    cond = {"eco": ("a_eco",), "soc": ("a_soc",), "sov": ("a_sov",), "ouverture": ("a_immigration", "a_droits"), "ecolo": ("a_ecolo",), "inst": ("a_institutions",), "inter": ("a_alliances",), "defense": ("a_defense",)}
    qs = {"eco": ("eco_depense", "eco_marche", "eco_transfert"), "soc": ("soc_autorite", "soc_libertes"), "sov": ("sov_niveau",), "ouverture": ("ouv_sens", "droits_statut"), "ecolo": ("env_sens",),
          "inst": ("inst_controle",), "inter": ("int_alliances",), "defense": ("def_effort",)}
    out = {}
    for a in Q2.AXES:
        out[a] = [[Q2.CONDITIONS[c]["question"], f"Oui : {Q2.CONDITIONS[c]['oui']}\nNon : {Q2.CONDITIONS[c]['non']}"] for c in cond[a]]
        out[a] += [[Q2.QUESTIONS[q]["question"], "\n".join(t for t in Q2.QUESTIONS[q]["options"].values())] for q in qs[a]]
    out["eco"].append(["Où va l'argent ?", "Une hausse ou une baisse de dépense ne compte pas si l'argent va d'abord aux entreprises et aux filières, ou à la police, à la justice et à la défense. Les règles et le gain "
                       "de chaque groupe comptent toujours. La position est la somme des trois questions : le budget et les règles comptent chacun pour 0,5, le gain ou la perte pour 0,75."])
    out["soc"].append(["Discriminations", "Si la mesure protège d'abord contre une discrimination, la sanction ne compte pas comme plus d'autorité : seul l'effet sur les libertés compte."])
    return out


def page(racine: Path, p: dict[str, Any], reponses: dict[str, Any]) -> None:
    import masquage_2027 as MQ
    from commun_2027 import blind_names
    d, noms = racine / SORTIE, blind_names(p["noms"])
    if (d / "cle.json").exists():
        raise SystemExit("Page déjà faite : le tirage des cas ne se refait pas.")
    cas = contradictions(p, reponses)
    rnd = random.Random(GRAINE)
    pris = rnd.sample(cas, min(CAS_MAX, len(cas)))
    fiches = []
    for i, x in enumerate(pris, 1):
        m = p["mesures"][x["uid"]]
        v, item = m["versions"][-1], next(f["item"] for f in p["fiches"] if f["uid"] == x["uid"])
        cit = next((s.get("quote") for s in v.get("sources") or m["proposition"].get("sources") or [] if s.get("quote")), "")
        f = {"n": i, "a": x["axe"], **{k: MQ.masquer_texte(t or "", frozenset(noms)).replace("\ufffd", "·") for k, t in (("t", v["title"]), ("d", v["description"]), ("q", cit), ("p", item.get("passage") or ""))}}
        if MQ.fuites({k: f[k] for k in "tdqp"}, noms):
            raise SystemExit(f"Un nom reste visible dans le cas {i}.")
        fiches.append(f)
    (d / "cle.json").write_text(json.dumps({"contradictions": len(cas), "cas": pris}, indent=1), encoding="utf-8")
    html = (Path(__file__).parent / "web" / "controle_trios_2027.html").read_text(encoding="utf-8")
    (d / "controle_trios.html").write_text(html.replace("__REGLES__", json.dumps(regles(), ensure_ascii=False).replace("<", "\\u003c")).replace("__DATA__", json.dumps(fiches, ensure_ascii=False).replace("<", "\\u003c")), encoding="utf-8")
    print(json.dumps({"propositions": len(p["fiches"]), "contradictions": len(cas), "sur_propositions": len({x["uid"] for x in cas}), "cas": len(pris), "par_axe": Counter(x["axe"] for x in cas)}, ensure_ascii=False))


def bilan(cle: dict[str, Any], texte: str, fiches: int) -> dict[str, Any]:
    import re
    texte = re.split(r"^Commentaires\s*$", texte, maxsplit=1, flags=re.M)[0]
    rep = {int(n): r for n, r in re.findall(r"\b(\d+):([-+0?])", texte)}
    if manque := [i for i in range(1, len(cle["cas"]) + 1) if i not in rep]:
        return {"manque": manque}
    ok = {t: [] for t in TRIOS}
    for i, x in enumerate(cle["cas"], 1):
        v = {"-": -1, "0": 0, "+": 1}.get(rep[i])
        for t in TRIOS:
            ok[t].append(v is not None and x[t] == v)
    out: dict[str, Any] = {"cas": len(cle["cas"]), "incertains": sum(r == "?" for r in rep.values()), "justes": {t: sum(v) for t, v in ok.items()}, "contre_le_trio_en_service": {}}
    gagnants = []
    for t in TRIOS[1:]:
        pour, contre = sum(a and not b for a, b in zip(ok[t], ok[TRIOS[0]])), sum(b and not a for a, b in zip(ok[t], ok[TRIOS[0]]))
        out["contre_le_trio_en_service"][t] = {"mieux": pour, "moins_bien": contre, "p": round(signes(pour, contre), 3),
                                              "ecart_pour_100_propositions": round(100 * (pour - contre) / len(cle["cas"]) * cle["contradictions"] / fiches, 1)}
        if pour > contre and signes(pour, contre) < .025:
            gagnants.append((pour - contre, t))
    out["decision"] = max(gagnants)[1] if gagnants else f"{TRIOS[0]} reste"
    return out


def main(argv: list[str] | None = None) -> int:
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("plan", "simuler", "lancer", "mesurer", "page", "bilan"))
    ap.add_argument("--tirage", action="store_true")
    ap.add_argument("--reponses", type=Path)
    ap.add_argument("--racine", required=True, type=Path)
    ap.add_argument("--max-cost", type=float, default=0.0)
    a = ap.parse_args(argv)
    racine = a.racine.resolve()
    if a.action == "bilan":
        d = racine / SORTIE
        print(json.dumps(bilan(json.loads((d / "cle.json").read_text(encoding="utf-8")), a.reponses.read_text(encoding="utf-8"), TIRAGE), ensure_ascii=False, indent=1))
        return 0
    p = preparer(racine, a.tirage or a.action == "page")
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
                  f"{EM.Depenses(d / 'depenses.jsonl').total(PHASE):.4f} $ inventés, {x and {k: v['litiges'] for k, v in x.items()}} litiges.")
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
        print("Incomplet : relancer reprend sans repayer." if x is None else f"Complet, fiches arbitrées : { {k: v['litiges'] for k, v in x.items()} }.")
        return RB.rendre_compte(b, PHASE, a.max_cost)
    x = derouler(RB.Banc(d), p)
    if x is None:
        raise SystemExit("Il manque des réponses : reprendre `lancer`. Aucune mesure partielle.")
    if a.action == "page":
        page(racine, p, x)
        return 0
    out: dict[str, Any] = {"ecartees": p["ecartees"], "contre_le_trio_en_service": {}}
    for t in TRIOS[1:]:
        par = {f["uid"]: (x[t]["reponses"][f["id"]], p["jev"][f["id"]]) for f in p["fiches"]}
        jug = {s: {u: tuple(juger(r, att) for r in par[u]) for u, att in v.items() if u in par} for s, v in p["attendus"].items()}
        tous = [c for v in jug.values() for c in v.values()]
        y: dict[str, Any] = {"litiges": x[t]["litiges"], "illisibles": x[t]["illisibles"], "sources": {}}
        for s, ps in {**{k: list(v.values()) for k, v in jug.items()}, "ensemble": tous}.items():
            a_, b_ = (sum((q[i] for q in ps), Counter()) for i in (0, 1))
            y["sources"][s] = {"fiches": len(ps), t: {**note(a_), **a_}, TRIOS[0]: {**note(b_), **b_}, "difference": ecart(ps)}
        h, g, ge = y["sources"]["hasard"], *(y["sources"][k]["difference"]["ecart"] for k in ("hasard", "ensemble"))
        plus = h[t].get("opposes", 0) - h[TRIOS[0]].get("opposes", 0)
        y["decision"] = t if g >= 3 and plus <= 0 and ge >= 0 else f"{TRIOS[0]} reste"
        out["contre_le_trio_en_service"][t] = y
    (d / "bilan.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
