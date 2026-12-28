#!/usr/bin/env python3
"""Prévol de la renotation q2 (v8, puis q3) : inventaire, devis, garanties du code et comparaison de deux exports. Aucun appel possible.

    python prevol_renotation_2027.py inventaire --racine DOSSIER [--sortie DOSSIER]   # mesures à lire, tailles, devis, lots
    python prevol_renotation_2027.py constats                                         # ce que le code de renotation garantit
    python prevol_renotation_2027.py comparer AVANT.json APRES.json                   # deux exports : états et positions

Tout tourne sous `garde_2027` : ni réseau, ni processus, ni `.env`, ni écriture hors de runs/prevol_renotation/ ; `--racine` n'est que lu.
Le lancement joué à blanc, avec coupures, est dans simulation_q2_2027.py (`repeter`) : il passe par la vraie commande.
Rapports : docs/notes/prevol_renotation_2027.md, docs/notes/fiabilisation_renotation_2027.md.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import random
import re
import statistics
import sys
import tempfile
import types
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from garde_2027 import Garde, sortie_isolee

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
OCTETS_RESERVE = 2.5          # estimation haute du devis (la plus forte facture vue en vaut 63 %), pas un maximum prouvé : voir appels_2027.Contrat
# Part des mesures en litige : 132 lectures de développement du banc A15 (bornes : intervalle de Wilson à 95 %).
LITIGES = {"drex+pplx": (.39, .48, .56), "pplx+jev": (.69, .77, .84)}
# Questions posées à l'arbitre sur ces mêmes litiges, par famille (portée : 2 questions, revenus : 5).
QUESTIONS_ARBITRE = {"drex+pplx": {"sens": 48, "portée": 30, "degré": 15, "revenus": 70}, "pplx+jev": {"sens": 112, "portée": 84, "degré": 21, "revenus": 95}}
def posees_a_l_arbitre(paire: str) -> dict[str, int]:
    """Questions que l'arbitre reçoit encore : q3 sépare les revenus, il n'en juge donc plus (Q2.REVENUS_RETENUS)."""
    import questionnaire_q2_2027 as Q2
    return {f: n for f, n in QUESTIONS_ARBITRE[paire].items() if f != "revenus" or Q2.REVENUS_RETENUS}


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
        from commun_2027 import blind_names
        self.c = BO.chemins(types.SimpleNamespace(racine=str(racine)))
        self.base = BO.charger_base(self.c)
        self.decisions = B.lire_json(self.c["decisions"], [])
        self.lexique = B.lire_json(self.c["lexique"], {})
        self.noms = blind_names(self.base.get("candidates") or [])
        self.export = {r["id"]: r for r in (B.lire_json(self.c["export"], {}) or {}).get("proposals") or []}

    def a_lire(self) -> list[dict[str, Any]]:
        import lecture_q2_2027 as L
        return L.a_lire(self.base, self.decisions)

    def items(self, mesures: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Textes tels que `annoter --q2` les enverra : nettoyés, masqués, vérifiés."""
        import renotation_q2_2027 as RQ
        return RQ.items_envoyes(self.c, self.base, self.decisions, mesures)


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
    for m, it in zip(mesures, d.items(mesures)):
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
    fiches = n * LITIGES[paire][i]   # borne haute sans les revenus : une fiche en litige sur eux seuls ne part plus
    reste = sum(posees_a_l_arbitre(paire).values()) / sum(QUESTIONS_ARBITRE[paire].values())   # approximation, au prorata des questions
    return {"fiches": round(fiches), "cout": reste * fiches * (entree * prix[0] + sortie * prix[1]) / 1e6 * (1 + RELANCES[cas][1])}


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
    poids, posees = poids_familles(), posees_a_l_arbitre(paire)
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
         "heures_des_lecteurs": {"un appel à la fois": round(6 * len(etats) * DELAIS["seul"] / 3600, 1),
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


# --- Comparaison de deux exports -----------------------------------------------------------------------------------------------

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


# --- Constats sur le code de renotation ------------------------------------------------------------------------------------------

def constats(sortie: Path) -> list[dict[str, Any]]:
    """Les seize propriétés demandées au lancement, essayées sur le code qui sert à la renotation, avec un fournisseur inventé. Les noms sont ceux du
    premier passage (27 décembre 2026, 2 tenues sur 16) : une régression se voit par comparaison."""
    import appels_2027 as AP
    import application_q2_2027 as APP
    import base_2027 as B
    import decisions_2027 as DX
    import essai_q2_2027 as E
    import lecture_q2_2027 as L
    import masquage_2027 as MQ
    import renotation_q2_2027 as RQ
    import simulation_q2_2027 as SIM
    import texte_lecture_2027 as T
    from unittest import mock
    out: list[dict[str, Any]] = []

    def dire(nom: str, tenu: bool, detail: str, ou: str) -> None:
        out.append({"propriete": nom, "tenu": bool(tenu), "detail": detail, "ou": ou})

    it, contrats = {"id": "00000001", "theme": "x", "title": "Mesure", "description": "Texte.", "quote": "Texte.", "passage": "Texte."}, SIM.contrats()
    avant = {"version": "q2", "methode": "essai-q2-v7", "modele": "x", "lecteurs": ["a", "b"], "date": "d", "version_mesure": 1, "reponses": {"degre": "notable"}, "confiances": {},
             "arbitrage": ["degre"], "arbitrages": {"degre": {}}, "divergences": ["degre"], "note": None}
    with tempfile.TemporaryDirectory(dir=sortie, ignore_cleanup_errors=True) as tmp:
        dossier, n = Path(tmp), iter(range(100))

        @contextlib.contextmanager
        def banc(pannes: dict[str, str] | None = None, plafond: float = 1.0) -> Any:
            """Registre neuf, vrai moteur, fournisseur inventé avec ces pannes."""
            d = dossier / f"b{next(n)}"
            d.mkdir()
            r = AP.Registre(d / "appels.sqlite", simulation=True, durable=False)
            f = SIM.Fournisseur(d / SIM.RELEVE, pannes or {})
            try:
                yield types.SimpleNamespace(r=r, f=f, moteur=lambda p=plafond: AP.Moteur(r, contrats, r.ouvrir_passage(AP.pico(p)), f, dormir=lambda s: None))
            finally:
                r.fermer()

        with banc() as b:
            passe = RQ.Passe(RQ.grille(), [it], b.r, contrats)
            un = AP.Contrat(L.LECTEUR1, contrats[L.LECTEUR1]).maximum({}, passe.cles(L.LECTEUR1, it)[0][1])
            m, refuse = b.moteur(AP.dollars(un)), False
            try:
                passe.lire(m, 1)
            except AP.PlafondAtteint:
                refuse = True
            dire("Plafond vérifié avant chaque appel, sur le coût maximal", refuse and b.f.n == 1 and b.r.compte(m.passage) <= un,
                 "plafond égal au maximum d'un appel : le premier part et coûte moins, le deuxième est refusé avant l'envoi car son maximum ne tient plus", "appels_2027.Registre.reserver")
        with banc({"3": "delai"}) as b:
            passe = RQ.Passe(RQ.grille(), [it], b.r, contrats)
            passe.lire(b.moteur(), 1)
            perdu = b.r.lignes("SELECT id, reserve FROM appels WHERE etat = 'incertain'")
            compte = b.r.compte()
            connus = b.r.lignes("SELECT SUM(cout) FROM appels WHERE etat = 'recu'")[0][0]
            dire("Un appel sans facture reçue reste compté", len(perdu) == 1 and compte == connus + perdu[0]["reserve"], "un délai dépassé compte pour son maximum, jusqu'au rapprochement", "appels_2027.Registre")
            RQ.Passe(RQ.grille(), [it], b.r, contrats).lire(b.moteur(), 1)
            avant_accord = b.f.n
            b.r.redemander(perdu[0]["id"], "constat")
            fin = RQ.Passe(RQ.grille(), [it], b.r, contrats)
            fin.lire(b.moteur(), 1, arbitre=False)
            dire("Une réponse payée n'est jamais redemandée", avant_accord == 6 and b.f.n == 7 and "lecteurs" not in fin.attend.values(),
                 "panne au 3e appel : les 5 réponses reçues servent, l'appel perdu attend une décision puis part seul", "renotation_q2_2027.Passe, appels_2027.Moteur")
        with banc({"1": "sans_facture"}) as b:
            passe, arret = RQ.Passe(RQ.grille(), [it], b.r, contrats), None
            try:
                passe.lire(b.moteur(), 1)
            except AP.FactureDouteuse as exc:
                arret = exc
            (x,) = b.r.lignes("SELECT * FROM appels")
            dire("Coût connu si la facture manque", arret is not None and x["cout"] is None and b.r.compte() == x["reserve"] and x["etat"] == "recu" and b.f.n == 1,
                 "le maximum prouvé est compté, la réponse gardée, et plus rien ne part avant le rapprochement", "appels_2027.Moteur")
        with banc(plafond=.001) as b:
            passe = RQ.Passe(RQ.grille(), [it], b.r, contrats)
            passe.file = {str(i): {**it, "id": str(i), "litiges": []} for i in range(40)}
            refuse = False
            try:
                passe.deposer(b.moteur())
            except AP.PlafondAtteint:
                refuse = True
            dire("Un batch est refusé si son coût maximal dépasse le plafond", refuse and b.f.n == 0 and b.r.compte() == 0, "somme des maximums de toutes ses requêtes, réservée d'un bloc", "appels_2027.Moteur.deposer_batch")
        # clés : celles de la production, sur les octets envoyés
        cles = lambda x, m=L.LECTEUR1: RQ.Passe(RQ.grille(), [x], None, contrats).cles(m, x)   # noqa: E731
        base = cles(it)
        coupe = {**it, "passage": "une réor-\nganisation"}
        with mock.patch.object(T, "graphies", lambda: frozenset({"réorganisation"})):
            k2 = cles(coupe)
        with mock.patch.object(T, "graphies", lambda: frozenset()):
            k3 = cles(coupe)
        dire("La clé porte le texte réellement envoyé", k2 != k3 and cles(it) == base, "la clé est l'empreinte des octets de la requête, après nettoyage et masquage", "appels_2027.empreinte")
        with mock.patch.object(E, "LOTS", tuple(reversed(E.LOTS))):
            k4 = cles(it)
        with mock.patch.object(E, "LOTS", (E.LOTS[0][:8], (*E.LOTS[0][8:], *E.LOTS[1]), E.LOTS[2])):
            k5 = cles(it)
        dire("La clé porte le découpage des questions en appels", set(k4) == set(base) and len(set(k5) & set(base)) == 1, "un appel dont le contenu ne change pas garde sa réponse ; un autre découpage est un autre appel", "appels_2027.empreinte")
        dire("La clé distingue modèle, fournisseur, texte et contexte", len({cles(it)[0][0], cles(it, "nace-ai/autre")[0][0], cles(it, "ci/drex-max-v2")[0][0], cles({**it, "passage": "Autre."})[0][0]}) == 4,
             "adresse du fournisseur, modèle, consigne, questions, texte, paramètres et limites", "appels_2027.empreinte")
        # base : une petite renotation par la vraie commande, étapes gratuites remplacées par un témoin
        c = {**__import__("boussole_2027").chemins(types.SimpleNamespace(racine=str(dossier / "copie")))}
        ms = [{"uid": f"m-x-{i}", "candidate_id": "x", "theme_id": "x", "statut": "active", "versions": [{"title": f"Mesure {i}", "description": "Texte.", "sources": [], "date": "d"}],
               "annotation": json.loads(json.dumps(avant)), "historique": {"corpus_id": f"corpus-{i:08d}"}, "proposition": {}, "affichage": {}, "file": [], "calculs": {}, "a_annoter": False} for i in range(3)]
        B.ecrire_json(c["base"], {"meta": {}, "candidates": [], "mesures": ms})
        (dossier / "copie" / SIM.TEMOIN).write_text("{}", encoding="utf-8")
        appliquees: list[dict[str, Any]] = []

        def etapes(c: Any, etapes: Any, rapport: Any, changement_methode: Any, base: Any, verifier: Any) -> dict[str, Any]:
            verifier(base, {"meta": {}, "proposals": []})
            appliquees.append(base)
            B.ecrire_json(c["base"], base)
            return {}

        def commande(**k: Any) -> int:
            args = types.SimpleNamespace(**{"uid": None, "uids": None, "limit": 0, "max_cost": 5.0, "plafond_total": 9.0, "simultanes": 2, "simuler": "", **k})
            with contextlib.redirect_stdout(io.StringIO()):
                return RQ.commande(c, args, etapes)
        partiel = commande(uid=["m-x-0", "m-x-1"])
        rien = not appliquees and B.lire_json(c["base"])["mesures"] == ms
        fini = commande(nouvelle_campagne=True)
        dire("Rien ne s'applique avant que tout soit lu", partiel == 3 and rien and fini == 0 and len(appliquees) == 1, "deux mesures lues sur trois : base intacte ; la troisième lue, tout s'applique d'un coup", "renotation_q2_2027.commande, application_q2_2027.appliquer")
        apres = B.lire_json(c["base"])["mesures"]
        garde = [m["historique"].get("annotations_precedentes", [{}])[-1] for m in apres]
        dire("Les réponses précédentes restent dans l'historique", all(x.get("reponses") == avant["reponses"] for x in garde), "réponses, confiances, modèle et date gardés", "lecture_q2_2027.appliquer")
        dire("L'annotation précédente est gardée entière", garde == [avant] * 3, "arbitrages, lecteurs, version et désaccords compris", "lecture_q2_2027.appliquer")
        autre = {**apres[0], "annotation": {**apres[0]["annotation"], "lecteurs": ["un-autre/modele", L.LECTEUR2]}}
        dire("Une mesure lue par d'autres modèles est à relire", L.a_lire({"mesures": apres}, []) == [] and L.a_lire({"mesures": [autre]}, []) == [autre], "lecteurs, arbitre, effort, méthode et version du texte comparés", "lecture_q2_2027.meme_systeme")
        (inst,) = APP.dossier(c).iterdir()
        for i in range(8):   # l'horodatage est à la seconde : on le simule
            with mock.patch.object(B, "datetime") as dt:
                dt.now.return_value.strftime.return_value = f"20250101_00000{i}"
                B.ecrire_json(c["base"], {"i": i}, c["sauvegardes"])
        dire("La base d'avant survit à toute la renotation", B.lire_json(inst / "base_2027.json")["mesures"] == ms, "instantané en lecture seule, hors de la rotation des 5 copies datées, avec ses empreintes", "application_q2_2027.instantane")
        for f in inst.iterdir():
            f.chmod(0o600)   # le dossier temporaire doit pouvoir s'effacer
    vrais = AP.lire_contrats(ICI / "donnees" / "contrats_appels_2027.json")
    textes = [x["imposer"] for x in vrais.values() if x["adresse"] == RQ.URL_CHAT]
    dire("L'arbitre a un fournisseur et un prix maximal imposés", bool(textes) and all(x and x["provider"].get("only") and x["provider"].get("max_price") for x in textes),
         "dans la requête elle-même ; sans eux, aucun coût maximal n'est calculé et rien ne part", "appels_2027.Contrat, donnees/contrats_appels_2027.json")
    dire("Les probabilités de CheaperInference sont gardées", "probability" in E.garder({"a": {"type": "predicate", "probability": .8}})["a"], "la réponse brute entière est aussi dans le registre", "essai_q2_2027.GARDE, appels_2027")
    with mock.patch.object(T, "graphies", lambda: frozenset({"rassemblement"})):
        envoye = json.dumps(E.etat(MQ.item_envoye({**it, "passage": "le Rassem-\nblement National propose"}, {"Rassemblement National"})), ensure_ascii=False)
    dire("Aucun nom ne réapparaît après le masquage", "Rassemblement" not in envoye, "nettoyé, masqué, puis relu ; une forme connue encore visible arrête tout. Une personne absente des listes n'est pas vue", "masquage_2027.item_envoye")
    return out


# --- Commandes --------------------------------------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    for nom in ("inventaire", "constats"):
        s = sub.add_parser(nom)
        s.add_argument("--sortie", type=Path, default=SORTIE)
        if nom != "constats":
            s.add_argument("--racine", type=Path, required=True)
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
    a.sortie = sortie_isolee(a.sortie, SORTIE)
    with Garde(a.sortie):
        if a.action == "inventaire":
            print(json.dumps(inventaire(a.racine, a.sortie), ensure_ascii=False, indent=1))
        else:
            rs = constats(a.sortie)
            ecrire(a.sortie / "constats.json", rs)
            for r in rs:
                print(f"{'tenu    ' if r['tenu'] else 'MANQUE  '}{r['propriete']}\n          {r['detail']} ({r['ou']})")
            print(f"{sum(r['tenu'] for r in rs)} tenus sur {len(rs)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
