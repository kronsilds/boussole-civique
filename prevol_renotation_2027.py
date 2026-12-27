#!/usr/bin/env python3
"""Prévol de la renotation q2 (v8, puis q3) : inventaire, devis, contrôle des clés et répétition. Aucun appel possible.

    python prevol_renotation_2027.py inventaire --racine DOSSIER [--sortie DOSSIER]   # mesures à lire, tailles, devis, lots
    python prevol_renotation_2027.py constats                                         # ce que le code de lecture actuel garantit
    python prevol_renotation_2027.py repeter --racine DOSSIER [--n 400]               # lancement joué à blanc, avec coupures
    python prevol_renotation_2027.py comparer AVANT.json APRES.json                   # deux exports : états et positions

Trois protections, indépendantes du bon vouloir du code appelé :
- `Garde` : dans ce processus, toute connexion, tout sous-processus et toute écriture hors du dossier de sortie lève une
  erreur (crochet d'audit de Python) ; `--racine` n'est donc que lu ;
- aucune clé n'est lue (le `.env` n'est jamais ouvert) et ce fichier ne contient aucun envoi HTTP ;
- `Moteur` refuse de démarrer hors de la garde : le « fournisseur » est une fonction locale qui invente ses réponses.

Les réponses inventées ne disent rien de la qualité d'un modèle. Rapport : docs/notes/prevol_renotation_2027.md.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import random
import re
import statistics
import sys
import tempfile
import threading
import types
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

ICI = Path(__file__).resolve().parent
SORTIE = ICI / "runs" / "prevol_renotation"

# Dollars par million de jetons (entrée, sortie). `plein` : prix sans remise ; `vu` : prix réellement facturé. `octets` : octets par
# jeton d'entrée. `preuve` dit d'où vient le prix : « facture » (nos appels) ou « catalogue » (page publique relevée ce jour-là, jamais
# facturée ici). Aucun prix n'a été relu pour ce prévol : tous sont à revérifier le jour du lancement.
TARIFS: dict[str, dict[str, Any]] = {
    "ci/drex-max-v2": {"plein": (.04, 0), "vu": (.0346, 0), "octets": 4.4, "date": "2026-12-25", "preuve": "facture"},
    "ci/pplx-decider-v1.2": {"plein": (.02, 0), "vu": (.0148, 0), "octets": 4.4, "date": "2026-12-25", "preuve": "facture"},
    "ci/jev-1.16.0": {"plein": (.042, 0), "vu": (.0207, 0), "octets": 3.9, "date": "2026-12-25", "preuve": "facture"},
    "ci/solon-1.0": {"plein": (.021, 0), "vu": (.0208, 0), "octets": 4.05, "plus": (1700, 7000), "date": "2026-12-25", "preuve": "facture"},
    "nace-ai/drex-max": {"plein": (.06, 0), "vu": (.06, 0), "octets": 4.4, "date": "2026-12-14", "preuve": "facture"},
    "perplexity/pplx-decider-v1.2": {"plein": (.02, 0), "vu": (.02, 0), "octets": 4.4, "date": "2026-12-13", "preuve": "facture"},
    # Terra écrit l'entrée en cache et la facture 1,25 $ au lieu de 1 $, sans qu'on l'ait demandé
    "openai/gpt-6.1-terra": {"plein": (1.25, 5.0), "vu": (1.25, 5.0), "octets": 4.2, "date": "2026-12-26", "preuve": "facture"},
    "openai/gpt-6.1-terra (batch)": {"plein": (.625, 2.5), "vu": (.50, 2.5), "octets": 4.2, "date": "2026-12-14", "preuve": "catalogue"},
    "ci/gpt-6.1-terra": {"plein": (.65, 3.25), "vu": (.65, 3.25), "octets": 4.2, "date": "2026-12-14", "preuve": "catalogue"},
    "meta/muse-ember-1.1": {"plein": (.07, .35), "vu": (.07, .35), "octets": 4.2, "date": "2026-12-26", "preuve": "facture"},
    "ci/muse-ember-1.1": {"plein": (.07, .34), "vu": (.07, .34), "octets": 4.2, "date": "2026-12-19", "preuve": "catalogue"}}
# Jetons par fiche en litige (entrée, sortie, raisonnement compris) : 519 fiches arbitrées en phase 2 du banc A15.
ARBITRE_PAR_FICHE = {"terra": (1575, 165), "muse": (1571, 457)}
OCTETS_RESERVE = 2.5          # borne large : la plus forte facture vue vaut 63 % de sa réserve
SORTIE_MAX_ARBITRE = 12000    # `max_tokens` de arbitrage_q2_2027.requete, effort bas
# Part des mesures en litige : 132 lectures de développement du banc A15 (bornes : intervalle de Wilson à 95 %).
LITIGES = {"drex+pplx": (.39, .48, .56), "pplx+jev": (.69, .77, .84)}
# Questions posées à l'arbitre sur ces mêmes litiges, par famille (portée : 2 questions, revenus : 5).
QUESTIONS_ARBITRE = {"drex+pplx": {"sens": 48, "portée": 30, "degré": 15, "revenus": 70}, "pplx+jev": {"sens": 112, "portée": 84, "degré": 21, "revenus": 95}}
# Secondes par appel, médianes : seul (journaux des 26 novembre et 14 décembre), puis 12 appels à la fois (banc A15).
DELAIS = {"seul": 1.5, "banc, 12 à la fois": 5.0}
PART_DESTINATION = (.28, .31, .38)   # budget public qui bouge : 4 625 / 15 194 dans la base, 37 à 50 / 132 au banc
RELANCES = {"bas": (0.0, 0.0), "central": (.01, .03), "haut": (.05, .10)}   # part des appels refaits (lecteurs, arbitre)
CAS = ("bas", "central", "haut")
# Systèmes chiffrés : (lecteur 1, lecteur 2, arbitre, jetons de l'arbitre, paire). Aucun n'est retenu ici.
SYSTEMES: dict[str, tuple[str, str, str, str, str]] = {
    "témoin, configuration en service, arbitre direct": ("ci/drex-max-v2", "ci/pplx-decider-v1.2", "openai/gpt-6.1-terra", "terra", "drex+pplx"),
    "témoin, arbitre en batch": ("ci/drex-max-v2", "ci/pplx-decider-v1.2", "openai/gpt-6.1-terra (batch)", "terra", "drex+pplx"),
    "témoin, tout chez OpenRouter": ("nace-ai/drex-max", "perplexity/pplx-decider-v1.2", "openai/gpt-6.1-terra", "terra", "drex+pplx"),
    "témoin, tout chez CheaperInference": ("ci/drex-max-v2", "ci/pplx-decider-v1.2", "ci/gpt-6.1-terra", "terra", "drex+pplx"),
    "système scellé pplx+jev@muse": ("ci/pplx-decider-v1.2", "ci/jev-1.16.0", "meta/muse-ember-1.1", "muse", "pplx+jev"),
    "pplx+jev, arbitre Terra direct": ("ci/pplx-decider-v1.2", "ci/jev-1.16.0", "openai/gpt-6.1-terra", "terra", "pplx+jev")}
FAMILLES = {"ouverture": lambda k, Q2, Q1: k in Q2.CONDITIONS, "sens": lambda k, Q2, Q1: k in Q2.QUESTIONS_SENS,
            "portée": lambda k, Q2, Q1: k in Q2.TAILLES, "degré": lambda k, Q2, Q1: k == "degre",
            "revenus": lambda k, Q2, Q1: k in Q1.CLASSES_REVENU or k == "statut_menages",
            "dispositif": lambda k, Q2, Q1: k in ("levier", "instrument", "cout", "financement", "chiffree"),
            "descriptif": lambda k, Q2, Q1: True}


# --- Garde ---------------------------------------------------------------------------------------------------------------

class Interdit(RuntimeError):
    """Connexion, sous-processus ou écriture hors du dossier de sortie, tentés pendant un prévol."""


class Garde:
    """Un crochet d'audit ne se retire pas : il est posé une fois, et n'agit qu'entre `with garde(...)`."""
    _pose = False
    active: "Garde | None" = None
    RESEAU = ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.sendto", "socket.sendmsg", "socket.bind", "urllib.Request")
    PROCESSUS = ("subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.startfile", "_winapi.CreateProcess")
    CHEMINS = ("os.remove", "os.rename", "os.mkdir", "os.rmdir", "os.link", "os.symlink", "os.truncate", "shutil.rmtree", "shutil.move",
               "shutil.copyfile", "shutil.copytree", "os.chmod", "os.utime")

    def __init__(self, *sorties: Path):
        self.sorties = [os.path.normcase(str(Path(s).resolve())) for s in sorties]
        self.refus: list[str] = []

    def permis(self, chemin: Any) -> bool:
        if isinstance(chemin, int):
            return True   # descripteur déjà ouvert : son ouverture a été contrôlée
        p = os.path.normcase(os.path.abspath(os.fsdecode(chemin)))
        return any(p == s or p.startswith(s + os.sep) for s in self.sorties)

    def refuser(self, quoi: str) -> None:
        self.refus.append(quoi)
        raise Interdit(quoi)

    def voir(self, evenement: str, args: tuple[Any, ...]) -> None:
        if evenement in self.RESEAU or evenement in self.PROCESSUS:
            self.refuser(f"{evenement} : interdit pendant un prévol")
        if evenement == "open":
            chemin, mode, drapeaux = args
            ecrit = any(c in mode for c in "wax+") if isinstance(mode, str) else bool((drapeaux or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC))
            if isinstance(chemin, (str, bytes, os.PathLike)) and os.path.basename(os.fsdecode(chemin)).startswith(".env"):
                self.refuser("ouverture d'un fichier .env")
            if ecrit and not self.permis(chemin):
                self.refuser(f"écriture hors du dossier de sortie : {chemin}")
        elif evenement in self.CHEMINS:
            cibles = args[1:2] if evenement in ("shutil.copyfile", "shutil.copytree") else args[:2] if evenement in ("os.rename", "shutil.move") else args[:1]
            for x in cibles:
                if isinstance(x, (str, bytes, os.PathLike)) and not self.permis(x):
                    self.refuser(f"{evenement} hors du dossier de sortie : {x}")

    def __enter__(self) -> "Garde":
        if not Garde._pose:
            sys.addaudithook(lambda e, a: Garde.active.voir(e, a) if Garde.active else None)
            Garde._pose = True
        self.avant, Garde.active = Garde.active, self
        self.pyc, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        return self

    def __exit__(self, *exc: Any) -> None:
        Garde.active, sys.dont_write_bytecode = self.avant, self.pyc


# --- Outils ----------------------------------------------------------------------------------------------------------------

def octets(x: Any) -> int:
    return len(json.dumps(x, ensure_ascii=False).encode("utf-8"))


def sha(x: Any) -> str:
    return hashlib.sha256(x if isinstance(x, bytes) else json.dumps(x, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def ecrire(chemin: Path, x: Any) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


class Donnees:
    """Base, décisions et textes de la racine, lus une fois ; les textes envoyés sont reconstruits par le code de production."""

    def __init__(self, racine: Path):
        import base_2027 as B
        import boussole_2027 as BO
        import contexte_2027 as CX
        from commun_2027 import blind_names
        self.c = BO.chemins(types.SimpleNamespace(racine=str(racine)))
        self.base = BO.charger_base(self.c)
        self.decisions = B.lire_json(self.c["decisions"], [])
        self.lexique = B.lire_json(self.c["lexique"], {})
        self.noms = blind_names(self.base.get("candidates") or [])
        self.masque = CX.masqueur(self.noms)
        # Le code de production relit le document entier pour chaque mesure ; ici, un document déjà lu est gardé.
        CX.json = types.SimpleNamespace(loads=lru_cache(maxsize=32)(json.loads), dumps=json.dumps)
        self.export = {r["id"]: r for r in (B.lire_json(self.c["export"], {}) or {}).get("proposals") or []}

    def a_lire(self) -> list[dict[str, Any]]:
        import lecture_q2_2027 as L
        return L.a_lire(self.base, self.decisions)

    def item(self, m: dict[str, Any]) -> dict[str, Any]:
        """Texte masqué d'une mesure, tel que la lecture q2 le construit (avant le nettoyage fait à l'envoi)."""
        import annotation_2027 as A
        import contexte_2027 as CX
        import lecture_q2_2027 as L
        return L.item_lu(CX.item(m, self.noms, self.c["corpus"] / "texts", self.lexique, self.masque, A.reprises(m, self.decisions)))


def etat_note(m: dict[str, Any]) -> str:
    a = m.get("annotation") or {}
    if not a.get("reponses"):
        return "sans note"
    return "note sur le texte courant" if a.get("version_mesure") == len(m["versions"]) and not m.get("a_annoter") else "note sur un texte antérieur"


def usage(m: dict[str, Any], export: dict[str, dict[str, Any]]) -> str:
    """Ce que devient la mesure dans l'export : elle compte, elle a un rôle qui ne pèse pas, ou elle attend une validation."""
    r = export.get(m["uid"])
    return "en attente, non publiée" if r is None else r.get("ro") or "compte"


# --- Inventaire et devis -------------------------------------------------------------------------------------------------------

def etats_envoyes(d: Donnees, mesures: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Par mesure : taille de ce qui partirait pour elle (deux formats), empreinte du texte réellement envoyé, passage trouvé ou non."""
    import essai_q2_2027 as E
    out = []
    for m in mesures:
        it = d.item(m)
        etat = E.etat(it)
        texte = json.dumps(etat, ensure_ascii=False)
        out.append({"uid": m["uid"], "id": it["id"], "candidat": m["candidate_id"], "version": len(m["versions"]), "note": etat_note(m),
                    "usage": usage(m, d.export), "openrouter": octets(etat), "ci": octets(texte), "texte": sha(texte.encode("utf-8")),
                    "nettoye": sha({k: v for k, v in it.items() if k in etat}) != sha({k: v for k, v in etat.items() if k != "lecture"}),
                    "passage": bool(it.get("passage")), "lexique": bool(it.get("lexique")), "item": it})
    return out


def fixes() -> dict[str, list[int]]:
    """Octets constants (consigne, questions, enveloppe) de chaque appel d'une lecture, par format ; le dernier est la destination."""
    import decisions_2027 as DX
    import destination_q2_2027 as DE
    import essai_destination_2027 as ED
    import essai_q2_2027 as E
    vide = {"title": "x"}
    out = {}
    for nom, modele in (("openrouter", "nace-ai/drex-max"), ("ci", "ci/drex-max-v2")):
        corps = [*E.methode_decision().requetes(modele, vide), *ED.methode_lecteur(DE.question()).requetes(modele, vide)]
        etat = E.etat(vide)
        variable = octets(json.dumps(etat, ensure_ascii=False)) if nom == "ci" else octets(etat)
        out[nom] = [octets(DX.corps_fournisseur(c)[1]) - variable for c in corps]
    return out


def jetons_lecteur(modele: str, variable: int, constant: int, cas: str) -> float:
    t = TARIFS[modele]
    return (variable + constant) / t["octets"] + (t.get("plus") or (0, 0))[cas == "haut"]


def devis_lecteur(modele: str, etats: list[dict[str, Any]], fixe: dict[str, list[int]], cas: str) -> dict[str, float]:
    """Trois appels par mesure, puis la destination sur la part des mesures dont le budget public bouge."""
    fmt = "ci" if modele.startswith("ci/") else "openrouter"
    prix = TARIFS[modele]["vu" if cas != "haut" else "plein"][0] / 1e6
    part, relance = PART_DESTINATION[CAS.index(cas)], 1 + RELANCES[cas][0]
    lecture = sum(jetons_lecteur(modele, e[fmt], f, cas) for e in etats for f in fixe[fmt][:-1])
    destination = part * sum(jetons_lecteur(modele, e[fmt], fixe[fmt][-1], cas) for e in etats)
    return {"lecture": lecture * prix * relance, "destination": destination * prix * relance, "jetons": lecture + destination,
            "appels": len(etats) * (len(fixe[fmt]) - 1) + round(part * len(etats))}


def devis_arbitre(arbitre: str, sorte: str, paire: str, n: int, cas: str) -> dict[str, float]:
    i = CAS.index(cas)
    prix = TARIFS[arbitre]["vu" if cas != "haut" else "plein"]
    entree, sortie = (x * (.9, 1.0, 1.3)[i] for x in ARBITRE_PAR_FICHE[sorte])
    fiches = n * LITIGES[paire][i]
    return {"fiches": round(fiches), "cout": fiches * (entree * prix[0] + sortie * prix[1]) / 1e6 * (1 + RELANCES[cas][1])}


def devis(etats: list[dict[str, Any]], fixe: dict[str, list[int]]) -> dict[str, Any]:
    out = {}
    for nom, (l1, l2, arb, sorte, paire) in SYSTEMES.items():
        out[nom] = {}
        for cas in CAS:
            a, b, c = devis_lecteur(l1, etats, fixe, cas), devis_lecteur(l2, etats, fixe, cas), devis_arbitre(arb, sorte, paire, len(etats), cas)
            out[nom][cas] = {"lecteur1": round(a["lecture"], 2), "lecteur2": round(b["lecture"], 2),
                             "destination": round(a["destination"] + b["destination"], 2), "arbitre": round(c["cout"], 2),
                             "fiches_arbitrees": c["fiches"], "appels_lecteurs": round(a["appels"] + b["appels"]),
                             "total": round(a["lecture"] + b["lecture"] + a["destination"] + b["destination"] + c["cout"], 2)}
    return out


def famille(k: str) -> str:
    import questionnaire_2027 as Q1
    import questionnaire_q2_2027 as Q2
    return next(f for f, test in FAMILLES.items() if test(k, Q2, Q1))


def poids_familles() -> dict[str, float]:
    """Part de chaque famille dans le texte des questions : c'est lui qu'on paie surtout. La mesure elle-même est répartie au prorata."""
    import essai_q2_2027 as E
    qs, c = E.questions_decision(), Counter()
    for k, q in qs.items():
        c[famille(k)] += octets({k: q})
    return {f: round(c[f] / sum(c.values()), 4) for f in FAMILLES}


def cout_par_famille(etats: list[dict[str, Any]], fixe: dict[str, list[int]], nom: str) -> dict[str, dict[str, float]]:
    """Cas central. Lecteurs : au prorata du texte des questions. Arbitre : au prorata des questions qu'il reçoit. Approximation des deux côtés."""
    l1, l2, arb, sorte, paire = SYSTEMES[nom]
    poids, posees = poids_familles(), QUESTIONS_ARBITRE[paire]
    lecteurs = [devis_lecteur(m, etats, fixe, "central")["lecture"] for m in (l1, l2)]
    arbitre = devis_arbitre(arb, sorte, paire, len(etats), "central")["cout"]
    return {f: {"lecteur1": round(lecteurs[0] * p, 2), "lecteur2": round(lecteurs[1] * p, 2),
                "arbitre": round(arbitre * posees.get(f, 0) / sum(posees.values()), 2)} for f, p in poids.items()}


def question_de_plus(etats: list[dict[str, Any]], modeles: tuple[str, ...]) -> float:
    """Coût d'une question de longueur moyenne ajoutée à un appel existant, pour toutes les mesures et ces lecteurs (cas central)."""
    import essai_q2_2027 as E
    qs = E.questions_decision()
    moyenne = octets(qs) / len(qs)
    return round(sum(len(etats) * moyenne / TARIFS[m]["octets"] * TARIFS[m]["vu"][0] / 1e6 for m in modeles), 3)


def cles_en_cache(d: Donnees, etats: list[dict[str, Any]], modeles: tuple[str, ...]) -> dict[str, int]:
    """Lectures v8 déjà payées et encore valables. Les caches ne sont pas chargés : seules leurs clés sont relevées."""
    import essai_q2_2027 as E
    connues: set[bytes] = set()
    for nom in ("cache_lecture_q2", "cache_essai_q2"):
        if d.c[nom].exists():
            connues |= set(re.findall(rb'"([0-9a-f]{64})"\s*:', d.c[nom].read_bytes()))
    if not connues:
        return dict.fromkeys(modeles, 0)
    dec = E.methode_decision()
    return {m: sum(dec.cle(m, e["item"]).encode() in connues for e in etats) for m in modeles}


def lots(etats: list[dict[str, Any]], taille: int = 2000, pilote: int = 200) -> list[list[str]]:
    """Un lot d'essai puis des lots égaux, dans un ordre tiré par empreinte : chaque lot ressemble au corpus, un arrêt ne biaise personne."""
    ordre = [e["uid"] for e in sorted(etats, key=lambda e: sha(f"prevol/{e['uid']}".encode()))]
    return [ordre[:pilote], *(ordre[i:i + taille] for i in range(pilote, len(ordre), taille))]


def inventaire(racine: Path, sortie: Path) -> dict[str, Any]:
    import essai_q2_2027 as E
    import questionnaire_q2_2027 as Q2
    d = Donnees(racine)
    mesures = d.a_lire()
    etats, fixe = etats_envoyes(d, mesures), fixes()
    comptent = [e for e in etats if e["usage"] == "compte"]
    tableau = Counter((e["usage"], e["note"]) for e in etats)
    par_methode = Counter(((m.get("annotation") or {}).get("methode") or "aucune", etat_note(m)) for m in mesures)
    textes = Counter(e["texte"] for e in etats)
    pilote = lots(etats)
    r = {"questionnaire": {"methode": E.METHODE, "conditions": len(Q2.CONDITIONS), "questions": len(Q2.QUESTIONS), "complements": list(Q2.COMPLEMENTS),
                           "empreinte": sha({"q": E.questions_decision(), "regles": E.REGLES, "lots": E.LOTS})},
         "base": {"mesures": len(d.base["mesures"]), "statuts": dict(Counter(m["statut"] for m in d.base["mesures"]))},
         "a_lire": {"total": len(etats), "usage": dict(Counter(e["usage"] for e in etats)), "note": dict(Counter(e["note"] for e in etats)),
                    "usage_et_note": {f"{a} | {b}": n for (a, b), n in sorted(tableau.items())},
                    "methode_et_note": {f"{a} | {b}": n for (a, b), n in sorted(par_methode.items())},
                    "candidats": dict(Counter(e["candidat"] for e in etats).most_common()),
                    "nature": dict(Counter(m["versions"][-1].get("nature") or "origine" for m in mesures))},
         "etats_par_axe_avant": etats_reponses(mesures),
         "textes": {"sans_passage": sum(not e["passage"] for e in etats), "avec_lexique": sum(e["lexique"] for e in etats),
                    "changes_par_le_nettoyage_apres_la_cle": sum(e["nettoye"] for e in etats),
                    "identiques_en_trop": sum(n - 1 for n in textes.values()), "identifiants_courts_distincts": len({e["id"] for e in etats}),
                    "octets_median": statistics.median(e["ci"] for e in etats), "octets_max": max(e["ci"] for e in etats), "octets_fixes": fixe},
         "deja_payees": cles_en_cache(d, etats, tuple(dict.fromkeys(m for s in SYSTEMES.values() for m in s[:2]))),
         "familles": poids_familles(),
         "cout_par_famille": {n: cout_par_famille(etats, fixe, n) for n in SYSTEMES if n.startswith(("témoin, config", "système"))},
         "une_question_de_plus": {"drex+pplx": question_de_plus(etats, ("ci/drex-max-v2", "ci/pplx-decider-v1.2")), "pplx+jev": question_de_plus(etats, ("ci/pplx-decider-v1.2", "ci/jev-1.16.0"))},
         "heures_des_lecteurs": {"un appel à la fois, comme le code actuel": round(6 * len(etats) * DELAIS["seul"] / 3600, 1),
                                 "12 appels à la fois": round(6 * len(etats) * DELAIS["banc, 12 à la fois"] / 12 / 3600, 1)},
         "devis": {"toutes": devis(etats, fixe), "seules_celles_qui_comptent": devis(comptent, fixe)},
         "reserve_max": {m: round(max(e["ci" if m.startswith("ci/") else "openrouter"] + max(fixe["ci" if m.startswith("ci/") else "openrouter"]) for e in etats)
                                  / OCTETS_RESERVE * TARIFS[m]["plein"][0] / 1e6, 6) for m in ("ci/drex-max-v2", "ci/pplx-decider-v1.2", "ci/jev-1.16.0")},
         "lots": [len(x) for x in pilote],
         "manifeste": sha([(e["uid"], e["version"], e["texte"]) for e in sorted(etats, key=lambda e: e["uid"])])}
    ecrire(sortie / "prevol.json", r)
    numero = {u: n for n, lot in enumerate(pilote) for u in lot}
    ecrire(sortie / "manifeste.csv", "uid;lot;version;usage;note;texte\n" + "".join(
        f"{e['uid']};{numero[e['uid']]};{e['version']};{e['usage']};{e['note']};{e['texte']}\n" for e in etats))
    return r


# --- Moteur de répétition --------------------------------------------------------------------------------------------------------

class PlafondAtteint(RuntimeError):
    pass


class Coupure(RuntimeError):
    """Arrêt brutal simulé du programme."""


class Journal:
    """Fichier en ajout seul, gardé ouvert et vidé à chaque ligne : le rouvrir coûte 86 ms sur le disque du projet, contre 2 ms ainsi."""

    def __init__(self, chemin: Path):
        chemin.parent.mkdir(parents=True, exist_ok=True)
        coupee = chemin.exists() and not chemin.read_bytes()[-1:] in (b"", b"\n")
        self.f = chemin.open("a", encoding="utf-8", newline="\n")
        if coupee:
            self.f.write("\n")   # la ligne coupée net reste seule : la suivante ne s'y colle pas

    def ajouter(self, x: dict[str, Any]) -> None:
        self.f.write(json.dumps(x, ensure_ascii=False) + "\n")
        self.f.flush()

    def fermer(self) -> None:
        self.f.close()


class Comptes:
    """Livre de dépenses en ajout seul. Une réserve sans solde (coupure, délai) compte pour son maximum, à la reprise aussi."""

    def __init__(self, chemin: Path):
        self.verrou, self.lignes, self.somme = threading.Lock(), {}, 0.0
        for x in lignes(chemin):
            self._compter(x)
        self.journal = Journal(chemin)

    @staticmethod
    def valeur(x: dict[str, Any]) -> float:
        return x["reel"] if x.get("reel") is not None else x["reserve"]

    def _compter(self, x: dict[str, Any]) -> None:
        ligne = self.lignes.setdefault(x["id"], {})
        avant = self.valeur(ligne) if ligne else 0.0
        ligne.update(x)
        self.somme += self.valeur(ligne) - avant

    def total(self) -> float:
        return self.somme

    def _ajouter(self, x: dict[str, Any]) -> None:
        self.journal.ajouter(x)
        self._compter(x)

    def reserver(self, modele: str, maximum: float, plafond: float) -> str:
        with self.verrou:
            if self.total() + maximum > plafond + 1e-12:
                raise PlafondAtteint(f"{self.total():.4f} $ comptés, {maximum:.4f} $ de plus au maximum, plafond {plafond:.4f} $")
            ident = f"r{len(self.lignes):07d}"
            self._ajouter({"id": ident, "modele": modele, "reserve": maximum})
            return ident

    def solder(self, ident: str, reel: float | None) -> None:
        with self.verrou:
            self._ajouter({"id": ident, "reel": reel})


def lignes(chemin: Path) -> list[dict[str, Any]]:
    """Lignes complètes d'un journal ; une ligne coupée net par un arrêt est ignorée, sa réponse sera redemandée."""
    out = []
    for x in chemin.read_text(encoding="utf-8", errors="replace").split("\n") if chemin.exists() else ():
        if x:
            try:
                out.append(json.loads(x))
            except ValueError:
                pass
    return out


def maximum(modele: str, envoi: dict[str, Any]) -> float:
    entree, sortie = TARIFS[modele]["plein"]
    return (octets(envoi) / OCTETS_RESERVE * entree + (envoi.get("max_tokens") or 0) * sortie) / 1e6


def cle_envoi(url: str, envoi: dict[str, Any], essai: int = 1) -> str:
    """Empreinte des octets qui partent : fournisseur, modèle, texte nettoyé et masqué, questions, leur ordre, paramètres, numéro d'essai."""
    return sha(f"{url}\0{essai}\0{json.dumps(envoi, ensure_ascii=False)}".encode("utf-8"))


class Moteur:
    """Seul chemin d'un appel : clé des octets envoyés, réserve du maximum, réponse écrite avant d'être lue, solde. `fournisseur` est une
    fonction locale ; la classe ne sait pas ouvrir de connexion et refuse de travailler hors de `Garde`."""

    def __init__(self, dossier: Path, plafond: float, fournisseur: Callable[[str, str, dict[str, Any]], dict[str, Any]]):
        if Garde.active is None:
            raise Interdit("Moteur hors de la garde : ce module ne lance rien de réel.")
        self.plafond, self.fournisseur, self.neufs = plafond, fournisseur, 0
        self.comptes = Comptes(dossier / "depenses.jsonl")
        self.recus = {x["cle"]: x["reponse"] for x in lignes(dossier / "appels.jsonl")}
        self.appels = Journal(dossier / "appels.jsonl")

    def __enter__(self) -> "Moteur":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.appels.fermer()
        self.comptes.journal.fermer()

    def demander(self, modele: str, url: str, envoi: dict[str, Any], uids: list[str], essai: int = 1) -> dict[str, Any] | None:
        """Réponse gardée ou neuve ; None après un délai dépassé (la réserve reste comptée, l'appel sera refait au prochain passage)."""
        k = cle_envoi(url, envoi, essai)
        if k in self.recus:
            return self.recus[k]
        ident = self.comptes.reserver(modele, maximum(modele, envoi), self.plafond)
        try:
            reponse = self.fournisseur(modele, url, envoi)
        except OSError:
            self.comptes.solder(ident, None)
            return None
        self.appels.ajouter({"cle": k, "modele": modele, "uids": uids, "essai": essai, "reponse": reponse})
        self.comptes.solder(ident, reponse["cout"])
        self.recus[k], self.neufs = reponse, self.neufs + 1
        return reponse


class FauxFournisseur:
    """Invente des réponses au bon format, toujours les mêmes pour un même envoi, et tient sa propre facture. `couper` : numéros d'appel où
    le programme est arrêté après facturation ; `delai` : numéros où la réponse facturée n'arrive jamais."""

    def __init__(self, ecart: float = .03, couper: tuple[int, ...] = (), delai: tuple[int, ...] = ()):
        self.ecart, self.couper, self.delai = ecart, set(couper), set(delai)
        self.n, self.facture, self.vus = 0, 0.0, Counter()

    def __call__(self, modele: str, url: str, envoi: dict[str, Any]) -> dict[str, Any]:
        self.n += 1
        self.vus[cle_envoi(url, envoi)] += 1
        entree, sortie = TARIFS[modele]["vu"]
        reponse = self.texte(envoi) if "messages" in envoi else self.decision(envoi)
        cout = round((octets(envoi) / TARIFS[modele]["octets"] * entree + (400 * len(reponse.get("rendu", [])) if "messages" in envoi else 0) * sortie) / 1e6, 8)
        self.facture += cout
        if self.n in self.couper:
            raise Coupure(f"arrêt simulé à l'appel {self.n}")
        if self.n in self.delai:
            raise TimeoutError("délai simulé")
        return {**reponse, "cout": cout}

    def decision(self, envoi: dict[str, Any]) -> dict[str, Any]:
        etat = envoi.get("input") or json.dumps(envoi["state"], ensure_ascii=False)
        qs = envoi["questions"] if isinstance(envoi["questions"], list) else [{"name": k, **q} for k, q in envoi["questions"].items()]
        out = {}
        for q in qs:
            nom, commun = q["name"], random.Random(sha(f"{etat}/{q['name']}".encode()))
            rng = random.Random(sha(f"{etat}/{q['name']}/{envoi['model']}".encode())) if random.Random(sha(f"{envoi['model']}/{q['name']}/{etat}".encode())).random() < self.ecart else commun
            if q["type"] in ("predicate", "noul"):
                out[nom] = {"type": q["type"], "probability" if q["type"] == "predicate" else "noul": rng.choice((.05, .1, .2, .9))}
                continue
            valeurs = [x["value"] for x in q["choices"]] if "choices" in q else list(range(len(q["levels"]))) if "levels" in q else \
                list(q["criteria"]) if isinstance(q["criteria"], dict) else list(range(len(q["criteria"])))
            v = rng.choice(valeurs)
            probs = [{"value": v, "probability": .8}] if isinstance(envoi["questions"], list) else {str(v): .8}
            out[nom] = {"type": q["type"], ("score" if q["type"] == "score" else "choice"): v, "confidence": .8, "probabilities": probs}
        return {"answers": out}

    def texte(self, envoi: dict[str, Any]) -> dict[str, Any]:
        contenu = envoi["messages"][0]["content"]
        x = json.loads(contenu[contenu.index("\n{") + 1:])
        if "options" in x:   # destination
            rendu = [{"id": m["id"], "value": m["A"], "confidence": .7} for m in x["mesures"]]
            return {"rendu": rendu, "choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"reviews": rendu})}}]}
        rendu = [{"id": m["id"], "litiges": [{"litige": y["litige"], "confiance": .7, "raison": "Réponse inventée.", "reponses": [
            {"question": k, "reponse": y["A"][k]["reponse"]} for k in y["questions"]]} for y in m["litiges"]]} for m in x["mesures"]]
        return {"rendu": rendu, "choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"arbitrages": rendu}, ensure_ascii=False)}}]}


URL_TEXTE = "https://openrouter.ai/api/v1/chat/completions"   # entre dans la clé seulement


def jouer(moteur: Moteur, items: dict[str, dict[str, Any]], systeme: tuple[str, ...]) -> dict[str, dict[str, Any]] | None:
    """Une passe : lecteurs, arbitre, destination, puis combinaison par le code de production. None tant qu'il manque une réponse : rien ne
    s'applique avant que tout soit là. Les lots de l'arbitre sont formés une fois les lecteurs complets, donc identiques à chaque reprise."""
    import arbitrage_q2_2027 as ARB
    import decisions_2027 as DX
    import destination_q2_2027 as DE
    import essai_destination_2027 as ED
    import essai_q2_2027 as E
    import lecture_q2_2027 as L
    l1, l2, arbitre = systeme[:3]
    lues: dict[str, dict[str, dict[str, Any]]] = {l1: {}, l2: {}}
    manque = False

    def lire(modele: str, u: str, corps: list[dict[str, Any]]) -> dict[str, Any] | None:
        rs = [moteur.demander(modele, *DX.corps_fournisseur(c), [u]) for c in corps]
        return {k: v for r in rs for k, v in DX._answers(DX.reponse_ci(r) if DX.chez_ci(modele) else r).items()} if all(rs) else None

    for modele in (l1, l2):
        for u, it in items.items():
            brut = lire(modele, u, E.methode_decision().requetes(modele, it))
            if brut is None:
                manque = True
            else:
                lues[modele][u] = E.lire_decision({"answers": brut})
    if manque:
        return None
    lits = {u: x for u, it in items.items() if (x := ARB.litiges(lues[l1][u], lues[l2][u], it["id"]))}
    file, arbitres = [ARB.item(items[u], x) for u, x in lits.items()], {}
    for i in range(0, len(file), L.TAILLE_LOT):
        lot = file[i:i + L.TAILLE_LOT]
        r = moteur.demander(arbitre, URL_TEXTE, ARB.requete(arbitre, lot, "low"), [x["id"] for x in lot])
        if r is None:
            manque = True
        else:
            arbitres.update(ARB.lire(r, lot))
    if manque:
        return None
    res = {u: L.combiner(lues[l1][u], lues[l2][u], lits.get(u), arbitres.get(it["id"])) for u, it in items.items()}
    if not all(res.values()):
        return None
    q = DE.question()
    lecteur, juge, disputees = ED.methode_lecteur(q), ED.methode_arbitre(q), {}
    for u in [u for u, r in res.items() if r["reponses"].get("eco_depense") in DE.CONCERNEES]:
        vals = [lire(m, u, lecteur.requetes(m, items[u])) for m in (l1, l2)]
        if not all(vals):
            manque = True
            continue
        a, b = (lecteur.lire({"answers": v})["value"] for v in vals)
        if a == b:
            res[u]["destination"] = a
        else:
            disputees[u] = ED.item_arbitre(items[u], a, b)
    if manque:
        return None
    file = list(disputees.values())
    for i in range(0, len(file), ED.TAILLE_LOT):
        lot = file[i:i + ED.TAILLE_LOT]
        r = moteur.demander(arbitre, URL_TEXTE, juge.requete(arbitre, lot, "low"), [x["id"] for x in lot])
        if r is None:
            return None
        rendu = juge.lire(r, lot)
        for u, x in disputees.items():
            if x["id"] in rendu:
                res[u]["destination"] = rendu[x["id"]]["value"]
    return res


# --- Application sur une copie, invariants, retour arrière ------------------------------------------------------------------------------

def appliquer_copie(base: dict[str, Any], res: dict[str, dict[str, Any]], systeme: tuple[str, ...], date: str) -> dict[str, Any]:
    """Copie de la base avec les réponses rangées par le code de production, et l'annotation d'avant gardée entière : le code actuel n'en
    garde que sept champs sur ceux qu'elle porte."""
    import lecture_q2_2027 as L
    import questionnaire_q2_2027 as Q2
    apres = copy.deepcopy(base)
    garde = L.LECTEURS, L.ARBITRE
    L.LECTEURS, L.ARBITRE = tuple(systeme[:2]), systeme[2]
    try:
        for m in apres["mesures"]:
            r = res.get(m["uid"])
            if not r:
                continue
            entiere = copy.deepcopy(m.get("annotation"))
            L.appliquer(m, r, date)
            if entiere and entiere.get("reponses"):
                h = m.setdefault("historique", {}).setdefault("annotations_precedentes", [])
                h[-1:] = [entiere]
            if r.get("destination"):
                m["annotation"]["reponses"]["eco_destination"] = r["destination"]
                m["annotation"]["destination"] = {"methode": Q2.METHODE_DESTINATION, "date": date, "version_mesure": len(m["versions"])}
    finally:
        L.LECTEURS, L.ARBITRE = garde
    return apres


# Seuls champs qu'une renotation a le droit de changer ; tout autre champ, connu ou ajouté plus tard, doit rester identique.
RECALCULES = ("annotation", "calculs", "file", "a_annoter", "historique")


def invariants(avant: dict[str, Any], apres: dict[str, Any], lues: set[str]) -> list[str]:
    """Ce qu'une renotation n'a pas le droit de changer. Liste vide : tout est conservé."""
    out = []
    a, b = ({m["uid"]: m for m in x["mesures"]} for x in (avant, apres))
    if list(a) != list(b):
        out.append(f"mesures : {len(set(a) - set(b))} perdues, {len(set(b) - set(a))} apparues, ou ordre changé")
    if {k: v for k, v in avant.items() if k not in ("meta", "mesures")} != {k: v for k, v in apres.items() if k not in ("meta", "mesures")}:
        out.append("candidats, thèmes, compteurs ou schéma modifiés")
    if avant["meta"].get("documents_integres") != apres["meta"].get("documents_integres"):
        out.append("documents intégrés modifiés")
    for u in a.keys() & b.keys():
        x, y = a[u], b[u]
        for k in (x.keys() | y.keys()) - set(RECALCULES):
            if x.get(k) != y.get(k):
                out.append(f"{u} : {k} modifié")
        hx, hy = x.get("historique") or {}, y.get("historique") or {}
        if {k: v for k, v in hx.items() if k != "annotations_precedentes"} != {k: v for k, v in hy.items() if k != "annotations_precedentes"}:
            out.append(f"{u} : historique modifié")
        px, py = hx.get("annotations_precedentes") or [], hy.get("annotations_precedentes") or []
        if u not in lues:
            if x.get("annotation") != y.get("annotation") or px != py:
                out.append(f"{u} : annotation changée sans lecture")
            continue
        if py[:len(px)] != px:
            out.append(f"{u} : anciennes annotations réécrites")
        if (x.get("annotation") or {}).get("reponses") and x["annotation"] not in py:
            out.append(f"{u} : annotation précédente incomplète dans l'historique")
        n = y.get("annotation") or {}
        if n.get("version_mesure") != len(y["versions"]) or y.get("a_annoter"):
            out.append(f"{u} : nouvelle note mal datée")
    return out


QUESTIONS_AXE = {"eco": ("eco_depense", "eco_marche", "eco_transfert"), "soc": ("soc_autorite", "soc_libertes"), "sov": ("sov_niveau",),
                 "ouverture": ("ouv_sens", "droits_statut"), "ecolo": ("env_sens",), "inst": ("inst_objet",), "inter": ("int_alliances",), "defense": ("def_effort",)}


def etats_reponses(mesures: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    """Par axe : pas encore lue ; hors sujet (condition fausse) ; sans note (sujet ouvert, mais aucune réponse ne donne de direction) ; neutre
    (note 0) ; orientée. L'export ne porte qu'un vide pour les trois premiers : ce compte se fait donc sur la base."""
    import questionnaire_q2_2027 as Q2
    out: dict[str, Counter] = {x: Counter() for x in Q2.AXES}
    for m in mesures:
        r = (m.get("annotation") or {}).get("reponses")
        v = Q2.calculer(r)[0] if r else None
        for x in Q2.AXES:
            out[x]["non lue" if v is None else "orientée" if v.get(x) else "neutre" if v.get(x) == 0
                   else "sans note" if any(r.get(q) for q in QUESTIONS_AXE[x]) else "hors sujet"] += 1
    return {x: dict(c) for x, c in out.items()}


def positions(lignes_export: list[dict[str, Any]]) -> dict[str, dict[str, tuple[float, int]]]:
    """Par candidat et par axe : moyenne pondérée par l'importance et nombre de notes. Approximation de la carte, qui passe par les thèmes."""
    s: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0]))
    for r in lignes_export:
        if r.get("ro"):
            continue
        v = r.get("v") or {}
        for k in ("eco", "soc", "sov", "ouverture", "ecolo", "inst", "inter", "defense"):
            if isinstance(v.get(k), (int, float)):
                p, x = float(v.get("importance") or 50), s[r["c"]][k]
                x[0], x[1], x[2] = x[0] + p * v[k], x[1] + p, x[2] + 1
    return {c: {k: (round(a / p, 1), n) for k, (a, p, n) in d.items()} for c, d in s.items()}


def comparer(avant: dict[str, Any], apres: dict[str, Any], minimum: int = 10) -> dict[str, Any]:
    """Export d'avant contre export d'après : propositions, états des notes, positions et paires de candidats qui changent d'ordre."""
    pa, pb = avant["proposals"], apres["proposals"]
    ia, ib = {r["id"] for r in pa}, {r["id"] for r in pb}
    a, b = positions(pa), positions(pb)
    axes: dict[str, Any] = {}
    for k in ("eco", "soc", "sov", "ouverture", "ecolo", "inst", "inter", "defense"):
        cs = [c for c in a if c in b and k in a[c] and k in b[c] and min(a[c][k][1], b[c][k][1]) >= minimum]
        ecarts = {c: round(b[c][k][0] - a[c][k][0], 1) for c in cs}
        inversions = sum((a[x][k][0] - a[y][k][0]) * (b[x][k][0] - b[y][k][0]) < 0 for i, x in enumerate(cs) for y in cs[i + 1:])
        axes[k] = {"candidats": len(cs), "ecart_max": max(map(abs, ecarts.values()), default=0), "inversions": inversions, "ecarts": ecarts}
    return {"propositions": {"avant": len(ia), "apres": len(ib), "perdues": len(ia - ib), "nouvelles": len(ib - ia)},
            "methodes": {"avant": avant["meta"].get("methodes"), "apres": apres["meta"].get("methodes")},
            "gardees_avec_leur_ancienne_note": sum(r.get("badge") == "en_revision" for r in pb), "axes": axes}


# --- Répétition ------------------------------------------------------------------------------------------------------------------

def repeter(d: Donnees, n: int, sortie: Path, nom: str = "système scellé pplx+jev@muse", graine: int = 20261227) -> dict[str, Any]:
    """Joue le lancement sur n vraies mesures : une passe sans incident (référence), puis la même avec deux arrêts brutaux, deux délais et un
    plafond trop bas ; reprend jusqu'au bout ; compare. Tout reste dans `sortie`."""
    systeme = SYSTEMES[nom]
    mesures = random.Random(graine).sample(d.a_lire(), n)
    items = {m["uid"]: d.item(m) for m in mesures}
    base = {**d.base, "mesures": mesures}
    r: dict[str, Any] = {"mesures": n, "systeme": nom, "graine": graine}
    with tempfile.TemporaryDirectory(dir=sortie) as tmp:
        tranquille = FauxFournisseur()
        with Moteur(Path(tmp) / "reference", 1e9, tranquille) as m:
            attendu = jouer(m, items, systeme)
            plus_forte = max(x["reserve"] for x in m.comptes.lignes.values())
        total = tranquille.n
        dossier, serveur = Path(tmp) / "coupee", FauxFournisseur(couper=(total // 5, total // 2), delai=(total // 7, total // 3))
        plafonds, i, passages, obtenu = [tranquille.facture * .6, tranquille.facture * 2 + 5 * plus_forte], 0, [], None
        depasse = False
        while obtenu is None and len(passages) < 12:
            with Moteur(dossier, plafonds[i], serveur) as m:   # rien ne survit d'un passage à l'autre, sauf les deux journaux
                try:
                    obtenu, fin = jouer(m, items, systeme), "passe finie"
                except Coupure as e:
                    fin = str(e)
                except PlafondAtteint:
                    fin, i = "plafond atteint", min(i + 1, len(plafonds) - 1)
            depasse |= serveur.facture > m.plafond + 1e-9 or m.comptes.total() < serveur.facture - 1e-9
            passages.append({"fin": fin, "appels": serveur.n, "facture": round(serveur.facture, 5), "compte": round(m.comptes.total(), 5), "plafond": round(m.plafond, 5)})
        avant_reprise = serveur.n
        with Moteur(dossier, plafonds[-1], serveur) as m:
            jouer(m, items, systeme)
        perdues = len(serveur.couper) + len(serveur.delai)
        r.update(passages=passages, appels_reference=total, appels_avec_incidents=serveur.n, reponses_perdues_par_les_incidents=perdues,
                 controles={"résultat identique au passage sans incident": obtenu == attendu,
                            "plafond jamais dépassé, facture invisible comprise": not depasse,
                            "aucun appel payé deux fois hors incidents": serveur.n == total + perdues,
                            "relance après la fin : aucun appel": serveur.n == avant_reprise})
        if obtenu:
            source = json.dumps(base, ensure_ascii=False).encode("utf-8")
            apres = appliquer_copie(base, obtenu, systeme, "2026-12-27T00:00:00+00:00")
            copie, secours = Path(tmp) / "base.json", Path(tmp) / "secours.json"
            copie.write_bytes(source)
            secours.write_bytes(source)
            ecrire(copie, apres)
            os.replace(secours, copie)   # retour arrière : la copie d'avant remplace le fichier entier
            r["controles"].update({"rien de perdu à l'application": not (v := invariants(base, apres, set(obtenu))),
                                   "base d'origine intacte": sha(json.dumps(base, ensure_ascii=False).encode("utf-8")) == sha(source),
                                   "retour arrière à l'octet près": sha(copie.read_bytes()) == sha(source),
                                   "seconde application : mêmes réponses": all(x["annotation"]["reponses"] == y["annotation"]["reponses"] for x, y in zip(
                                       apres["mesures"], appliquer_copie(apres, obtenu, systeme, "2026-12-28T00:00:00+00:00")["mesures"]))})
            r["ecarts_invariants"], r["etats_inventes"] = v[:20], etats_reponses(apres["mesures"])
    r["prix_simule"], r["plus_forte_reserve"] = round(tranquille.facture, 4), round(plus_forte, 6)
    r["reussie"] = all(r["controles"].values())
    ecrire(sortie / "repetition.json", r)
    return r


# --- Constats sur le code de lecture actuel ------------------------------------------------------------------------------------------

def constats(sortie: Path) -> list[dict[str, Any]]:
    """Propriétés demandées au lancement, essayées sur le code actuel avec des réponses inventées. Un constat passe à « tenu » quand le code change."""
    import arbitrage_q2_2027 as ARB
    import base_2027 as B
    import contexte_2027 as CX
    import decisions_2027 as DX
    import essai_q2_2027 as E
    import lecture_q2_2027 as L
    import texte_lecture_2027 as T
    from llm_logging_2027 import LLMJournal
    from commun_2027 import masquer_alias
    from unittest import mock
    out: list[dict[str, Any]] = []

    def dire(nom: str, tenu: bool, detail: str, ou: str) -> None:
        out.append({"propriete": nom, "tenu": bool(tenu), "detail": detail, "ou": ou})

    modele, it = "ci/drex-max-v2", {"id": "00000001", "theme": "x", "title": "Mesure", "description": "Texte.", "quote": "Texte.", "passage": "Texte."}
    dec, faux = E.methode_decision(), FauxFournisseur()
    with tempfile.TemporaryDirectory(dir=sortie) as tmp:
        def journal(nom: str) -> Any:
            return LLMJournal(Path(tmp) / f"{nom}.jsonl")

        def reseau(prix: float | None, panne: int = 0) -> Any:
            n = [0]

            def appel(req: Any, delai: float, *, journal: Any, stage: str, proposal_ids: list[str]) -> dict[str, Any]:
                n[0] += 1
                if n[0] == panne:
                    raise TimeoutError("délai simulé")
                corps = json.loads(req.data)
                r = {**faux.decision(corps), **({"billing": {"billed_cost_usd": prix}} if prix is not None else {})}
                journal.write("api_response", response=r)
                return r
            appel.n = n   # type: ignore[attr-defined]
            return appel

        def lire(a: Any, nom: str, plafond: float, cache: dict[str, Any], items: list[dict[str, Any]]) -> dict[str, int]:
            j = journal(nom)
            try:
                with mock.patch("builtins.print"):
                    return DX.lire_direct(items, modele, "aucune", j, plafond, cache.update, appel=a, cout_estime=L.COUT_PAR_MODELE[modele], methode=dec)
            finally:
                j.close()
        from update_corpus_2027 import journal_cost
        lire(reseau(.0003), "plafond", .0007, {}, [it])
        vu = journal_cost(Path(tmp) / "plafond.jsonl")
        dire("Plafond vérifié avant chaque appel, sur le coût maximal", vu <= .0007, f"plafond 0,0007 $, dépensé {vu:.4f} $ : le contrôle se fait par mesure (3 appels) ou par lot, sur un coût moyen ; le dépassement reste borné à cette mesure ou à ce lot", "decisions_2027.lire_direct, contexte_2027.relire_direct")
        a, a2, cache = reseau(.0002, panne=3), reseau(.0002), {}
        lire(a, "delai", 1, cache, [it])
        lire(a2, "delai2", 1, cache, [it])
        dire("Une réponse payée n'est jamais redemandée", a.n[0] + a2.n[0] == 4, f"panne au 3e appel d'une mesure : ses 2 réponses payées sont perdues, {a2.n[0]} appels refaits", "decisions_2027.lire_direct (cache écrit par mesure)")
        compte = journal_cost(Path(tmp) / "delai.jsonl")
        dire("Un appel sans facture reçue reste compté", compte > 2 * .0002 + 1e-9, f"3 appels partis, {compte:.4f} $ comptés, soit les 2 réponses reçues : un délai dépassé vaut 0 $", "update_corpus_2027.journal_cost")
        dire("Coût connu si la facture manque", DX.cout_ci(modele, {"usage": {"input_tokens": 1000}}) is not None, f"{modele} n'a pas de prix de secours dans TARIFS_CI", "decisions_2027.TARIFS_CI")
        for nom in ("a", "b"):
            (Path(tmp) / f"x_avant_{nom}.json").write_text("{}", encoding="utf-8")
        cible = Path(tmp) / "x.json"
        cible.write_text("0", encoding="utf-8")
        for i in range(8):   # l'horodatage est à la seconde : on le simule
            with mock.patch.object(B, "datetime") as dt:
                dt.now.return_value.strftime.return_value = f"20270101_00000{i}"
                B.ecrire_json(cible, i, Path(tmp))
        restent = sorted(p.name for p in Path(tmp).glob("x_2027*.json"))
        dire("La base d'avant survit à toute la renotation", "x_20270101_000000.json" in restent, f"après 8 écritures il reste {len(restent)} copies datées : les copies nommées « avant_… » occupent des places sur les 5", "base_2027.ecrire_json (garder=5)")
    cle, corps = dec.cle(modele, it), dec.requetes(modele, it)
    coupe = {**it, "passage": "une réor-\nganisation"}
    with mock.patch.object(T, "graphies", lambda: frozenset({"réorganisation"})):
        k2, e2 = dec.cle(modele, coupe), dec.requetes(modele, coupe)
    with mock.patch.object(T, "graphies", lambda: frozenset()):
        k3, e3 = dec.cle(modele, coupe), dec.requetes(modele, coupe)
    dire("La clé porte le texte réellement envoyé", (e2 == e3) == (k2 == k3), "le nettoyage est fait après le calcul de la clé : changer la liste des graphies change le texte envoyé, pas la clé", "essai_q2_2027.methode_decision, texte_lecture_2027.lecture")
    with mock.patch.object(E, "LOTS", tuple(reversed(E.LOTS))):
        k4, e4 = E.methode_decision().cle(modele, it), E.methode_decision().requetes(modele, it)
    dire("La clé porte le découpage des questions en appels", k4 != cle or e4 == corps, "réunir autrement les questions change les réponses (essai du 26 novembre), pas la clé", "essai_q2_2027.methode_decision")
    autre = {**it, "passage": "Autre."}
    dire("La clé distingue modèle, fournisseur, texte et contexte", len({cle, dec.cle("nace-ai/drex-max", it), dec.cle("ci/drex-max-v1.2", it), dec.cle(modele, autre)}) == 4, "modèle avec son préfixe, titre, description, citation, passage et lexique", "essai_q2_2027.methode_decision")
    m = {"uid": "m-x-0001", "statut": "active", "versions": [{}], "annotation": {"version": "q2", "methode": L.METHODE, "version_mesure": 1, "lecteurs": ["un-autre/modele"]}}
    dire("Une mesure lue par d'autres modèles est à relire", bool(L.a_lire({"mesures": [m]}, [])), "l'état « lue » ne regarde que la méthode et la version du texte : changer de lecteur en route mélange deux systèmes sans le dire", "lecture_q2_2027.a_lire")
    ancienne = {"version": "q2", "methode": "essai-q2-v7", "modele": "x", "lecteurs": ["a", "b"], "date": "d", "version_mesure": 1, "reponses": {"degre": "notable"}, "confiances": {}, "arbitrage": ["degre"], "arbitrages": {"degre": {}}, "divergences": ["degre"], "note": None}
    m = {"uid": "m-x-0001", "versions": [{}], "annotation": dict(ancienne)}
    L.appliquer(m, {"reponses": {}, "confiances": {}, "arbitrage": [], "divergences": []}, "e")
    perdus = sorted(set(ancienne) - set(m["historique"]["annotations_precedentes"][-1]))
    dire("Les réponses précédentes restent dans l'historique", m["historique"]["annotations_precedentes"][-1]["reponses"] == ancienne["reponses"], "réponses, confiances, modèle et date gardés", "lecture_q2_2027.appliquer")
    dire("L'annotation précédente est gardée entière", not perdus, "perdus : " + ", ".join(perdus), "lecture_q2_2027.appliquer")
    lu = E.lire_decision({"answers": {k: v for c in corps for k, v in DX._answers(DX.reponse_ci(faux.decision(DX.corps_fournisseur(c)[1]))).items()}})
    r = {"m1": lu, "m2": lu}
    et = {L.LECTEUR1: {"lues": r}, L.LECTEUR2: {"lues": {"m1": lu}}, "arbitres": {}}
    dire("Rien ne s'applique avant que tout soit lu", not (L.resultats([{"id": "m1"}, {"id": "m2"}], et) or ARB.litiges(lu, lu, "m1")), "une partie lue est rangée dans la base puis exportée : anciennes et nouvelles notes se mélangent", "boussole_2027.cmd_lecture_q2")
    demande = ARB.requete("openai/gpt-6.1-terra", [ARB.item(it, [])], "low")
    dire("L'arbitre a un fournisseur et un prix maximal imposés", "provider" in demande, "un même modèle se vend jusqu'à deux fois plus cher selon le fournisseur choisi par OpenRouter", "arbitrage_q2_2027.requete")
    estime, borne = 10 * L.COUT_PAR_MODELE["openai/gpt-6.1-terra"] / 2, maximum("openai/gpt-6.1-terra (batch)", demande)
    dire("Un batch est refusé si son coût maximal dépasse le plafond", estime >= borne, f"comparé à un coût moyen : {estime:.3f} $ par lot de 10 pour un maximum de {borne:.3f} $, et un batch ne s'annule pas", "commun_2027.batch_submit")
    dire("Les probabilités de CheaperInference sont gardées", "probability" in E.garder({"a": {"type": "predicate", "probability": .8}})["a"], "celle des conditions est perdue en cache : pas de nouveau seuil sans repayer, et l'arbitre ne voit pas l'hésitation sur les questions oui ou non", "essai_q2_2027.GARDE")
    masque = CX.masqueur({"Rassemblement National"})
    with mock.patch.object(T, "graphies", lambda: frozenset({"rassemblement"})):
        envoye = json.dumps(E.etat(masquer_alias({**it, "passage": masque("le Rassem-\nblement National propose")})), ensure_ascii=False)
    dire("Aucun nom ne réapparaît après le masquage", "Rassemblement National" not in envoye, "un nom coupé en fin de ligne est recollé après le masquage", "contexte_2027.masqueur puis texte_lecture_2027.lecture")
    return out


# --- Commandes --------------------------------------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    for nom in ("inventaire", "constats", "repeter"):
        s = sub.add_parser(nom)
        s.add_argument("--sortie", type=Path, default=SORTIE)
        if nom != "constats":
            s.add_argument("--racine", type=Path, required=True)
    s.add_argument("--n", type=int, default=400)
    s.add_argument("--systeme", choices=tuple(SYSTEMES), default="système scellé pplx+jev@muse")
    s = sub.add_parser("comparer")
    s.add_argument("avant", type=Path)
    s.add_argument("apres", type=Path)
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.action == "comparer":
        with Garde():
            print(json.dumps(comparer(*(json.loads(x.read_text(encoding="utf-8")) for x in (a.avant, a.apres))), ensure_ascii=False, indent=1))
        return 0
    if hasattr(a, "racine") and a.sortie.resolve().is_relative_to(a.racine.resolve() / "donnees"):
        p.error("--sortie ne peut pas être dans les données de production.")
    a.sortie.mkdir(parents=True, exist_ok=True)
    with Garde(a.sortie):
        if a.action == "inventaire":
            print(json.dumps(inventaire(a.racine, a.sortie), ensure_ascii=False, indent=1))
        elif a.action == "constats":
            rs = constats(a.sortie)
            ecrire(a.sortie / "constats.json", rs)
            for r in rs:
                print(f"{'tenu    ' if r['tenu'] else 'MANQUE  '}{r['propriete']}\n          {r['detail']} ({r['ou']})")
            print(f"{sum(r['tenu'] for r in rs)} tenus sur {len(rs)}.")
        else:
            r = repeter(Donnees(a.racine), a.n, a.sortie, a.systeme)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            return 0 if r["reussie"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
