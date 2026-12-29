"""Contrôle à l'aveugle de l'axe Société après Q3 (29 décembre 2026), gratuit : 40 cas tirés, une page, puis la règle fixée d'avance.

    python controle_societe_2027.py tirer --racine . --exclus FICHIER   # lit le registre et l'export, écrit runs/controle_societe_2027/
    python controle_societe_2027.py bilan --racine . --reponses TEXTE
    python controle_societe_2027.py appliquer --racine . [--ecrire]   # retire de l'axe les notes ouvertes par un seul lecteur

`tirer` et `bilan` ne modifient jamais la base ; `appliquer --ecrire` garde d'abord un instantané (retour : annoter --q2 --retour-arriere). La règle (REGLE) est écrite et enregistrée dans git avant la première réponse."""
from __future__ import annotations

import argparse
import json
import random
import re
import sqlite3
import sys
import zlib
from collections import Counter
from pathlib import Path
from typing import Any

GRAINE, FORT = 20261229, .7
QUOTAS = {"jev_seul": 12, "pplx_seul": 6, "deux_faibles": 10, "deux_forts": 6, "refusee": 6}
REGLE = """Un cas « touche » l'axe si la réponse est oui ; « je ne sais pas » ne compte pas comme un oui.
1. Contrôles : au moins 4 oui sur les 6 « deux_forts » et au plus 3 oui sur les 6 « refusee ». Sinon, aucune règle : revoir la question elle-même.
2. Notes ouvertes par un seul lecteur (18 cas) : gardées s'il y a au moins 12 oui, retirées sinon.
3. Notes ouvertes par les deux lecteurs, dont un sous 0,7 (10 cas) : gardées s'il y a au moins 5 oui, retirées sinon.
4. Plus de 4 « je ne sais pas » au point 2, ou plus de 3 au point 3 : ce point reste sans décision.
La position d'un candidat n'entre jamais dans la décision."""


def strate(pplx: float, jev: float, notee: bool) -> str | None:
    n = (pplx >= .5) + (jev >= .5)
    if not n:
        return None
    if not notee:
        return "refusee"
    if n == 1:
        return "jev_seul" if jev >= .5 else "pplx_seul"
    return "deux_forts" if min(pplx, jev) >= FORT else "deux_faibles"


def tirer(groupes: dict[str, list[str]], graine: int = GRAINE) -> list[tuple[str, str]]:
    """(strate, uid), dans un ordre mêlé."""
    rnd = random.Random(graine)
    out = [(k, u) for k, n in QUOTAS.items() for u in rnd.sample(sorted(groupes[k]), n)]
    rnd.shuffle(out)
    return out


def lire_reponses(texte: str) -> dict[int, tuple[str, str]]:
    """« 1:oL 2:n 3:? 4:oO 5:o0 » -> {1: ("o", "L"), ...}. Les commentaires, écrits à la suite, ne sont pas des réponses."""
    texte = re.split(r"^Commentaires\s*$", texte, maxsplit=1, flags=re.M)[0]
    return {int(n): (r, s) for n, r, s in re.findall(r"\b(\d+):([on?])([LO0]?)", texte)}


def decider(strates: list[str], rep: dict[int, tuple[str, str]]) -> dict[str, Any]:
    manque = [i for i in range(1, len(strates) + 1) if i not in rep]
    if manque:
        return {"decision": None, "manque": manque}
    t: dict[str, Counter] = {k: Counter() for k in QUOTAS}
    for i, k in enumerate(strates, 1):
        t[k][rep[i][0]] += 1
    seul = t["jev_seul"] + t["pplx_seul"]
    out: dict[str, Any] = {"compte": {k: dict(v) for k, v in t.items()}}
    if t["deux_forts"]["o"] < 4 or t["refusee"]["o"] > 3:
        return {**out, "decision": "revoir la question"}
    out["decision"] = {"un_seul_lecteur": None if seul["?"] > 4 else "garder" if seul["o"] >= 12 else "retirer",
                       "deux_faibles": None if t["deux_faibles"]["?"] > 3 else "garder" if t["deux_faibles"]["o"] >= 5 else "retirer"}
    return out


def ouvertures(registre: Path) -> dict[str, dict[str, float]]:
    """Identifiant envoyé -> probabilité que chaque lecteur donne à la condition de l'axe."""
    out: dict[str, dict[str, float]] = {}
    with sqlite3.connect(f"file:{registre.as_posix()}?mode=ro", uri=True) as c:
        for modele, ids, rep in c.execute("SELECT modele, ids, reponse FROM appels WHERE etape = 'grille' AND etat = 'recu'"):
            rep = rep if rep[:1] == b"{" else zlib.decompress(rep)
            for a in json.loads(rep)["answers"]:
                if a["name"] == "a_soc":
                    out.setdefault(json.loads(ids)[0], {})["jev" if "jev" in modele else "pplx"] = a["probability"]
    return out


def appliquer(racine: Path, ecrire: bool) -> int:
    """Marque les lectures déjà appliquées (`axes_un_lecteur`), puis refait calculs et export. Un écart ailleurs : rien n'est écrit."""
    import modeles_2027
    modeles_2027.charger_env(racine)   # avant lecture_q2_2027, qui lit les modèles à l'import
    import application_q2_2027 as AQ
    import base_2027 as B
    import boussole_2027 as BO
    import commun_2027 as CO
    import questionnaire_q2_2027 as Q2
    c = BO.chemins(argparse.Namespace(racine=racine))
    base, p, uids = B.lire_json(c["base"]), ouvertures(c["appels"]), set()
    for m in base["mesures"]:
        an = m.get("annotation") or {}
        o = p.get(CO.short_id(m["historique"].get("corpus_id") or "")) or {}
        if an.get("methode") == "q3-v1" and len(o) == 2 and (o["pplx"] >= .5) != (o["jev"] >= .5) and any(an["reponses"].get(k) for k in Q2.DEUX_LECTEURS["soc"]):
            an["axes_un_lecteur"] = ["soc"]
            uids.add(m["uid"])
    avant, export_avant = B.lire_json(c["base"]), B.lire_json(c["export"])
    vu: dict[str, Any] = {}

    def verifier(neuve: dict[str, Any], export: dict[str, Any]) -> None:
        neuve, export = json.loads(json.dumps(neuve, ensure_ascii=False)), json.loads(json.dumps(export, ensure_ascii=False))
        ecarts = AQ.invariants(avant, neuve, uids) + AQ.invariants_export(export_avant, export, uids)
        for x, y in zip(avant["mesures"], neuve["mesures"], strict=True):
            if {k: v for k, v in (y.get("annotation") or {}).items() if k != "axes_un_lecteur"} != (x.get("annotation") or {}):
                ecarts.append(f"{x['uid']} : la lecture elle-même a changé")
        n = [sum(not r.get("ro") and r["v"].get("soc") is not None for r in e["proposals"]) for e in (export_avant, export)]
        autres = sum(r["v"].get(k) != s["v"].get(k) for r, s in zip(export_avant["proposals"], export["proposals"], strict=True)
                     for k in ("eco", "sov", "ouverture", "ecolo", "inst", "inter", "defense", "rupture"))
        if autres:
            ecarts.append(f"export : {autres} notes d'un autre axe ont changé")
        vu.update(mesures_marquees=len(uids), notes_societe=n, avant=AQ.compte(avant, export_avant), apres=AQ.compte(neuve, export))
        if ecarts:
            raise AQ.Ecarts(ecarts)
        if not ecrire:
            raise SystemExit(json.dumps({"plan": True, **vu}, ensure_ascii=True))

    if ecrire:
        vu["instantane"] = AQ.instantane(c, "societe-deux-lecteurs").name
    r = BO.executer(c, ["calculs", "file", "export", "controle", "bilan"], {}, changement_methode=uids, base=base, verifier=verifier)
    print(json.dumps({**vu, "file": r["file"], "controle": r.get("controle")}, ensure_ascii=True, default=str))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("commande", choices=("tirer", "bilan", "appliquer"))
    ap.add_argument("--racine", type=Path, required=True)
    ap.add_argument("--exclus", type=Path)
    ap.add_argument("--reponses", type=Path)
    ap.add_argument("--ecrire", action="store_true")
    a = ap.parse_args(argv)
    if a.commande == "appliquer":
        return appliquer(a.racine.resolve(), a.ecrire)
    d = a.racine / "runs" / "controle_societe_2027"
    if a.commande == "bilan":
        cle = json.loads((d / "cle.json").read_text(encoding="utf-8"))
        rep = lire_reponses(a.reponses.read_text(encoding="utf-8"))
        b = decider([x["strate"] for x in cle], rep)
        if not b.get("manque"):
            sens = [(x["note"], rep[i][1]) for i, x in enumerate(cle, 1) if rep[i][0] == "o" and rep[i][1] in ("L", "O") and x["note"]]
            b["sens"] = {"compares": len(sens), "d'accord": sum((n < 0) == (s == "L") for n, s in sens)}
        print(json.dumps(b, ensure_ascii=True, indent=1))
        return 0
    import commun_2027 as C
    import masquage_2027 as MQ
    if (d / "cle.json").exists():
        raise SystemExit("Tirage déjà fait : il ne se refait pas.")
    don = a.racine / "donnees"
    lire = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
    ms = lire(don / "base_2027.json")["mesures"]
    mesures = {m["uid"]: m for m in (ms.values() if isinstance(ms, dict) else ms)}
    reg = lire(don / "candidats_2027.json")
    noms = C.blind_names(reg.get("candidates") or reg["candidats"])
    exclus = set(re.findall(r"m-[\w-]+-\d{4}", a.exclus.read_text(encoding="utf-8"))) if a.exclus else set()
    p, groupes, lignes = ouvertures(don / "appels_2027.sqlite"), {k: [] for k in QUOTAS}, {}
    for r in lire(don / "donnees_interface_2027.json")["proposals"]:
        o = p.get(C.short_id(mesures[r["id"]]["historique"].get("corpus_id") or "")) or {}
        if r.get("ro") or r["id"] in exclus or len(o) < 2:
            continue
        k = strate(o["pplx"], o["jev"], r["v"].get("soc") is not None)
        if k:
            groupes[k].append(r["id"])
            lignes[r["id"]] = r
    tires, fiches = tirer(groupes), []
    for i, (_, u) in enumerate(tires, 1):
        r = lignes[u]
        cx = r.get("cx") or r.get("ctx") or ""
        f = {"n": i, **{k: MQ.masquer_texte(v, frozenset(noms)) for k, v in
                        (("t", r["title"]), ("d", r.get("desc") or ""), ("q", r.get("quote") or ""), ("p", cx if isinstance(cx, str) else ""))}}
        if MQ.fuites({k: f[k] for k in "tdqp"}, noms):
            raise SystemExit(f"Un nom reste visible dans le cas {i}.")
        fiches.append(f)
    d.mkdir(parents=True, exist_ok=True)
    (d / "cle.json").write_text(json.dumps([{"strate": k, "uid": u, "note": lignes[u]["v"].get("soc")} for k, u in tires], indent=1), encoding="utf-8")
    page = (Path(__file__).parent / "web" / "controle_societe_2027.html").read_text(encoding="utf-8")
    (d / "controle_societe.html").write_text(page.replace("__DATA__", json.dumps(fiches, ensure_ascii=False).replace("<", "\\u003c")), encoding="utf-8")
    print(json.dumps({"tailles": {k: len(v) for k, v in groupes.items()}, "tires": len(tires)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
