#!/usr/bin/env python3
"""Protocole comparatif des modeles en q2 v8 (24 decembre 2026) : lecteurs de decision et arbitres, juges sur la relecture
humaine. Rien n'est applique a la base. Sans `--max-cost`, aucun appel : le plan donne appels, estimation et plafonds.

- Phase `lecteurs` : six modeles de decision (cheaperinference) lisent les 108 fiches de l'essai du 20 decembre, avec les
  memes textes, le meme masquage, les 48 questions et le decoupage (un appel par fiche) de `essai_q2_relecture_2027`.
- Phase `arbitres` : modeles de texte (OpenRouter) sur les 53 fiches en litige entre drex-max-v2 et pplx-decider-v1.2,
  requete de `arbitrage_q2_2027`, lots de 10, effort bas. L'essai du 24 decembre envoyait l'identifiant de la fiche, qui
  contient le nom du candidat : ici l'identifiant est neutre, et Terra est relu dans les memes conditions pour servir de
  temoin. Les deux cohortes (`nominatif`, ancienne ; `aveugle`, celle-ci) ne sont jamais melangees.
- Phase `validation` : les modeles retenus et les lecteurs actuels sur 42 fiches qui n'ont pas servi a regler les questions.
  Deux references de provenance differente, jamais fondues (`GROUPES`) : 12 fiches lues avant ce protocole, et 30 fiches
  preremplies par une IA puis validees par Olivier, qui ne sont pas un etalon humain independant.

Anciens caches en lecture seule. Tout ce qui est paye va dans `runs/essai_modeles_q2_v8/` : une reponse, meme incomplete,
y est gardee et n'est jamais redemandee (sauf `--reessayer`). Garde-fou : avant chaque appel, son cout maximal (jetons
comptes large au prix sans remise, sortie au maximum permis) est reserve dans `depenses.jsonl` ; l'appel n'est pas fait si
la depense de la phase, reservations comprises et tous lancements confondus, depasserait le plafond.

    python essai_modeles_q2_v8_2027.py plan --racine DOSSIER
    python essai_modeles_q2_v8_2027.py lecteurs --racine DOSSIER --max-cost X [--modeles ci/...]
    python essai_modeles_q2_v8_2027.py arbitres --racine DOSSIER --max-cost X [--arbitres modele:effort ...]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import arbitrage_q2_2027 as ARB
import decisions_2027 as DX
import essai_arbitre_2027 as EA
import essai_q2_2027 as E
import essai_q2_relecture_2027 as RL
import relecture_aleatoire_q2_2027 as RA
from scoring_context_2027 import ScoringAPIError, number

SORTIE = Path("runs") / "essai_modeles_q2_v8"
VALIDATION = SORTIE / "validation"   # tirage et relectures : validation_q2_v8_2027.py
GROUPES = {"12 anciennes": VALIDATION / "reponses.json", "30 assistées": VALIDATION / "reponses-relecture-assistee-validees.json"}
# Empreintes du 25 decembre 2026, avant tout appel de validation : requetes des 42 fiches (textes du tirage, questions v8 du
# 20 decembre, regles), consigne de l'arbitre, reponses de reference. La base et la branche q2-v8 continuent de changer.
GEL = {"lectures": "954f24a0ffce14c7", "arbitrage": "80f59e9afaa715f3", "references": "e0f48040c600a331"}
# Prix releves le 24 decembre 2026, dollars par million de jetons (entree, sortie). Lecteurs : catalogue public de
# cheaperinference, prix affiche puis prix sans remise (la remise est « estimee » et varie : le 20 decembre, elle etait de 1 %
# la ou le catalogue annonce aujourd'hui 13 a 27 %). Arbitres : catalogue public d'OpenRouter, en direct.
LECTEURS = {"ci/gpt-6-luna-decisions": (.07, .10), "ci/jev-1.16.0": (.02079, .042), "ci/subq-snap-1.3": (.0198, .0198),
            "ci/solon-1.0": (.02079, .021), "ci/decision-1.1": (.04158, .042), "ci/d1.3-ultra": (.034272, .042)}
ACTUELS = {"ci/drex-max-v2": (.034648, .04), "ci/pplx-decider-v1.2": (.01518, .02)}   # pplx releve le 25 decembre ; les autres inchanges
TARIFS_LECTEURS = {**LECTEURS, **ACTUELS}
TARIFS_ARBITRES = {"openai/gpt-6.1-terra": (1.0, 5.0), "anthropic/claude-opus-5.6": (4.0, 20.0),
                   "anthropic/claude-sonnet-5.6": (2.0, 10.0), "mistralai/mistral-5-flash": (.084, .24),
                   "meta/muse-ember-1.1": (.07, .35)}
TEMOIN = "openai/gpt-6.1-terra:low"
ARBITRES = (TEMOIN, "anthropic/claude-opus-5.6:low", "mistralai/mistral-5-flash:low", "anthropic/claude-sonnet-5.6:low",
            "meta/muse-ember-1.1:low")
SECOND_TEMPS = ("anthropic/claude-opus-5.6:medium",)
# Octets de requete par jeton. Mesure sur les journaux des 20 et 24 decembre : 4,0 a 4,4. Attendu / estimation prudente /
# reservation avant l'appel.
OCTETS = {"attendu": 4.0, "prudent": 3.0, "reserve": 2.5}
# Jetons de sortie d'un arbitre pour les 53 fiches. Observe : Terra 7 763, Sol 10 409, Hydrogen 22 848 (raisonnement
# compris). Prudent : le double du plus bavard ; a l'effort moyen, le double encore.
SORTIE_ARBITRE = {"attendu": {"low": 23000, "medium": 46000}, "prudent": {"low": 46000, "medium": 92000}}
FICHES_LITIGE = 53
PARALLELES = 3


# --- Depenses -----------------------------------------------------------------------------------------------------------
class PlafondAtteint(RuntimeError):
    pass


class Depenses:
    """Livre de compte en ajout seulement, commun a tous les lancements. Une reservation sans solde (coupure, delai
    depasse) compte pour son maximum : le plafond ne peut pas etre depasse par une facture qu'on n'aurait pas vue."""

    def __init__(self, chemin: Path):
        self.chemin, self.verrou = chemin, threading.Lock()
        self.lignes: dict[str, dict[str, Any]] = {}
        if chemin.exists():
            for ligne in chemin.read_text(encoding="utf-8").splitlines():
                if ligne.strip():
                    self._compter(json.loads(ligne))

    def _compter(self, x: dict[str, Any]) -> None:
        self.lignes.setdefault(x["id"], {}).update(x)

    def _ecrire(self, x: dict[str, Any]) -> None:
        self.chemin.parent.mkdir(parents=True, exist_ok=True)
        with self.chemin.open("a", encoding="utf-8") as f:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self._compter(x)

    @staticmethod
    def montant(x: dict[str, Any]) -> float:
        return x["reel"] if x.get("reel") is not None else x["reserve"]

    def total(self, phase: str | None = None, modele: str | None = None) -> float:
        return sum(self.montant(x) for x in self.lignes.values()
                   if (phase is None or x["phase"] == phase) and (modele is None or x["modele"] == modele))

    def reserver(self, phase: str, modele: str, maximum: float, plafond: float, plafond_modele: float | None = None) -> str:
        with self.verrou:
            if self.total(phase) + maximum > plafond + 1e-12:
                raise PlafondAtteint(f"plafond de la phase ({plafond:.2f} $)")
            if plafond_modele is not None and self.total(phase, modele) + maximum > plafond_modele + 1e-12:
                raise PlafondAtteint(f"part de {modele} ({plafond_modele:.2f} $)")
            ident = uuid4().hex
            self._ecrire({"id": ident, "phase": phase, "modele": modele, "reserve": round(maximum, 8),
                          "date": datetime.now(timezone.utc).isoformat(timespec="seconds")})
            return ident

    def solder(self, ident: str, reel: float | None, note: str = "") -> None:
        """`reel` None : cout inconnu, la reservation reste comptee en entier."""
        with self.verrou:
            self._ecrire({"id": ident, "reel": None if reel is None else round(float(reel), 8), "note": note})


# --- Fiches et lectures -------------------------------------------------------------------------------------------------
def lire_json(p: Path, defaut: Any = None) -> Any:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else defaut


def ecrire_json(p: Path, x: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def nom_fichier(modele: str) -> str:
    return modele.replace("/", "_").replace(":", "_")


def methode() -> Any:
    """Lecture en un appel de l'essai du 20 decembre : memes questions, memes cles de cache."""
    return E.methode_decision(un_appel=True)


def fiches_historiques(racine: Path) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """(fiches relues et completes, id -> item envoye, id -> reponses du premier relecteur) : celles de l'essai du 20."""
    donnees = lire_json(racine / RA.DOSSIER / "donnees.json")
    saisies = lire_json(racine / RL.SORTIE / "reponses.json")
    premiers = {i: RL.humain(x["reponses"]) for i, x in saisies.items() if (x.get("reponses") or {}).get("a_particuliers")}
    fiches = [f for f in donnees["fiches"] if f["id"] in premiers]
    return fiches, {f["id"]: RL.item(donnees, f) for f in fiches}, premiers


def fiches_validation(racine: Path, relues: bool = True) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Comme `fiches_historiques`, pour le tirage de validation. `relues` : seulement les fiches qu'une personne a lues."""
    donnees = lire_json(racine / VALIDATION / "donnees.json")
    if not donnees:
        raise SystemExit("Pas de tirage de validation : validation_q2_v8_2027.py tirer.")
    premiers = {i: r for x in references_validation(racine).values() for i, r in x.items()}
    fiches = [f for f in donnees["fiches"] if f["id"] in premiers or not relues]
    return fiches, {f["id"]: RL.item(donnees, f) for f in fiches}, premiers


def references_validation(racine: Path) -> dict[str, dict[str, dict[str, Any]]]:
    """Provenance -> id de fiche -> reponses. Chaque fichier est lu tel quel et jamais reecrit ; une fiche presente dans deux
    groupes arrete tout, plutot que de choisir une reference a la place d'Olivier."""
    out, vues = {}, set()
    for nom, f in GROUPES.items():
        out[nom] = {i: RL.humain(x["reponses"]) for i, x in lire_json(racine / f, {}).items() if (x.get("reponses") or {}).get("a_particuliers")}
        if vues & set(out[nom]):
            raise SystemExit(f"Fiches dans deux groupes de reference : {sorted(vues & set(out[nom]))}")
        vues |= set(out[nom])
    return out


def empreintes(items: dict[str, dict[str, Any]], references: dict[str, dict[str, Any]]) -> dict[str, str]:
    """Une empreinte par entree de la validation ; la cle de cache couvre methode, regles, 48 questions et texte de la fiche."""
    m = methode()
    return {n: E.digest(x)[:16] for n, x in {"lectures": [m.cle("gel", items[i]) for i in sorted(items)],
                                             "arbitrage": [ARB.METHODE, ARB.CONSIGNE], "references": references}.items()}


def verifier_gel(racine: Path) -> None:
    vues = empreintes(fiches_validation(racine, relues=False)[1], references_validation(racine))
    if vues != GEL:
        raise SystemExit(f"Entrees de la validation modifiees depuis le gel : {[n for n in GEL if vues[n] != GEL[n]]}. Aucun appel, aucune mesure.")


def lectures_payees(sortie: Path, items: dict[str, dict[str, Any]], modele: str) -> dict[str, dict[str, Any]]:
    """Reponses de ce protocole (valides ou non) : id de fiche -> entree du cache."""
    cache, m = lire_json(sortie / f"lecteur_{nom_fichier(modele)}.json", {}), methode()
    return {i: cache[k] for i, it in items.items() if (k := m.cle(modele, it)) in cache}


def anciennes_lectures(racine: Path, items: dict[str, dict[str, Any]], modeles: tuple[str, ...]) -> dict[str, dict[str, Any]]:
    """Lectures payees le 20 decembre, en lecture seule. Vide si la redaction v8 n'est plus celle qui a ete lue."""
    cache, m = lire_json(racine / RL.SORTIE / "cache.json", {}), methode()
    return {n: {i: cache[k] for i, it in items.items() if (k := m.cle(n, it)) in cache} for n in modeles}


def neutre(uid: str) -> str:
    """Identifiant envoye : empreinte de l'uid. Ni « m-<candidat>-<n> », ni `short_id`, qui garde la fin du nom."""
    return "f" + hashlib.sha256(uid.encode("utf-8")).hexdigest()[:8]


def litiges_aveugles(racine: Path, fiches: list[dict[str, Any]], items: dict[str, dict[str, Any]],
                     lectures: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """id de fiche -> item d'arbitrage, identifiant neutre a la place de « aleatoire:m-<candidat>-<n> »."""
    out = {}
    for f in fiches:
        l1, l2 = (lectures[m].get(f["id"]) for m in EA.LECTEURS)
        lits = ARB.litiges(l1, l2, f["uid"]) if l1 and l2 else []
        if lits:
            out[f["id"]] = {**ARB.item(items[f["id"]], lits), "id": neutre(f["uid"])}
    return out


# --- Requetes et couts --------------------------------------------------------------------------------------------------
def octets(corps: dict[str, Any]) -> int:
    return len(json.dumps(corps, ensure_ascii=False).encode("utf-8"))


def corps_lecteur(modele: str, it: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return DX.corps_fournisseur(methode().requetes(modele, it)[0])


def maximum_lecteur(modele: str, corps: dict[str, Any]) -> float:
    return octets(corps) / OCTETS["reserve"] * TARIFS_LECTEURS[modele][1] / 1e6


def maximum_arbitre(modele: str, corps: dict[str, Any]) -> float:
    entree, sortie = TARIFS_ARBITRES[modele]
    return (octets(corps) / OCTETS["reserve"] * entree + corps["max_tokens"] * sortie) / 1e6


def estimer_lecteurs(modele: str, items: list[dict[str, Any]]) -> dict[str, float]:
    o = sum(octets(corps_lecteur(modele, it)[1]) for it in items)
    affiche, plein = TARIFS_LECTEURS[modele]
    return {"appels": len(items), "attendu": o / OCTETS["attendu"] * affiche / 1e6, "prudent": o / OCTETS["prudent"] * plein / 1e6}


def estimer_arbitre(config: str, items: list[dict[str, Any]]) -> dict[str, float]:
    modele, effort = config.rsplit(":", 1)
    entree, sortie = TARIFS_ARBITRES[modele]
    lots = en_lots(items)
    reserve = max((maximum_arbitre(modele, ARB.requete(modele, lot, effort)) for lot in lots), default=0.0)
    o, part = sum(octets(ARB.requete(modele, lot, effort)) for lot in lots), len(items) / FICHES_LITIGE
    out = {n: (o / OCTETS[n] * entree + SORTIE_ARBITRE[n][effort] * part * sortie) / 1e6 for n in ("attendu", "prudent")}
    return {"appels": len(lots), **out, "prudent": max(out["prudent"], reserve)}   # sinon un petit jeu serait bloque des son premier lot


def en_lots(items: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    return [items[i:i + EA.TAILLE_LOT] for i in range(0, len(items), EA.TAILLE_LOT)]


# --- Execution ----------------------------------------------------------------------------------------------------------
def manquantes(reponse: dict[str, Any], questions: dict[str, Any]) -> list[str]:
    try:
        brut = DX._answers(reponse)
    except ValueError:
        return sorted(questions)
    return sorted(k for k in questions if not isinstance(brut.get(k), dict) or brut[k].get("type") == "refusal")


def cout_reel(modele: str, reponse: dict[str, Any]) -> float | None:
    """Montant facture ; None si la reponse ne le donne pas (la reservation reste alors comptee)."""
    if DX.chez_ci(modele):
        facture = (reponse.get("billing") or {}).get("billed_cost_usd")
        try:
            return float(facture)
        except (TypeError, ValueError):
            return None
    c = (reponse.get("usage") or {}).get("cost")
    return float(c) if number(c) else None


def appeler(modele: str, url: str, corps: dict[str, Any], maximum: float, ctx: dict[str, Any], ids: list[str]) -> dict[str, Any]:
    """Un appel sous reservation. Refus HTTP permanent (400, 404, 422...) : solde a zero et remonte ; delai depasse ou
    erreur reseau : cout inconnu, la reservation reste."""
    ident = ctx["depenses"].reserver(ctx["phase"], ctx["nom"], maximum, ctx["plafond"], ctx.get("plafond_modele"))
    req = urllib.request.Request(url, data=json.dumps(corps, ensure_ascii=False).encode("utf-8"),
                                 headers={"Authorization": "Bearer " + ctx["cle_api"], "Content-Type": "application/json",
                                          "Accept": "application/json", "User-Agent": "essai-modeles/1.0"})
    try:
        reponse = ctx["appel"](req, 600, journal=ctx["journal"], stage=ctx["phase"], proposal_ids=ids)
    except ScoringAPIError:
        ctx["depenses"].solder(ident, 0.0, "refus HTTP, non facture")
        raise
    except Exception as exc:
        ctx["depenses"].solder(ident, None, f"cout inconnu : {type(exc).__name__}")
        raise
    ctx["depenses"].solder(ident, cout_reel(modele, reponse))
    return reponse


def lire_modele(modele: str, items: list[dict[str, Any]], cache_path: Path, ctx: dict[str, Any], paralleles: int = PARALLELES) -> dict[str, int]:
    """Lit `items` : une fiche d'essai d'abord, et le modele est abandonne si elle n'a pas ses 48 reponses valides."""
    m, cache, verrou = methode(), lire_json(cache_path, {}), threading.Lock()
    a_lire = [it for it in items if m.cle(modele, it) not in cache]
    stats, arret = {"appels": 0, "valides": 0, "incompletes": 0, "erreurs": 0}, threading.Event()

    def une(it: dict[str, Any]) -> bool:
        if arret.is_set():
            return False
        url, corps = corps_lecteur(modele, it)
        questions = m.requetes(modele, it)[0]["questions"]
        try:
            with verrou:
                stats["appels"] += 1
            reponse = appeler(modele, url, corps, maximum_lecteur(modele, corps), ctx, [neutre(it["id"])])
        except PlafondAtteint as exc:
            arret.set()
            with verrou:
                stats["appels"] -= 1
            print(f"  {modele} : arret, {exc}.")
            return False
        except ScoringAPIError as exc:
            arret.set()
            with verrou:
                stats["erreurs"] += 1
            print(f"  {modele} : arret, {str(exc)[:300]}")
            return False
        except (OSError, ValueError) as exc:
            with verrou:
                stats["erreurs"] += 1
                if stats["erreurs"] >= DX.ECHECS_MAX:
                    arret.set()
            print(f"  {modele} : erreur, {str(exc)[:200]}")
            return False
        norme = DX.reponse_ci(reponse) if DX.chez_ci(modele) else reponse
        trous = manquantes(norme, questions)
        entree: dict[str, Any] = {"cout": cout_reel(modele, reponse), "usage": reponse.get("usage"), "manquantes": trous}
        try:
            entree["lecture"] = m.lire(norme)
        except (ValueError, KeyError, TypeError) as exc:   # reponse payee : gardee telle quelle, jamais redemandee
            entree.update(lecture=None, erreur=str(exc)[:300], answers=norme.get("answers"))
        with verrou:
            cache[m.cle(modele, it)] = entree
            ecrire_json(cache_path, cache)
            stats["valides" if entree["lecture"] else "incompletes"] += 1
        return entree["lecture"] is not None

    if a_lire and not cache and not une(a_lire[0]):
        print(f"  {modele} : la premiere fiche n'a pas donne une lecture complete ; modele arrete.")
        return stats
    a_lire = [it for it in a_lire if m.cle(modele, it) not in cache]
    with ThreadPoolExecutor(max_workers=max(1, paralleles)) as pool:
        list(pool.map(une, a_lire))
    return stats


def arbitrer_modele(config: str, items: list[dict[str, Any]], cache_path: Path, ctx: dict[str, Any], reessayer: bool = False) -> dict[str, int]:
    """Lots de 10 dans l'ordre de l'essai du 24 decembre. Une fiche rendue sans arbitrage valide est notee `null` et n'est
    redemandee qu'avec `reessayer`."""
    modele, effort = config.rsplit(":", 1)
    cache = lire_json(cache_path, {"arbitrages": {}, "appels": []})
    faits = cache["arbitrages"]
    a_faire = [it for it in items if (k := ARB.cle(modele, it, effort)) not in faits or (reessayer and faits[k] is None)]
    stats = {"appels": 0, "valides": 0, "incompletes": 0, "erreurs": 0}
    for lot in en_lots(a_faire):
        corps = ARB.requete(modele, lot, effort)
        try:
            reponse = appeler(modele, "https://openrouter.ai/api/v1/chat/completions", corps, maximum_arbitre(modele, corps), ctx,
                              [x["id"] for x in lot])
        except PlafondAtteint as exc:
            print(f"  {config} : arret, {exc}.")
            break
        except ScoringAPIError as exc:
            stats["erreurs"] += 1
            print(f"  {config} : arret, {str(exc)[:300]}")
            break
        except (OSError, ValueError) as exc:
            stats["erreurs"] += 1
            print(f"  {config} : erreur, {str(exc)[:200]}")
            if stats["erreurs"] >= 2:
                break
            continue
        stats["appels"] += 1
        try:
            res, erreur = ARB.lire(reponse, lot), None
        except (ValueError, KeyError, TypeError) as exc:
            res, erreur = {}, str(exc)[:300]
        for x in lot:
            faits[ARB.cle(modele, x, effort)] = res.get(x["id"])
        stats["valides"] += len(res)
        stats["incompletes"] += len(lot) - len(res)
        cache["appels"].append({"fiches": len(lot), "valides": len(res), "cout": cout_reel(modele, reponse), "usage": reponse.get("usage"),
                                "fin": (reponse.get("choices") or [{}])[0].get("finish_reason"), "erreur": erreur,
                                **({"contenu": (reponse.get("choices") or [{}])[0].get("message")} if len(res) < len(lot) else {})})
        ecrire_json(cache_path, cache)
        if not res:
            print(f"  {config} : lot sans aucun arbitrage valide ; modele arrete.")
            break
    return stats


def complets(texte: str) -> list[dict[str, Any]]:
    """Arbitrages entiers d'une reponse coupee par la limite de sortie : le dernier, inacheve, est laisse."""
    debut, out, lecteur = texte.find("[", texte.find('"arbitrages"')), [], json.JSONDecoder()
    while debut >= 0:
        debut += 1
        while debut < len(texte) and texte[debut] in " \r\n\t,":
            debut += 1
        try:
            x, fin = lecteur.raw_decode(texte, debut)
        except ValueError:
            break
        out.append(x)
        debut = fin - 1
    return out


def recuperer(config: str, items: list[dict[str, Any]], cache_path: Path) -> int:
    """Gratuit : reprend dans les reponses deja payees et coupees les arbitrages entiers et valides."""
    modele, effort = config.rsplit(":", 1)
    cache, n = lire_json(cache_path, {"arbitrages": {}, "appels": []}), 0
    for a in cache["appels"]:
        if a["fin"] != "length" or not (a.get("contenu") or {}).get("content"):
            continue
        texte = json.dumps({"arbitrages": complets(a["contenu"]["content"])}, ensure_ascii=False)
        try:
            res = ARB.lire({"choices": [{"finish_reason": "stop", "message": {"content": texte}}]}, items)
        except ValueError:
            continue
        for it in items:
            k = ARB.cle(modele, it, effort)
            if it["id"] in res and cache["arbitrages"].get(k, 0) is None:
                cache["arbitrages"][k], n = res[it["id"]], n + 1
        a["recuperes"] = a.get("recuperes", 0) + len(res)
    if n:
        ecrire_json(cache_path, cache)
    return n


# --- Plan ---------------------------------------------------------------------------------------------------------------
def preparer(racine: Path, jeu: str = "historique", relues: bool = True) -> dict[str, Any]:
    if jeu == "validation":   # les lecteurs actuels n'ont pas lu ces fiches : lectures de ce protocole seulement
        fiches, items, premiers = fiches_validation(racine, relues)
        actuelles = {n: {i: x["lecture"] for i, x in lectures_payees(racine / SORTIE, items, n).items() if x["lecture"]} for n in EA.LECTEURS}
        return {"fiches": fiches, "items": items, "premiers": premiers, "anciennes": actuelles,
                "litiges": litiges_aveugles(racine, fiches, items, actuelles)}
    fiches, items, premiers = fiches_historiques(racine)
    anciennes = anciennes_lectures(racine, items, EA.LECTEURS)
    for n, x in anciennes.items():
        if len(x) != len(items):
            raise SystemExit(f"{n} : {len(x)} lectures retrouvees sur {len(items)} ; la redaction v8 a change, cohortes a separer.")
    return {"fiches": fiches, "items": items, "premiers": premiers, "anciennes": anciennes,
            "litiges": litiges_aveugles(racine, fiches, items, anciennes)}


def part(estimation: float) -> float:
    """Part maximale d'un modele : l'estimation prudente, au centime superieur."""
    return math.ceil(estimation * 100) / 100


def plan_validation(racine: Path, litiges: list[dict[str, Any]], candidats: tuple[str, ...], arbitres: tuple[str, ...]) -> dict[str, dict[str, Any]]:
    """Borne de la validation : les deux lecteurs actuels, les deux candidats les plus chers, Terra et l'arbitre candidat le
    plus cher, avec la meme part de fiches en litige que dans l'essai. Cout entier, meme si l'essai est deja paye."""
    if not (racine / VALIDATION / "donnees.json").exists():
        return {}
    items = list(preparer(racine, "validation", relues=False)["items"].values())
    chers = sorted((n for n in candidats if n in LECTEURS), key=lambda n: -TARIFS_LECTEURS[n][1] * 1000 - TARIFS_LECTEURS[n][0])[:2]
    out = {n: {**estimer_lecteurs(n, items), "phase": "validation"} for n in (*ACTUELS, *chers)}
    couts, f = {n: estimer_arbitre(n, litiges) for n in {TEMOIN, *arbitres}}, len(items) / 108
    autre = max((n for n in arbitres if n != TEMOIN), key=lambda n: couts[n]["prudent"], default=TEMOIN)
    for n in dict.fromkeys((TEMOIN, autre)):   # 53 fiches en litige sur 108 : le cout suit le nombre de fiches du tirage
        out[n] = {"appels": math.ceil(len(items) * FICHES_LITIGE / 108 / EA.TAILLE_LOT), "phase": "validation",
                  "attendu": couts[n]["attendu"] * f, "prudent": couts[n]["prudent"] * f}
    return out


def plan(d: dict[str, Any], sortie: Path, lecteurs: tuple[str, ...], arbitres: tuple[str, ...], enveloppe: str | None = None) -> dict[str, dict[str, Any]]:
    """`enveloppe` : phase commune (validation) ; sinon une par etape."""
    m, out = methode(), {}
    for n in lecteurs:
        cache = lire_json(sortie / f"lecteur_{nom_fichier(n)}.json", {})
        out[n] = estimer_lecteurs(n, [it for it in d["items"].values() if m.cle(n, it) not in cache])
        out[n]["phase"] = enveloppe or "lecteurs"
    for c in arbitres:
        modele, effort = c.rsplit(":", 1)
        faits = lire_json(sortie / f"arbitre_{nom_fichier(c)}.json", {"arbitrages": {}})["arbitrages"]
        out[c] = estimer_arbitre(c, [it for it in d["litiges"].values() if ARB.cle(modele, it, effort) not in faits])
        out[c]["phase"] = enveloppe or ("second temps" if c in SECOND_TEMPS else "arbitres")
    return out


def afficher(p: dict[str, dict[str, Any]], depenses: Depenses) -> None:
    for phase in dict.fromkeys(x["phase"] for x in p.values()):
        lignes = {n: x for n, x in p.items() if x["phase"] == phase}
        print(f"\nPhase {phase} : {sum(x['appels'] for x in lignes.values())} appels, attendu "
              f"{sum(x['attendu'] for x in lignes.values()):.2f} $, prudent {sum(x['prudent'] for x in lignes.values()):.2f} $, "
              f"parts cumulees {sum(part(x['prudent']) for x in lignes.values()):.2f} $ ; deja compte {depenses.total(phase):.4f} $.")
        for n, x in lignes.items():
            print(f"  {n:38} {x['appels']:4} appels  attendu {x['attendu']:.3f} $  prudent {x['prudent']:.3f} $  part max {part(x['prudent']):.2f} $")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("phase", choices=("plan", "lecteurs", "arbitres", "recuperer"))
    p.add_argument("--racine", required=True, help="dossier principal du projet (relectures, anciens caches, .env)")
    p.add_argument("--modeles", nargs="+", default=list(LECTEURS), choices=list(TARIFS_LECTEURS))
    p.add_argument("--arbitres", nargs="+", default=list(ARBITRES), help="modele:effort (low ou medium)")
    p.add_argument("--jeu", choices=("historique", "validation"), default="historique")
    p.add_argument("--max-cost", type=float, default=0.0, help="plafond de la phase, tous lancements confondus ; 0 = plan")
    p.add_argument("--paralleles", type=int, default=PARALLELES)
    p.add_argument("--reessayer", action="store_true", help="redemander (et repayer) les arbitrages invalides")
    args = p.parse_args()
    for c in args.arbitres:
        if c.rsplit(":", 1)[0] not in TARIFS_ARBITRES or c.rsplit(":", 1)[-1] not in ("low", "medium"):
            p.error(f"arbitre sans prix releve ou effort non prevu : {c}")
    racine = Path(args.racine)
    sortie = racine / SORTIE
    if args.jeu == "validation":
        verifier_gel(racine)
    d, depenses = preparer(racine, args.jeu, relues=args.phase != "plan"), Depenses(sortie / "depenses.jsonl")
    # une enveloppe par etape validee : lecteurs, arbitres, second temps, validation (lecteurs et arbitres ensemble)
    phase = "validation" if args.jeu == "validation" else "second temps" if args.phase == "arbitres" and set(args.arbitres) <= set(SECOND_TEMPS) else args.phase
    if phase == "arbitres" and set(args.arbitres) & set(SECOND_TEMPS):
        p.error("l'effort moyen a sa propre enveloppe : le lancer seul")
    enveloppe = "validation" if args.jeu == "validation" else None
    print(f"{len(d['items'])} fiches relues ; {len(d['litiges'])} en litige, {sum(len(x['litiges']) for x in d['litiges'].values())} litiges.")
    if args.phase == "recuperer":
        for c in args.arbitres:
            print(f"  {c} : {recuperer(c, list(d['litiges'].values()), sortie / f'arbitre_{nom_fichier(c)}.json')} arbitrages recuperes, sans appel.")
        return 0
    if args.phase == "plan" or args.max_cost <= 0:
        arbitres = tuple(args.arbitres) + (SECOND_TEMPS if args.phase == "plan" and not enveloppe else ())
        x = plan(d, sortie, tuple(args.modeles) if args.phase != "arbitres" else (), arbitres if args.phase != "lecteurs" else (), enveloppe)
        afficher(x, depenses)
        if enveloppe and not all(d["anciennes"].values()):
            print("\nLitiges inconnus tant que les deux lecteurs actuels n'ont pas lu : borne des arbitres dans le plan du jeu historique.")
        if args.phase == "plan" and args.jeu == "historique":
            afficher(plan_validation(racine, list(d["litiges"].values()), tuple(args.modeles), tuple(args.arbitres)), depenses)
        print("\nAucun appel.")
        return 0
    import pipeline_scoring_2027 as ps
    from llm_logging_2027 import LLMJournal
    ps.load_env_file(racine / ".env")
    estimations = plan(d, sortie, tuple(args.modeles) if args.phase == "lecteurs" else (), tuple(args.arbitres) if args.phase == "arbitres" else ())
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    def lancer(nom: str) -> None:
        modele = nom if args.phase == "lecteurs" else nom.rsplit(":", 1)[0]
        cle_api = os.getenv(DX.variable_cle(modele), "").strip()
        if not cle_api:
            print(f"  {nom} : {DX.variable_cle(modele)} manque ; aucun appel.")
            return
        journal = LLMJournal(sortie / "journaux" / f"{args.phase}_{stamp}_{nom_fichier(nom)}.jsonl", secrets=(cle_api,))
        ctx = {"depenses": depenses, "phase": phase, "nom": nom, "plafond": args.max_cost, "cle_api": cle_api, "journal": journal,
               "plafond_modele": depenses.total(phase, nom) + part(estimations[nom]["prudent"]), "appel": E.appel_patient()}
        try:
            if args.phase == "lecteurs":
                s = lire_modele(modele, list(d["items"].values()), sortie / f"lecteur_{nom_fichier(nom)}.json", ctx, args.paralleles)
            else:
                s = arbitrer_modele(nom, list(d["litiges"].values()), sortie / f"arbitre_{nom_fichier(nom)}.json", ctx, args.reessayer)
        finally:
            journal.close()
        print(f"  {nom} : {s}, depense comptee {depenses.total(phase, nom):.4f} $")

    noms = args.modeles if args.phase == "lecteurs" else args.arbitres
    with ThreadPoolExecutor(max_workers=len(noms)) as pool:
        list(pool.map(lancer, noms))
    print(f"Phase {phase} : {depenses.total(phase):.4f} $ comptes sur {args.max_cost:.2f} $.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
