"""Tableaux joints a l'export : le passage d'une proposition, avec son tableau en lignes et colonnes au lieu d'une suite de
nombres. Affichage seulement : ni la base, ni la citation, ni la notation, ni les cles de cache n'en dependent.

- citation en prose, tableau dans le passage qui l'entoure : la citation ne change pas ; dans `ctx`, le tableau aplati
  devient un seul caractere (REPERE) que la fiche remplace par le tableau. Il ne parait donc jamais deux fois, et il ne
  compte que pour un caractere dans la longueur du passage : il n'est plus coupe ;
- citation prise dans le tableau : la fiche montre le tableau et marque les lignes citees, le texte brut reste lisible ;
- citation a cheval sur le bord du tableau : le passage reste tel quel et le tableau est montre a part, en le disant ;
- tableau incertain : rien n'est remplace, `tbv` dit de le lire dans le document.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import export_interface_2027 as ei
import point_programme_2027 as PP
import tableaux_2027 as T
import tableaux_corpus_2027 as TC
from texte_lecture_2027 import nettoyer, original, presenter

REPERE = "\ufffc"     # « caractere de remplacement d'objet » : la place d'un objet dans un texte
_PRIVE = 0xE000       # un caractere distinct par tableau pendant le calcul


def oublier(export: dict[str, Any], mesures: dict[str, dict[str, Any]], corpus: Path) -> None:
    """Retire les tableaux d'un export precedent. Une ligne en revision est gardee d'un export a l'autre, avec son passage a
    tableau : il est recalcule comme l'export le fait sans tableaux, pour qu'eteindre le reglage rende l'export d'avant."""
    export.pop("tableaux", None)
    for row in export["proposals"]:
        row.pop("tbv", None)
        if "tb" not in row and REPERE not in "".join(row.get("ctx") or []):
            continue
        row.pop("tb", None)
        row.pop("ctx", None)
        sans_passage = row.pop("tbs", None)   # elle n'en avait pas (ligne plus ancienne que `ctx`) : ne pas lui en inventer
        (row.get("original") or {}).pop("ctx", None)
        if row.get("original") == {}:
            del row["original"]
        src = _source(row, mesures[row["id"]]) if row["id"] in mesures and not sans_passage else None
        ctx = PP.point_de_mesure({"versions": [{"sources": [src]}]}, corpus / "texts", avant_max=500, apres_max=200) if src else None
        if ctx and ctx["repere"]:
            row["ctx"] = [ctx["avant"], ctx["apres"]]
            presenter(row)


def _source(row: dict[str, Any], m: dict[str, Any]) -> dict[str, Any] | None:
    """Source dont vient la citation affichee (celle de la version publiee, meme si une plus recente attend)."""
    citation = original(row, "quote")
    return next((s for v in reversed(m["versions"]) for s in (v.get("sources") or [])[:1] if s.get("content_hash") and s.get("segment_id")
                 and citation and ei.short(s.get("quote"), 500) == citation), None)


def passage(segments: list[dict[str, Any]], src: dict[str, Any], tableaux: list[dict[str, Any]]) -> dict[str, Any] | None:
    """{"ctx", "tb", "tbv"} du passage qui entoure la citation, ou None si aucun tableau ne le touche."""
    rang = {s["id"]: i for i, s in enumerate(segments)}
    i = rang.get(src["segment_id"])
    if i is None or segments[i]["text"][src["start"]:src["end"]] != src["quote"]:
        return None
    lo, hi = max(0, i - 1), min(len(segments) - 1, i + 1)
    proches = [t for t in tableaux if t["etat"] in (T.SUR, T.A_VERIFIER) and any(lo <= rang[z["segment_id"]] <= hi for z in t["places"])]
    if not proches:
        return None
    for t in proches:   # un tableau HTML tient sur un segment par ligne : on le prend entier, et ce qui l'entoure
        rangs = [rang[z["segment_id"]] for z in t["places"]]
        lo, hi = min(lo, max(0, min(rangs) - 1)), max(hi, min(len(segments) - 1, max(rangs) + 1))
    base, bloc = {}, "\n"   # un debut de segment ouvre toujours un point, comme dans PP.point_de_mesure
    for s in segments[lo:hi + 1]:
        base[s["id"]] = len(bloc)
        bloc += s["text"] + "\n"
    q0 = base[src["segment_id"]] + src["start"]
    q1 = q0 + len(src["quote"])

    sorties: list[dict[str, Any]] = []
    coupes: list[tuple[int, int, str]] = []
    dans = None
    for n, t in enumerate(proches):
        a = min(base[z["segment_id"]] + z["debut"] for z in t["places"])
        titre = t.get("place_du_titre") or t.get("titre") or {}
        if "fin" in titre and base[t["segment_id"]] + titre["fin"] <= a and not bloc[base[t["segment_id"]] + titre["fin"]:a].strip():   # titre colle au tableau : ecrit avec lui, une fois
            a = base[t["segment_id"]] + titre["debut"]
        b = max(base[z["segment_id"]] + z["fin"] for z in t["places"])
        if t["etat"] == T.A_VERIFIER:
            if a < q1 and q0 < b:
                return {"tbv": 1}
            continue
        lignes = [x["id"] for x in t["lignes"] if any(base[z["segment_id"]] + z["debut"] < q1 and q0 < base[z["segment_id"]] + z["fin"]
                                                      for z in T.zones_ligne(t, x))]
        if a <= q0 and q1 <= b:
            dans = (f"({chr(_PRIVE + n)})", t, lignes)
        elif a < q1 and q0 < b:
            sorties.append({"t": t["id"], "r": "page", **({"l": lignes} if lignes else {})})
            continue
        coupes.append((a, b, f"({chr(_PRIVE + n)})"))   # entre parentheses, il peut ouvrir une phrase (PP.FIN_PHRASE)
    if not coupes:
        return {"tb": sorties} if sorties else None

    # le bloc ou chaque tableau n'est plus qu'un caractere, puis le meme decoupage du point que l'export
    texte, place, fin = "", q0, 0
    for a, b, c in sorted(coupes):
        texte += bloc[fin:a] + f" {c} "
        if b <= q0:
            place = q0 - b + len(texte)
        elif dans and dans[0] == c:
            place = len(texte) - 4
        fin = b
    texte += bloc[fin:]
    citation = dans[0] if dans else src["quote"]
    point = PP.point(texte[max(0, place - PP.FENETRE):place + len(citation) + PP.FENETRE], citation, avant_max=500, apres_max=200)
    avant, apres = (re.sub(r"\(([\ue000-\uf8ff])\)", r"\1", point[k]) if point and point["repere"] else "" for k in ("avant", "apres"))
    par_signe = {chr(_PRIVE + n): t for n, t in enumerate(proches)}
    if not dans and not (avant or apres):   # debut du point inconnu : pas de passage, comme sans tableau
        return {"tb": sorties} if sorties else None
    vus = [(c, r) for r, cote in (("avant", avant), ("apres", apres)) for c in cote if c in par_signe]
    if not vus and not dans and not sorties:   # hors du passage ; mais le decoupage d'aujourd'hui en garde peut-etre un morceau aplati
        ancien = PP.point(bloc[max(0, q0 - PP.FENETRE):q1 + PP.FENETRE], src["quote"], avant_max=500, apres_max=200) or {"avant": "", "apres": ""}
        if not any(a < q0 and b > q0 - len(ancien["avant"]) or b > q1 and a < q1 + len(ancien["apres"]) for a, b, _ in coupes):
            return None
    ordre = [{"t": par_signe[c]["id"], "r": r} for c, r in vus]
    if dans:
        ordre.insert(sum(r == "avant" for _, r in vus), {"t": dans[1]["id"], "r": "citation", "l": dans[2]})
    signes = {ord(c): REPERE for c in par_signe}
    propre = [" ".join(x.translate(signes).split()) for x in (avant, apres)]
    # sans texte autour, l'ancien passage ne montrait que des morceaux du tableau, desormais affiche entier : il disparait
    return {**({"ctx": propre if any(propre) else None} if coupes else {}), **({"tb": ordre + sorties} if ordre or sorties else {})}


def compact(t: dict[str, Any], p: int | None) -> dict[str, Any]:
    """Tableau pour la page : textes exacts, profondeur des composantes, mentions utiles. Pas de position ni de couleur."""
    parents = {x["id"]: x.get("parent") for x in t["lignes"]}
    totaux = {x["id"] for x in t["lignes"] if x.get("role") in ("total", "sous_total")}

    def profondeur(i: str) -> int:
        n, parent = 0, parents[i]
        while parent:
            n, parent = n + (parent not in totaux), parents[parent]
        return n
    lignes = []
    for x in t["lignes"]:
        ligne: dict[str, Any] = {"i": x["id"], "l": x["libelle"], "c": [c["texte"] if not c.get("reprise") else None for c in x["cellules"]]}
        if any(x.get("groupes", [])):
            ligne["g"] = x["groupes"]
        if x.get("role") or x.get("composantes"):
            ligne["k"] = x.get("role") or "somme"
        if profondeur(x["id"]):
            ligne["n"] = profondeur(x["id"])
        lignes.append(ligne)
    titre = t.get("titre") or {}
    return {"p": p, "h": t["entetes"], "r": lignes,
            **({"titre": titre["texte"]} if titre else {}), **({"image": 1} if titre.get("origine") == "lu sur l'image de la page" else {}),
            **({"sous": t["sous_titre"]} if t.get("sous_titre") else {}), **({"u": t["unite"]["texte"]} if t.get("unite") else {}),
            **({"hg": t["entetes_groupes"]} if t.get("entetes_groupes") else {}), **({"notes": t["notes"]} if t.get("notes") else {}),
            **({"suite": 1} if t.get("suite_de") else {})}


def completer_export(export: dict[str, Any], base: dict[str, Any], corpus: Path, reglages: dict[str, Any]) -> dict[str, int] | None:
    """Pose `tb`, `tbv` et `tableaux` dans l'export. Sans effet, sauf menage, si le reglage « affichage » est eteint."""
    mesures = {m["uid"]: m for m in base["mesures"]}
    oublier(export, mesures, corpus)
    if not reglages["affichage"]:
        return None
    from programme_corpus_2027 import load_manifest
    documents = {d["content_hash"]: d for d in load_manifest(corpus)["documents"].values() if d.get("content_hash")}
    records: dict[str, dict[str, Any] | None] = {}
    segments: dict[str, list[dict[str, Any]]] = {}
    tables: dict[str, dict[str, Any]] = {}
    comptes = {"propositions": 0, "a_verifier": 0}
    for row in export["proposals"]:
        src = _source(row, mesures[row["id"]]) if row["id"] in mesures else None
        if src is None:
            continue
        if row.get("page") and src.get("page") and row["page"] != src["page"]:
            continue   # page corrigee (pages_visibles_2027) : le tableau est sur la page collectee, le lien mene a une autre
        h = src["content_hash"]
        if h not in records:
            records[h] = TC.lire(corpus, documents[h], reglages["verifications"]) if h in documents else None
        record = records[h]
        if not record or not any(t["etat"] != T.ECARTE for t in record["tableaux"]):
            continue
        if h not in segments:
            segments[h] = PP._segments(str(corpus / "texts" / f"{h}.json"))
        vue = passage(segments[h], src, record["tableaux"])
        if not vue:
            continue
        if vue.get("tbv"):
            row["tbv"] = 1
            comptes["a_verifier"] += 1
            continue
        if "ctx" in vue:
            if row.pop("ctx", None) is None:
                row["tbs"] = 1
            (row.get("original") or {}).pop("ctx", None)
            if vue["ctx"]:
                row["ctx"] = [nettoyer(x) for x in vue["ctx"]]
                if row["ctx"] != vue["ctx"]:
                    row.setdefault("original", {})["ctx"] = vue["ctx"]
            if row.get("original") == {}:
                del row["original"]
        if not vue.get("tb"):
            row["tb"] = []   # passage coupe avant un tableau qu'il ne montre pas : `oublier` doit savoir le refaire
            continue
        par_id = {t["id"]: t for t in record["tableaux"]}
        for x in vue["tb"]:
            cle = f"{h[:10]}-{x['t']}"
            tables[cle] = compact(par_id[x["t"]], par_id[x["t"]]["page"])
            x["t"] = cle
        row["tb"] = vue["tb"]
        comptes["propositions"] += 1
    if tables:
        export["tableaux"] = dict(sorted(tables.items()))
    return {**comptes, "tableaux": len(tables)}
