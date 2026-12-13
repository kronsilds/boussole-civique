"""Tirage cible de la relecture humaine (decision du 2026-12-13) : 40 fiches sur ce que la v8 change et que les deux autres
tirages voient peu. Commande : python .\\relecture_q2_2027.py aleatoire --tirage ciblee [--graine N] [--forcer]

- **Menages, 30 fiches** : 8 aides ouvertes ou retirees selon le statut, lues sans effet sur les menages
  (`Q2.aide_sans_effet`) ; 22 mesures dont la reponse publiee touche le budget des menages, 2 par statut de la question v8
  `statut_menages` (A3), l'une aux revenus disputes entre les deux lecteurs (motif d'arbitrage « revenus »), l'autre non.
- **Societe, 10 fiches** : mesures sans bloc societe en v7, sur ce que la condition `a_soc` reecrite (A1) peut faire entrer :
  4 sur la police (unites, armes, controle), 2 sur les peines, 4 sur la vie en ligne. Les mots-cles suivent le texte de
  A1 : un premier tirage par sujet seulement ne ramenait que des effectifs et des constructions de prisons (refait le
  2026-12-13, avant toute relecture ; les 30 fiches des menages n'ont pas change).

Le statut et le sujet sont approches par mots-cles, pour repartir les fiches seulement : ce ne sont pas des reponses, et la
page ne les montre pas. Dans chaque case, le candidat le moins servi passe d'abord. **Echantillon non representatif** : il
compare des lectures entre elles, il ne donne aucun taux d'ensemble ; jamais fusionne avec le tirage au hasard.

Page publiee : https://claude.ai/artifact/XPyV5uBcoeNoWZfCsJBhkE (privee ; memes capacites et meme collecte des reponses que les deux autres).

Les mesures deja relues ou a relire (tirages au hasard et par axe, desaccords, etalons) sont exclues. Dossier
`runs/relecture_q2_2027/ciblee/`, identifiants `ciblee:<uid>`, questions v8 des le depart. Aucun appel, base non modifiee.
"""
from __future__ import annotations

import random
import re
from collections import Counter
from pathlib import Path
from typing import Any

import questionnaire_q2_2027 as Q2

GRAINE = 20271213
AIDES = 8
SUJETS = {"police": 4, "peines": 2, "en_ligne": 4}

_I = re.IGNORECASE
# Statuts de `statut_menages` (v8), cherches dans le titre ; un titre qui en nomme plusieurs n'est pas range.
STATUTS = {
    "salaries": re.compile(r"\bsalari[ée]|\bSMIC\b|\bsalaires?\b|heures supp", _I),
    "fonctionnaires": re.compile(r"fonctionnaire|agents? publics?|enseignant|professeur|soignant|infirmi|policier|militaire|point d.indice", _I),
    "independants": re.compile(r"ind[ée]pendants?\b|artisan|commer[çc]ant|entrepreneur|professions? lib[ée]rale", _I),
    "agriculteurs": re.compile(r"agricult|agricole|[ée]leveur|p[êe]cheur|paysan", _I),
    "retraites": re.compile(r"retrait[ée]|\bpensions?\b(?! alimentaire)|minimum vieillesse|\bASPA\b", _I),
    "jeunes": re.compile(r"[ée]tudiant|\bjeunes?\b|apprenti|stagiaire|\bbourses?\b|lyc[ée]en", _I),
    "familles": re.compile(r"famil|\bparent|enfant|cong[ée] (?:parental|maternit|paternit|de naissance)|cr[èe]che|natalit|cantine", _I),
    "locataires": re.compile(r"locataire|\bloyers?\b|\bAPL\b|logements? socia|\bHLM\b", _I),
    "proprietaires": re.compile(r"propri[ée]taire|taxe fonci|h[ée]rit|succession|[ée]pargn|patrimoine|donation|\bISF\b|\bIFI\b", _I),
    "chomeurs_allocataires": re.compile(r"ch[ôo]m|\bRSA\b|minima sociaux|allocataire|demandeurs? d.emploi|\bAAH\b", _I),
}
# Sujets que `a_soc` reecrite (A1) nomme, cherches dans le titre et le resume : methodes, unites, armes et controle de la
# police ; execution des peines ; regles sur ce qu'on publie, voit ou garde prive en ligne.
MOTS_SUJETS = {
    "police": re.compile(r"(?-i:\bBRAV|\bBACs?\b|\bLBD\b|\bIGPN\b|\bOPJ\b)|brigades? anticriminalit|violences polici|"
                         r"d[ée]ontologie (?:polici|de la police)|r[ée]f[ée]rence d[ée]ontologique|armement des polices|"
                         r"police judiciaire aux|contr[ôo]les? d.identit|maintien de l.ordre", _I),
    "peines": re.compile(r"(?:am[ée]nagements?|remises?|ex[ée]cution|application) (?:de |des )(?:courtes )?peines?|"
                         r"lib[ée]ration conditionnelle|peines? planchers?|courtes peines|peines r[ée]elles", _I),
    "en_ligne": re.compile(r"(?=.*(?:r[ée]seaux sociaux|plateformes?|en ligne|donn[ée]es))(?=.*(?:donn[ée]es personnelles|"
                           r"donn[ée]es hors de France|addicti|algorithmes?\b|deepfake|anonymat|\bmineurs?\b|retirer|[ée]diteur|"
                           r"responsab|interdi\w+ (?:avant|aux moins de) \d+ ans))(?!.*(?:\btax|publicit|manuels|m[ée]dias d.information))", _I | re.S),
}


def statut_approche(titre: str) -> str | None:
    """Statut nomme par le titre ; « tous » si aucun, None si plusieurs (mesure non rangee)."""
    vus = [k for k, p in STATUTS.items() if p.search(titre or "")]
    return "tous" if not vus else vus[0] if len(vus) == 1 else None


def cases(pop: list[dict[str, Any]], mesures: dict[str, dict[str, Any]], exclus: set[str]) -> dict[str, list[dict[str, Any]]]:
    """Vivier de chaque case, hors `exclus`. Les textes sont ceux de la derniere version, que la page montre."""
    import relecture_aleatoire_q2_2027 as RA
    out: dict[str, list[dict[str, Any]]] = {"aides": []}
    for s in (*STATUTS, "tous"):
        out[f"menages|{s}|dispute"], out[f"menages|{s}|accord"] = [], []
    out.update({f"societe|{s}": [] for s in SUJETS})
    for x in pop:
        if x["uid"] in exclus:
            continue
        m = mesures[x["uid"]]
        v, a = m["versions"][-1], m.get("annotation") or {}
        r, titre, texte = a.get("reponses") or {}, v.get("title") or "", f"{v.get('title')} {v.get('description')}"
        if Q2.aide_sans_effet(r, texte):
            out["aides"].append(x)
        elif RA.bloc_ouvert(r, "a_menages"):
            s = statut_approche(titre)
            if s:
                out[f"menages|{s}|{'dispute' if 'revenus' in (a.get('arbitrage') or []) else 'accord'}"].append(x)
        elif not RA.bloc_ouvert(r, "a_soc"):
            s = next((k for k, p in MOTS_SUJETS.items() if p.search(texte)), None)
            if s:
                out[f"societe|{s}"].append(x)
    return out


def tirer(viviers: dict[str, list[dict[str, Any]]], graine: int = GRAINE) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Tirage reproductible. Case de statut vide : l'autre case du meme statut donne la fiche manquante."""
    hasard = random.Random(graine)
    par_candidat: Counter[str] = Counter()
    pris: set[str] = set()
    tires: list[dict[str, Any]] = []

    def prendre(case: str, k: int) -> int:
        reste = sorted((x for x in viviers.get(case, []) if x["uid"] not in pris), key=lambda x: x["uid"])
        hasard.shuffle(reste)
        n = 0
        while reste and n < k:
            x = min(reste, key=lambda x: par_candidat[x["candidat"]])   # a egalite : ordre du melange
            reste.remove(x)
            pris.add(x["uid"])
            par_candidat[x["candidat"]] += 1
            tires.append({**x, "strate": case, "axe": case.split("|")[0]})
            n += 1
        return n

    statuts = sorted({c.split("|")[1] for c in viviers if c.startswith("menages|")},
                     key=lambda s: (sum(len(viviers[f"menages|{s}|{d}"]) for d in ("dispute", "accord")), s))
    for s in statuts:   # les statuts les plus rares d'abord
        a, b = f"menages|{s}|dispute", f"menages|{s}|accord"
        manque_a, manque_b = 1 - prendre(a, 1), 1 - prendre(b, 1)
        if manque_a:
            prendre(b, manque_a)
        if manque_b:
            prendre(a, manque_b)
    prendre("aides", AIDES)
    for s, k in SUJETS.items():
        prendre(f"societe|{s}", k)
    hasard.shuffle(tires)
    prevu = AIDES + 2 * len(statuts) + sum(SUJETS.values())
    return tires, {"graine": graine, "taille": len(tires), "taille_prevue": prevu, "representatif": False,
                   "strates": {c: {"vivier": len(v), "fiches": sum(x["strate"] == c for x in tires)} for c, v in viviers.items()},
                   "par_candidat": dict(sorted(par_candidat.items())), "arbitrees": sum(x["arbitree"] for x in tires)}


def deja_relues(racine: Path) -> set[str]:
    """Mesures des autres lots de relecture : au hasard, par axe, desaccords, etalons (q2 et v8)."""
    lots = racine / "runs" / "relecture_q2_2027"
    fichiers = [lots / "aleatoire" / "tirage.json", lots / "axes" / "tirage.json", lots / "donnees.json",
                lots / "etalons_v8" / "donnees.json", racine / "donnees" / "etalons_q2_2027.json",
                racine / "donnees" / "etalons_q2_v8_2027.json"]
    return {u for f in fichiers if f.exists() for u in re.findall(r"\bm-[a-z][a-z-]*-\d+\b", f.read_text(encoding="utf-8"))}
