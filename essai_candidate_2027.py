#!/usr/bin/env python3
"""Grille candidate (choix A a G) contre la grille q3 en service : memes lecteurs (PPLX + Jev), meme arbitre (Muse), meme texte envoye.
Rien n'est applique a la base, a l'export ni au registre : tout reste dans `runs/essai_candidate_2027/`. Note : docs/notes/essai_candidate_2027.md.

    python essai_candidate_2027.py plan    --racine .                  # gratuit
    python essai_candidate_2027.py simuler --racine .                  # gratuit : vrais textes, reponses inventees, aucun reseau
    python essai_candidate_2027.py lancer  --racine . --max-cost X     # PAYANT, plafond commun a tous les lancements
    python essai_candidate_2027.py mesurer --racine .                  # gratuit : cas inventes et part des positions qui changent
    python essai_candidate_2027.py page    --racine .                  # gratuit : au plus 40 changements, a juger a l'aveugle
    python essai_candidate_2027.py bilan   --racine . --reponses TEXTE # gratuit

Trois lots : les cas inventes (lus avec les deux grilles), des propositions au hasard, et des regles pour les professionnels sans note en
economie dans q3 (choix G). Les propositions n'ont servi ni a ecrire les textes ni a un controle precedent. Les reponses q3 sont celles de
la base. Regle de decision, fixee avant le premier appel : `decider`."""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import random
import re
import sys
import tempfile
import types
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any

import essai_drex_q3_2027 as D
import grille_candidate_2027 as G

SORTIE, PHASE, PLAFOND = Path("runs") / "essai_candidate_2027", "candidate", .80   # borne du code ; l'accord d'Olivier fixe --max-cost
GRAINE, HASARD, REGLES = 20270101, 300, 60
CAS = {"hasard": 24, "regles": 16}       # changements montres a la relecture, au plus
LECTEURS = ("pplx", "jev")


@contextlib.contextmanager
def grille(nom: str):
    """`candidate` : lecteurs et arbitre recoivent les textes candidats, dans ce processus et le temps du bloc ; `q3` : rien ne change."""
    if nom == "q3":
        yield
        return
    import arbitrage_q2_2027 as ARB
    import essai_q2_2027 as E
    qs = G.questions_decision()
    avant = E.questions_decision, ARB.CONSIGNE
    with G.installee():
        E.questions_decision, ARB.CONSIGNE = (lambda echelles="score": qs), ARB.CONSIGNE.rstrip() + G.REGLE_COMMUNE
        try:
            yield
        finally:
            E.questions_decision, ARB.CONSIGNE = avant


def regle_professionnels(r: dict[str, Any], eco: Any) -> bool:
    return eco is None and r.get("levier") in ("obligation_ou_interdiction", "suppression_ou_allegement") and bool(r.get("taille_professionnels"))


def tirer(racine: Path, lignes: list[tuple[dict[str, Any], dict[str, Any]]], deja: set[str]) -> dict[str, list[str]]:
    """Hors de tout ce qui a deja servi. Le tirage ne se refait pas."""
    import questionnaire_q2_2027 as Q2
    f = racine / SORTIE / "tirage.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))["uids"]
    exclus = set(deja)
    for x in (D.SORTIE / "exclus.txt", D.SORTIE / "tirage.json", Path("runs/audit_contexte_2027/tirage.json")):
        exclus |= set(re.findall(r"m-[\w-]+-\d{4}", (racine / x).read_text(encoding="utf-8")))
    libres = {p["id"]: r for p, r in lignes if p["id"] not in exclus and not p.get("revision") and p.get("badge") not in ("en_revision", "non_reprise")}
    rnd = random.Random(GRAINE)
    uids = {"hasard": rnd.sample(sorted(libres), HASARD)}
    uids["regles"] = rnd.sample(sorted(u for u, r in libres.items() if u not in uids["hasard"] and regle_professionnels(r, Q2.calculer(r)[0]["eco"])), REGLES)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"graine": GRAINE, "exclus": len(exclus), "uids": uids}, indent=1), encoding="utf-8")
    return uids


def inventes() -> list[dict[str, Any]]:
    import essai_modeles_q2_v8_2027 as EM
    out = []
    for x in G.cas():
        uid = f"invente-{x['id']}"
        out.append({"id": EM.neutre(uid), "uid": uid, "item": {"id": EM.neutre(uid), "title": x["mesure"], "description": f"{x['mesure']} Situation actuelle : {x['situation']}"}})
    return out


def preparer(racine: Path) -> dict[str, Any]:
    import modeles_2027
    modeles_2027.charger_env(racine)   # avant lecture_q2_2027
    import base_2027 as B
    import boussole_2027 as BO
    import essai_modeles_q2_v8_2027 as EM
    import lecture_q2_2027 as L
    import renotation_q2_2027 as RQ
    c = BO.chemins(types.SimpleNamespace(racine=str(racine)))
    base = B.lire_json(c["base"])
    mesures = {m["uid"]: m for m in base["mesures"]}
    uids = tirer(racine, G._lignes(racine), {u for d in D.attendus(racine, mesures)[0].values() for u in d})
    if perimes := [u for v in uids.values() for u in v if (mesures[u].get("annotation") or {}).get("methode") != L.METHODE or mesures[u].get("a_annoter")]:
        raise SystemExit(f"{len(perimes)} mesures n'ont plus leur lecture q3 : l'essai ne peut pas comparer.")
    lots = {}
    for lot, us in uids.items():
        its = RQ.items_envoyes(c, base, B.lire_json(c["decisions"], []), [mesures[u] for u in us])
        lots[lot] = [{"id": EM.neutre(u), "uid": u, "item": it} for u, it in zip(us, its, strict=True)]
    return {"lots": lots, "inventes": inventes(), "mesures": {u: mesures[u] for v in uids.values() for u in v}, "noms": base.get("candidates") or []}


def lectures(f: dict[str, Any], lecteur: str) -> list[tuple[str, dict[str, Any]]]:
    import referentiel_banc_2027 as RB
    return RB.requetes(lecteur, f)[:-1]


def lire_lot(b: Any, fiches: list[dict[str, Any]], nom: str, connues: dict[str, str | None]) -> dict[str, Any] | None:
    """uid -> reponses retenues avec cette grille (None : illisible), `_un_lecteur` compris. None : il manque des appels."""
    import arbitrage_q2_2027 as ARB
    import decisions_2027 as DX
    import destination_q2_2027 as DE
    import essai_destination_2027 as ED
    import essai_modeles_q2_v8_2027 as EM
    import essai_q2_2027 as E
    import lecture_q2_2027 as L
    import referentiel_banc_2027 as RB
    import referentiel_prix_2027 as PX

    def lire(x: tuple[dict[str, Any], str]) -> Any:
        f, lecteur = x
        xs = [b.demander(lecteur, f"lecture-{nom}", url, envoi, [f["id"]]) for url, envoi in lectures(f, lecteur)]
        if not all(xs):
            return None
        try:
            return E.lire_decision({"answers": {k: v for y in xs for k, v in DX._answers(DX.reponse_ci(y["reponse"])).items()}})
        except (ValueError, KeyError, TypeError):
            return False   # illisible

    with grille(nom):
        travaux = [(f, n) for f in fiches for n in LECTEURS]
        premiers = [lire(x) for x in travaux[:2]]
        if b.ctx is not None and False in premiers:
            raise SystemExit("Première fiche illisible, arrêt.")
        with ThreadPoolExecutor(max_workers=RB.PARALLELES) as pool:
            lus = {(f["id"], n): r for (f, n), r in zip(travaux, [*premiers, *pool.map(lire, travaux[2:])], strict=True)}
        if any(r is None for r in lus.values()):
            return None
        deux = {f["id"]: (lus[f["id"], "pplx"], lus[f["id"], "jev"]) for f in fiches}
        lits = {f["id"]: ARB.litiges(*deux[f["id"]], f["uid"]) for f in fiches if all(deux[f["id"]])}
        items = [ARB.item(RB.anonyme(f), lits[f["id"]]) for f in fiches if lits.get(f["id"])]
        rendus, _ = RB._par_lots(b, "muse", f"arbitrage-{nom}", items, PX.TAILLE_LOT, ARB.requete, ARB.lire)
        if rendus.get("incomplet"):
            return None
        out: dict[str, Any] = {}
        for f in fiches:
            i = f["id"]
            r = L.combiner(*deux[i], lits[i] or None, rendus.get(EM.neutre(f["uid"]))) if i in lits else None
            out[f["uid"]] = r and {**r["reponses"], "_un_lecteur": r.get("axes_un_lecteur") or []}
    # Destination de l'argent : la question ne change pas ; la reponse de la base sert aux deux grilles, sinon celle de PPLX
    for f in fiches:
        r = out[f["uid"]]
        if not r or r.get("eco_depense") not in DE.CONCERNEES:
            continue
        v = connues.get(f["uid"])
        if not v:
            url, envoi = RB.requetes("pplx", f)[-1]
            rep = b.demander("pplx", "destination", url, envoi, [f["id"]])
            if rep is None:
                return None
            v = ED.methode_lecteur(DE.question()).lire(DX.reponse_ci(rep["reponse"]))["value"]
        r[DE.K] = v
    return out


def derouler(b: Any, p: dict[str, Any]) -> dict[str, Any] | None:
    import destination_q2_2027 as DE
    connues = {u: m["annotation"]["reponses"].get(DE.K) for u, m in p["mesures"].items()}
    out = {}
    for cle, fiches, nom in (("inventes_q3", p["inventes"], "q3"), ("inventes_candidate", p["inventes"], "candidate"),
                             *((lot, fs, "candidate") for lot, fs in p["lots"].items())):
        x = lire_lot(b, fiches, nom, connues)
        if x is None:
            return None
        out[cle] = x
    return out


def signes(r: dict[str, Any] | None, nom: str, seul: list[str] | None = None) -> dict[str, int]:
    """Axe -> -1, 0 (pas de position, ou au milieu) ou 1, calcule comme sur la carte."""
    import questionnaire_q2_2027 as Q2
    if not r:
        return dict.fromkeys(Q2.AXES, 0)
    retenues = Q2.reponses_retenues({"reponses": {k: x for k, x in r.items() if not k.startswith("_")}, "axes_un_lecteur": r.get("_un_lecteur") or seul or []}, {})
    v = (G.calculer if nom == "candidate" else Q2.calculer)(retenues)[0]
    return {a: 0 if not v.get(a) else 1 if v[a] > 0 else -1 for a in Q2.AXES}


def changements(p: dict[str, Any], x: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    out = {}
    for lot, fiches in p["lots"].items():
        out[lot] = []
        for f in fiches:
            a = p["mesures"][f["uid"]]["annotation"]
            q3, cand = signes(a["reponses"], "q3", a.get("axes_un_lecteur")), signes(x[lot][f["uid"]], "candidate")
            out[lot] += [{"uid": f["uid"], "lot": lot, "axe": k, "q3": q3[k], "candidate": cand[k]} for k in q3 if q3[k] != cand[k]]
    return out


def juger_inventes(x: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"cas": 0, "q3": 0, "candidate": 0, "par_groupe": {}, "rates_candidate": []}
    for c in G.cas():
        voulu, g = c["axes"], out["par_groupe"].setdefault(c["id"].split("-")[0], Counter())
        out["cas"] += 1
        g["cas"] += 1
        for nom in ("q3", "candidate"):
            obtenu = {a: {-1: "-", 1: "+"}[v] for a, v in signes(x[f"inventes_{nom}"][f"invente-{c['id']}"], nom).items() if v}
            juste = obtenu == {a: s for a, s in voulu.items() if s != "0"}
            out[nom] += juste
            g[nom] += juste
            if nom == "candidate" and not juste:
                out["rates_candidate"].append({"id": c["id"], "attendu": voulu, "obtenu": obtenu})
    return out


def decider(inv: dict[str, Any], lots: dict[str, dict[str, Any]]) -> dict[str, str]:
    """Fixe avant le premier appel. Toute la grille : au moins 85 % des cas inventes et pas moins que q3 ; sur les changements tires au
    hasard, plus souvent juste que q3, sans plus de sens opposes. Choix G : plus souvent juste que q3 sur son propre lot, en economie.
    Un axe ou la candidate perd d'au moins 3 cas est retire ou reecrit."""
    h, g = lots["hasard"], lots["regles"]["par_axe"].get("eco", {"candidate": 0, "q3": 0})
    ok = inv["candidate"] >= .85 * inv["cas"] and inv["candidate"] >= inv["q3"] and h["candidate"] > h["q3"] and h["opposes_candidate"] <= h["opposes_q3"]
    par: Counter = Counter()
    for x in lots.values():
        for a, v in x["par_axe"].items():
            par[a] += v["candidate"] - v["q3"]
    return {"grille": "retenue" if ok else "q3 reste", "choix_G": "retenu" if g["candidate"] > g["q3"] else "retiré",
            "axes_a_reecrire": ", ".join(sorted(a for a, n in par.items() if n <= -3)) or "aucun"}


def bilan(cle: dict[str, Any], texte: str) -> dict[str, Any]:
    texte = re.split(r"^Commentaires\s*$", texte, maxsplit=1, flags=re.M)[0]
    rep = {int(n): r for n, r in re.findall(r"\b(\d+):([-+0?])", texte)}
    if manque := [i for i in range(1, len(cle["cas"]) + 1) if i not in rep]:
        return {"manque": manque}
    lots: dict[str, dict[str, Any]] = {k: {"juges": 0, "incertains": 0, "q3": 0, "candidate": 0, "opposes_q3": 0, "opposes_candidate": 0, "par_axe": {}} for k in CAS}
    for i, x in enumerate(cle["cas"], 1):
        y = lots[x["lot"]]
        y["juges"] += 1
        if rep[i] == "?":
            y["incertains"] += 1
            continue
        v, a = {"-": -1, "0": 0, "+": 1}[rep[i]], y["par_axe"].setdefault(x["axe"], {"q3": 0, "candidate": 0})
        for n in ("q3", "candidate"):
            y[n] += x[n] == v
            a[n] += x[n] == v
            y[f"opposes_{n}"] += x[n] * v < 0
    return {"changements": cle["changements"], "lots": lots, "decision": decider(cle["inventes"], lots)}


def page(racine: Path, p: dict[str, Any], x: dict[str, Any]) -> None:
    import masquage_2027 as MQ
    from commun_2027 import blind_names
    d, noms = racine / SORTIE, blind_names(p["noms"])
    if (d / "cle.json").exists():
        raise SystemExit("Page déjà faite : le tirage des cas ne se refait pas.")
    tous, rnd = changements(p, x), random.Random(GRAINE)
    pris = [c for lot, n in CAS.items() for c in rnd.sample(tous[lot], min(n, len(tous[lot])))]
    rnd.shuffle(pris)
    par, fiches = {f["uid"]: f["item"] for fs in p["lots"].values() for f in fs}, []
    for i, c in enumerate(pris, 1):
        v = p["mesures"][c["uid"]]["versions"][-1]
        cit = next((s.get("quote") for s in v.get("sources") or [] if s.get("quote")), "")
        f = {"n": i, "a": c["axe"], **{k: MQ.masquer_texte(t or "", frozenset(noms)).replace("\ufffd", "·")
                                       for k, t in (("t", v["title"]), ("d", v["description"]), ("q", cit), ("p", par[c["uid"]].get("passage") or ""))}}
        if MQ.fuites({k: f[k] for k in "tdqp"}, noms):
            raise SystemExit(f"Un nom reste visible dans le cas {i}.")
        fiches.append(f)
    with G.installee():
        regles = D.regles()
    js = lambda o: json.dumps(o, ensure_ascii=False).replace("<", "\\u003c")   # noqa: E731
    html = (Path(__file__).parent / "web" / "controle_trios_2027.html").read_text(encoding="utf-8")
    for a, b in (("atlas-controle-trios-2", "atlas-controle-grille-1"), ("'Contrôle trios : '", "'Contrôle grille : '"), ("Atlas · Contrôle des modèles", "Atlas · Contrôle de la grille"),
                 ("Les modèles se contredisent sur chacun de ces cas ; aucun n'est plus probable qu'un autre.", "Deux versions de la grille donnent des réponses différentes sur chacun de ces cas."),
                 ("__REGLES__", js(regles)), ("__DATA__", js(fiches))):
        if html.count(a) != 1:
            raise SystemExit(f"Gabarit changé : {a[:40]}")
        html = html.replace(a, b)
    (d / "cle.json").write_text(json.dumps({"changements": {k: len(v) for k, v in tous.items()}, "inventes": juger_inventes(x), "cas": pris}, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "controle_grille.html").write_text(html, encoding="utf-8")
    print(json.dumps({"changements": {k: len(v) for k, v in tous.items()}, "cas_a_juger": len(pris)}, ensure_ascii=False))


def plan(p: dict[str, Any]) -> dict[str, Any]:
    """Cout attendu et haut. Arbitre : au plus toutes les fiches, a la sortie maximale observee par fiche (voir `ARBITRE`)."""
    import referentiel_banc_2027 as RB
    couts, n = Counter(), 0
    for fiches, nom in ((p["inventes"], "q3"), (p["inventes"], "candidate"), *((fs, "candidate") for fs in p["lots"].values())):
        with grille(nom):
            for f in fiches:
                for lecteur in LECTEURS:
                    for _, envoi in lectures(f, lecteur):
                        n += 1
                        for cas in ("attendu", "haut"):
                            couts[cas] += RB.cout_lecteur(lecteur, envoi, cas)
    fiches = 2 * len(p["inventes"]) + sum(map(len, p["lots"].values()))
    return {"fiches": {"inventes": len(p["inventes"]), **{k: len(v) for k, v in p["lots"].items()}}, "appels_lecteurs": n,
            "lecteurs": {k: round(v, 3) for k, v in couts.items()}, "arbitre": {"attendu": round(fiches * ARBITRE[0], 3), "haut": round(fiches * ARBITRE[1], 3)},
            "total": {"attendu": round(couts["attendu"] + fiches * ARBITRE[0], 2), "haut": round(couts["haut"] + fiches * ARBITRE[1], 2)}}


ARBITRE = (.00022, .0004)   # dollars par fiche lue : moyenne et maximum des 54 factures de l'essai du 29 decembre


def main(argv: list[str] | None = None) -> int:
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("plan", "simuler", "lancer", "mesurer", "page", "bilan"))
    ap.add_argument("--racine", required=True, type=Path)
    ap.add_argument("--reponses", type=Path)
    ap.add_argument("--max-cost", type=float, default=0.0)
    a = ap.parse_args(argv)
    racine = a.racine.resolve()
    d = racine / SORTIE
    if a.action == "bilan":
        print(json.dumps(bilan(json.loads((d / "cle.json").read_text(encoding="utf-8")), a.reponses.read_text(encoding="utf-8")), ensure_ascii=False, indent=1))
        return 0
    if pb := G.controler():
        raise SystemExit("Grille candidate incohérente : " + " ; ".join(pb[:5]))
    p = preparer(racine)
    import essai_modeles_q2_v8_2027 as EM
    import essai_q2_2027 as E
    import referentiel_banc_2027 as RB
    if a.action == "plan":
        print(json.dumps({**plan(p), "prix_du_jour": RB.prix_du_jour() or "inchangés"}, ensure_ascii=False, indent=1))
        return 0
    if a.action == "simuler":
        import referentiel_simulation_2027 as S
        with tempfile.TemporaryDirectory() as t:
            dd, reseau = Path(t), S.Reseau(panne=(7,))
            derouler(RB.Banc(dd, S.contexte(dd, PHASE, PLAFOND, reseau)), p)
            x = derouler(RB.Banc(dd, S.contexte(dd, PHASE, PLAFOND, reseau)), p)
            print(f"Simulation : complète {x is not None}, relue à l'identique {derouler(RB.Banc(dd), p) == x}, {reseau.n} envois, doubles {sum(v > 1 for v in reseau.envois.values())}, "
                  f"{EM.Depenses(dd / 'depenses.jsonl').total(PHASE):.4f} $ inventés.")
        return 0
    if a.action == "lancer":
        if not 0 < a.max_cost <= PLAFOND:
            raise SystemExit(f"Aucun appel : --max-cost attendu, au plus {PLAFOND:.2f} $.")
        if chers := RB.prix_du_jour():
            raise SystemExit("Aucun appel, prix à revoir : " + " ; ".join(chers))
        import decisions_2027 as DX
        from llm_logging_2027 import LLMJournal
        cles = {v: os.getenv(v, "").strip() for v in {DX.variable_cle(m) for m in (*(RB.LECTEURS[n] for n in LECTEURS), RB.ARBITRES["muse"])}}
        if absentes := [v for v, c in cles.items() if not c]:
            raise SystemExit(f"Aucun appel : {', '.join(absentes)} manque.")
        ctx = {"main_mise": RB.seul_a_lancer(d), "depenses": EM.Depenses(d / "depenses.jsonl"), "phase": PHASE, "plafond": a.max_cost, "cles": cles,
               "journal": LLMJournal(d / "journaux" / f"{datetime.now():%Y%m%d_%H%M%S}.jsonl", secrets=tuple(cles.values())), "reseau": lambda m: E.appel_patient(E.PAUSE.get(m, 0.0))}
        b = RB.Banc(d, ctx)
        print("Incomplet : relancer reprend sans repayer." if derouler(b, p) is None else "Complet.")
        return RB.rendre_compte(b, PHASE, a.max_cost)
    x = derouler(RB.Banc(d), p)
    if x is None:
        raise SystemExit("Il manque des réponses : reprendre `lancer`. Aucune mesure partielle.")
    if a.action == "page":
        page(racine, p, x)
        return 0
    ch = changements(p, x)
    print(json.dumps({"inventes": juger_inventes(x), "changements": {k: {"propositions": len(p["lots"][k]), "touchees": len({c["uid"] for c in v}), "par_axe": Counter(c["axe"] for c in v)} for k, v in ch.items()}},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
