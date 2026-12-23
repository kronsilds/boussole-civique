"""Tableaux des documents : lignes, colonnes, en-tetes et unites, lus dans la geometrie du PDF ou les balises HTML.

Le texte collecte (`corpus_programmes/texts`) aplatit les tableaux : « 10 14 20 20 20 » n'y dit plus quelle annee ni
quelle unite. Ce module relit le document brut et range la structure A COTE du texte (`corpus_programmes/tableaux`) :
segments, empreintes, positions des citations, identifiants et cles de cache ne changent jamais.

Regles :
- aucune valeur n'est calculee, corrigee ni devinee ; chaque cellule porte le texte exact du segment et sa position ;
- un tableau n'est « sur » que si deux lectures independantes disent la meme chose, dans le meme ordre : les cellules
  delimitees par les traits du PDF (pdfplumber) et le texte deja collecte (pypdf) ;
- tout le reste (colonnes ambigues, cellules fusionnees, page scannee, graphique) est signale avec son motif, pour une
  verification humaine : ni affiche, ni envoye au modele.

pdfplumber (MIT) n'est necessaire que pour lire les PDF : sans lui, rien ne casse, l'etape dit qu'elle est indisponible.
"""
from __future__ import annotations

import hashlib
import html.parser
import io
import json
import logging
import re
import unicodedata
from decimal import Decimal
from typing import Any

VERSION = 1            # change la representation, donc les morceaux et les fichiers qui en dependent
SUR, A_VERIFIER, ECARTE = "sur", "a_verifier", "ecarte"
TABLEAU, TABLEAU_TEXTE, GRAPHIQUE = "tableau", "tableau_texte", "graphique"

REGLAGES = {"vertical_strategy": "lines", "horizontal_strategy": "lines"}
MARGE_TITRE = 48       # hauteur, en points, ou l'on cherche le titre au-dessus du tableau
COLONNE_MIN = 8        # une bande plus etroite est un bord dessine, pas une colonne

MOINS = "-−‐‑"
ESPACES = " \u00a0\u202f\u2009"
# les espaces ne separent que des milliers : « 10 14 » est fait de deux nombres, pas de mille quatorze
NOMBRE = re.compile(rf"[{MOINS}+±~≈]?\s?(?:\d{{1,3}}(?:[{ESPACES}]\d{{3}})+|\d+)(?:[.,]\d+)?")
SUFFIXE = r"(?:%|€|\$|pts?|points?|M€|Md€|Mds?€?|Mds? ?€|k€|millions?|milliards?|euros?|d['’]euros?|/an|par an|\*+|\(\d\))"
CHIFFRE = re.compile(rf"\(?(?P<n>{NOMBRE.pattern})\)?(?:\s*{SUFFIXE})*", re.I)
ANNEE = re.compile(r"(?:19|20)\d\d(?:\s*[-–—/]\s*(?:(?:19|20)?\d\d))?(?:\s*\(.{1,30}\))?")
VIDE = re.compile(r"[-–—./\s]*|n\.?\s?[acds]\.?|nd|ns", re.I)
UNITE = re.compile(
    r"\(?\s*(?:montants?\s+)?(?:en|unité\s*:)\s+(?:%|pourcentage|points?|millions?|milliards?|milliers?|Mds?|M€|Md€|k€|euros?|€)"
    r"(?:\s*(?:d['’]\s*)?(?:euros?|€|de\s+(?:tonnes|personnes|logements|PIB)|du\s+PIB))?[^\n;:,.()]{0,25}\)?"
    r"|\(\s*(?:%[^()]{0,20}|Mds?\s*(?:€|d?['’]?\s*euros?)?|M€|k€|€|euros?)\s*\)", re.I)
TOTAL = re.compile(r"\b(?:sous[- ])?t ?ota(?:l|ux|le|les)\b|^ensemble$", re.I)


def normalise(texte: str) -> str:
    return " ".join((texte or "").split())


# --- Correspondance avec le texte collecte ----------------------------------------------------------------------------

_UNIS = str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "`": "'", "´": "'", "“": '"', "”": '"', "«": '"', "»": '"',
                       "−": "-", "‐": "-", "‑": "-", "–": "-", "—": "-"})


def projection(texte: str) -> tuple[str, list[int]]:
    """Texte sans espaces, ligatures et apostrophes unifiees, avec la place d'origine de chaque caractere. A la difference
    de la recherche des citations, les tirets sont gardes : dans une cellule, « -5,5 » n'est pas « 5,5 »."""
    sortie: list[str] = []
    places: list[int] = []
    for i, original in enumerate(texte):
        for c in unicodedata.normalize("NFKC", original).translate(_UNIS):
            if c.isspace() or c in "\xad\u200b\ufeff\u2060":
                continue
            sortie.append(c)
            places.append(i)
    return "".join(sortie), places


def _occurrences(aiguille: str, meule: str) -> list[int]:
    places, i = [], meule.find(aiguille)
    while i >= 0:
        places.append(i)
        i = meule.find(aiguille, i + 1)
    return places


BALISES = r"(?:<[^<>]{0,400}>)*"


def aligner(lignes: list[list[dict[str, Any]]], segments: list[dict[str, Any]], *, entre: str = "",
            depuis: int = 0) -> tuple[list[dict[str, Any]], int] | None:
    """Place chaque cellule dans le texte collecte : toutes, ligne par ligne, d'un seul tenant et a un seul endroit.
    Remplace leur texte par celui du segment et pose `segment_id`, `debut`, `fin`. Rend les places du tableau, une par
    segment, et la fin en caracteres projetes ; None si l'ordre ou un caractere differe. `entre` : ce qui peut separer
    deux cellules (balises du HTML echappe). `depuis` : pour un tableau repete dans la page, chercher apres le precedent."""
    suite = [c for ligne in lignes for c in ligne if c["texte"] and not c.get("reprise") and not c.get("a_part")]
    bloc, bornes = "", []
    for seg in segments:
        bornes.append(len(bloc))
        bloc += seg["text"] + "\n"
    projete, places = projection(bloc)
    voulus = [projection(c["texte"])[0] for c in suite]
    if not any(voulus):
        return None
    motif = re.compile(entre.join(f"({re.escape(v)})" for v in voulus)) if entre and len(voulus) <= 900 else None
    if motif:
        trouves = list(motif.finditer(projete, depuis))
        debuts = [[m.start(k + 1) for k in range(len(voulus))] for m in trouves]
    else:
        debuts = []
        for i in _occurrences("".join(voulus), projete):
            if i >= depuis:
                rang = []
                for v in voulus:
                    rang.append(i)
                    i += len(v)
                debuts.append(rang)
    if not debuts or (len(debuts) > 1 and len(segments) == 1 and len("".join(voulus)) < 60):
        return None   # un petit tableau trouve deux fois : on ne sait pas lequel ; un long est le meme texte repete
    zones: dict[str, dict[str, Any]] = {}
    for cellule, voulu, i in zip(suite, voulus, debuts[0]):
        debut, fin = places[i], places[i + len(voulu) - 1] + 1
        n = max(k for k, x in enumerate(bornes) if x <= debut)
        seg, base = segments[n], bornes[n]
        if fin - base <= len(seg["text"]):   # une cellule de deux paragraphes tient sur deux segments : pas de place unique
            cellule.update(segment_id=seg["id"], debut=debut - base, fin=fin - base, texte=bloc[debut:fin])
        for k in range(n, len(segments)):
            if bornes[k] >= fin:
                break
            d, f = max(debut - bornes[k], 0), min(fin - bornes[k], len(segments[k]["text"]))
            z = zones.setdefault(segments[k]["id"], {"segment_id": segments[k]["id"], "debut": d, "fin": f})
            z["debut"], z["fin"] = min(z["debut"], d), max(z["fin"], f)
    return list(zones.values()), debuts[0][-1] + len(voulus[-1])


def aligner_corps(lignes: list[list[dict[str, Any]]], n: int, g: int, segments: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int] | None:
    """Second essai : les lignes de donnees (intitules et valeurs) se suivent d'un seul tenant, mais les en-tetes ou les
    groupes sont ecrits ailleurs dans la meme page. Chacun doit y etre, mot pour mot, hors des lignes placees."""
    regles = [lambda j, c: c.get("hauteur", 1) > 1, lambda j, c: j < g,
              lambda j, c: j < g and not TOTAL.search(c["texte"])]
    for regle in regles:
        a_part = [c for i, ligne in enumerate(lignes) for j, c in enumerate(ligne) if i < n or regle(j, c)]
        for c in a_part:
            c["a_part"] = True
        places = aligner(lignes, segments)
        for c in a_part:
            c.pop("a_part")
        if places is None:
            continue
        zones = {z["segment_id"]: z for z in places[0]}
        reste = []
        for seg in segments:
            z = zones.get(seg["id"])
            reste += [projection(x)[0] for x in ((seg["text"][:z["debut"]], seg["text"][z["fin"]:]) if z else (seg["text"],))]
        if all(any(projection(c["texte"])[0] in r for r in reste) for c in a_part if c["texte"]):
            return places
    return None


# --- Lecture des cellules ---------------------------------------------------------------------------------------------

def est_annee(texte: str) -> bool:
    return bool(ANNEE.fullmatch(normalise(texte)))


def est_vide(texte: str) -> bool:
    return bool(VIDE.fullmatch(normalise(texte)))


def est_nombre(texte: str) -> bool:
    return bool(CHIFFRE.fullmatch(normalise(texte)))


def decimal(texte: str) -> Decimal | None:
    """Valeur exacte d'une cellule d'un seul nombre (controles seulement, jamais affichee)."""
    m = CHIFFRE.fullmatch(normalise(texte))
    if not m:
        return None
    brut = re.sub(rf"[{ESPACES}+±~≈]", "", m["n"]).replace(",", ".")
    for c in MOINS:
        brut = brut.replace(c, "-")
    return Decimal(brut) if brut.count(".") <= 1 else None


def _lignes_entete(lignes: list[list[dict[str, Any]]]) -> int:
    """Nombre de lignes d'en-tete : 1 si la premiere ne porte que des intitules (annees comprises) et se distingue des
    suivantes, par ses valeurs ou par son aspect ; 0 si rien ne le montre."""
    if len(lignes) < 2:
        return 0
    tete, corps = lignes[0], lignes[1:]
    if all(c.get("th") for c in tete if c["texte"]) and any(c["texte"] for c in tete):
        return 1
    if any(not c["texte"] and not c.get("reprise") for c in tete[1:]) or any(
            re.match(rf"[{MOINS}+(~≈]?\s?\d", c["texte"]) and not est_annee(c["texte"]) for c in tete[1:]):
        return 0
    for j in range(1, len(tete)):
        valeurs = [ligne[j]["texte"] for ligne in corps if j < len(ligne) and ligne[j]["texte"]]
        if valeurs and sum(bool(re.match(rf"[{MOINS}+(~]?\s?\d", v)) for v in valeurs) >= .6 * len(valeurs):
            return 1
    aspect = {(c.get("gras"), c.get("fond")) for c in tete if c["texte"]}
    autres = {(c.get("gras"), c.get("fond")) for c in corps[0] if c["texte"]}
    return 1 if len(aspect) == 1 and aspect.isdisjoint(autres) else 0


def _unite(*candidats: tuple[str, str]) -> dict[str, str] | None:
    for texte, origine in candidats:
        m = UNITE.search(texte or "")
        if m:
            return {"texte": normalise(m[0]).strip("() "), "origine": origine}
    return None


def _bornes(texte: str) -> tuple[Decimal, Decimal] | None:
    """(valeur, valeur) d'un nombre, ou les deux bornes d'un intervalle (« 12,5 à 15,7 Md€ »)."""
    v = decimal(texte)
    if v is not None:
        return v, v
    m = re.fullmatch(rf"({NOMBRE.pattern})\s*(?:à|a|-|–)\s*({NOMBRE.pattern})((?:\s*{SUFFIXE})*)", normalise(texte), re.I)
    if not m or est_annee(texte):
        return None
    x, y = decimal(m[1]), decimal(m[2])
    return (x, y) if x is not None and y is not None and x <= y else None


def _somme(parent: list[tuple[Decimal, Decimal] | None], lignes: list[list[tuple[Decimal, Decimal] | None]]) -> str | None:
    """« exacte » si chaque colonne du parent est la somme des lignes, « arrondis » si l'ecart tient dans les arrondis,
    « faible » si l'addition est exacte mais que toutes les colonnes repetent la meme egalite."""
    pire = "exacte"
    egalites = set()
    for j, p in enumerate(parent):
        colonne = [x[j] for x in lignes]
        if p is None or any(v is None for v in colonne):
            return None
        for borne in (0, 1):
            valeurs = [v[borne] for v in colonne]
            if p[borne]:
                egalites.add((p[borne], *valeurs))
            ecart = abs(p[borne] - sum(valeurs))
            if ecart:
                pas = max(Decimal(1).scaleb(v.as_tuple().exponent) for v in [p[borne], *valeurs])
                if ecart > pas / 2 * (len(valeurs) + 1):
                    return None
                pire = "arrondis"
    if not egalites:
        return None
    return "faible" if len(egalites) == 1 and pire == "exacte" else None if len(egalites) == 1 else pire


def hierarchie(t: dict[str, Any]) -> None:
    """Lignes parentes et composantes, pour ne pas compter deux fois un montant. Une ligne n'est dite parente que si
    l'addition est exacte sur des colonnes differentes, ou si le fond des lignes confirme une addition exacte mais
    repetee, ou exacte aux arrondis pres. Un total ecrit en bas est compare aux lignes qui le precedent. Sinon rien n'est
    affirme. Les valeurs ne sont jamais modifiees."""
    corps = t["lignes"]
    colonnes = [j for j in range(len(corps[0]["cellules"]))
                if all(_bornes(x["cellules"][j]["texte"]) for x in corps if x["cellules"][j]["texte"])
                and sum(bool(x["cellules"][j]["texte"]) for x in corps) >= .6 * len(corps)] if corps else []
    if not colonnes:
        return
    valeurs = [[_bornes(x["cellules"][j]["texte"]) for j in colonnes] for x in corps]

    def lier(parent: int, enfants: list[int], preuve: str) -> None:
        corps[parent]["composantes"] = [corps[e]["id"] for e in enfants]
        corps[parent]["preuve_somme"] = preuve
        for e in enfants:
            corps[e]["parent"] = corps[parent]["id"]

    racines: list[int] = []
    for i in range(len(corps) - 1, -1, -1):
        for k in range(2, len(racines) + 1):
            enfants = racines[:k]
            preuve = _somme(valeurs[i], [valeurs[e] for e in enfants])
            if preuve in ("arrondis", "faible"):
                fonds = {corps[e]["fond"] for e in enfants}
                suivant = corps[racines[k]]["fond"] if k < len(racines) else corps[i]["fond"]
                if len(fonds) != 1 or corps[i]["fond"] in fonds or suivant in fonds:
                    continue
            if preuve and not corps[i].get("sans_intitule"):
                lier(i, enfants, "exacte" if preuve == "exacte" else "arrondis et fond" if preuve == "arrondis" else "exacte et fond")
                racines = racines[k:]
                break
        racines.insert(0, i)
    # totaux et sous-totaux ecrits sous leurs lignes : dits par l'intitule, ou sans intitule en fin de groupe
    for i, ligne in enumerate(corps):
        total = ligne.get("role") == "total"
        if ligne.get("composantes") or ligne.get("parent") or not (total or ligne.get("sans_intitule")):
            continue
        enfants: list[int] = []
        for e in range(i - 1, -1, -1):   # en remontant : un sous-total s'arrete au precedent, un total prend les sous-totaux
            if corps[e].get("role") in ("total", "dont") or (not total and corps[e].get("sans_intitule")):
                break
            if not corps[e].get("parent"):
                enfants.insert(0, e)
        preuve = _somme(valeurs[i], [valeurs[e] for e in enfants]) if enfants and (total or len(corps[i]["cellules"]) > 0) else None
        if preuve:
            lier(i, enfants, "arrondis" if preuve == "arrondis" else "exacte")
            if not total:
                ligne["role"] = "sous_total"


def _separer_bandeaux(lignes: list[list[dict[str, Any]]]) -> tuple[list[list[dict[str, Any]]], list[str], list[str]]:
    """Lignes d'une seule cellule sur toute la largeur : titre au-dessus, notes en dessous. Au milieu, elles restent."""
    largeur = len(lignes[0])
    def bandeau(ligne: list[dict[str, Any]]) -> bool:
        return bool(ligne[0]["texte"]) and ligne[0].get("largeur", 1) == largeur
    haut = 0
    while haut < len(lignes) and bandeau(lignes[haut]):
        haut += 1
    bas = len(lignes)
    while bas > haut and bandeau(lignes[bas - 1]):
        bas -= 1
    return lignes[haut:bas], [normalise(x[0]["texte"]) for x in lignes[:haut]], [normalise(x[0]["texte"]) for x in lignes[bas:]]


def _groupes(lignes: list[list[dict[str, Any]]], n: int) -> int:
    """Nombre de premieres colonnes qui ne portent que des groupes : du texte dont une cellule au moins couvre plusieurs
    lignes, suivi d'une colonne d'intitules ligne par ligne."""
    g = 0
    while g + 2 < len(lignes[0]) + (g > 0):
        colonne = [ligne[g] for ligne in lignes[n:]]
        ecrites = [c for c in colonne if c["texte"] and not c.get("reprise")]
        if not any(c.get("hauteur", 1) > 1 for c in ecrites) or any(est_nombre(c["texte"]) for c in ecrites):
            break
        g += 1
    return g


def assembler(lignes: list[list[dict[str, Any]]], *, page: int | None, segments: list[dict[str, Any]], methode: str,
              titre: dict[str, Any] | None, motifs: list[str], bbox: list[float] | None = None, entetes_lues: int | None = None,
              entre: str = "", depuis: int = 0, abscisses: list[float] | None = None) -> dict[str, Any] | None:
    """Tableau range : en-tetes, unites, groupes, lignes, hierarchie, places dans le texte, etat et motifs. `entetes_lues` :
    nombre de lignes d'en-tete quand la source le dit (thead, th)."""
    motifs = list(motifs)
    places = aligner(lignes, segments, entre=entre, depuis=depuis)
    haut: list[str] = []
    notes: list[str] = []
    if methode == "pdf-traits":
        lignes, haut, notes = _separer_bandeaux(lignes)
        if len(lignes) < 2:
            return None
    n = _lignes_entete(lignes) if entetes_lues is None else entetes_lues
    g = _groupes(lignes, n)
    if places is None and not entre:
        places = aligner_corps(lignes, n, g, segments)
        if places:
            motifs.append("ordre_different")
    if places is None:
        motifs.append("texte_different")
    entetes = [" · ".join(dict.fromkeys(normalise(ligne[j]["texte"]) for ligne in lignes[:n] if normalise(ligne[j]["texte"])))
               for j in range(len(lignes[0]))] if n else []
    if n and methode == "pdf-traits":   # un en-tete large vaut pour toutes les colonnes qu'il couvre
        for j, c in enumerate(lignes[0]):
            for k in range(j + 1, j + c.get("largeur", 1)):
                entetes[k] = entetes[k] or entetes[j]
    corps = lignes[n:]
    montants = [c for ligne in corps for c in ligne[g + 1:] if re.search(r"\d", c["texte"])]
    texte_entier = "".join(c["texte"] for ligne in lignes for c in ligne)
    lisibles = sum(ch.isalnum() for ch in texte_entier)
    if lisibles < .6 * len(re.sub(r"\s", "", texte_entier)):
        motifs.append("texte_illisible")
    cle_valeur = not n and len(lignes[0]) - g == 2 and len(corps) >= 2 and all(
        ligne[g]["texte"] and re.search(rf"\d.*(?:%|€|euros?|millions?|milliards?)", ligne[g + 1]["texte"], re.I) for ligne in corps)
    if not n and not cle_valeur:
        motifs.append("sans_entete")
    if n and len(set(entetes[g + 1:])) != len(entetes[g + 1:]):
        motifs.append("entetes_repetes")
    if any(len(re.findall(r"(?<![\d,.])\d[\d.,]*", normalise(c["texte"]))) > 1 and not NOMBRE.fullmatch(normalise(c["texte"]))
           and re.fullmatch(rf"[{MOINS}\d{ESPACES}.,%]+", normalise(c["texte"])) for c in montants):
        motifs.append("plusieurs_nombres_par_cellule")
    unite = _unite((entetes[g] if entetes else "", "cellule d'angle"), *((x, "titre du tableau") for x in haut),
                   ((titre or {}).get("texte", ""), "titre"))
    par_colonne = [_unite_colonne(e) for e in entetes[g + 1:]] or [None] * (len(lignes[0]) - g - 1)
    principal = places[0][0]["segment_id"] if places else segments[0]["id"] if len(segments) == 1 else None
    rangees, sans_unite, courants = [], False, [""] * g
    for i, ligne in enumerate(corps):
        for j in range(g):   # une case vide que rien ne couvre (groupe coupe par la page) n'herite pas du groupe precedent
            if ligne[j]["texte"] or not ligne[j].get("couvert"):
                courants[j] = normalise(ligne[j]["texte"])
        tete, groupes = ligne[g], list(courants)
        if g and not tete["texte"]:   # intitule qui commence dans les colonnes de groupes : « Total », ou une ligne entiere
            k = next((k for k in range(g) if ligne[k]["texte"] and (ligne[k].get("largeur", 1) > g - k or TOTAL.search(ligne[k]["texte"]))), None)
            if k is not None:
                tete, groupes = ligne[k], [*courants[:k], *[""] * (g - k)]
        libelle = normalise(tete["texte"])
        propre = UNITE.search(libelle)
        cellules = []
        for j, c in enumerate(ligne[g + 1:]):
            cellules.append({"texte": normalise(c["texte"]), **{k: c[k] for k in ("debut", "fin", "largeur", "hauteur", "reprise") if c.get(k)},
                             **({"segment_id": c["segment_id"]} if c.get("segment_id") not in (None, principal) else {})})
            intitule = entetes[g + 1 + j] if entetes else ""
            if est_nombre(c["texte"]) and not re.search(r"[%€$]|euro|million|milliard|Mds?\b", c["texte"], re.I) and not propre \
                    and unite is None and not par_colonne[j] and (not intitule or est_annee(intitule)):
                sans_unite = True
        bornes = [c for c in ligne[g:] if c.get("segment_id") == principal and c.get("debut") is not None]
        rangees.append({
            "id": f"L{i + 1}", "libelle": libelle, "cellules": cellules,
            **({"groupes": groupes} if g else {}),
            **({"unite": normalise(propre[0]).strip("() ")} if propre else {}),
            **({"role": "total"} if TOTAL.search(libelle) or any(TOTAL.search(normalise(c["texte"])) for c in ligne[:g])
               or any(re.fullmatch(r"(?:sous[- ])?totaux?|total\s*:?", normalise(c["texte"]), re.I) for c in ligne[g + 1:])
               else {"role": "dont"} if re.match(r"dont\b", libelle, re.I) else {}),
            **({"sans_intitule": True} if not libelle else {}),
            "gras": bool(tete.get("gras") or not libelle and any(c.get("gras") for c in ligne)), "fond": tete.get("fond"),
            **({"debut": min(c["debut"] for c in bornes), "fin": max(c["fin"] for c in bornes)} if bornes else {}),
            **({"libelle_debut": tete["debut"], "libelle_fin": tete["fin"]} if tete.get("debut") is not None else {}),
            **({"segment_id": tete["segment_id"]} if tete.get("segment_id") not in (None, principal) else {})})
    if any(c.get("largeur", 1) > 1 or c.get("hauteur", 1) > 1 for i, ligne in enumerate(lignes) for j, c in enumerate(ligne)
           if not (i < n and j + c.get("largeur", 1) <= g + 1) and not j < g):
        motifs.append("cellules_fusionnees")
    if sans_unite:
        motifs.append("unite_absente")
    t = {"id": "", "segment_id": principal, "page": page, "methode": methode, "genre": TABLEAU if montants else TABLEAU_TEXTE,
         "bbox": bbox, "titre": titre or ({"texte": " · ".join(haut), "origine": "première ligne du tableau"} if haut else None),
         "unite": unite, "entetes": entetes[g:], "lignes": rangees, "places": places[0] if places else [], "motifs": motifs}
    if titre and haut:
        t["sous_titre"] = " · ".join(haut)
    if g:
        t["entetes_groupes"] = entetes[:g]
    if any(par_colonne):
        t["unites_colonnes"] = [u and u["texte"] for u in par_colonne]
    if notes:
        t["notes"] = notes
    if abscisses:
        t["abscisses"] = [round(x, 1) for x in abscisses]
    hierarchie(t)
    if any(x.get("sans_intitule") and x.get("role") != "sous_total" for x in rangees):
        motifs.append("ligne_sans_libelle")
    if _mise_en_page(lignes, motifs):
        motifs.append("mise_en_page")
    juger(t)
    if places:
        t["_suite"] = places[1]
    return t


def _unite_colonne(intitule: str) -> dict[str, str] | None:
    if re.fullmatch(r"(?:en\s+)?(?:%|€|M€|Md€|Mds\s?€|k€|euros?|millions? d['’]euros|milliards? d['’]euros)", normalise(intitule), re.I):
        return {"texte": normalise(intitule), "origine": "en-tête de colonne"}
    return _unite((intitule, "en-tête de colonne"))


def _mise_en_page(lignes: list[list[dict[str, Any]]], motifs: list[str]) -> bool:
    """Couverture, encadre, jeu de lettres : une grille dessinee sans donnees en lignes et colonnes."""
    ecrites = [c["texte"] for ligne in lignes for c in ligne if c["texte"]]
    if ecrites and all(len(x) <= 2 and not re.search(r"\d", x) for x in ecrites):
        return True
    chiffrees = sum(bool(re.match(rf"[{MOINS}+(~≈]?\s?\d", c["texte"])) for ligne in lignes for c in ligne[1:])
    trous = {"texte_hors_cellule", "cellule_absente", "ligne_sans_libelle"} & set(motifs)
    return chiffrees < 3 and ("texte_different" in motifs and bool(trous) or len(trous) >= 2)


def juger(t: dict[str, Any]) -> None:
    """Etat du tableau d'apres ses motifs."""
    t["motifs"] = motifs = list(dict.fromkeys(t["motifs"]))
    bloquants = set(motifs) - INFORMATIFS - ({"cellules_fusionnees"} if t["methode"].startswith("html") else set())
    t["etat"] = ECARTE if "mise_en_page" in motifs else A_VERIFIER if bloquants else SUR


# Motifs dits au lecteur sans empecher l'usage du tableau : la structure est sure, une information manque dans la source.
INFORMATIFS = {"unite_absente", "titre_dessine", "ordre_different", "suite", "texte_hors_page"}
MOTIFS = {
    "ordre_different": "les en-têtes ou les groupes sont écrits ailleurs dans le texte de la page ; les lignes, elles, se suivent",
    "suite": "suite du tableau précédent : mêmes colonnes, en-têtes repris de lui",
    "texte_hors_page": "le fichier contient aussi du texte hors du cadre visible de la page",
    "texte_illisible": "la police du document ne donne pas de texte lisible",
    "grille_partielle": "le tableau continue au-delà de la partie quadrillée",
    "mise_en_page": "encadré, couverture ou jeu : la grille ne porte pas de données en lignes et colonnes",
    "texte_different": "les cellules ne redonnent pas exactement le texte collecté, dans le même ordre",
    "sans_entete": "aucune ligne d'en-tête reconnue",
    "entetes_repetes": "deux colonnes portent le même intitulé",
    "plusieurs_nombres_par_cellule": "une cellule contient plusieurs nombres : colonnes peut-être mal séparées",
    "ligne_sans_libelle": "une ligne n'a pas d'intitulé et n'est pas un sous-total vérifié",
    "cellules_fusionnees": "des cellules s'étendent sur plusieurs lignes ou colonnes",
    "cellule_absente": "la grille a un trou : une cellule n'est pas délimitée",
    "texte_hors_cellule": "du texte du tableau n'est dans aucune cellule",
    "texte_a_cheval": "un mot chevauche deux cellules",
    "page_sans_texte": "page scannée ou lue par OCR : la géométrie des cellules n'est pas connue",
    "lecture_impossible": "la géométrie de la page n'a pas pu être lue",
    "suite_de_nombres": "suite de nombres hors de tout tableau (sommaire, téléphone, numéros de pages…)",
    "graphique": "données d'un graphique, pas un tableau",
    "colonnes_sans_traits": "tableau probable sans traits verticaux : la séparation des colonnes serait une hypothèse",
    "texte_vertical": "du texte est écrit verticalement",
    "tableau_imbrique": "un tableau en contient un autre",
    "html_echappe": "tableau écrit en HTML échappé dans la page",
    "unite_absente": "l'unité n'est pas écrite dans le tableau ni juste au-dessus",
    "titre_dessine": "le titre est dessiné dans la page, il n'est pas dans le texte du document",
}


# --- PDF --------------------------------------------------------------------------------------------------------------

def disponible() -> bool:
    try:
        import pdfplumber  # noqa: F401
    except ModuleNotFoundError:
        return False
    return True


def _couleur(valeur: Any) -> str | None:
    """Couleur de fond arrondie (gris, RVB ou CMJN) ; le blanc et l'absence de fond se valent."""
    if valeur is None:
        return None
    composantes = [float(x) for x in (valeur if isinstance(valeur, (list, tuple)) else [valeur]) if isinstance(x, (int, float))]
    if not composantes or (len(composantes) in (1, 3) and min(composantes) > .985) or (len(composantes) == 4 and max(composantes) < .015):
        return None
    return "-".join(f"{x:.2f}" for x in composantes)


def _sans_fonds_invisibles(page: Any) -> Any:
    """Page sans les rectangles qu'on ne voit pas : meme couleur que le rectangle plus grand qui les contient. Certains
    logiciels en posent un par ligne de texte ; pris pour des bords, ils couperaient un intitule en plusieurs rangees."""
    par_couleur: dict[Any, list[dict[str, Any]]] = {}
    for r in page.rects:
        if r.get("fill") and not r.get("stroke"):
            par_couleur.setdefault(str(r.get("non_stroking_color")), []).append(r)
    caches = set()
    for groupe in par_couleur.values():
        if len(groupe) > 4000:   # dessin, pas un tableau
            continue
        groupe.sort(key=lambda r: -(r["x1"] - r["x0"]) * (r["bottom"] - r["top"]))
        for i, r in enumerate(groupe):
            for g in groupe[:i]:
                if g["x0"] - 1 <= r["x0"] and r["x1"] <= g["x1"] + 1 and g["top"] - 1 <= r["top"] and r["bottom"] <= g["bottom"] + 1 \
                        and (g["x1"] - g["x0"]) * (g["bottom"] - g["top"]) > 1.05 * (r["x1"] - r["x0"]) * (r["bottom"] - r["top"]):
                    caches.add((r["x0"], r["top"], r["x1"], r["bottom"]))
                    break
    if not caches:
        return page
    return page.filter(lambda o: o["object_type"] != "rect" or (o["x0"], o["top"], o["x1"], o["bottom"]) not in caches)


def _texte(chars: list[dict[str, Any]]) -> str:
    from pdfplumber.utils import extract_text
    return extract_text(chars, x_tolerance_ratio=.18, y_tolerance=3) if chars else ""


def _dans(c: dict[str, Any], b: tuple[float, float, float, float]) -> bool:
    x, y = (c["x0"] + c["x1"]) / 2, (c["top"] + c["bottom"]) / 2
    return b[0] <= x < b[2] and b[1] <= y < b[3]


def _matrice(table: Any, chars: list[dict[str, Any]], fonds: list[dict[str, Any]]) -> tuple[list[list[dict[str, Any]]], list[str], list[float]]:
    """Cellules d'une grille : lignes et colonnes logiques, sans les bandes vides que dessinent les bords."""
    motifs: list[str] = []
    boites = [c for c in table.cells if c[2] - c[0] > 1.5 and c[3] - c[1] > 1.5]   # un trait double n'est pas une cellule
    if not boites:
        return [], motifs, []
    xs, ys = sorted({c[0] for c in boites}), sorted({c[1] for c in boites})
    fin_x, fin_y = max(c[2] for c in boites), max(c[3] for c in boites)
    bords_x, bords_y = [*xs, fin_x], [*ys, fin_y]
    occupation: dict[tuple[int, int], int] = {}
    cellules = []
    for n, b in enumerate(boites):
        c0, c1 = xs.index(b[0]), max(j for j, x in enumerate(bords_x[:-1]) if x < b[2] - 1) + 1
        l0, l1 = ys.index(b[1]), max(i for i, y in enumerate(bords_y[:-1]) if y < b[3] - 1) + 1
        dedans = [c for c in chars if _dans(c, b)]
        visibles = [c for c in dedans if not c["text"].isspace()]
        fond = [f for f in fonds if f["x0"] <= (b[0] + b[2]) / 2 <= f["x1"] and f["top"] <= (b[1] + b[3]) / 2 <= f["bottom"]]
        cellules.append({"l0": l0, "l1": l1, "c0": c0, "c1": c1, "texte": normalise(_texte(dedans)), "bbox": b,
                         "gras": bool(visibles) and all("bold" in c["fontname"].lower() or "black" in c["fontname"].lower() for c in visibles),
                         "fond": _couleur(min(fond, key=lambda f: (f["x1"] - f["x0"]) * (f["bottom"] - f["top"])).get("non_stroking_color")) if fond else None})
        for i in range(l0, l1):
            for j in range(c0, c1):
                occupation[i, j] = n
    places = {id(c) for b in boites for c in chars if _dans(c, b)}
    x0, y0, x1, y1 = table.bbox
    if any(id(c) not in places and not c["text"].isspace() for c in chars if _dans(c, (x0, y0, x1, y1))):
        motifs.append("texte_hors_cellule")
    cols, ligs = list(range(len(xs))), list(range(len(ys)))
    # une bande n'est gardee que si une cellule ecrite y commence ; sinon c'est un bord ou un espace
    ecrites = [c for c in cellules if c["texte"]]
    cols = [j for j in cols if any(c["c0"] == j for c in ecrites)]
    ligs = [i for i in ligs if any(c["l0"] == i for c in ecrites)]
    # bandes voisines d'une meme colonne : l'intitule commence tantot dans l'une, tantot dans l'autre
    j = 0
    alias: dict[int, int] = {}
    while j + 1 < len(cols):
        a, b = cols[j], cols[j + 1]
        if bords_x[b] - bords_x[a] <= COLONNE_MIN and not any(
                any(c["c0"] == a and c["l0"] == i for c in ecrites) and any(c["c0"] == b and c["l0"] == i for c in ecrites) for i in ligs):
            alias[b] = a
            cols.pop(j + 1)
        else:
            j += 1
    grille: list[list[dict[str, Any]]] = []
    for i in ligs:
        rangee = []
        for j in cols:
            c = next((c for c in ecrites if c["l0"] == i and alias.get(c["c0"], c["c0"]) == j), None)
            if c is None:
                n = occupation.get((i, j))
                couvre = cellules[n] if n is not None else None
                if couvre is None:
                    motifs.append("cellule_absente")
                a_gauche = bool(couvre and couvre["texte"] and couvre["l0"] == i and couvre["c0"] < j)
                rangee.append({"texte": "", "couvert": bool(couvre and couvre["texte"] and couvre["l0"] < i), "bbox": None,
                               **({"reprise": True} if a_gauche else {}),
                               "fond": (couvre or {}).get("fond"), "gras": False})
                continue
            largeur = sum(c["c0"] <= k < c["c1"] for k in cols)
            hauteur = sum(c["l0"] <= k < c["l1"] for k in ligs)
            rangee.append({"texte": c["texte"], "bbox": c["bbox"], "gras": c["gras"], "fond": c["fond"],
                           "largeur": max(largeur, 1), "hauteur": max(hauteur, 1)})
        grille.append(rangee)
    # intitule coupe par des fonds de paragraphe : la suite n'a que sa premiere colonne, les autres viennent d'au-dessus
    fusion: list[list[dict[str, Any]]] = []
    for rangee in grille:
        if fusion and rangee[0]["texte"] and len(rangee) > 1 and all(c.get("couvert") for c in rangee[1:]):
            tete = fusion[-1]
            tete[0]["texte"] = normalise(tete[0]["texte"] + " " + rangee[0]["texte"])
            for c in tete[1:]:
                c["hauteur"] = max(1, c.get("hauteur", 1) - 1)
            continue
        fusion.append(rangee)
    for rangee in fusion:
        for c in rangee:
            for k in ("largeur", "hauteur"):
                if c.get(k, 1) <= 1:
                    c.pop(k, None)
    return fusion, list(dict.fromkeys(motifs)), [bords_x[j] for j in cols]


def _titre(page: Any, bbox: tuple[float, float, float, float], chars: list[dict[str, Any]], segment: dict[str, Any],
           corps: float) -> tuple[dict[str, Any] | None, bool]:
    """Titre ecrit juste au-dessus (gras, ou plus grand que le texte courant), avec sa place dans le segment ; et si un
    titre dessine (contours, sans texte) s'y trouve aussi."""
    x0, haut, x1, _ = bbox
    zone = [c for c in chars if haut - 3 * MARGE_TITRE <= c["top"] and c["bottom"] <= haut + 2 and x0 - 20 <= c["x0"] and c["x1"] <= x1 + 20]
    rangs: list[list[dict[str, Any]]] = []
    for c in sorted(zone, key=lambda c: (round(c["bottom"]), c["x0"])):
        if rangs and abs(rangs[-1][-1]["bottom"] - c["bottom"]) <= 3:
            rangs[-1].append(c)
        else:
            rangs.append([c])
    gardes: list[list[dict[str, Any]]] = []
    for rang in reversed(rangs):
        visibles = [c for c in rang if not c["text"].isspace()]
        if not visibles:
            continue
        fort = all(any(m in c["fontname"].lower() for m in ("bold", "black", "heavy")) for c in visibles) or \
            min(c["size"] for c in visibles) >= corps * 1.15
        if gardes:
            suivante = [c for c in gardes[0] if not c["text"].isspace()]
            proche = min(c["top"] for c in suivante) - max(c["bottom"] for c in visibles) <= visibles[0]["size"]
            pareille = abs(suivante[0]["size"] - visibles[0]["size"]) <= 1 and {c["fontname"] for c in suivante} & {c["fontname"] for c in visibles}
        else:
            proche, pareille = haut - max(c["bottom"] for c in visibles) <= MARGE_TITRE, True
        if not fort or not proche or not pareille:
            break
        gardes.insert(0, rang)
    dessine = sum(1 for k in page.curves if haut - MARGE_TITRE * 1.6 <= k["top"] and k["bottom"] <= haut + 2) >= 8
    if not gardes:
        return None, dessine
    texte = normalise(" ".join(_texte(r) for r in gardes))
    trouves = _occurrences(projection(texte)[0], projection(segment["text"])[0])
    if len(texte) < 4 or len(texte) > 200 or len(gardes) > 3 or len(trouves) != 1:
        return None, dessine
    places = projection(segment["text"])[1]
    debut, fin = places[trouves[0]], places[trouves[0] + len(projection(texte)[0]) - 1] + 1
    return {"texte": segment["text"][debut:fin], "origine": "texte au-dessus du tableau", "debut": debut, "fin": fin}, dessine


def _graphique(page: Any, bbox: tuple[float, float, float, float], lignes: list[list[dict[str, Any]]]) -> bool:
    """Un repere d'axes ou des barres dessinent parfois une grille : courbes nombreuses dans la zone et cellules vides."""
    x0, y0, x1, y1 = bbox
    courbes = [c for c in page.curves if x0 <= c["x0"] and c["x1"] <= x1 and y0 <= c["top"] and c["bottom"] <= y1
               and (c["x1"] - c["x0"]) > .2 * (x1 - x0) and (c["bottom"] - c["top"]) > 5]
    cases = [c for ligne in lignes for c in ligne]
    vides = sum(not c["texte"] for c in cases) / max(len(cases), 1)
    return bool(courbes) and vides > .3 or vides > .6


def _imprimes_deux_fois(chars: list[dict[str, Any]]) -> set[int]:
    """Caracteres superposes a un caractere identique deja ecrit (faux gras, calque repete). Deux lettres doubles d'un mot,
    « ll », se suivent dans le fichier et ne sont pas au meme endroit : elles restent."""
    vus: dict[tuple[str, int, int], list[tuple[int, dict[str, Any]]]] = {}
    doubles = set()
    for i, c in enumerate(chars):
        if c["text"].isspace():
            continue
        x, y = round(c["x0"] / 2), round(c["top"] / 2)
        for cle in ((c["text"], x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):
            if any((ecart := max(abs(c["x0"] - v["x0"]), abs(c["top"] - v["top"]))) <= .35 or i - j > 1 and ecart <= 1.5 for j, v in vus.get(cle, [])):
                doubles.add(id(c))
                break
        else:
            vus.setdefault((c["text"], x, y), []).append((i, c))
    return doubles


def page_visible(page: Any) -> tuple[Any, float]:
    """Page reduite a ce qu'on voit : sans le texte hors du cadre (une feuille de calcul exportee peut y laisser les autres
    pages) ni les caracteres imprimes deux fois au meme endroit. Rend aussi la part du texte qui etait hors du cadre."""
    x0, y0, x1, y1 = page.bbox
    chars = page.chars
    ecrits = [c for c in chars if not c["text"].isspace()]
    dehors = {id(c) for c in ecrits if not _dans(c, (x0 - 1, y0 - 1, x1 + 1, y1 + 1))}
    retires = dehors | _imprimes_deux_fois([c for c in chars if id(c) not in dehors])
    if retires:
        page = page.filter(lambda o: o["object_type"] != "char" or id(o) not in retires)
    return page, len(dehors) / max(len(ecrits), 1)


def _grille_partielle(page: Any, bbox: tuple[float, float, float, float], chars: list[dict[str, Any]],
                      autres: list[tuple[float, float, float, float]]) -> bool:
    """D'autres filets de meme largeur, separes du tableau par du texte : seule une partie du tableau est quadrillee.
    `autres` : les tableaux voisins, dont les filets ne comptent pas."""
    x0, y0, x1, y1 = bbox
    par_hauteur: dict[int, list[tuple[float, float]]] = {}
    for e in page.edges:
        y = e["top"]
        if e["orientation"] == "h" and e["x0"] >= x0 - 4 and e["x1"] <= x1 + 4 and (y0 - 60 <= y < y0 - 8 or y1 + 8 < y <= y1 + 60) \
                and not any(b[1] - 2 <= y <= b[3] + 2 for b in autres):
            par_hauteur.setdefault(round(y), []).append((e["x0"], e["x1"]))
    for y, morceaux in par_hauteur.items():
        couvert, fin = 0.0, x0
        for a, b in sorted(morceaux):
            couvert += max(0.0, b - max(a, fin))
            fin = max(fin, b)
        bande = (y, y0) if y < y0 else (y1, y)
        if couvert >= .85 * (x1 - x0) and any(_dans(c, (x0, bande[0], x1, bande[1])) and not c["text"].isspace() for c in chars):
            return True
    return False


def tableaux_page(page: Any, segment: dict[str, Any], hors_page: float = 0.0) -> list[dict[str, Any]]:
    chars = page.chars
    if not chars:
        return []
    fonds = [r for r in page.rects if r.get("fill") and r["x1"] - r["x0"] > 8 and r["bottom"] - r["top"] > 8]
    sortie, boites = [], []
    x0, y0, x1, y1 = page.bbox
    trouvees = _sans_fonds_invisibles(page).find_tables(REGLAGES)
    for table in trouvees:
        if table.bbox[1] >= y1 or table.bbox[3] <= y0:
            continue
        lignes, motifs, abscisses = _matrice(table, chars, fonds)
        if len(lignes) < 2 or len(lignes[0]) < 2:
            continue
        if any(b[0] - 2 <= table.bbox[0] and b[1] - 2 <= table.bbox[1] and b[2] + 2 >= table.bbox[2] and b[3] + 2 >= table.bbox[3] for b in boites):
            motifs.append("tableau_imbrique")
        boites.append(table.bbox)
        tailles = sorted(round(c["size"], 1) for c in chars if not c["text"].isspace() and not _dans(c, table.bbox))
        titre, dessine = _titre(page, table.bbox, chars, segment, tailles[len(tailles) // 2] if len(tailles) > 60 else 10.0)
        if dessine:
            motifs.append("titre_dessine")
        if hors_page:
            motifs.append("texte_hors_page")
        if _grille_partielle(page, table.bbox, chars, [t.bbox for t in trouvees if t is not table]):
            motifs.append("grille_partielle")
        if any(not c.get("upright", True) for c in chars if _dans(c, table.bbox)):
            motifs.append("texte_vertical")
        graphique = _graphique(page, table.bbox, lignes) or "texte_vertical" in motifs
        t = assembler(lignes, page=segment.get("page"), segments=[segment], methode="pdf-traits", titre=titre,
                      motifs=motifs, bbox=[round(float(x), 1) for x in table.bbox], abscisses=abscisses)
        if t is None:
            continue
        if graphique and "mise_en_page" not in t["motifs"] and t["etat"] != SUR:
            t["genre"] = GRAPHIQUE
            t["motifs"].append("graphique")
        sortie.append(t)
    return sortie


def _reprendre_entetes(tableaux: list[dict[str, Any]]) -> None:
    """Tableau qui continue sur la page suivante sans repeter ses en-tetes : memes colonnes, aux memes abscisses."""
    for avant, t in zip(tableaux, tableaux[1:]):
        if "sans_entete" not in t["motifs"] or not avant["entetes"] or "texte_different" in avant["motifs"] or not t.get("abscisses") \
                or t["page"] - avant["page"] not in (0, 1) or len(t["abscisses"]) != len(avant["abscisses"]) \
                or any(abs(x - y) > 3 for x, y in zip(t["abscisses"], avant["abscisses"])) or len(t["entetes_groupes"] if t.get("entetes_groupes") else t["lignes"][0].get("groupes", [])) != len(avant.get("entetes_groupes", [])):
            continue
        for k in ("entetes", "entetes_groupes", "unite", "unites_colonnes"):
            if avant.get(k):
                t[k] = avant[k]
        t["suite_de"] = {"page": avant["page"], "bbox": avant["bbox"]}
        t["motifs"] = [m for m in t["motifs"] if m not in ("sans_entete", "unite_absente")] + ["suite"]
        juger(t)


def _repetitions(tableaux: list[dict[str, Any]], segments: list[dict[str, Any]]) -> None:
    """Autres endroits du document ou le texte d'un tableau revient mot pour mot (feuille entiere cachee dans chaque page)."""
    projetes = [(s, *projection(s["text"])) for s in segments]
    for t in tableaux:
        if t["etat"] != SUR or len(t["places"]) != 1:
            continue
        z = t["places"][0]
        texte = next(s["text"] for s in segments if s["id"] == z["segment_id"])[z["debut"]:z["fin"]]
        voulu = projection(texte)[0]
        ailleurs = []
        for s, p, places in projetes if len(voulu) >= 60 else []:
            for i in _occurrences(voulu, p):
                d, f = places[i], places[i + len(voulu) - 1] + 1
                if (s["id"], d) != (z["segment_id"], z["debut"]):
                    ailleurs.append({"segment_id": s["id"], "debut": d, "fin": f})
        if ailleurs:
            t["repetitions"] = ailleurs


def numeroter(tableaux: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rangs: dict[str, int] = {}
    for t in tableaux:
        t.pop("_suite", None)
        base = t["segment_id"] or "hors-texte"
        rangs[base] = n = rangs.get(base, 0) + 1
        t["id"] = f"{base}-t{n}"
    return tableaux


# --- HTML -------------------------------------------------------------------------------------------------------------

class TableauxHTML(html.parser.HTMLParser):
    """Tables de la page, avec leurs cellules fusionnees et la zone d'en-tete ; memes zones ignorees que le texte collecte."""
    IGNOREES = {"script", "style", "nav", "footer", "header", "noscript", "svg", "form"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ignorees: list[str] = []
        self.pile: list[dict[str, Any]] = []
        self.tables: list[dict[str, Any]] = []
        self.echappes: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.ignorees:
            if tag == self.ignorees[-1]:
                self.ignorees.append(tag)
            return
        if tag in self.IGNOREES:
            self.ignorees.append(tag)
        elif tag == "table":
            for t in self.pile:
                t["imbrique"] = True
            self.pile.append({"rangs": [], "entete": 0, "zone": "", "legende": "", "imbrique": bool(self.pile), "ouverte": None})
        elif self.pile:
            t, a = self.pile[-1], {k: v or "" for k, v in attrs}
            if tag in ("thead", "tbody", "tfoot", "caption"):
                t["zone"] = tag
            elif tag == "tr":
                t["rangs"].append([])
                t["ouverte"] = None
                t["entete"] += t["zone"] == "thead"
            elif tag in ("td", "th"):
                if not t["rangs"]:
                    t["rangs"].append([])
                t["ouverte"] = {"morceaux": [], "th": tag == "th" or t["zone"] == "thead", "gras": tag == "th", "fond": None,
                                "largeur": self._nombre(a.get("colspan")), "hauteur": self._nombre(a.get("rowspan"))}
                t["rangs"][-1].append(t["ouverte"])
            elif t["ouverte"] is not None and tag in ("p", "div", "br", "li"):
                t["ouverte"]["morceaux"].append(" ")

    @staticmethod
    def _nombre(valeur: str | None) -> int:
        return max(1, min(int(valeur), 60)) if (valeur or "").strip().isdigit() else 1

    def handle_endtag(self, tag: str) -> None:
        if self.ignorees:
            if tag == self.ignorees[-1]:
                self.ignorees.pop()
            return
        if not self.pile:
            return
        if tag == "table":
            self.tables.append(self.pile.pop())
        elif tag in ("thead", "tbody", "tfoot", "caption"):
            self.pile[-1]["zone"] = ""
        elif tag in ("td", "th", "tr"):
            self.pile[-1]["ouverte"] = None

    def handle_data(self, data: str) -> None:
        if self.ignorees:
            return
        if self.pile:
            t = self.pile[-1]
            if t["zone"] == "caption":
                t["legende"] += data
            elif t["ouverte"] is not None:
                t["ouverte"]["morceaux"].append(data)
        elif re.search(r"<table\b", data, re.I):
            self.echappes.append(data)


def _deplier(rangs: list[list[dict[str, Any]]]) -> list[list[dict[str, Any]]]:
    """Grille complete : une cellule fusionnee occupe toutes ses places ; seule la premiere porte la valeur, les autres
    sont marquees « reprise » pour qu'aucun montant ne paraisse deux fois."""
    grille: dict[tuple[int, int], dict[str, Any]] = {}
    for i, rang in enumerate(rangs):
        j = 0
        for c in rang:
            while (i, j) in grille:
                j += 1
            texte = normalise("".join(c["morceaux"]))
            hauteur = min(c["hauteur"], len(rangs) - i)
            for y in range(hauteur):
                for x in range(c["largeur"]):
                    premiere = not x and not y
                    grille[i + y, j + x] = {"texte": texte, "th": c["th"], "gras": c["gras"], "fond": None,
                                            **({} if premiere else {"reprise": True}),
                                            **({"largeur": c["largeur"]} if premiere and c["largeur"] > 1 else {}),
                                            **({"hauteur": hauteur} if premiere and hauteur > 1 else {})}
            j += c["largeur"]
    largeur = max((j for _, j in grille), default=-1) + 1
    return [[grille.get((i, j), {"texte": "", "manque": True}) for j in range(largeur)] for i in range(len(rangs))]


def decoder(payload: bytes) -> str:
    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError:
        m = re.search(rb"charset=[\"']?([\w-]+)", payload[:4096], re.I)
        try:
            return payload.decode(m[1].decode("ascii") if m else "cp1252", errors="replace")
        except LookupError:
            return payload.decode("utf-8", errors="replace")


def extraire_html(payload: bytes, segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    lecteur = TableauxHTML()
    lecteur.feed(decoder(payload))
    lecteur.close()
    sources = [(t, "html-table", "") for t in lecteur.tables]
    for texte in lecteur.echappes:   # « &lt;table&gt; » : le texte collecte garde les balises, visibles
        interne = TableauxHTML()
        interne.feed(texte)
        interne.close()
        sources += [(t, "html-echappe", BALISES) for t in interne.tables]
    sortie, suite = [], 0
    for t, methode, entre in sources:
        lignes = [rang for rang in _deplier([r for r in t["rangs"] if r]) if any(c["texte"] for c in rang)]
        if len(lignes) < 2 or len(lignes[0]) < 2 or t["imbrique"] and not any(c["texte"] for c in lignes[0]):
            continue
        n = t["entete"] or next((i for i, rang in enumerate(lignes) if not all(c.get("th") for c in rang if c["texte"])), 0)
        motifs = ["tableau_imbrique"] if t["imbrique"] else []
        if any(c.get("manque") for rang in lignes for c in rang):
            motifs.append("cellule_absente")
        legende = normalise(t["legende"])
        x = assembler(lignes, page=None, segments=segments, methode=methode, motifs=motifs, entre=entre, depuis=suite,
                      titre={"texte": legende, "origine": "légende du tableau"} if legende else None,
                      entetes_lues=n if 0 < n < len(lignes) else None)
        suite = x.get("_suite", suite)
        sortie.append(x)
    return numeroter(sortie)


# --- Ce qui ressemble a des donnees sans etre un tableau lisible -------------------------------------------------------

SUITE_NOMBRES = re.compile(r"(?:(?<=\s)|^)[-−+]?\d+(?:[.,]\d+)?%?(?:\s+[-−+]?\d+(?:[.,]\d+)?%?){3,}(?=\s|$)")
LEGENDE = re.compile(r"\btableau\s+(?:n[°o]\s*)?\d+\s*[:.–-]", re.I)


def signaler_page(page: Any, segment: dict[str, Any], tableaux: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Ce qu'une page montre hors des tableaux lus : colonnes ou filets sans traits verticaux, legende « Tableau 2 : »,
    graphique, ou simple suite de nombres. Rien n'est reconstitue ; la page est signalee, avec ce qui a ete vu."""
    texte = segment["text"]
    zones = [z for t in tableaux for z in t["places"]]
    suites = [m for m in SUITE_NOMBRES.finditer(texte) if not any(z["debut"] <= m.start() < z["fin"] for z in zones)]
    legendes = [] if any(t["etat"] == SUR for t in tableaux) else list(LEGENDE.finditer(texte))
    boites = [t["bbox"] for t in tableaux if t["bbox"]]
    filets = _filets(_sans_fonds_invisibles(page), boites) if page is not None else 0
    if not suites and not legendes and filets < 4:
        return None
    alignees = _colonnes_alignees(page, boites) if page is not None else 0
    traces = page is not None and (len(page.curves) >= 8 or len(page.lines) >= 8)
    dit_graphique = bool(re.search(r"\bgraphiques?\b", texte, re.I))
    if re.match(r"\s*(?:sommaire|table des mati[eè]res)\b", texte, re.I) and not legendes:
        filets = 0   # un sommaire a des filets et des numeros de page, pas de donnees
    if page is None:
        motif = "page_sans_texte"
    elif legendes or (filets >= 4 or alignees >= 3) and not dit_graphique:
        motif = "colonnes_sans_traits"
    elif suites and (dit_graphique or traces or re.search(r"\bSources?\s*:", texte)):
        motif = "graphique"
    elif suites:
        motif = "suite_de_nombres"
    else:
        return None
    vu = max(suites, key=lambda m: m.end() - m.start()) if suites else legendes[0] if legendes else None
    extrait = texte[max(0, vu.start() - 40):vu.end() + 60] if vu else texte[:120]
    return {"page": segment.get("page"), "segment_id": segment["id"], "genre": GRAPHIQUE if motif == "graphique" else "indetermine",
            "motifs": [motif], "lignes_alignees": alignees, "filets": filets, "extrait": extrait[:220]}


def _filets(page: Any, exclues: list[list[float]]) -> int:
    """Nombre de filets horizontaux de meme largeur, espaces de une a six lignes de texte, hors des tableaux lus."""
    groupes: dict[tuple[int, int], set[int]] = {}
    for e in page.edges:
        if e["orientation"] == "h" and e["x1"] - e["x0"] > 150 and not any(b[1] - 4 <= e["top"] <= b[3] + 4 for b in exclues):
            groupes.setdefault((round(e["x0"] / 4), round(e["x1"] / 4)), set()).add(round(e["top"]))
    mots = page.extract_words() if groupes else []
    meilleur = 0
    for (x0, x1), hauteurs in groupes.items():
        tops = sorted(hauteurs)
        suite = 1
        for a, b in zip(tops, tops[1:]):
            if 9 <= b - a <= 75 and any(a <= (m["top"] + m["bottom"]) / 2 <= b and m["x0"] < x0 * 4 + (x1 - x0) * 1.4 for m in mots) \
                    and any(a <= (m["top"] + m["bottom"]) / 2 <= b and m["x0"] > x0 * 4 + (x1 - x0) * 2 for m in mots):
                suite += 1
                meilleur = max(meilleur, suite)
            elif b - a > 3:
                suite = 1
    return meilleur


def _colonnes_alignees(page: Any, exclues: list[list[float]]) -> int:
    """Plus longue suite de lignes voisines dont trois nombres au moins tombent aux memes abscisses."""
    mots = [m for m in page.extract_words(x_tolerance_ratio=.18, keep_blank_chars=False) if re.fullmatch(r"[-−+]?\d[\d.,]*%?", m["text"])
            and not any(b[0] <= m["x0"] <= b[2] and b[1] <= m["top"] <= b[3] for b in exclues)]
    rangs: list[list[dict[str, Any]]] = []
    for m in sorted(mots, key=lambda m: (m["top"], m["x0"])):
        if rangs and abs(rangs[-1][0]["top"] - m["top"]) <= 3:
            rangs[-1].append(m)
        else:
            rangs.append([m])
    rangs = [r for r in rangs if len(r) >= 3]
    meilleure = suite = 1 if rangs else 0
    for a, b in zip(rangs, rangs[1:]):
        communs = sum(any(abs((x["x0"] + x["x1"]) - (y["x0"] + y["x1"])) <= 12 for y in b) for x in a)
        suite = suite + 1 if communs >= 3 and b[0]["top"] - a[0]["top"] <= 60 else 1
        meilleure = max(meilleure, suite)
    return meilleure


# --- Un document ------------------------------------------------------------------------------------------------------

def lire_document(payload: bytes, segments: list[dict[str, Any]], pages: set[int] | None = None) -> dict[str, list[dict[str, Any]]]:
    """{"tableaux", "signalements"} d'un document deja collecte. Ne modifie ni les segments ni le document."""
    if not payload.lstrip().startswith(b"%PDF"):
        return {"tableaux": extraire_html(payload, segments), "signalements": []}
    import pdfplumber
    logging.getLogger("pdfminer").setLevel(logging.ERROR)
    par_page = {s.get("page"): s for s in segments}
    tableaux, signalements = [], []

    def signaler(segment: dict[str, Any], motif: str, extrait: str, genre: str = "indetermine") -> None:
        signalements.append({"page": segment.get("page"), "segment_id": segment["id"], "genre": genre, "motifs": [motif],
                             "lignes_alignees": 0, "extrait": extrait[:220]})

    with pdfplumber.open(io.BytesIO(payload)) as pdf:
        for n, brute in enumerate(pdf.pages, 1):
            segment = par_page.get(n)
            if segment is None or (pages is not None and n not in pages):
                continue
            lue_par_ocr = str(segment.get("source_method", "")).startswith("openrouter:")
            try:
                page, dehors = page_visible(brute)
                de_la_page = [] if lue_par_ocr else tableaux_page(page, segment, dehors)
                signal = signaler_page(None if lue_par_ocr else page, segment, de_la_page)
            except Exception as exc:   # une page illisible pour la geometrie ne doit ni arreter la collecte, ni passer inapercue
                signaler(segment, "lecture_impossible", f"{type(exc).__name__}: {exc}")
                continue
            tableaux += de_la_page
            if signal:
                signalements.append(signal)
            if dehors > .05 and not lue_par_ocr:
                signaler(segment, "texte_hors_page", f"{round(dehors * 100)} % des caractères du fichier sont hors du cadre visible de cette page")
            brute.close()
    _reprendre_entetes(tableaux)
    _repetitions(tableaux, segments)
    return {"tableaux": numeroter(tableaux), "signalements": signalements}


# --- Representations derivees : jamais lues a la place de la structure -----------------------------------------------

def empreinte(t: dict[str, Any]) -> str:
    """Contenu et place du tableau : une verification humaine ne vaut que pour ce qui a ete vu."""
    vu = [t["segment_id"], t["entetes"], t.get("entetes_groupes"), t.get("unites_colonnes"), (t.get("unite") or {}).get("texte"), t["places"],
          [[x["libelle"], x.get("groupes"), [c["texte"] for c in x["cellules"]]] for x in t["lignes"]]]
    return hashlib.sha256(json.dumps(vu, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def zones_ligne(t: dict[str, Any], ligne: dict[str, Any]) -> list[dict[str, Any]]:
    """Places de la ligne dans le texte collecte, une par segment (une ligne HTML peut en couvrir plusieurs)."""
    zones: dict[str, dict[str, Any]] = {}
    morceaux = [(ligne.get("segment_id"), ligne.get("libelle_debut"), ligne.get("libelle_fin"))] + [
        (c.get("segment_id"), c.get("debut"), c.get("fin")) for c in ligne["cellules"]]
    for seg, d, f in morceaux:
        if d is not None:
            z = zones.setdefault(seg or t["segment_id"], {"segment_id": seg or t["segment_id"], "debut": d, "fin": f})
            z["debut"], z["fin"] = min(z["debut"], d), max(z["fin"], f)
    return list(zones.values())


def unite_de(t: dict[str, Any], ligne: dict[str, Any], j: int) -> str | None:
    """Unite ecrite dans la source pour une cellule : celle de sa ligne, sinon de sa colonne, sinon du tableau."""
    par_colonne = t.get("unites_colonnes") or []
    return ligne.get("unite") or (par_colonne[j] if j < len(par_colonne) else None) or (t.get("unite") or {}).get("texte")


def relations(t: dict[str, Any], gardees: set[str] | None = None) -> list[str]:
    """Phrases sur les lignes qui en additionnent d'autres, pour ne pas compter deux fois un montant."""
    sortie = []
    for x in t["lignes"]:
        if x.get("composantes") and (gardees is None or x["id"] in gardees or gardees & set(x["composantes"])):
            sortie.append(f"{x['id']} additionne {', '.join(x['composantes'])}" + (" (aux arrondis pres)" if "arrondis" in x["preuve_somme"] else ""))
    return sortie


def _case(texte: str) -> str:
    """Texte d'une case Markdown : rien n'y ferme la case ni n'y ouvre une balise."""
    return normalise(texte).replace("\\", "\\\\").replace("|", "\\|").replace("<", "&lt;")


def markdown(t: dict[str, Any], gardees: list[str] | None = None, *, reperes: bool = True, entete: bool = True) -> str:
    """Tableau Markdown derive de la structure : titre et unite repetes, une ligne du document par ligne, cases vides
    laissees vides, cellule fusionnee ecrite une seule fois. `gardees` : lignes d'un morceau ; `reperes` : leurs numeros."""
    g = max((len(x.get("groupes", [])) for x in t["lignes"]), default=0)
    largeur = max((len(x["cellules"]) for x in t["lignes"]), default=0)
    titres_groupes = (t.get("entetes_groupes") or []) + [""] * g
    entetes = t["entetes"] or [""] * (largeur + 1)
    rangs = [(["Ligne"] if reperes else []) + [_case(x) for x in titres_groupes[:g]] + [_case(x) for x in entetes]]
    rangs.append(["---"] * len(rangs[0]))
    for x in t["lignes"]:
        if gardees is None or x["id"] in gardees:
            cases = [c["texte"] for c in x["cellules"]]
            rangs.append(([x["id"]] if reperes else []) + [_case(v) for v in (x.get("groupes") or [""] * g)]
                         + [_case(x["libelle"])] + [_case(v) for v in cases])
    tete = []
    if entete:
        titre = " · ".join(v for v in ((t.get("titre") or {}).get("texte"), t.get("sous_titre")) if v)
        if titre:
            tete.append(f"Titre : {normalise(titre)}")
        if t.get("unite"):
            tete.append(f"Unité : {t['unite']['texte']}")
    corps = "\n".join("| " + " | ".join(r) + " |" for r in rangs)
    return ("\n".join(tete) + "\n\n" if tete else "") + corps
