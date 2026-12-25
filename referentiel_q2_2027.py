#!/usr/bin/env python3
"""Referentiel Q2 v8 a deux juges : gel, tirage, lots aveugles, controles. Gratuit, aucun appel de modele, aucune ecriture
hors de `runs/referentiel_q2_v8_a15/`. Le tirage et le pilote restent dans `runs/referentiel_q2_v8/` (v8 d'origine), jamais reecrit.
Protocole preenregistre : docs/notes/referentiel_q2_v8_2027.md.

    python referentiel_q2_2027.py preparer  --racine DOSSIER     # une seule fois : gel, base de sondage, tirage, lots, pilote publie (fait)
    python referentiel_q2_2027.py refaire   --racine DOSSIER     # memes fiches et memes textes, avec le questionnaire amende (A15), sans le pilote
    python referentiel_q2_2027.py controler --racine DOSSIER     # completude, fuites, reproductibilite, lectures deja payees
    python referentiel_q2_2027.py publier   --racine DOSSIER lot-01 [lot-02 ...]
    python referentiel_q2_2027.py copie-juge --racine DOSSIER --vers DOSSIER_NEUTRE   # copie du partage hors du depot

Aucune reponse de modele, note publiee ou divergence n'est lue pour choisir une fiche : la population vient du statut et
du role des propositions, le reste vient de leur texte.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import random
import re
import secrets
import shutil
import subprocess
import sys
import types
from collections import Counter, defaultdict
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import arbitrage_q2_2027 as ARB
import essai_q2_2027 as E
import lecture_q2_2027 as L
import questionnaire_2027 as Q1
import questionnaire_q2_2027 as Q2
import referentiel_retour_2027 as RR

ORIGINE = Path("runs") / "referentiel_q2_v8"        # v8 d'origine : tirage, pilote, calibration de A15 ; lecture seule
SORTIE = Path("runs") / "referentiel_q2_v8_a15"    # version gelee avec A15
PARTAGE, PRIVE = SORTIE / "partage", SORTIE / "prive_ne_pas_ouvrir"
ICI = Path(__file__).resolve().parent
FORMAT_LOT, FORMAT_QUESTIONNAIRE = "referentiel-q2-v8/lot/1", "referentiel-q2-v8/questionnaire/1"
GRAINE = 20261225
N_P, PAR_DOMAINE, CONF_PAR_DOMAINE = 108, 6, 2          # P : une fiche sur trois en confirmation
TAILLE_LOT, N_PILOTE_P, N_DIFFICULTE = 12, 6, 12
PILOTE_E = ("droits_statut", "alliances", "defense", "etrangers", "institutions", "revenus")   # une fiche chacun
SEUIL_SENS, SEUIL_MOTS, DISTANCE_PASSAGE = .84, .60, 1200
# Releve le 25 decembre par `boussole_2027.py modeles` (le .env n'est jamais lu ici).
PRODUCTION = {"lecteur1": "ci/drex-max-v2", "lecteur2": "ci/pplx-decider-v1.2", "arbitre": "openai/gpt-6.1-terra:low", "format": "3 appels de 16 questions"}
CODE = ("questionnaire_q2_2027.py", "questionnaire_2027.py", "descripteurs_2027.py", "essai_q2_2027.py", "lecture_q2_2027.py",
        "decisions_2027.py", "contexte_2027.py", "annotation_2027.py", "commun_2027.py", "texte_lecture_2027.py", "pagination_2027.py",
        "lexique_2027.py", "arbitrage_q2_2027.py", "destination_q2_2027.py", "essai_destination_2027.py",
        "donnees/graphies_lecture_2027.txt", "donnees/reperes_pagination_2027.json", "donnees/etalons_q2_a12_2027.json",
        "donnees/gel_q2_v8_2027.json")
DONNEES = ("base_2027.json", "donnees_interface_2027.json", "lexique_2027.json", "roles_propositions_2027.json",
           "recherche_sens_2027.json", "recherche_sens_2027.npy", "controle_base_2027.json")

# Fiches deja vues : chaque fichier de ces listes qui cite un identifiant de mesure (la table des fiches renumerotees donne
# l'ancien et le nouveau). Au-dela de 1 000 identifiants, c'est une
# copie de l'export, pas une relecture.
VUES = ("runs/relecture_q2_2027/**/*", "runs/essai_*", "runs/essai_*/**/*", "runs/echantillon_*.json", "runs/comparaison_*",
        "runs/arbitrage_*", "runs/pilote_*", "runs/pilote_*/**/*", "runs/extremes_*", "donnees/etalons_q2*.json",
        "donnees/controle_q2*.json", "donnees/relecture_*.json", "docs/*.md", "docs/suivi/*.md", "docs/notes/*.md",
        "docs/notes/audit_q2_v8/*", "docs/notes/audit_q2_v8/revision_72/*", "docs/notes/audit_q2_v8/resultats_72/*",
        "docs/notes/audit_grille_2027/pilote.csv", "docs/notes/audit_grille_2027/repetitions/relecture_A.csv", "SUIVI_PROJET.md",
        "archives/pilotes/*", "*.py", "tests/*.py")
UID = re.compile(r"\bm-[a-z]+(?:-[a-z]+)*-\d{4,5}\b")
MAX_UIDS = 1000

# --- Domaines de la composante enrichie : mots du titre, de la description et de la citation ---------------------------------
_ACTES = ("abaisser|abolir|abroger|allonger|augmenter|autoriser|baisser|bloquer|construire|créer|diminuer|doubler|encadrer|étendre|exonérer|"
          "fermer|financer|fixer|fusionner|généraliser|geler|imposer|indexer|instaurer|interdire|investir|limiter|nationaliser|obliger|ouvrir|"
          "plafonner|privatiser|prolonger|recruter|réduire|relever|rembourser|remplacer|rétablir|revaloriser|sanctionner|simplifier|"
          "sortir|supprimer|suspendre|taxer|transférer|tripler")
_MONTANT = r"\d[\d  .,]*\s?(?:€|euros?\b|milliards?\b|Md|M€|millions? d['’]euros)"


def _m(motif: str, casse: bool = False) -> re.Pattern[str]:
    return re.compile(motif, 0 if casse else re.I)


DOMAINES: dict[str, re.Pattern[str] | None] = {   # du plus rare au plus courant : une fiche va au premier qu'elle remplit
    "droits_statut": _m(r"priorité nationale|préférence nationale|réserv\w+ aux (?:français|nationaux|citoyens)|ans de (?:résidence|présence)|"
                        r"aide médicale (?:d['’])?état|\bAME\b|vote des (?:étrangers|résidents)|condition de (?:nationalité|résidence)|"
                        r"(?:allocations?|aides?|prestations?)[^.]{0,40}étrangers|sans condition de nationalité|résidents étrangers"),
    "alliances": _m(r"\bOTAN\b|\bOPEX\b|[Aa]tlanti(?:que Nord|ste)|[Nn]on[- ][Aa]lign|\bUkraine|\bRussie|[Oo]pérations? extérieures?|"
                    r"[Bb]ases? militaires?|[Dd]éfense européenne|[Aa]rmée européenne|[Aa]utonomie stratégique|[Aa]ccords? de défense", True),
    "defense": _m(r"\barmées?\b|\bmilitaires?\b|défense nationale|dissuasion|armes? nucléaires?|réservistes?|porte-avions|sous-marins?|"
                  r"soldats?|réarmement|désarmement|service national|cyberdéfense|munitions?"),
    "moeurs_libertes": _m(r"\bPMA\b|\bGPA\b|\bIVG\b|avortement|fin de vie|aide (?:active )?à mourir|euthanasie|cannabis|drogues?\b|laïcité|\bvoile\b|"
                          r"signes? religieux|libertés? (?:publiques?|d['’]expression|de manifester|individuelles?|d['’]association)|racisme|"
                          r"antisémitisme|homophob|LGBT|transgenre|vidéosurveillance|vidéoprotection|reconnaissance faciale|anonymat|vie privée"),
    "police_peines": _m(r"\bpeines?\b|prisons?\b|détenus?\b|polici\w+|\bpolice\b|récidiv|garde à vue|\bdélits?\b|comparution|gendarm|perquisition"),
    "etrangers": _m(r"\bimmigr|\bmigra(?:nt|toire|tion)|étrang(?:er|ère)s? (?:en situation|malades|délinquants)|\basile\b|réfugié|titres? de séjour|"
                    r"sans[- ]papiers|naturalis|\bOQTF\b|expulsion|regroupement familial|droit du sol|\bvisas?\b|Schengen|régularis"),
    "europe": _m(r"Union européenne|\bUE\b|Commission européenne|[Tt]raités? européens?|[Dd]roit européen|zone euro|Mercosur|[Ll]ibre[- ][ée]change|"
                 r"\bCETA\b|\bOMC\b|\bONU\b|\bCEDH\b|\bCJUE\b|Parlement européen|Nations unies", True),
    "institutions": _m(r"référendum|\bRIC\b|la Constitution\b|constitutionnel|proportionnelle|49[.-]3|\bSénat\b|\bParlement\b|parlementaires?|"
                       r"députés|constituante|scrutin|vote blanc|décentralis|indépendance de la justice|\bparquet\b|lobby|conflits? d['’]intérêts|"
                       r"corruption|inéligibilité|cumul des mandats"),
    "montant": _m(_MONTANT),
    "revenus": _m(r"\bsalaires?\b|\bSMIC\b|\bpensions?\b|allocations?\b|\bRSA\b|\bAPL\b|\bprimes?\b|impôts? sur (?:le revenu|la fortune)|\bISF\b|"
                  r"\bTVA\b|\bloyers?\b|cotisations?\b|\bbourses?\b|héritages?|successions?\b|pouvoir d['’]achat|gratuit|\bCSG\b|crédit d['’]impôt|"
                  r"départ à la retraite"),
    "vague": _m(r"^(?:Renforcer|Garantir|Soutenir|Encourager|Défendre|Promouvoir|Favoriser|Améliorer|Lutter|Assurer|Développer|Valoriser|"
                r"Affirmer|Repenser|Accompagner)\b[^\d]*$"),
    "composee": None,
}
_COMPOSEE = _m(rf"\b({_ACTES})\b")
_CONTREPARTIE = _m(r"compens(?:er|é|ation)|en contrepartie|en échange|à budget constant|à enveloppe constante|redéploi|redéploy|recentr")


def domaine(texte: dict[str, Any]) -> str | None:
    t = " \n".join(str(texte.get(k) or "") for k in ("title", "description", "quote"))
    description = str(texte.get("description") or "")
    for nom, motif in DOMAINES.items():
        if nom == "composee":
            if len({x.lower() for x in _COMPOSEE.findall(description)}) >= 3 or _CONTREPARTIE.search(t):
                return nom
        elif motif.search(description if nom == "vague" else t):
            return nom
    return None


# --- Defauts de texte ------------------------------------------------------------------------------------------------------
_SUITE_NOMBRES = re.compile(r"(?:(?<!\w)[~≈+-]?\d+(?:[.,]\d+)?(?!\w)[ \n]+){3,}")
_MOTS_LONGS = re.compile(r"[a-zà-öø-ÿœæ]{27,}", re.I)
_CASSE = re.compile(r"(?<!\w)[a-zà-öø-ÿ]{3,}[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{3,}")   # « mesureLes » ; pas MaPrimeRénov ni FranceConnect


def defauts(texte: dict[str, Any], longueur_citation: int, tableau: bool, signale: bool) -> list[str]:
    """Defauts qu'une regle repere. Une citation en fragment de phrase n'en est pas un : le lecteur a le passage."""
    q, p = str(texte.get("quote") or ""), str(texte.get("passage") or "")
    court = " \n ".join(str(texte.get(k) or "") for k in ("title", "description", "quote"))
    mots = RR.plat(q).lower().split()
    out = []
    if not q or not p or RR.plat(q)[:50] not in RR.plat(p):
        out.append("citation_absente_du_passage")
    if tableau or _SUITE_NOMBRES.search(q):
        out.append("tableau_aplati")
    if longueur_citation > 600:
        out.append("citation_coupee")
    if re.search(r"[a-zà-ÿ]{2,}[-‐][ \n]+(?!(?:et|ou|de|à)\b)[a-zà-ÿ]{2,}|[\ufffd\xad\x00-\x08\x0b-\x1f]", court):
        out.append("cesure_ou_caractere")
    if _MOTS_LONGS.search(court) or _CASSE.search(court):
        out.append("mots_colles")
    if any(mots[i:i + n] == mots[i + n:i + 2 * n] for n in range(4, 13) for i in range(len(mots) - 2 * n + 1)):
        out.append("passage_repete")
    if signale:
        out.append("texte_sans_rapport")
    return out


# --- Chargement (lecture seule) --------------------------------------------------------------------------------------------
def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloc in iter(lambda: f.read(1 << 22), b""):
            h.update(bloc)
    return h.hexdigest()


def lire_json(p: Path, defaut: Any = None) -> Any:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else defaut


def ecrire_json(p: Path, x: Any, indent: int | None = 1) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(x, ensure_ascii=False, indent=indent) + "\n", encoding="utf-8")
    tmp.replace(p)


class _Textes:
    """Dossier des textes collectes, chaque document lu et analyse une seule fois (contexte_2027.passage le relit sinon a
    chaque mesure)."""

    def __init__(self, dossier: Path):
        self.dossier, self.lus = dossier, {}

    def __truediv__(self, nom: str) -> Any:
        chemin = self.dossier / nom
        return types.SimpleNamespace(exists=chemin.exists, read_text=lambda encoding=None: self._lire(nom))

    def _lire(self, nom: str) -> str:
        if nom not in self.lus:
            self.lus[nom] = (self.dossier / nom).read_text(encoding="utf-8")
        return self.lus[nom]


def charger(racine: Path) -> dict[str, Any]:
    """Mesures lues par la production, avec leur item exact (`L.item_lu`) et les seules metadonnees utiles au tirage."""
    import annotation_2027 as A
    import base_2027 as B
    import boussole_2027 as BO
    import contexte_2027 as CX
    from commun_2027 import blind_names
    c = BO.chemins(types.SimpleNamespace(racine=str(racine)))
    base, export = lire_json(c["base"]), lire_json(c["export"])
    decisions, lexique = B.lire_json(c["decisions"], []), B.lire_json(c["lexique"], {})
    noms = blind_names(base.get("candidates") or [])
    masque, textes = CX.masqueur(noms), _Textes(c["corpus"] / "texts")
    publiees = {p["id"]: p for p in export["proposals"]}
    signalees = {k.split(":")[1] for k in lire_json(racine / "donnees/controle_base_2027.json", {}).get("cas", {}) if not k.startswith("doublon:")}
    reprises = Counter(d["uid"] for d in decisions if d["type"] == "retraiter")
    vrai, cache = CX.json, lru_cache(maxsize=None)(json.loads)
    CX.json = types.SimpleNamespace(loads=cache, dumps=json.dumps)   # meme resultat, documents analyses une fois
    mesures = {}
    try:
        for m in base["mesures"]:
            p = publiees.get(m["uid"])
            if m["statut"] != "active" or p is None or p.get("ro"):
                continue
            item = L.item_lu(CX.item(m, noms, textes, lexique, masque, reprises.get(m["uid"], 0)))
            s = (m["versions"][-1].get("sources") or [{}])[0] or {}
            mesures[m["uid"]] = {"candidat": m["candidate_id"], "item": item, "sujet": p.get("st"), "date": m["versions"][-1].get("date"),
                                 "longueur_citation": len(s.get("quote") or ""), "tableau": bool(p.get("tb") or p.get("tbs") or p.get("tbv")),
                                 "signale": m["uid"] in signalees, "lieu": [s.get("content_hash"), s.get("segment_id"), s.get("start")]}
    finally:
        CX.json = vrai
    tous = {m["uid"]: m for m in base["mesures"]}
    return {"mesures": mesures, "tous": tous, "statuts": dict(Counter(m["statut"] for m in base["mesures"])),
            "roles": dict(Counter(p.get("ro") or "compte" for p in export["proposals"])), "candidats": base.get("candidates") or [], "noms": noms}


def texte_lu(item: dict[str, Any]) -> dict[str, Any]:
    """Ce que le lecteur recoit de la fiche, mot pour mot (`essai_q2_2027.etat`), sans la regle de lecture commune."""
    return {k: v for k, v in E.etat(item).items() if k != "lecture"}


# --- Exclusions et grappes --------------------------------------------------------------------------------------------------
def deja_vues(racine: Path) -> dict[str, list[str]]:
    vues: dict[str, set[str]] = defaultdict(set)
    for motif in VUES:
        for p in racine.glob(motif):
            if p.is_file() and p.suffix in (".json", ".jsonl", ".md", ".csv", ".txt", ".html", ".py") and p.stat().st_size < 40e6:
                uids = set(UID.findall(p.read_text(encoding="utf-8", errors="ignore")))
                if len(uids) <= MAX_UIDS:
                    for u in uids:
                        vues[u].add(motif)
    return {u: sorted(s) for u, s in vues.items()}


def _mots(t: dict[str, Any]) -> frozenset[str]:
    return frozenset(re.sub(r"\W+", " ", " ".join(str(t.get(k) or "") for k in ("title", "description", "quote")).lower()).split())


def paires_proches(racine: Path, textes: dict[str, dict[str, Any]], anciennes: dict[str, dict[str, Any]]) -> list[tuple[str, str]]:
    """Paires de quasi-doublons : sens (index publie, deja calcule) entre fiches publiees ; meme citation ; mots communs avec
    les fiches deja vues qui ne sont plus publiees (`anciennes`)."""
    import numpy as np
    index = lire_json(racine / "donnees/recherche_sens_2027.json")
    vecteurs = np.load(racine / "donnees/recherche_sens_2027.npy", mmap_mode="r")
    uids = index["uids"]
    garde = [i for i, u in enumerate(uids) if u in textes or u in anciennes]
    v = np.asarray(vecteurs[garde], dtype=np.float32)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    noms, out = [uids[i] for i in garde], []
    for i in range(0, len(v), 1500):
        a, b = np.nonzero(v[i:i + 1500] @ v[i:].T >= SEUIL_SENS)
        out += [(noms[i + x], noms[i + y]) for x, y in zip(a.tolist(), b.tolist()) if x < y]
    par_citation: dict[str, list[str]] = defaultdict(list)
    for u, t in {**anciennes, **textes}.items():
        q = RR.plat(str(t.get("quote") or "")).lower()
        if len(q) >= 25:
            par_citation[q].append(u)
    out += [(us[0], u) for us in par_citation.values() for u in us[1:]]
    connues = set(noms)
    mots = {u: _mots(t) for u, t in textes.items()}
    for u, t in anciennes.items():
        if u not in connues:
            m = _mots(t)
            out += [(u, x) for x, n in mots.items() if m and len(m & n) / len(m | n) >= SEUIL_MOTS]
    return out


def grappes(uids: list[str], paires: list[tuple[str, str]]) -> dict[str, str]:
    """uid -> premier uid de sa grappe (composantes connexes)."""
    parent = {u: u for u in uids}

    def tete(u: str) -> str:
        while parent[u] != u:
            parent[u] = parent[parent[u]]
            u = parent[u]
        return u
    for a, b in paires:
        if a in parent and b in parent:
            x, y = sorted((tete(a), tete(b)))
            parent[y] = x
    return {u: tete(u) for u in uids}


def motif_noms(noms: Any) -> re.Pattern[str]:
    return re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in sorted(noms, key=len, reverse=True)) + r")(?!\w)", re.I)


def base_de_sondage(racine: Path, d: dict[str, Any]) -> dict[str, Any]:
    """Une ligne par proposition de la population : texte resume par son empreinte, domaine, defauts, grappe, raison d'exclusion."""
    vues = deja_vues(racine)
    textes = {u: texte_lu(m["item"]) for u, m in d["mesures"].items()}
    anciennes = {}
    for u in vues:
        if u not in textes and u in d["tous"]:
            v = d["tous"][u]["versions"][-1]
            anciennes[u] = {"title": v.get("title"), "description": v.get("description"), "quote": ((v.get("sources") or [{}])[0] or {}).get("quote")}
    paires = paires_proches(racine, textes, anciennes)
    voisines_vues = {b if a in vues else a for a, b in paires if (a in vues) != (b in vues)}
    lignes, nomme = {}, motif_noms(d["noms"])
    for u, m in d["mesures"].items():
        visible = nomme.search(json.dumps(textes[u], ensure_ascii=False))
        lignes[u] = {"candidat": m["candidat"], "theme": m["item"].get("theme"), "domaine": domaine(textes[u]), "texte": RR.empreinte(textes[u])[:16],
                     "defauts": defauts(textes[u], m["longueur_citation"], m["tableau"], m["signale"]), "lieu": m["lieu"], "exclue": None}
        lignes[u]["exclue"] = "deja_vue" if u in vues else "proche_d_une_vue" if u in voisines_vues else \
            "nom_non_masque" if visible else "defaut_de_texte" if lignes[u]["defauts"] else None
    libres = sorted(u for u, x in lignes.items() if x["exclue"] in (None, "defaut_de_texte"))
    tete = grappes(libres, paires)
    membres: dict[str, list[str]] = defaultdict(list)
    for u in libres:
        lignes[u]["grappe"] = tete[u]
        membres[tete[u]].append(u)
    rng = random.Random(f"{GRAINE}/grappes")
    for t in sorted(membres):   # une seule fiche par grappe ; une fiche saine passe avant une fiche defectueuse
        saines = [u for u in membres[t] if lignes[u]["exclue"] is None]
        garde = rng.choice(saines or membres[t])
        for u in membres[t]:
            lignes[u]["taille_grappe"] = len(membres[t])
            if u != garde and lignes[u]["exclue"] is None:
                lignes[u]["exclue"] = "doublon"
            elif u != garde:
                lignes[u]["doublon"] = True
    return {"graine": GRAINE, "lignes": lignes, "vues": len(vues)}


# --- Tirage ----------------------------------------------------------------------------------------------------------------
def meme_passage(a: list[Any], b: list[Any]) -> bool:
    return a[0] == b[0] and a[1] == b[1] and abs((a[2] or 0) - (b[2] or 0)) < DISTANCE_PASSAGE


def systematique(ordre: list[str], n: int, rng: random.Random, libre) -> list[str]:
    """n unites a pas constant depuis un depart au hasard. Une unite qui partage son passage avec une fiche deja tiree laisse
    la place a la suivante."""
    pas, depart, pris = len(ordre) / n, rng.random() * len(ordre) / n, []
    for j in range(n):
        i = int(depart + j * pas)
        while ordre[i % len(ordre)] in pris or not libre(ordre[i % len(ordre)], pris):
            i += 1
        pris.append(ordre[i % len(ordre)])
    return pris


def tirer(sondage: dict[str, Any]) -> dict[str, Any]:
    """Tirage complet depuis la base de sondage figee : ne depend ni de la base, ni de l'export."""
    lignes = sondage["lignes"]
    unites = sorted(u for u, x in lignes.items() if x["exclue"] is None)
    tailles, tires, remplacees = Counter(lignes[u]["candidat"] for u in unites), {}, 0

    def libre(u: str, pris: list[str]) -> bool:
        nonlocal remplacees
        ok = not any(meme_passage(lignes[u]["lieu"], lignes[v]["lieu"]) for v in (*pris, *tires))
        remplacees += not ok
        return ok

    def ordonner(us: list[str], cle: str) -> list[str]:
        rng, xs = random.Random(f"{GRAINE}/{cle}/ordre"), sorted(us)
        rng.shuffle(xs)
        return sorted(xs, key=lambda u: (-tailles[lignes[u]["candidat"]], lignes[u]["candidat"], lignes[u]["theme"]))   # tri stable

    ordre = ordonner(unites, "P")
    p = systematique(ordre, N_P, random.Random(f"{GRAINE}/P/depart"), libre)
    choix = random.Random(f"{GRAINE}/P/confirmation")
    for j in range(0, N_P, 3):
        conf = j + choix.randrange(3)
        for i in range(j, j + 3):
            tires[p[i]] = {"composante": "P", "domaine": lignes[p[i]]["domaine"], "jeu": "confirmation" if i == conf else "developpement"}
    pi_p, effectifs = N_P / len(unites), {}
    for nom in DOMAINES:
        rng = random.Random(f"{GRAINE}/E/{nom}")
        vivier = [u for u in unites if lignes[u]["domaine"] == nom and u not in tires]
        rng.shuffle(vivier)
        pris: list[str] = []
        for u in vivier:
            if len(pris) < PAR_DOMAINE and libre(u, pris):
                pris.append(u)
        effectifs[nom] = {"population": sum(lignes[u]["domaine"] == nom for u in unites), "vivier": len(vivier), "tirees": len(pris)}
        for i, u in enumerate(pris):
            tires[u] = {"composante": "E", "domaine": nom, "jeu": "confirmation" if i < CONF_PAR_DOMAINE else "developpement"}
    for u, x in tires.items():   # probabilite d'entrer dans l'une ou l'autre composante, pour repondrer le total
        e = effectifs.get(x["domaine"]) if x["domaine"] else None
        x["pi_P"], x["pi_E"] = pi_p, e["tirees"] / e["vivier"] if e else 0.0
        x["pi"] = pi_p + (1 - pi_p) * x["pi_E"]
    reste = [u for u in unites if u not in tires]
    pilote = systematique(ordonner(reste, "pilote"), N_PILOTE_P, random.Random(f"{GRAINE}/pilote/depart"), libre)
    tires.update({u: {"composante": "P", "domaine": lignes[u]["domaine"], "jeu": "pilote"} for u in pilote})
    for nom in PILOTE_E:
        vivier = [u for u in reste if lignes[u]["domaine"] == nom and u not in tires]
        random.Random(f"{GRAINE}/pilote/{nom}").shuffle(vivier)
        tires[next(u for u in vivier if libre(u, []))] = {"composante": "E", "domaine": nom, "jeu": "pilote"}
    par_defaut: dict[str, list[str]] = defaultdict(list)
    for u in sorted(lignes):
        if lignes[u]["exclue"] == "defaut_de_texte" and not lignes[u].get("doublon"):
            par_defaut[lignes[u]["defauts"][0]].append(u)
    for k, us in par_defaut.items():
        random.Random(f"{GRAINE}/difficulte/{k}").shuffle(us)
    files, n = [par_defaut[k] for k in sorted(par_defaut)], 0
    while n < N_DIFFICULTE and any(files):   # a tour de role entre les sortes de defauts
        for f in files:
            while f and n < N_DIFFICULTE:
                u = f.pop()
                if libre(u, []):
                    tires[u] = {"composante": "difficulte", "domaine": lignes[u]["domaine"], "jeu": "difficulte", "defauts": lignes[u]["defauts"]}
                    n += 1
                    break
    return {"graine": GRAINE, "unites": len(unites), "domaines": effectifs, "remplacees_meme_passage": remplacees, "fiches": tires}


def repartir(tirage: dict[str, Any]) -> dict[str, list[str]]:
    """Nom de lot -> uids. Developpement et confirmation ne partagent aucun lot ; P et E y sont meles."""
    lots, debut = {}, 1
    for jeu in ("developpement", "confirmation"):
        us = sorted(u for u, x in tirage["fiches"].items() if x["jeu"] == jeu)
        random.Random(f"{GRAINE}/lots/{jeu}").shuffle(us)
        for i in range(0, len(us), TAILLE_LOT):
            lots[f"lot-{debut:02d}"] = us[i:i + TAILLE_LOT]
            debut += 1
    for nom, jeu in (("pilote-01", "pilote"), ("difficulte-01", "difficulte")):
        lots[nom] = sorted(u for u, x in tirage["fiches"].items() if x["jeu"] == jeu)
    return lots


# --- Ce que lisent les juges -----------------------------------------------------------------------------------------------
PAR_DEFAUT = {"chiffree": ("non",), "financement": ("non_finance",), "cout": ("sans_impact_notable",), "age_vise": ("tous_ages",),
              "etendue_geo": ("nationale",), "degre": ("ajustement",), "eco_depense": ("inchange",), "eco_marche": ("inchange",),
              "eco_transfert": ("neutre",), "soc_autorite": ("inchange",), "soc_libertes": ("inchange",), "soc_egalite": ("non",),
              "sov_niveau": ("equilibre",), "ouv_sens": ("inchange",), "droits_statut": ("inchange",), "env_sens": ("neutre",),
              "inst_direct": ("inchange",), "inst_controle": ("inchange",), "int_alliances": ("equilibre",), "def_effort": ("inchange",),
              "statut_menages": ("tous",), "eco_destination": ("autre",), **{k: ("non_concernee",) for k in Q1.CLASSES_REVENU}}


def questionnaire() -> dict[str, Any]:
    """Textes exacts envoyes aux lecteurs (`E.questions_decision`), avec les cles des options et ce qui ouvre chaque question."""
    api = E.questions_decision()
    out: dict[str, Any] = {"format": FORMAT_QUESTIONNAIRE, "methode": E.METHODE, "regles": E.REGLES, "conditions": {}, "questions": {}}
    for c, q in Q2.CONDITIONS.items():
        out["conditions"][c] = {"question": api[c]["instructions"], "oui": q["oui"], "non": q["non"]}
    for k, q in {**Q2.QUESTIONS, **Q2.COMPLEMENTS}.items():
        out["questions"][k] = {"libelle": q["libelle"], "type": q["type"], "question": api[k]["instructions"] if k in api else E.PREFIXE + q["question"],
                               "options": dict(q["options"]), "si": list(Q2.conditions_de(q)), "par_defaut": list(PAR_DEFAUT.get(k, ()))}
    out["questions"]["eco_destination"]["et"] = {"question": "eco_depense", "dans": ["augmente", "reduit"]}   # destination_q2_2027.CONCERNEES
    out["empreinte"] = RR.empreinte({k: v for k, v in out.items()})
    return out


def identifiant(sel: str, uid: str) -> str:
    return "F" + base64.b32encode(hmac.new(bytes.fromhex(sel), uid.encode(), hashlib.sha256).digest()).decode()[:7]


def fabriquer_lot(nom: str, uids: list[str], items: dict[str, dict[str, Any]], sel: str, empreinte_q: str) -> dict[str, Any]:
    fiches = sorted(({"id": identifiant(sel, u), "texte": texte_lu(items[u])} for u in uids), key=lambda f: f["id"])
    lot = {"format": FORMAT_LOT, "lot": nom, "questionnaire": empreinte_q, "fiches": fiches}
    return {**lot, "empreinte": RR.empreinte_lot(lot)}


# --- Controles -------------------------------------------------------------------------------------------------------------
MODELES = re.compile(r"\b(?:drex|pplx|perplexity|jev|solon|terra|muse-ember|gemini|mistral|openai|openrouter|cheaperinference)\b", re.I)
TECHNIQUE = re.compile(r"\bcorpus-[0-9a-f]{6,}|\bm-[a-z-]+-\d{4}\b|https?://|\bwww\.|\bfile://|[A-Z]:\\|\.pdf\b", re.I)
CLES_FICHE = {"theme", "title", "description", "quote", "passage", "lexique"}


def fuites(lot: dict[str, Any], noms: set[str]) -> dict[str, list[str]]:
    """`bloquantes` : cle inattendue, identifiant interne, nom de candidat ou de parti non masque. `residuelles` : adresse, nom de
    modele ou d'outil dans le texte meme de la source, que les lecteurs voient aussi."""
    bloquantes, residuelles = [], []
    if set(lot) != {"format", "lot", "questionnaire", "fiches", "empreinte"}:
        bloquantes.append(f"cles du lot : {sorted(lot)}")
    motif = motif_noms(noms)
    for f in lot["fiches"]:
        if set(f) != {"id", "texte"} or not set(f["texte"]) <= CLES_FICHE:
            bloquantes.append(f"{f.get('id')} : cles {sorted(f)} {sorted(f.get('texte') or {})}")
        t = json.dumps(f["texte"], ensure_ascii=False)
        bloquantes += [f"{f['id']} : nom {m!r}" for m in set(motif.findall(t))]
        for m in set(TECHNIQUE.findall(t)):
            (bloquantes if m.startswith(("corpus-", "m-")) else residuelles).append(f"{f['id']} : {m!r}")
        residuelles += [f"{f['id']} : {m!r}" for m in set(MODELES.findall(t))]
    return {"bloquantes": bloquantes, "residuelles": residuelles}


def couverture(sondage: dict[str, Any], tirage: dict[str, Any], sujets: dict[str, str | None]) -> dict[str, Any]:
    """Effectifs agreges, sans aucune fiche ni aucun lot : de quoi juger le tirage sans l'orienter."""
    lignes = sondage["lignes"]
    unites = [u for u, x in lignes.items() if x["exclue"] is None]
    principal = {u: x for u, x in tirage["fiches"].items() if x["jeu"] in ("developpement", "confirmation")}
    p, e = ([u for u, x in principal.items() if x["composante"] == c] for c in "PE")

    def par(champ: str) -> dict[str, dict[str, Any]]:
        pop, population = Counter(lignes[u][champ] for u in unites), Counter(x[champ] for x in lignes.values())
        cp, ce = Counter(lignes[u][champ] for u in p), Counter(lignes[u][champ] for u in e)
        return {str(k): {"population": population[k], "eligibles": pop[k], "attendu_P": round(len(p) * pop[k] / len(unites), 1), "P": cp[k], "E": ce[k]}
                for k, _ in population.most_common()}
    return {"population": len(lignes), "exclusions": dict(Counter(x["exclue"] for x in lignes.values() if x["exclue"])), "eligibles": len(unites),
            "defauts": dict(Counter(k for x in lignes.values() for k in x["defauts"])),
            "defauts_parmi_non_vues": sum(x["exclue"] == "defaut_de_texte" for x in lignes.values()),
            "themes": par("theme"), "candidats": par("candidat"),
            "domaines": {str(k): {"eligibles": sum(lignes[u]["domaine"] == k for u in unites), "P": sum(lignes[u]["domaine"] == k for u in p),
                                  "E": sum(lignes[u]["domaine"] == k for u in e)} for k in (*DOMAINES, None)},
            "sujets_distincts": len({sujets.get(u) for u in principal if sujets.get(u)}), "remplacees_meme_passage": tirage["remplacees_meme_passage"],
            "jeux": dict(Counter(x["jeu"] for x in tirage["fiches"].values())), "poids_E": {k: round(v["vivier"] / v["tirees"], 1) for k, v in tirage["domaines"].items()}}


# --- Gel et preparation ----------------------------------------------------------------------------------------------------
def geler(racine: Path) -> dict[str, Any]:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ICI, capture_output=True, text=True, check=False).stdout.strip()
    questions = E.questions_decision()
    return {"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "commit": commit, "graine": GRAINE, "methode": E.METHODE, "seuil": E.SEUIL,
            "lots_production": [list(x) for x in E.LOTS], "questions": RR.empreinte(questions), "regles": RR.empreinte(E.REGLES),
            "complement": RR.empreinte(Q2.COMPLEMENTS), "arbitre": {"methode": ARB.METHODE, "consigne": RR.empreinte(ARB.CONSIGNE)},
            "modeles_production": PRODUCTION,
            "code": {f: sha(ICI / f) for f in CODE}, "donnees": {f: sha(racine / "donnees" / f) for f in DONNEES},
            "textes": {"questions_decision": questions, "regles": E.REGLES, "complements": Q2.COMPLEMENTS, "consigne_arbitre": ARB.CONSIGNE}}


def manifeste(gel: dict[str, Any], q: dict[str, Any], lots: dict[str, dict[str, Any]], tirage: dict[str, Any], prives: dict[str, str]) -> dict[str, Any]:
    """Public : empreintes et tailles seulement. Les fichiers prives y sont engages par leur empreinte, sans etre decrits."""
    return {"protocole": "docs/notes/referentiel_q2_v8_2027.md", "date": gel["date"], "commit": gel["commit"], "questionnaire": q["empreinte"],
            "methode": gel["methode"], "questions_v8": gel["questions"], "code": gel["code"], "donnees": gel["donnees"],
            "lots": {n: {"fiches": len(x["fiches"]), "empreinte": x["empreinte"]} for n, x in sorted(lots.items())},
            "jeux": {"pilote": ["pilote-01"] if "pilote-01" in lots else [], "developpement": [f"lot-{i:02d}" for i in range(1, 11)],
                     "confirmation_scellee": [f"lot-{i:02d}" for i in range(11, 16)], "difficulte": ["difficulte-01"]},
            "fichiers_prives": prives, "fiches": sum(len(x["fiches"]) for x in lots.values())}


def sujets_de(d: dict[str, Any]) -> dict[str, str | None]:
    return {u: m["sujet"] for u, m in d["mesures"].items()}


def preparer(racine: Path) -> dict[str, Any]:
    prive, partage = racine / PRIVE, racine / PARTAGE
    if (prive / "tirage.json").exists() or (racine / ORIGINE / "prive_ne_pas_ouvrir/tirage.json").exists():
        raise SystemExit("Tirage deja fait : il ne se refait pas. `controler` le verifie.")
    d = charger(racine)
    sondage = base_de_sondage(racine, d)
    tirage, sel = tirer(sondage), secrets.token_hex(16)
    items = {u: d["mesures"][u]["item"] for u in tirage["fiches"]}
    gel, q, repartition = geler(racine), questionnaire(), repartir(tirage)
    lots = {n: fabriquer_lot(n, us, items, sel, q["empreinte"]) for n, us in repartition.items()}
    pires = {n: x for n, lot in lots.items() if (x := fuites(lot, d["noms"]))["bloquantes"]}
    if pires:
        raise SystemExit(f"Fuite d'identite, rien n'est ecrit : {json.dumps(pires, ensure_ascii=False)[:1500]}")
    cov = couverture(sondage, tirage, sujets_de(d))
    cles = {"sel": sel, "lots": repartition, "fiches": {identifiant(sel, u): u for u in tirage["fiches"]}, "noms": sorted(d["noms"])}
    for nom, x in (("base_de_sondage.json", sondage), ("tirage.json", tirage), ("items.json", items), ("couverture.json", cov)):
        ecrire_json(prive / nom, x, None if nom == "base_de_sondage.json" else 1)
    _ecrire(racine, gel, q, cles, lots, tirage)
    publier(racine, ["pilote-01"])
    return cov


def _ecrire(racine: Path, gel: dict[str, Any], q: dict[str, Any], cles: dict[str, Any], lots: dict[str, dict[str, Any]], tirage: dict[str, Any]) -> None:
    prive, partage = racine / PRIVE, racine / PARTAGE
    ecrire_json(prive / "gel_v8.json", gel)
    ecrire_json(prive / "correspondances.json", cles)
    for nom, lot in lots.items():
        ecrire_json(prive / "lots" / f"{nom}.json", lot)
    prives = {str(p.relative_to(prive)).replace("\\", "/"): sha(p) for p in sorted(prive.rglob("*.json"))}
    ecrire_json(partage / "questionnaire.json", q)
    ecrire_json(partage / "manifeste.json", manifeste(gel, q, lots, tirage, prives))
    shutil.copyfile(ICI / "referentiel_retour_2027.py", partage / "verifier.py")
    shutil.copyfile(ICI / "docs/notes/referentiel_q2_v8_2027/CONSIGNES.md", partage / "CONSIGNES.md")
    (partage / "sceaux").mkdir(exist_ok=True)


def refaire(racine: Path) -> dict[str, Any]:
    """Version amendee : tirage, textes, identifiants et repartition repris a l'octet pres de la v8 d'origine ; seuls le questionnaire
    et les empreintes changent. Le pilote, deja juge, reste attache a l'ancienne version."""
    prive, avant = racine / PRIVE, racine / ORIGINE / "prive_ne_pas_ouvrir"
    if (prive / "tirage.json").exists():
        raise SystemExit("Deja refait. `controler` le verifie.")
    engage = lire_json(racine / ORIGINE / "partage/manifeste.json")["fichiers_prives"]
    if modifies := [n for n, s in engage.items() if sha(avant / n) != s]:
        raise SystemExit(f"Version d'origine modifiee : {modifies}")
    tirage, items, anciennes = (lire_json(avant / f"{n}.json") for n in ("tirage", "items", "correspondances"))
    if tirer(lire_json(avant / "base_de_sondage.json")) != tirage:
        raise SystemExit("Le tirage d'origine ne se refait pas.")
    gel, q = geler(racine), questionnaire()
    if (vieux := lire_json(avant / "gel_v8.json"))["donnees"] != gel["donnees"]:
        raise SystemExit("La base a change depuis le tirage.")
    if vieux["questions"] == gel["questions"]:
        raise SystemExit("Le questionnaire n'a pas change : rien a refaire.")
    cles = {**anciennes, "lots": sans_pilote(repartir(tirage))}
    cles["fiches"] = {i: u for i, u in anciennes["fiches"].items() if tirage["fiches"][u]["jeu"] != "pilote"}
    lots = {n: fabriquer_lot(n, us, items, cles["sel"], q["empreinte"]) for n, us in cles["lots"].items()}
    if autres := [n for n, x in lots.items() if x["fiches"] != lire_json(avant / "lots" / f"{n}.json")["fiches"]]:
        raise SystemExit(f"Fiches differentes de la version d'origine : {autres}")
    if pires := [n for n, x in lots.items() if fuites(x, set(cles["noms"]))["bloquantes"]]:
        raise SystemExit(f"Fuite d'identite : {pires}")
    prive.mkdir(parents=True, exist_ok=True)
    for nom in ("base_de_sondage", "tirage", "items", "couverture"):
        shutil.copyfile(avant / f"{nom}.json", prive / f"{nom}.json")
    _ecrire(racine, gel, q, cles, lots, tirage)
    return {"lots": len(lots), "fiches": sum(len(x["fiches"]) for x in lots.values()), "questionnaire": q["empreinte"]}


def sans_pilote(lots: dict[str, list[str]]) -> dict[str, list[str]]:
    return {n: us for n, us in lots.items() if n != "pilote-01"}


def publier(racine: Path, noms: list[str]) -> None:
    prive, partage = racine / PRIVE, racine / PARTAGE
    engage = lire_json(partage / "manifeste.json")["lots"]
    q = lire_json(partage / "questionnaire.json")
    for nom in noms:
        lot = lire_json(prive / "lots" / f"{nom}.json")
        if not lot or RR.empreinte_lot(lot) != engage[nom]["empreinte"]:
            raise SystemExit(f"{nom} : lot absent ou different de l'empreinte engagee.")
        if nom in lire_json(partage / "manifeste.json")["jeux"]["confirmation_scellee"] and not (racine / SORTIE / "developpement_clos.json").exists():
            raise SystemExit(f"{nom} : confirmation scellee tant que le developpement n'est pas clos.")
        ecrire_json(partage / "lots" / f"{nom}.json", lot)
        ecrire_json(partage / "gabarits" / f"{nom}.vide.json", RR.gabarit(lot, q))


def isole(vers: Path) -> Path:
    """Dossier d'un juge : neuf, hors de tout depot, sans CLAUDE.md au-dessus (sa session le lirait d'office)."""
    vers = vers.resolve()
    for d in (vers, *vers.parents):
        if (d / ".git").exists() or (d / "CLAUDE.md").exists():
            raise SystemExit(f"{vers} : {d} contient un depot ou un CLAUDE.md, la session du juge le lirait.")
    if vers.exists() and any(vers.iterdir()):
        raise SystemExit(f"{vers} n'est pas vide.")
    return vers


def copie_juge(racine: Path, vers: Path) -> Path:
    """Copie du partage entier (pilote). Les lots suivants ont chacun leur dossier : referentiel_organisation_2027.py."""
    vers = isole(vers)
    shutil.copytree(racine / PARTAGE, vers, dirs_exist_ok=True)
    return vers


def controler(racine: Path, complet: bool = True) -> dict[str, Any]:
    """Relit tout ce qui est ecrit et le refait. Leve une erreur au premier ecart ; rend un resume sans aucune fiche."""
    prive, partage = racine / PRIVE, racine / PARTAGE
    m, q, cles = lire_json(partage / "manifeste.json"), lire_json(partage / "questionnaire.json"), lire_json(prive / "correspondances.json")
    sondage, tirage, items, gel = (lire_json(prive / f"{n}.json") for n in ("base_de_sondage", "tirage", "items", "gel_v8"))
    ecarts = [f"fichier prive modifie : {n}" for n, s in m["fichiers_prives"].items() if sha(prive / n) != s]
    ecarts += [f"code modifie depuis le gel : {f}" for f, s in gel["code"].items() if sha(ICI / f) != s]
    if RR.empreinte(E.questions_decision()) != gel["questions"] or questionnaire() != q:
        ecarts.append("questionnaire different du gel")
    if tirer(sondage) != tirage:
        ecarts.append("le tirage ne se refait pas depuis la base de sondage")
    repartition = repartir(tirage) if m["jeux"]["pilote"] else sans_pilote(repartir(tirage))
    if repartition != cles["lots"]:
        ecarts.append("la repartition en lots ne se refait pas")
    lots, noms = {}, set(cles["noms"])
    for nom, us in cles["lots"].items():
        lots[nom] = lire_json(prive / "lots" / f"{nom}.json")
        if fabriquer_lot(nom, us, items, cles["sel"], q["empreinte"]) != lots[nom] or lots[nom]["empreinte"] != m["lots"][nom]["empreinte"]:
            ecarts.append(f"{nom} : ne se refait pas a l'identique")
        ecarts += fuites(lots[nom], noms)["bloquantes"]
    vus = [f["id"] for lot in lots.values() for f in lot["fiches"]]
    if len(vus) != len(set(vus)) or set(vus) != set(cles["fiches"]) or len(vus) != sum(len(us) for us in repartition.values()):
        ecarts.append("identifiants : doublon ou manque")
    tires = list(tirage["fiches"])
    ecarts += [f"meme passage : {a} / {b}" for i, a in enumerate(tires) for b in tires[i + 1:]
               if meme_passage(sondage["lignes"][a]["lieu"], sondage["lignes"][b]["lieu"])]
    grappes_ = Counter(sondage["lignes"][u]["grappe"] for u in tires)
    ecarts += [f"deux fiches d'une grappe : {g}" for g, n in grappes_.items() if n > 1]
    ecarts += [f"fiche deja vue : {u}" for u in tires if sondage["lignes"][u]["exclue"] not in (None, "defaut_de_texte")]
    publics = [p for p in partage.rglob("*") if p.is_file()]
    for p in publics:   # aucun identifiant interne ni reponse dans le dossier partage
        t = p.read_text(encoding="utf-8")
        if UID.search(t) or re.search(r"\bcorpus-[0-9a-f]{6,}", t) or any(u in t for u in tires):
            ecarts.append(f"identifiant interne dans {p.name}")
    for p in (partage / "gabarits").glob("*.json"):
        if any(x["reponse"] is not None for f in lire_json(p)["fiches"] for b in ("conditions", "reponses") for x in f[b].values()):
            ecarts.append(f"{p.name} : gabarit prerempli")
    for p in (partage / "lots").glob("*.json"):
        if lire_json(p) != lots[p.stem]:
            ecarts.append(f"{p.name} : different du lot prive")
    resume = {"lots": {n: len(x["fiches"]) for n, x in lots.items()}, "publies": sorted(p.stem for p in (partage / "lots").glob("*.json")),
              "mentions_residuelles": sum(len(fuites(x, noms)["residuelles"]) for x in lots.values()),
              "base_inchangee": all(sha(racine / "donnees" / f) == s for f, s in gel["donnees"].items())}
    if complet and resume["base_inchangee"]:   # refait la base de sondage depuis la base et le corpus
        d = charger(racine)
        refaits = {u: d["mesures"][u]["item"] for u in tires}
        if refaits != items:
            ecarts.append("les textes ne se refont pas depuis la base")
        resume["textes_refaits"] = len(refaits)
    if ecarts:
        raise SystemExit("\n".join(ecarts[:40]) + f"\n{len(ecarts)} ecart(s).")
    return resume


def lectures_existantes(racine: Path) -> dict[str, int]:
    """Combien de fiches tirees ont deja une lecture v8 payee, par fichier de cache et par modele : 0 attendu."""
    items = lire_json(racine / PRIVE / "items.json")
    caches = ["donnees/cache_lecture_q2_2027.json", "donnees/cache_essai_q2_2027.json", "donnees/cache_essai_blocs_2027.json",
              "runs/essai_q2_v8_relecture/cache.json", *(str(p.relative_to(racine)) for p in (racine / "runs/essai_modeles_q2_v8").glob("lecteur_*.json"))]
    modeles = ("ci/drex-max-v2", "ci/pplx-decider-v1.2", "ci/jev-1.16.0", "ci/solon-1.0", "ci/drex-max-v1.2", "nace-ai/drex-max", "perplexity/pplx-decider-v1.2")
    cles = {me.cle(n, it): n for me in (E.methode_decision(), E.methode_decision(un_appel=True)) for n in modeles for it in items.values()}
    out = {}
    for f in caches:
        contenu = lire_json(racine / f, {})
        out[f] = sum(k in contenu for k in cles)
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("preparer", "refaire", "controler", "publier", "copie-juge"))
    p.add_argument("noms", nargs="*", help="lots a publier")
    p.add_argument("--racine", required=True, type=Path, help="dossier principal du projet (base, corpus, runs)")
    p.add_argument("--vers", type=Path)
    p.add_argument("--rapide", action="store_true", help="controler sans relire la base ni les caches")
    a = p.parse_args()
    if a.action == "preparer":
        cov = preparer(a.racine)
        print(json.dumps({k: cov[k] for k in ("population", "exclusions", "eligibles", "jeux", "remplacees_meme_passage")}, ensure_ascii=False, indent=1))
    elif a.action == "refaire":
        print(json.dumps(refaire(a.racine), indent=1))
    elif a.action == "publier":
        publier(a.racine, a.noms)
        print(f"Publies : {', '.join(a.noms)}")
    elif a.action == "copie-juge":
        if not a.vers:
            p.error("--vers DOSSIER_NEUTRE")
        print(f"Copie : {copie_juge(a.racine, a.vers)}")
    else:
        print(json.dumps(controler(a.racine, not a.rapide), ensure_ascii=False, indent=1))
        if not a.rapide:
            x = lectures_existantes(a.racine)
            print(f"Lectures v8 deja payees sur les fiches tirees : {sum(x.values())} ({len(x)} caches).")
            if sum(x.values()):
                raise SystemExit(json.dumps(x, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
