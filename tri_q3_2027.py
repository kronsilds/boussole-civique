"""Tri des textes modifiés et des doublons possibles avant la renotation q3 (décision d'Olivier, 28 décembre 2026).

Pour chaque proposition de `donnees/tri_q3_2027.json` :
- nouveau : le texte courant remplace celui du site ;
- ancien  : le texte du site redevient le texte courant (nouvelle version « retour »). `complete` garde l'empreinte du texte écarté : une
  collecte qui le relit à l'identique ne le remet pas. Son sujet et ses rattachements le suivent (`sous_themes_2027.empreinte_texte`) ;
- publier : une proposition cachée comme doublon possible paraît ;
- toute autre valeur : rien ne change.
« nouveau » et « publier » sont des décisions « tri », jamais « validation » : la fiche ne dit pas qu'une personne a relu.

À lancer juste avant la renotation : jusqu'à sa fin, l'export local montre les nouveaux textes avec leurs anciennes notes. Ne rien publier entre
les deux. Aucun appel.

    python tri_q3_2027.py preparer FICHIER [--reponses REPONSES.json]   # écrit donnees/tri_q3_2027.json (dépôt), avec les réponses d'Olivier
    python tri_q3_2027.py plan --racine DOSSIER                         # ce qui changerait
    python tri_q3_2027.py appliquer --racine DOSSIER                    # copie nommée, vérification, puis écriture
    python tri_q3_2027.py annuler --racine DOSSIER                      # remet l'état d'avant, tant que rien d'autre n'a changé
"""
from __future__ import annotations

import argparse
import json
import sys
import types
from collections import Counter
from pathlib import Path
from typing import Any

import application_q2_2027 as AQ
import base_2027 as B
import rapprochement_2027 as RP

FICHIER = Path(__file__).resolve().parent / "donnees" / "tri_q3_2027.json"
AUTEUR = "tri-q3"
TEXTE, CACHEE = ("nouveau", "ancien"), ("publier",)
# Ce qu'une ligne de l'export doit garder quand sa mesure n'est pas triée ; `px` (même sujet ailleurs) dépend des autres propositions.
VOISINAGE = frozenset({"px"})


def preparer(tri: dict[str, Any], reponses: dict[str, Any] | None = None) -> dict[str, Any]:
    """Décisions à appliquer. Une réponse d'Olivier l'emporte ; « je ne sais pas » laisse la proposition comme elle est."""
    lignes = {x["uid"]: x for x in [*tri["revision"], *tri["doublons"]]}
    relues = {r["id"]: r for r in (reponses or {}).get("reponses") or [] if r.get("choix")}
    if inconnues := set(relues) - set(lignes):
        raise ValueError(f"Réponses sur des propositions absentes du tri : {sorted(inconnues)[:3]}")
    out = {}
    for u, x in lignes.items():
        d, choix = x["decision"], (relues.get(u) or {}).get("choix")
        if choix and choix != "egal":
            d = "attente" if choix == "?" else choix
        if d not in (TEXTE if "avant" in x else (*CACHEE, "deja")) and d not in ("attente", "relire"):
            raise ValueError(f"{u} : décision impossible ({d}).")
        out[u] = {"decision": d, "raison": x["raison"] if d == x["decision"] else "réponse d'Olivier", **({"relue": True} if choix else {})}
    for u, x in lignes.items():   # un texte découpé et ses morceaux cachés vont ensemble
        for v in x.get("paquet") or []:
            if out[u]["decision"] != "nouveau" and out[v]["decision"] == "publier" and not out[v].get("relue"):
                out[v] = {"decision": "attente", "raison": f"son ancien texte reste entier dans {u}"}
            elif out[u]["decision"] == "nouveau" and out[v]["decision"] != "publier":
                raise ValueError(f"{u} : son texte est découpé, mais le morceau {v} ne serait pas publié.")
    return out


def _lu(t: Any) -> str:
    return (B.ei.short(t, 800) or "").casefold()


def version_publiee(m: dict[str, Any], ligne: dict[str, Any]) -> dict[str, Any]:
    """Version de la mesure dont le site montre le texte. Sans correspondance exacte : refus."""
    titre, desc = B.empreinte(B.original(ligne, "title"), None), _lu(B.original(ligne, "desc"))
    for v in reversed(m["versions"]):
        if B.empreinte(v.get("title"), None) == titre and _lu(v.get("description")) == desc:
            return v
    raise ValueError(f"{m['uid']} : le texte du site ne correspond à aucune version.")


def revenir(m: dict[str, Any], v: dict[str, Any], date: str, citation: str = "") -> None:
    """Remet le texte `v` comme texte courant, sans effacer celui qu'il remplace. `citation` : celle que le site montre, à garder en tête."""
    ecarte = m["versions"][-1]
    sources = sorted(v.get("sources") or [], key=lambda x: B.ei.short(x.get("quote"), 500) != citation)
    s = (sources or [{}])[0]
    p = {"title": v["title"], "description": v["description"], "source_evidence": sources, "context": None,
         "source_url": s.get("source_url"), "source_title": s.get("source_title"), "source_date": s.get("source_date"), "source_page": s.get("page")}
    RP._nouvelle_version(m, p, "retour", date)
    m["versions"][-1]["complete"] = ecarte["empreinte"]


def trier(base: dict[str, Any], journal: list[dict[str, Any]], export: dict[str, Any], decisions: dict[str, dict[str, Any]], date: str) -> Counter:
    """Modifie `base` et `journal` en mémoire. Refuse un état qui n'est plus celui du tri."""
    mesures, lignes, faits = {m["uid"]: m for m in base["mesures"]}, {r["id"]: r for r in export["proposals"]}, Counter()
    if any(d["type"] == "tri" for d in journal):
        raise ValueError("Tri déjà appliqué.")
    for u, x in decisions.items():
        d = x["decision"]
        if d not in (*TEXTE, *CACHEE):
            continue
        m, r = mesures.get(u), lignes.get(u)
        motifs = {f["motif"] for f in (m or {}).get("file") or []}
        if m is None or m["statut"] in ("rejetee", "remplacee") or (d in TEXTE) != (r is not None) or not motifs & B.BLOQUANTS or r and r.get("badge") != "en_revision":
            raise ValueError(f"{u} : l'état a changé depuis le tri. Refaire le tri.")
        if d == "ancien":
            revenir(m, version_publiee(m, r), date, B.original(r, "quote"))
        # « ancien » aussi : il peut rester un doublon possible, et le texte vient d'être choisi sans relecture
        B.nouvelle_decision(journal, base, u, "tri", valeur=d, motif=x["raison"], auteur="olivier" if x.get("relue") else AUTEUR, date=date)
        faits[d] += 1
    return faits


def verifier(avant: dict[str, Any], apres: dict[str, Any], decisions: dict[str, dict[str, Any]], base: dict[str, Any]) -> dict[str, int]:
    """Compare les deux exports. Lève `AQ.Ecarts` ; rien n'est alors écrit."""
    la, lb = ({r["id"]: r for r in e["proposals"]} for e in (avant, apres))
    par = {d: {u for u, x in decisions.items() if x["decision"] == d} for d in (*TEXTE, *CACHEE)}
    touchees, courant, out = par["nouveau"] | par["ancien"], {m["uid"]: m["versions"][-1] for m in base["mesures"]}, []
    if set(lb) - set(la) != par["publier"] or set(la) - set(lb):
        out.append(f"lignes : {len(set(lb) - set(la))} ajoutées pour {len(par['publier'])} prévues, {len(set(la) - set(lb))} perdues")
    for u in set(la) & set(lb):
        x, y = la[u], lb[u]
        if u not in touchees:
            out += [f"{u} : {k} changé sans raison" for k in {*x, *y} - VOISINAGE if x.get(k) != y.get(k)]
        elif u in par["ancien"]:   # une citation peut revenir entière, avec le numéro que le site avait coupé
            out += [f"{u} : {k} n'est pas revenu tel quel" for k in ("title", "desc", "quote") if (B.original(x, k) or "") not in ((B.original(y, k) or "",) if k != "quote" else B.original(y, k) or "")]
            out += [f"{u} : {k} perdu" for k in ("st", "t", "rp") if x.get(k) != y.get(k)]
    for u in touchees | par["publier"]:
        y = lb.get(u) or {}
        if y.get("badge") not in ("non_relue", "non_reprise") or (y.get("lec") or {}).get("val"):
            out.append(f"{u} : badge {y.get('badge')}, une relecture humaine serait annoncée")
        if u not in par["ancien"] and _lu(B.original(y, "desc")) != _lu(courant[u]["description"]):
            out.append(f"{u} : le texte courant n'est pas celui publié")
    if out:
        raise AQ.Ecarts(out)
    return {"lignes": len(lb), "en_revision": sum(r.get("badge") == "en_revision" for r in lb.values()), "sans_sujet_avant": sum(not r.get("st") for r in la.values()),
            "sans_sujet": sum(not r.get("st") for r in lb.values())}


def appliquer(c: dict[str, Path], decisions: dict[str, dict[str, Any]], ecrire: bool = True) -> dict[str, Any]:
    """Copie nommée, calcul en mémoire, vérification, puis écriture (journal des décisions, export, base). `ecrire` False : rien n'est écrit."""
    import boussole_2027 as BO
    base, journal, export = B.lire_json(c["base"]), B.lire_json(c["decisions"], []), B.lire_json(c["export"])
    nombres, etapes, sans = {}, ["calculs", "file", "export", "controle", "bilan"], {}

    class Plan(Exception):
        pass

    def reference(_: dict[str, Any], x: dict[str, Any]) -> None:   # même code, même base, sans le tri : l'export du disque peut venir d'un code plus ancien
        sans.update(json.loads(json.dumps(x, ensure_ascii=False)))
        raise Plan

    def controle(neuve: dict[str, Any], apres: dict[str, Any]) -> None:
        nombres.update(verifier(sans, json.loads(json.dumps(apres, ensure_ascii=False)), decisions, neuve))
        if not ecrire:
            raise Plan
    try:
        BO.executer(c, etapes, base=B.lire_json(c["base"]), verifier=reference)
    except Plan:
        pass
    faits = trier(base, journal, export, decisions, B.maintenant())
    d = AQ.instantane(c, "avant-tri-q3") if ecrire else None
    tmp = {**c, "decisions": c["decisions"].with_name("decisions_tri.tmp.json")}   # le journal n'est remplacé qu'une fois tout vérifié
    B.ecrire_json(tmp["decisions"], journal)
    try:
        BO.executer(tmp, etapes, changement_methode=set(decisions), base=base, verifier=controle)
        tmp["decisions"].replace(c["decisions"])
    except Plan:
        pass
    finally:
        tmp["decisions"].unlink(missing_ok=True)
    if d:   # empreintes d'après : `annuler` refuse si quelque chose a bougé depuis
        B.ecrire_json(_apres(c), {"copie": d.name, "fichiers": {x: AQ.empreinte(c[x]) for x in ("base", "export", "decisions")}})
    return {"faits": dict(faits), **nombres, "copie": str(d) if d else None}


def _apres(c: dict[str, Path]) -> Path:
    return AQ.dossier(c) / "tri-q3-apres.json"


def annuler(c: dict[str, Path]) -> str:
    """Remet la base, l'export, les nouveautés et le journal d'avant le tri, octet pour octet. Refusé si l'un d'eux a changé depuis."""
    x = B.lire_json(_apres(c))
    if not x:
        raise ValueError("Aucun tri appliqué ici.")
    if changes := [k for k, e in x["fichiers"].items() if AQ.empreinte(c[k]) != e]:
        raise ValueError(f"Modifié depuis le tri : {', '.join(changes)}. Annuler perdrait ces changements.")
    AQ._remettre(AQ.dossier(c) / x["copie"], c, AQ.FICHIERS)
    _apres(c).unlink()
    return x["copie"]


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    s = sub.add_parser("preparer")
    s.add_argument("fichier", type=Path)
    s.add_argument("--reponses", type=Path)
    for nom in ("plan", "appliquer", "annuler"):
        sub.add_parser(nom).add_argument("--racine", type=Path, required=True)
    a = p.parse_args(argv)
    if a.action == "preparer":
        x = preparer(B.lire_json(a.fichier), B.lire_json(a.reponses) if a.reponses else None)
        B.ecrire_json(FICHIER, {"meta": {"date": B.maintenant(), "reponses": sum(bool(v.get("relue")) for v in x.values()), "comptes": dict(Counter(v["decision"] for v in x.values()))}, "decisions": x})
        print(json.dumps(B.lire_json(FICHIER)["meta"], ensure_ascii=False))
        return 0
    import boussole_2027 as BO
    c, tri = BO.chemins(types.SimpleNamespace(racine=str(a.racine))), B.lire_json(FICHIER)
    if a.action == "appliquer" and not tri["meta"]["reponses"]:
        print("Refusé : l'échantillon n'a pas encore été relu par Olivier (relancer `preparer` avec --reponses).")
        return 2
    with BO.Verrou(c["verrou"], False):
        if a.action == "annuler":
            print(f"Remis dans l'état de {annuler(c)}.")
            return 0
        print(json.dumps(appliquer(c, tri["decisions"], a.action == "appliquer"), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
