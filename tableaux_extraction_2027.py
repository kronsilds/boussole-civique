"""Tableaux et extraction : ce que le modele recoit a la place d'un tableau aplati, et la verification de ce qu'il en tire.

Un morceau qui contient un tableau sur est le seul a changer : la place du tableau y devient `[[TABLEAU id]]` et son
contenu part a cote, en Markdown, avec colonnes, unite, numero de ligne et relations entre lignes. Chaque ligne n'est
donnee qu'une fois dans tout le document (les morceaux se recouvrent). Les autres morceaux gardent leur texte, leur
consigne et leur cle de cache.

La reponse n'est jamais crue sur parole : une valeur tiree d'un tableau doit nommer sa ligne et sa colonne, redonner la
valeur exacte et la bonne unite ; tout nombre du titre et du resume doit se retrouver dans les cellules citees, l'intitule
ou la prose. Sinon la proposition n'est pas gardee et rejoint la file de controle avec son motif. La citation enregistree
reste le texte brut du document, a sa place.
"""
from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path
from typing import Any

import tableaux_2027 as T

VERSION = 1              # change le contenu envoye, donc la cle des seuls morceaux a tableau
MAX_MARKDOWN = 5000      # au-dela, le tableau part en plusieurs parties, titre, unite et colonnes repetes
MOTIF = "tableau : "     # debut commun des motifs de rejet, pour les retrouver dans les caches d'extraction

INSTRUCTIONS = (
    "Ce morceau contient des tableaux. Dans le texte, [[TABLEAU id]] marque leur place ; leur contenu est dans `tables`, en "
    "Markdown : intitules de colonnes, unite, et une ligne numerotee (L1, L2...) par ligne du document. "
    "Une ligne de tableau n'est une proposition que si son intitule decrit une action ou un engagement du candidat ; un total, "
    "un constat, une projection, un indicateur ou un montant seul n'en est pas une. "
    "Pour une proposition tiree d'une ligne : segment_id est le segment qui porte le marqueur, quote est l'intitule exact "
    "de la ligne, et ajoute \"table_ref\": {\"table_id\": identifiant, \"row\": \"L3\", \"cells\": [{\"column\": intitule exact de la "
    "colonne, \"value\": valeur exacte de la case}], \"unit\": unite exacte ou null}. "
    "Cite dans cells chaque case dont title ou description reprend le montant, et aucune autre. N'additionne, ne convertis, "
    "n'arrondis, ne moyenne et ne deduis aucun montant ; garde l'annee et l'unite de chaque montant. "
    "`relations` dit quelles lignes en additionnent d'autres : retiens les composantes ou la ligne qui les additionne, jamais les deux. "
    "Une proposition tiree de la prose garde sa citation de prose et les regles ci-dessus ; si elle reprend un montant d'un "
    "tableau, elle ajoute aussi table_ref."
)


# --- Ce qui est envoye ------------------------------------------------------------------------------------------------

def _zones(record: dict[str, Any], etat: str) -> list[tuple[dict[str, Any], dict[str, Any], bool]]:
    """(tableau, place, repetition) : la place du tableau et les autres endroits ou le meme texte revient."""
    return [(t, z, r) for t in record["tableaux"] if t["etat"] == etat
            for r, zones in ((False, t["places"]), (True, t.get("repetitions", []))) for z in zones]


def _couvre(morceau: dict[str, Any], z: dict[str, Any]) -> bool:
    d = morceau["offset"]
    return morceau["id"].split(":")[0] == z["segment_id"] and z["debut"] < d + len(morceau["text"]) and z["fin"] > d


def _parties(t: dict[str, Any], lignes: list[str]) -> list[list[str]]:
    """Lignes d'un tableau en paquets de taille bornee ; une ligne n'est jamais coupee."""
    paquets: list[list[str]] = [[]]
    base = len(T.markdown(t, []))
    taille = base
    for i in lignes:
        n = len(T.markdown(t, [i])) - base
        if paquets[-1] and taille + n > MAX_MARKDOWN:
            paquets.append([])
            taille = base
        paquets[-1].append(i)
        taille += n
    return paquets


def preparer(chunks: list[dict[str, Any]], record: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Pour chaque morceau touche : `chunk` (texte envoye), `tables`, et de quoi verifier la reponse. `change` : le morceau
    contient un tableau sur ; sinon seuls les tableaux incertains y sont notes, et rien de l'envoi ne change."""
    surs, incertains = _zones(record, T.SUR), _zones(record, T.A_VERIFIER)
    signales = {s["segment_id"] for s in record["signalements"]
                if s["motifs"][0] in ("colonnes_sans_traits", "graphique", "page_sans_texte", "lecture_impossible")}
    signales |= {t["segment_id"] for t in record["tableaux"] if t["etat"] == T.A_VERIFIER and not t["places"]}
    donnees: set[tuple[str, str]] = set()
    sortie = {}
    for chunk in chunks:
        segments, lignes, tableaux, change = [], {}, {}, False
        for m in chunk["segments"]:
            texte, d = m["text"], m["offset"]
            coupes = []
            for t, z, repete in surs:
                if not _couvre(m, z):
                    continue
                change = True
                if not repete:
                    for x in t["lignes"]:
                        zone = T.zones_ligne(t, x)
                        if zone and zone[0]["segment_id"] == z["segment_id"] and d <= zone[0]["debut"] \
                                and zone[0]["fin"] <= d + len(texte) and (t["id"], x["id"]) not in donnees:
                            donnees.add((t["id"], x["id"]))
                            lignes.setdefault(t["id"], []).append(x["id"])
                            tableaux[t["id"]] = t
                coupes.append((max(z["debut"] - d, 0), min(z["fin"] - d, len(texte)), t["id"]))
            for a, b, tid in sorted(coupes, reverse=True):
                texte = texte[:a] + f"[[TABLEAU {tid}]]" + texte[b:]
            segments.append({**m, "text": texte})
        flous = [{"segment_id": z["segment_id"], "debut": z["debut"], "fin": z["fin"], "tableau": t["id"]}
                 for t, z, _ in incertains if any(_couvre(m, z) for m in chunk["segments"])]
        pages = sorted(signales & {m["id"].split(":")[0] for m in chunk["segments"]})
        if not change and not flous and not pages:
            continue
        tables = []
        for tid, ids in lignes.items():
            t = tableaux[tid]
            paquets = _parties(t, ids)
            for n, paquet in enumerate(paquets, 1):
                rel = T.relations(t, set(paquet))
                tables.append({"table_id": tid, "segment_id": t["segment_id"], "page": t["page"],
                               **({"part": f"{n}/{len(paquets)}"} if len(paquets) > 1 else {}),
                               "markdown": T.markdown(t, paquet), **({"relations": rel} if rel else {})})
        sortie[chunk["id"]] = {
            "change": change, "chunk": {**chunk, "segments": segments} if change else chunk, "tables": tables, "lignes": lignes,
            "tableaux": tableaux, "incertains": flous, "pages_signalees": pages,
            "zones": [{**z, "tableau": t["id"]} for t, z, _ in surs if any(_couvre(m, z) for m in chunk["segments"])]}
    return sortie


def envois(root: Path, doc: dict[str, Any], chunks: list[dict[str, Any]], reglages: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Envois du document selon le reglage « extraction » ; vide s'il est a « non » ou si les tableaux n'ont pas ete lus."""
    if not reglages or reglages["extraction"] == "non":
        return {}
    import tableaux_corpus_2027 as TC
    record = TC.lire(root, doc, reglages["verifications"])
    return preparer(chunks, record) if record else {}


def pour_cle(envoi: dict[str, Any]) -> dict[str, Any]:
    """Ce qui distingue un morceau a tableau dans la cle de cache : tout ce que le modele recoit de plus ou d'autre."""
    return {"version": [VERSION, T.VERSION], "instructions": INSTRUCTIONS, "tables": envoi["tables"],
            "textes": [s["text"] for s in envoi["chunk"]["segments"]]}


# --- Ce qui revient ---------------------------------------------------------------------------------------------------

_NOMBRE = re.compile(r"(?<![\w.,])(?P<n>[-−+]?\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:[.,]\d+)?|[-−+]?\d+(?:[.,]\d+)?)"
                     r"(?!\s?(?:er|ers|re|res|e|es|eme|ème|èmes|nd|nde)\b)(?=\W|_|$|(?:Mds?|M|k)€|Mds?\b|millions?\b|milliards?\b)")
_ANNEES = re.compile(r"(?<![\w.,])((?:19|20)\d\d)(?:\s*[-–—/]\s*((?:19|20)\d\d|\d\d))?(?![\w%€])(?!\s*(?:%|€|euros?|millions?|milliards?))")
_CLASSES = (("milliard", r"milliards?|mds?\b|md€|mds€"), ("million", r"millions?|m€"), ("millier", r"milliers?|k€"),
            ("%", r"%|pour ?cents?|points?\b|pts?\b"), ("euro", r"€|euros?"))


def classe(texte: str | None, *, debut: bool = False) -> str | None:
    """Ordre de grandeur ecrit dans une unite ou juste apres un nombre : milliard, million, millier, %, euro."""
    for nom, motif in _CLASSES:
        if (re.match if debut else re.search)(rf"\s*(?:{motif})" if debut else rf"(?<![a-zà-ÿ])(?:{motif})", texte or "", re.I):
            return nom
    return None


def annees(texte: str) -> list[tuple[int, int | None, int, int]]:
    """(annee, seconde annee ou None, debut, fin) : « 2027–28 » donne (2027, 2028)."""
    sortie = []
    for m in _ANNEES.finditer(texte):
        a, b = int(m[1]), m[2] and int(m[2] if len(m[2]) == 4 else m[1][:2] + m[2])
        sortie.append((a, b, m.start(), m.end()) if b is None or a <= b <= a + 60 else (a, None, m.start(), m.start() + 4))
    return sortie


def nombres(texte: str) -> list[dict[str, Any]]:
    """Nombres d'un texte, hors annees et ordinaux, avec leur ordre de grandeur quand il est ecrit."""
    prises = [(d, f) for *_, d, f in annees(texte)]
    sortie = []
    for m in _NOMBRE.finditer(texte):
        if not any(d < m.end() and m.start() < f for d, f in prises):
            valeur = re.sub(r"[\s\u00a0\u202f+]", "", m["n"]).replace("−", "-").replace(",", ".")
            sortie.append({"valeur": abs(Decimal(valeur)), "classe": classe(texte[m.end():m.end() + 16], debut=True),
                           "debut": m.start(), "fin": m.end(), "texte": m["n"]})
    return sortie


def _proj(texte: Any) -> str:
    return T.projection(str(texte if texte is not None else ""))[0].casefold()


def _atteste(n: dict[str, Any], sources: list[dict[str, Any]]) -> bool:
    """Le nombre est-il ecrit la, sans ordre de grandeur contraire ?"""
    return any(n["valeur"] == s["valeur"] and (n["classe"] == s["classe"] or None in (n["classe"], s["classe"])) for s in sources)


def _valeurs(texte: str, unite: str | None) -> list[dict[str, Any]]:
    """Nombres d'une case, avec l'ordre de grandeur de son unite quand la case ne le dit pas."""
    return [{**n, "classe": n["classe"] or classe(unite)} for n in nombres(texte)] or (
        [{"valeur": abs(v), "classe": classe(unite)}] if (v := T.decimal(texte)) is not None else [])


def _prose(envoi: dict[str, Any]) -> str:
    return "\n".join(re.sub(r"\[\[TABLEAU [^\]]*\]\]", "\n", s["text"]) for s in envoi["chunk"]["segments"])


def _rejet(motif: str, **detail: Any) -> dict[str, Any]:
    return {"motif": MOTIF + motif, "detail": detail}


def verifier(p: dict[str, Any], envoi: dict[str, Any]) -> dict[str, Any]:
    """{"motif", "detail"} si la proposition ne peut pas etre gardee ; sinon {"preuve", "citation"} : la reference verifiee
    a joindre a la preuve, et la place de la ligne quand c'est elle qui est citee (None : citation de prose)."""
    texte = f"{p['title']}\n{p['description']}"
    ref = p.get("table_ref")
    if not ref:
        if envoi["change"]:
            ecrits = nombres(_prose(envoi))
            cases = [v for t in envoi["tableaux"].values() for x in t["lignes"] for j, c in enumerate(x["cellules"])
                     for v in _valeurs(c["texte"], T.unite_de(t, x, j))]
            for n in nombres(texte):
                if n["classe"] and not _atteste(n, ecrits) and _atteste(n, cases):
                    return _rejet("montant sans reference de cellule", nombre=n["texte"])
        return {"preuve": None, "citation": None}
    if not isinstance(ref, dict) or not set(ref) <= {"table_id", "row", "cells", "unit"} or not isinstance(ref.get("cells", []), list):
        return _rejet("reference illisible")
    t = envoi["tableaux"].get(ref.get("table_id"))
    if t is None or ref.get("row") not in envoi["lignes"][t["id"]]:
        return _rejet("ligne inconnue", tableau=str(ref.get("table_id")), ligne=str(ref.get("row")))
    ligne = next(x for x in t["lignes"] if x["id"] == ref["row"])
    ou = {"tableau": t["id"], "ligne": ligne["id"]}
    if ligne.get("role") in ("total", "sous_total") or not ligne["libelle"]:
        return _rejet("ligne de total", **ou)
    entetes = t["entetes"][1:] if t["entetes"] else [""] * len(ligne["cellules"])
    citees = []
    for c in ref.get("cells") or []:
        if not isinstance(c, dict) or set(c) != {"column", "value"}:
            return _rejet("reference illisible", **ou)
        colonnes = [j for j, e in enumerate(entetes) if _proj(e) == _proj(c["column"])]
        if len(colonnes) != 1:
            return _rejet("colonne inconnue" if not colonnes else "colonne ambigue", **ou, colonne=str(c["column"]))
        cellule = ligne["cellules"][colonnes[0]]
        if not cellule["texte"] or _proj(cellule["texte"]) != _proj(c["value"]):
            return _rejet("valeur differente de la case", **ou, colonne=entetes[colonnes[0]], attendu=cellule["texte"], recu=str(c["value"]))
        citees.append((colonnes[0], cellule))
    unites = {T.unite_de(t, ligne, j) for j, _ in citees}
    if ref.get("unit") and citees and _proj(ref["unit"]) not in {_proj(u) for u in unites if u}:
        return _rejet("unite differente", **ou, attendu=sorted(u for u in unites if u), recu=str(ref["unit"]))

    cases = [v for j, c in citees for v in _valeurs(c["texte"], T.unite_de(t, ligne, j))]
    titres = " \n ".join(filter(None, [ligne["libelle"], *ligne.get("groupes", []), *t["entetes"], (t.get("titre") or {}).get("texte"), t.get("sous_titre")]))
    prose = _prose(envoi)
    ecrits = nombres(titres) + nombres(prose)
    for n in nombres(texte):
        if _atteste(n, ecrits):
            continue
        memes = [v for v in cases if v["valeur"] == n["valeur"]]
        if not memes:
            ailleurs = any(v["valeur"] == n["valeur"] for x in t["lignes"] for j, c in enumerate(x["cellules"]) for v in _valeurs(c["texte"], None))
            return _rejet("montant d'une autre case" if ailleurs else "montant non atteste", **ou, nombre=n["texte"])
        if n["classe"] and all(v["classe"] is None for v in memes):
            return _rejet("unite absente de la source", **ou, nombre=n["texte"], recu=n["classe"])
        if not _atteste(n, memes):
            return _rejet("unite differente", **ou, nombre=n["texte"], recu=n["classe"])
    connues = {y for a, b, *_ in annees(titres + " \n " + prose) for y in (a, b) if y}
    for a, b, *_ in annees(texte):
        if {a, b or a} - connues:
            return _rejet("annee non attestee", **ou, annee=a)
    faux = _mauvaise_annee(texte, ligne, entetes, t)
    if faux:
        return _rejet("montant d'une autre annee", **ou, **faux)

    libelle, zones = ligne["libelle"], T.zones_ligne(t, ligne)
    brut = _proj(libelle + "".join(c["texte"] for c in ligne["cellules"] if not c.get("reprise")))
    citation = zones[0] if zones and _proj(p["quote"]) in (_proj(libelle), brut) else None
    preuve = {"id": t["id"], "empreinte": T.empreinte(t), "page": t["page"], "ligne": ligne["id"], "libelle": libelle,
              "cellules": [{"colonne": entetes[j], "texte": c["texte"], "unite": T.unite_de(t, ligne, j), "debut": c.get("debut"), "fin": c.get("fin"),
                            **({"segment_id": c["segment_id"]} if c.get("segment_id") else {})} for j, c in citees],
              **{k: ligne[k] for k in ("parent", "composantes") if ligne.get(k)}, **({"citee": True} if citation else {})}
    return {"preuve": preuve, "citation": citation}


def _mauvaise_annee(texte: str, ligne: dict[str, Any], entetes: list[str], t: dict[str, Any]) -> dict[str, Any] | None:
    """Dans une proposition de phrase qui n'a qu'un montant et qu'une annee, le montant doit etre celui de cette colonne."""
    colonnes = {}
    for j, e in enumerate(entetes):
        for a, b, *_ in annees(e):
            colonnes.setdefault((a, b), j)
            colonnes.setdefault((a, None), j)
    if not colonnes:
        return None
    for clause in re.split(r"[;\n]|[.,](?!\d)|\bpuis\b|\bet\b|\bcontre\b", texte):
        ans, montants = annees(clause), nombres(clause)
        if len(ans) == 1 and len(montants) == 1 and (ans[0][0], ans[0][1]) in colonnes:
            j = colonnes[ans[0][0], ans[0][1]]
            case = _valeurs(ligne["cellules"][j]["texte"], T.unite_de(t, ligne, j))
            if all(v["valeur"] != montants[0]["valeur"] for v in case):
                autres = [v["valeur"] for k, c in enumerate(ligne["cellules"]) if k != j for v in _valeurs(c["texte"], None)]
                if montants[0]["valeur"] in autres:
                    return {"annee": entetes[j], "attendu": ligne["cellules"][j]["texte"], "recu": montants[0]["texte"]}
    return None


def citation_refusee(segment_id: str, debut: int, fin: int, citation: str, envoi: dict[str, Any], preuve: dict[str, Any] | None) -> dict[str, Any] | None:
    """Une citation retrouvee dans un tableau sans que sa ligne soit nommee, ou dans un tableau que l'on ne sait pas lire."""
    def touche(zones: list[dict[str, Any]]) -> list[str]:
        return [z["tableau"] for z in zones if z["segment_id"] == segment_id and z["debut"] < fin and debut < z["fin"]]
    if touche(envoi["zones"]):
        return _rejet("citation prise dans un tableau sans sa ligne", tableau=touche(envoi["zones"])[0])
    if touche(envoi["incertains"]) or segment_id in envoi["pages_signalees"] and T.SUITE_NOMBRES.search(citation):
        return _rejet("a verifier, colonnes incertaines", tableau=(touche(envoi["incertains"]) or [segment_id])[0])
    return None


def sans_double_compte(validees: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[tuple[dict[str, Any], dict[str, Any]]]]:
    """Une ligne citee avec une de ses composantes compterait deux fois le meme montant : elle part au controle, ses
    composantes restent. Rend (gardees, [(proposition, rejet)])."""
    def lignes(p: dict[str, Any]) -> tuple[str, dict[str, Any]] | None:
        t = p["evidence"].get("tableau")
        return (t["id"], t) if t and t.get("citee") else None
    presentes = {(i, t["ligne"]) for i, t in filter(None, map(lignes, validees))}
    gardees, ecartees = [], []
    for p in validees:
        ligne = lignes(p)
        dedans = [c for c in ligne[1].get("composantes", []) if (ligne[0], c) in presentes] if ligne else []
        if dedans:
            ecartees.append((p, _rejet("ligne citee avec ses composantes", tableau=ligne[0], ligne=ligne[1]["ligne"], composantes=dedans)))
        else:
            gardees.append(p)
    return gardees, ecartees
