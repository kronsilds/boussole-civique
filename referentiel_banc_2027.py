#!/usr/bin/env python3
"""Banc principal Q2 v8 (A15) : lecteurs, arbitres et routages juges sur le referentiel a deux juges, au format de production (trois
appels de 16 questions, puis `eco_destination`). Protocole : docs/notes/referentiel_q2_v8_2027.md, section 8 ; conduite et devis :
docs/notes/referentiel_q2_v8_2027/banc.md. Rien n'est applique a la base, a l'export ni aux anciens caches.

    python referentiel_banc_2027.py plan     --racine DOSSIER             # gratuit : appels, prix du jour, cout attendu et maximal
    python referentiel_banc_2027.py simuler  --racine DOSSIER             # gratuit : tout le banc, vrais textes, fausses reponses
    python referentiel_banc_2027.py lecteurs --racine DOSSIER --max-cost X    # phase 1, PAYANT : 132 fiches x 4 lecteurs
    python referentiel_banc_2027.py arbitres --racine DOSSIER --max-cost X    # phase 2, PAYANT : 3 paires x 2 arbitres
    python referentiel_banc_2027.py choisir  --racine DOSSIER             # gratuit : bilan du developpement, systemes proposes
    python referentiel_banc_2027.py sceller  --racine DOSSIER [--systemes uniforme routé]   # gratuit : verrou avant la confirmation
    python referentiel_banc_2027.py confirmer --racine DOSSIER --max-cost X   # phase 3, PAYANT : 60 fiches, systemes scelles seulement
    python referentiel_banc_2027.py decider  --racine DOSSIER             # gratuit : regle de decision, une seule fois

Chaque reponse payee est ajoutee a `runs/banc_q2_v8_a15/<jeu>/appels.jsonl` et n'est jamais redemandee : relancer une phase reprend ou
elle s'est arretee. Avant chaque appel, son cout maximal est reserve ; le plafond vaut pour la phase entiere, tous lancements confondus.

Une source : `drex` (un lecteur), `drex+pplx` (moyenne des probabilites), `drex+pplx@terra` (paire arbitree, comme en production). Un
systeme : une source par famille de questions ; celle de l'ouverture decide seule quels blocs s'ouvrent.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
from time import perf_counter
from typing import Any, Callable

import arbitrage_q2_2027 as ARB
import decisions_2027 as DX
import destination_q2_2027 as DE
import essai_destination_2027 as ED
import essai_modeles_q2_v8_2027 as EM
import essai_q2_2027 as E
import lecture_q2_2027 as L
import questionnaire_q2_2027 as Q2
import referentiel_cloture_2027 as CL
import referentiel_confrontation_2027 as CF
import referentiel_mesures_2027 as M
import referentiel_prix_2027 as PX
import referentiel_q2_2027 as R
import referentiel_retour_2027 as RR
from scoring_context_2027 import ScoringAPIError, digest

METHODE, SORTIE = "banc-q2-v8-a15-1", Path("runs") / "banc_q2_v8_a15"
LECTEURS = {"drex": "ci/drex-max-v2", "pplx": "ci/pplx-decider-v1.2", "jev": "ci/jev-1.16.0", "solon": "ci/solon-1.0"}   # ordre : lecteur 1 d'une paire d'abord
ARBITRES = {"muse": "meta/muse-ember-1.1", "terra": "openai/gpt-6.1-terra"}   # du moins cher au plus cher
TEMOIN, EFFORT = "drex+pplx@terra", "low"
PLAFONDS = {"lecteurs": .50, "arbitres": 1.30, "confirmation": .80}   # demandes a Olivier ; un --max-cost plus haut est refuse
PAIRES_MAX, SYSTEMES_MAX, PARALLELES, ESSAIS = 3, 2, 3, 2
CODE = ("referentiel_banc_2027.py", "referentiel_cloture_2027.py", "referentiel_mesures_2027.py", "referentiel_confrontation_2027.py", "referentiel_prix_2027.py",
        "essai_modeles_q2_v8_2027.py", "scoring_context_2027.py")
K = DE.K

# Lecteurs, dollars par million de jetons d'entree (sortie gratuite) : prix sans remise, compte dans la reserve, puis prix observe.
# `octets` : octets par jeton, mesures sur les 42 a 150 fiches deja facturees (24 et 25 decembre) ; `plus` : jetons ajoutes sans raison
# visible. Solon a facture 16 000 jetons pour deux fiches sur trois, 27 000 ou 34 000 pour les autres, sur le meme questionnaire.
PRIX = {"drex": {"plein": .04, "vu": .0346, "octets": 4.4}, "pplx": {"plein": .02, "vu": .0152, "octets": 4.4},
        "jev": {"plein": .042, "vu": .0208, "octets": 3.9}, "solon": {"plein": .021, "vu": .0208, "octets": 4.05, "plus": {"attendu": 5200, "haut": 19000, "reserve": 30000}}}
OCTETS_RESERVE = 2.5   # borne large : jamais moins de 3,8 octets par jeton hors supplement de Solon

M.STATS.setdefault("ouverture et sens", (("ouverture.vp", "ouverture.fp", "ouverture.fn", "sens.justes", "sens.utiles"),
                                         lambda vp, fp, fn, j, u: None if (o := M._ouverture(vp, fp, fn)) is None or not u else (o + j / u) / 2))
Fiche = dict[str, Any]          # id (aveugle), uid, item (texte des lecteurs), jeu
Plan = dict[str, str]           # famille -> source


# --- Requetes et couts --------------------------------------------------------------------------------------------------------
def requetes(lecteur: str, f: Fiche) -> list[tuple[str, dict[str, Any]]]:
    """Trois appels de production, puis la question A12. Celle-ci est posee sur toutes les fiches : elle ne compte que si le budget public
    bouge, mais la reponse retenue sur le budget depend du systeme, donc n'est pas connue d'avance."""
    m = LECTEURS[lecteur]
    return [DX.corps_fournisseur(c) for c in (*E.methode_decision("score").requetes(m, f["item"]), *ED.methode_lecteur(DE.question()).requetes(m, f["item"]))]


def maximum_lecteur(lecteur: str, envoi: dict[str, Any]) -> float:
    p = PRIX[lecteur]
    return (EM.octets(envoi) / OCTETS_RESERVE + (p.get("plus") or {}).get("reserve", 0)) * p["plein"] / 1e6


def cout_lecteur(lecteur: str, envoi: dict[str, Any], cas: str) -> float:
    """`attendu` : jetons et prix observes ; `haut` : sans remise, et le plus fort supplement de Solon a chaque appel."""
    p = PRIX[lecteur]
    return (EM.octets(envoi) / p["octets"] + (p.get("plus") or {}).get(cas, 0)) * p["vu" if cas == "attendu" else "plein"] / 1e6


def prix_du_jour(lire: Callable[[str], Any] | None = None, arbitres: bool = True) -> list[str]:
    """Compare les catalogues publics (gratuits, sans cle) aux prix de la reserve. Rend ce qui est plus cher ou introuvable."""
    def http(url: str) -> Any:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "prix/1.0"}), timeout=60) as r:
            return json.load(r)
    lire, out = lire or http, []
    for n, m in LECTEURS.items():
        try:
            x = lire(f"https://api.cheaperinference.com/public/models/{m[len(DX.PREFIXE_CI):]}")
            x = x.get("model", x)
            if float(x["reference_input_per_million"]) > PRIX[n]["plein"] + 1e-9 or float(x["reference_output_per_million"]) or x.get("input_per_million_above_threshold"):
                out.append(f"{n} : tarif changé")
        except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
            out.append(f"{n} : prix illisible ({type(exc).__name__})")
    for m in ARBITRES.values() if arbitres else ():
        t = PX.TARIFS[m]
        try:
            e = next(x for x in lire(f"https://openrouter.ai/api/v1/models/{m}/endpoints")["data"]["endpoints"] if x["tag"] == t["fournisseur"])["pricing"]
            entree = max(float(e.get(k) or 0) for k in ("prompt", "input_cache_write")) * 1e6
            if entree > t["entree_max"] + 1e-9 or float(e["prompt"]) * 1e6 > t["prix"][0] + 1e-9 or float(e["completion"]) * 1e6 > t["prix"][1] + 1e-9:
                out.append(f"{m} : tarif changé")
        except (OSError, KeyError, TypeError, ValueError, StopIteration) as exc:
            out.append(f"{m} : prix illisible ({type(exc).__name__})")
    return out


# --- Appels -----------------------------------------------------------------------------------------------------------------------
class Banc:
    """Seul chemin d'un appel. Une reponse recue est ecrite avant d'etre lue et n'est jamais redemandee ; `appel` None : lecture seule,
    ce qui manque est compte dans `manquants`."""

    def __init__(self, dossier: Path, ctx: dict[str, Any] | None = None):
        self.chemin, self.ctx, self.verrou = dossier / "appels.jsonl", ctx, threading.Lock()
        self.appels: dict[str, dict[str, Any]] = {}
        self.neufs, self.manquants, self.erreurs, self.arret = 0, 0, Counter(), threading.Event()
        if self.chemin.exists():
            for ligne in self.chemin.read_text(encoding="utf-8").splitlines():
                x = json.loads(ligne)
                self.appels[x["cle"]] = x

    def demander(self, nom: str, etape: str, url: str, envoi: dict[str, Any], ids: list[str], essai: int = 1) -> dict[str, Any] | None:
        """Reponse gardee, ou appel sous reservation. None : plafond, arret ou panne ; rien n'est alors ecrit et une relance reessaie."""
        k = digest({"methode": METHODE, "envoi": envoi, **({"essai": essai} if essai > 1 else {})})
        if k in self.appels:
            return self.appels[k]
        if self.ctx is None:
            with self.verrou:
                self.manquants += 1
            return None
        if self.arret.is_set() or self.erreurs[nom] >= DX.ECHECS_MAX:
            return None
        modele, debut = LECTEURS.get(nom) or ARBITRES[nom], perf_counter()
        maximum = maximum_lecteur(nom, envoi) if nom in LECTEURS else PX.maximum(envoi)
        ctx = {**self.ctx, "nom": nom, "cle_api": self.ctx["cles"][DX.variable_cle(modele)], "appel": self.ctx["reseau"](modele)}
        try:
            reponse = EM.appeler(modele, url, envoi, maximum, ctx, ids)
        except EM.PlafondAtteint as exc:
            self.arret.set()
            print(f"  arrêt : {exc}")
            return None
        except ScoringAPIError as exc:   # refus permanent, non facture : cle, credit, parametre ou prix
            self.arret.set()
            print(f"  {nom} : arrêt, {str(exc)[:300]}")
            return None
        except (OSError, ValueError) as exc:
            with self.verrou:
                self.erreurs[nom] += 1
            print(f"  {nom} : erreur, {str(exc)[:200]}")
            return None
        cout = EM.cout_reel(modele, reponse)
        x = {"cle": k, "nom": nom, "etape": etape, "ids": ids, "essai": essai, "cout": cout, "secondes": round(perf_counter() - debut, 2),
             "date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "reponse": reponse}
        with self.verrou:
            self.chemin.parent.mkdir(parents=True, exist_ok=True)
            with self.chemin.open("a", encoding="utf-8") as f:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
            self.appels[k], self.neufs, self.erreurs[nom] = x, self.neufs + 1, 0
        alertes = PX.anomalies(envoi, reponse) if nom in ARBITRES else anomalies_lecteur(cout, maximum)
        if alertes:   # la reserve n'est plus un maximum : la reponse est gardee, rien d'autre ne part
            self.arret.set()
            print(f"  {nom} : arrêt, {' ; '.join(alertes)}")
        return x


def anomalies_lecteur(cout: float | None, maximum: float) -> list[str]:
    if cout is None:
        return ["coût absent de la réponse : la réservation reste comptée en entier"]
    return [f"facturé {cout:.6f} $ pour un maximum de {maximum:.6f} $"] if cout > maximum + 1e-6 else []   # factures arrondies au millionieme


# --- Lectures ----------------------------------------------------------------------------------------------------------------------
def lire_fiche(b: Banc, lecteur: str, f: Fiche) -> dict[str, Any] | None:
    """{lecture ou None, brut, destination ou None, cles}. None : pas encore lue en entier. `brut` garde toutes les probabilites : la
    lecture gelee (`E.garder`) laisse tomber celle des conditions pour les modeles de cheaperinference. Une reponse manquante ou hors options rend la
    lecture invalide, comme en production ; une destination illisible n'invalide qu'elle-meme."""
    xs = [b.demander(lecteur, "lecture" if n < len(E.LOTS) else "destination", url, envoi, [f["id"]]) for n, (url, envoi) in enumerate(requetes(lecteur, f))]
    if not all(xs):
        return None
    rendues, out = [DX.reponse_ci(x["reponse"]) for x in xs], {"cles": [x["cle"] for x in xs], "lecture": None, "destination": None}   # type: ignore[index]
    try:
        out["brut"] = {k: v for r in rendues[:-1] for k, v in DX._answers(r).items()}
        out["lecture"] = E.lire_decision({"answers": out["brut"]})
    except (ValueError, KeyError, TypeError) as exc:
        out["erreur"] = str(exc)[:200]
    try:
        out["destination"] = {**ED.methode_lecteur(DE.question()).lire(rendues[-1]), "brut": DX._answers(rendues[-1])[K]}
    except (ValueError, KeyError, TypeError):
        pass
    return out


def lire_tout(b: Banc, lecteurs: tuple[str, ...], fiches: list[Fiche]) -> dict[str, dict[str, Any]]:
    """Lecteurs en parallele, trois appels a la fois chacun. Une premiere fiche d'essai : un lecteur qui ne la rend pas complete s'arrete la."""
    def un(n: str) -> dict[str, Any]:
        premier = lire_fiche(b, n, fiches[0])
        if premier and not premier["lecture"] and b.ctx is not None:
            print(f"  {n} : première fiche illisible ({premier.get('erreur')}), lecteur arrêté.")
            return {fiches[0]["id"]: premier}
        with ThreadPoolExecutor(max_workers=PARALLELES) as pool:
            return dict(zip([f["id"] for f in fiches], [premier, *pool.map(lambda f: lire_fiche(b, n, f), fiches[1:])]))
    with ThreadPoolExecutor(max_workers=len(lecteurs)) as pool:
        return dict(zip(lecteurs, pool.map(un, lecteurs)))


def source(nom: str) -> tuple[tuple[str, ...], str | None]:
    paire, _, arbitre = nom.partition("@")
    lecteurs = tuple(paire.split("+"))
    if not set(lecteurs) <= set(LECTEURS) or lecteurs != tuple(n for n in LECTEURS if n in lecteurs) or (arbitre and (arbitre not in ARBITRES or len(lecteurs) != 2)):
        raise ValueError(f"Source inconnue : {nom}")
    return lecteurs, arbitre or None


# --- Arbitres ----------------------------------------------------------------------------------------------------------------------
def _par_lots(b: Banc, arbitre: str, etape: str, items: list[dict[str, Any]], taille: int, requete: Callable[..., dict[str, Any]], lire: Callable[..., dict[str, Any]]) -> tuple[dict[str, Any], list[str]]:
    """Lots dans l'ordre des fiches. Une fiche rendue sans arbitrage valide est redemandee une fois, comme le ferait un second passage de
    production ; ensuite elle compte comme illisible."""
    rendus: dict[str, Any] = {}
    cles = []
    for essai in range(1, ESSAIS + 1):
        reste = [it for it in items if it["id"] not in rendus]
        for lot in (reste[i:i + taille] for i in range(0, len(reste), taille)):
            x = b.demander(arbitre, etape, PX.URL, PX.borner(requete(ARBITRES[arbitre], lot, EFFORT)), [it["id"] for it in lot], essai)
            if x is None:
                return {**rendus, "incomplet": True}, cles
            cles.append(x["cle"])
            try:
                rendus.update(lire(x["reponse"], lot))
            except (ValueError, KeyError, TypeError):
                pass
    return rendus, cles


def anonyme(f: Fiche) -> dict[str, Any]:
    return {**f["item"], "id": EM.neutre(f["uid"])}   # l'identifiant de production garde la fin du nom du candidat


def arbitrer(b: Banc, nom: str, fiches: list[Fiche], lus: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Une paire arbitree comme en production : memes litiges, meme requete, meme combinaison, puis la destination de l'argent. Rend
    {reponses : id -> reponses ou None, cles, incomplet}."""
    (a, c), arbitre = source(nom)
    paires = {f["id"]: (lus[a][f["id"]], lus[c][f["id"]]) for f in fiches}
    if any(x is None for p in paires.values() for x in p):
        return {"reponses": {}, "cles": [], "incomplet": True}
    lits = {f["id"]: ARB.litiges(x["lecture"], y["lecture"], f["uid"]) for f in fiches for x, y in [paires[f["id"]]] if x["lecture"] and y["lecture"]}
    items = items_en_litige(nom.partition("@")[0], fiches, lus)
    rendus, cles = _par_lots(b, arbitre, "arbitrage", items, PX.TAILLE_LOT, ARB.requete, ARB.lire)
    if rendus.get("incomplet"):
        return {"reponses": {}, "cles": cles, "incomplet": True}
    out: dict[str, dict[str, Any] | None] = {}
    for f in fiches:
        x, y = paires[f["id"]]
        r = L.combiner(x["lecture"], y["lecture"], lits[f["id"]] or None, rendus.get(EM.neutre(f["uid"]))) if f["id"] in lits else None
        out[f["id"]] = r and dict(r["reponses"])
    ouvertes = [f for f in fiches if (out[f["id"]] or {}).get("eco_depense") in DE.CONCERNEES and all(x["destination"] for x in paires[f["id"]])]
    disputees = [f for f in ouvertes if len({x["destination"]["value"] for x in paires[f["id"]]}) == 2]
    juge = ED.methode_arbitre(DE.question())
    dest, cles2 = _par_lots(b, arbitre, "destination", [ED.item_arbitre(anonyme(f), *(x["destination"]["value"] for x in paires[f["id"]])) for f in disputees], ED.TAILLE_LOT, juge.requete, juge.lire)
    if dest.get("incomplet"):
        return {"reponses": {}, "cles": cles + cles2, "incomplet": True}
    for f in ouvertes:
        x = dest.get(EM.neutre(f["uid"])) if f in disputees else paires[f["id"]][0]["destination"]
        if x:
            out[f["id"]][K] = x["value"]   # type: ignore[index]
    return {"reponses": out, "cles": cles + cles2, "incomplet": False, "en_litige": len(items), "destinations_disputees": len(disputees)}


# --- Systemes ------------------------------------------------------------------------------------------------------------------------
def _moyenne(xs: list[dict[str, float]]) -> dict[str, float]:
    out: Counter = Counter()
    for x in xs:
        for v, p in x.items():
            out[v] += p / len(xs)
    return out


def _tete(d: dict[str, float]) -> str | None:
    return max(d, key=d.get) if d else None   # type: ignore[arg-type]


def moyenne_question(lus: list[dict[str, Any]], k: str) -> str | None:
    """Reponse la plus probable en moyenne, meme si un lecteur fermait le bloc : il a deja repondu a tout."""
    if k == K:
        ds = [x["destination"] for x in lus if x["destination"]]
        probs = [{str(a): float(p) for a, p in (d["brut"].get("probabilities") or {d["value"]: 1.0}).items()} for d in ds]
        return _tete(_moyenne(probs))
    return _tete(_moyenne([M.distribution(x["brut"][k], k) for x in lus]))


class Systemes:
    """Reponses d'une source ou d'un plan, calculees une fois depuis les lectures et les arbitrages gardes."""

    def __init__(self, fiches: list[Fiche], lus: dict[str, dict[str, Any]], arbitrees: dict[str, dict[str, Any]]):
        self.fiches, self.lus, self.arbitrees = fiches, lus, arbitrees
        self._tables: dict[str, dict[str, dict[str, Any] | None]] = {}

    def lectures(self, nom: str, i: str) -> list[dict[str, Any]] | None:
        xs = [self.lus[n][i] for n in source(nom)[0]]
        return xs if all(x and x["lecture"] for x in xs) else None

    def _conditions(self, nom: str, i: str) -> Callable[[str], bool]:
        if source(nom)[1]:
            r = self.table(nom)[i] or {}
            return lambda c: M.ouvert(r, c)
        xs = self.lectures(nom, i) or []
        return lambda c: _moyenne([M.distribution(x["brut"][c], c) for x in xs])[Q2.OUI] >= E.SEUIL

    def table(self, nom: str) -> dict[str, dict[str, Any] | None]:
        """Toutes les familles prises a la meme source."""
        if nom not in self._tables:
            if source(nom)[1]:
                self._tables[nom] = self.arbitrees[nom]["reponses"]
            else:
                self._tables[nom] = {f["id"]: self._sans_arbitre(nom, f["id"]) for f in self.fiches}
        return self._tables[nom]

    def _sans_arbitre(self, nom: str, i: str) -> dict[str, Any] | None:
        xs = self.lectures(nom, i)
        if xs is None:
            return None
        if len(xs) == 1:
            r = dict(E.reponses(xs[0]["lecture"]))
        else:
            ouvert = self._conditions(nom, i)
            r = {k: moyenne_question(xs, k) if Q2.ouverte(q, ouvert) else None for k, q in Q2.QUESTIONS.items()}
        return self._destination(r, xs)

    @staticmethod
    def _destination(r: dict[str, Any], xs: list[dict[str, Any]]) -> dict[str, Any]:
        r.pop(K, None)
        if r.get("eco_depense") in DE.CONCERNEES and (v := moyenne_question(xs, K)):
            r[K] = v
        return r

    def composer(self, plan: Plan) -> dict[str, dict[str, Any] | None]:
        """Une source par famille. Quand la source d'une famille avait ferme un bloc que l'ouverture ouvre, la moyenne de ses lecteurs
        repond : ils ont tous deja repondu, rien n'est repaye."""
        s0 = plan["ouverture"]
        if set(plan.values()) == {s0}:
            return self.table(s0)
        out: dict[str, dict[str, Any] | None] = {}
        for f in self.fiches:
            i = f["id"]
            tables = {s: self.table(s)[i] for s in set(plan.values())}
            if any(t is None for t in tables.values()):
                out[i] = None
                continue
            ouvert, r = self._conditions(s0, i), {}
            for k, q in Q2.QUESTIONS.items():
                s = plan[CF.FAMILLE_DE[k]]
                v = tables[s].get(k)   # type: ignore[union-attr]
                r[k] = v if s == s0 else None if not Q2.ouverte(q, ouvert) else v if v is not None else moyenne_question(self.lectures(s, i) or [], k)
            s = plan[CF.FAMILLE_DE[K]]
            if r.get("eco_depense") in DE.CONCERNEES:
                r[K] = tables[s].get(K) or moyenne_question(self.lectures(s, i) or [], K)   # type: ignore[union-attr]
            out[i] = r
        return out


def besoins(plans: list[Plan]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Lecteurs a lire et paires a arbitrer pour ces systemes, temoin compris."""
    noms = {TEMOIN, *(s for p in plans for s in p.values())}
    return tuple(n for n in LECTEURS if any(n in source(s)[0] for s in noms)), tuple(sorted(s for s in noms if source(s)[1]))


# --- Choix sur les 120 fiches de developpement ------------------------------------------------------------------------------------
def prix_source(nom: str) -> float:
    lecteurs, arbitre = source(nom)
    return sum(PRIX[n]["vu"] * (1.35 if n == "solon" else 1) for n in lecteurs) + (0 if not arbitre else .12 if arbitre == "muse" else 1.2)


def simples_d_abord(noms: Any) -> list[str]:
    """Du plus simple au plus complexe : un lecteur, deux lecteurs, une paire arbitree ; a complexite egale, le moins cher."""
    return sorted(noms, key=lambda n: (len(source(n)[0]) + 2 * bool(source(n)[1]), prix_source(n), n))


SANS_ARBITRE = tuple(simples_d_abord([*LECTEURS, *("+".join(p) for p in combinations(LECTEURS, 2))]))


def paires_a_arbitrer(refs: dict[str, Any], s: Systemes) -> list[str]:
    """Paire actuelle, puis les deux meilleures autres d'apres la moyenne de leurs probabilites (ouverture et sens, 120 fiches). Regle
    ecrite avant la premiere lecture ; egalite : la moins chere."""
    actuelle = TEMOIN.partition("@")[0]
    autres = {p: M.mesurer(M.comptes(refs, {i: s.table(p)[i] for i in refs}), "ouverture et sens", tirages=0)["valeur"] or 0.0 for p in SANS_ARBITRE if "+" in p and p != actuelle}
    return [actuelle, *sorted(autres, key=lambda p: (-round(autres[p], 6), prix_source(p), p))[:PAIRES_MAX - 1]]


def choisir(refs: dict[str, Any], accord: dict[str, Any], s: Systemes, noms: list[str]) -> dict[str, Any]:
    """Deux systemes au plus. `uniforme` : une seule source pour tout, choisie sur l'ouverture et le sens. `routé` : la source de
    l'ouverture, puis, a ouverture fixee, celle de chaque famille qui a le droit de decider ; une famille descriptive (revenus) suit
    l'ouverture. Toujours par validation croisee, le plus simple gagnant a moins d'une erreur type."""
    M.du_tirage(refs)
    noms, comptes = simples_d_abord(noms), {}

    def de(plan: Plan) -> dict[str, Any]:
        cle = tuple(sorted(plan.items()))
        if cle not in comptes:
            comptes[cle] = M.comptes(refs, {i: r for i, r in s.composer(plan).items() if i in refs})
        return comptes[cle]
    tout = lambda n: dict.fromkeys(CF.FAMILLES, n)  # noqa: E731
    decisives, detail = M.suffisance(refs, accord), {}
    detail["uniforme"] = M.choisir({n: de(tout(n)) for n in noms}, "ouverture et sens", noms)
    detail["ouverture"] = M.choisir({n: de(tout(n)) for n in noms}, "ouverture", noms)
    x0 = detail["ouverture"]["choix"]
    route = tout(x0)
    for f in CF.FAMILLES:
        if f == "ouverture" or not decisives[f]["decisive"]:
            continue
        ordre = [x0, *(n for n in noms if n != x0)]
        detail[f] = M.choisir({n: de({**tout(x0), f: n}) for n in ordre}, f, ordre)
        route[f] = detail[f]["choix"]
    temoin, proposes = de(tout(TEMOIN)), {}
    for nom, plan in (("uniforme", tout(detail["uniforme"]["choix"])), ("routé", route)):
        if plan == tout(TEMOIN) or plan in [p["plan"] for p in proposes.values()]:
            continue
        gains = {k: M.par_composante(refs, de(plan), k, temoin) for k in ("ouverture", "sens")}
        proposes[nom] = {"plan": plan, "gains": gains, "confirmation_utile": any((g["total"]["valeur"] or 0) >= M.GAIN_MIN for g in gains.values())}
    return {"choix": detail, "proposes": proposes, "familles": decisives}


def valeurs(refs: dict[str, Any], c: dict[str, Any], stat: str) -> dict[str, float | None]:
    """P, E et total repondere, sans intervalle : les intervalles se donnent sur les ecarts, pas sur les niveaux."""
    out = {z: M.mesurer({i: x for i, x in c.items() if refs[i]["composante"] == z}, stat, tirages=0)["valeur"] for z in ("P", "E")}
    return {**out, "total": M.mesurer(c, stat, poids={i: 1 / refs[i]["pi"] for i in c}, tirages=0)["valeur"]}


def tableau(refs: dict[str, Any], b: Banc, s: Systemes, noms: list[str]) -> dict[str, Any]:
    """Chaque source seule : P, E et total repondere, ecart au temoin, sensibilites, cout et delai reels."""
    temoin, out = M.comptes(refs, {i: s.table(TEMOIN)[i] for i in refs}) if TEMOIN in s.arbitrees else None, {}
    for n in noms:
        t = {i: s.table(n)[i] for i in refs}
        c = M.comptes(refs, t)
        x: dict[str, Any] = {k: valeurs(refs, c, k) for k in M.STATS}
        x["invalides"], x["cout_et_delai"] = sum(v["invalides"] for v in c.values()), depense(b, s, n)
        if temoin and n != TEMOIN:
            x["contre_le_temoin"] = {k: M.par_composante(refs, c, k, temoin) for k in ("ouverture", "sens")}   # avec intervalles
        x["sensibilites"] = {nom: M.mesurer(M.comptes({i: r for i, r in refs.items() if garde(r)}, t, **options), "ouverture et sens", tirages=0)["valeur"] for nom, (options, garde) in M.SENSIBILITES.items()}
        for j in RR.JUGES:   # Terra et Dot viennent du meme editeur : une avance qui n'existe que face a Dot ne compte pas
            x["sensibilites"][f"{j} seul"] = M.mesurer(M.comptes(M.contre_un_juge(refs, j), t), "ouverture et sens", tirages=0)["valeur"]
        out[n] = x
    return out


def depense(b: Banc, s: Systemes, nom: str) -> dict[str, float]:
    """Cout facture par fiche et duree d'appel cumulee par fiche, arbitrage compris (partage entre toutes les fiches)."""
    cles = [k for n in source(nom)[0] for x in s.lus[n].values() if x for k in x["cles"]] + (s.arbitrees[nom]["cles"] if source(nom)[1] else [])
    n = max(1, len(s.fiches))
    return {"dollars": sum(b.appels[k]["cout"] or 0.0 for k in cles) / n, "secondes": sum(b.appels[k]["secondes"] for k in cles) / n}


# --- Phases ----------------------------------------------------------------------------------------------------------------------------
def fiches_de(racine: Path, jeu: str) -> list[Fiche]:
    """Textes aveugles d'un jeu, tries par identifiant. Aucune reference n'est lue ici. `developpement` : lot difficile compris."""
    tirage, items = R.lire_json(racine / R.PRIVE / "tirage.json")["fiches"], R.lire_json(racine / R.PRIVE / "items.json")
    jeux = ("developpement", M.HORS_TIRAGE) if jeu == "developpement" else (jeu,)
    return sorted(({"id": i, "uid": u, "item": items[u], "jeu": tirage[u]["jeu"]} for i, u in R.lire_json(racine / R.PRIVE / "correspondances.json")["fiches"].items()
                   if tirage[u]["jeu"] in jeux), key=lambda f: f["id"])


def derouler(b: Banc, fiches: list[Fiche], lecteurs: tuple[str, ...], arbitrees: tuple[str, ...]) -> Systemes:
    lus = lire_tout(b, lecteurs, fiches)
    return Systemes(fiches, lus, dict(zip(arbitrees, map(lambda n: arbitrer(b, n, fiches, lus), arbitrees))))


def complet(b: Banc, s: Systemes, quoi: str) -> None:
    if b.manquants or any(a["incomplet"] for a in s.arbitrees.values()):
        raise SystemExit(f"{quoi} : il manque des réponses ({b.manquants} appels). Reprendre la phase payante d'abord ; aucune mesure partielle.")


def developper(b: Banc, fiches: list[Fiche], refs: dict[str, Any]) -> tuple[Systemes, list[str]]:
    """Lectures, puis arbitrages des paires retenues par la regle ; `b` en lecture seule ou sous plafond."""
    lus = lire_tout(b, tuple(LECTEURS), fiches)
    if any(x is None for t in lus.values() for x in t.values()) or any(len(t) < len(fiches) for t in lus.values()):
        raise SystemExit("Phase lecteurs incomplète : la reprendre avant les arbitres. Un lecteur arrêté se décide avec Olivier.")
    s = Systemes(fiches, lus, {})
    noms = [f"{p}@{a}" for a in ARBITRES for p in paires_a_arbitrer(refs, s)]
    with ThreadPoolExecutor(max_workers=PARALLELES) as pool:
        s.arbitrees = dict(zip(noms, pool.map(lambda n: arbitrer(b, n, fiches, lus), noms)))
    return s, noms


def bilan(b: Banc, fiches: list[Fiche], refs: dict[str, Any], accord: dict[str, Any], difficiles: dict[str, Any]) -> dict[str, Any]:
    s, arbitrees = developper(b, fiches, refs)
    complet(b, s, "Bilan")
    noms = [*SANS_ARBITRE, *arbitrees]
    return {"temoin": s.table(TEMOIN), "sources": tableau(refs, b, s, noms), **choisir(refs, accord, s, noms), "arbitrees": {n: {k: s.arbitrees[n][k] for k in ("en_litige", "destinations_disputees")} for n in arbitrees},
            "lot_difficile": M.decrire(difficiles, {n: {i: s.table(n)[i] for i in difficiles} for n in noms})}


def verrou(proposes: dict[str, Any], noms: list[str], empreintes: dict[str, Any]) -> dict[str, Any]:
    if len(noms) > SYSTEMES_MAX or (inconnus := set(noms) - set(proposes)):
        raise SystemExit(f"Seuls les systèmes proposés se scellent : {', '.join(proposes) or 'aucun'}." if len(noms) <= SYSTEMES_MAX else "Deux systèmes au plus.")
    return {"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "temoin": TEMOIN, "systemes": {n: proposes[n]["plan"] for n in noms}, "empreintes": empreintes}


def confirmation(b: Banc, fiches: list[Fiche], v: dict[str, Any]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Reponses du temoin et des systemes scelles, rien d'autre."""
    plans = list(v["systemes"].values())
    s = derouler(b, fiches, *besoins(plans))
    if b.ctx is None:
        complet(b, s, "Confirmation")
    if b.manquants or any(a["incomplet"] for a in s.arbitrees.values()):
        return {}, {}
    return s.table(v["temoin"]), {n: s.composer(p) for n, p in v["systemes"].items()}


def decision(refs: dict[str, Any], accord: dict[str, Any], temoin: dict[str, Any], systemes: dict[str, Any]) -> dict[str, Any]:
    x: dict[str, Any] = {"regle": M.decider(refs, temoin, systemes, accord) if systemes else "aucun système scellé : le témoin reste", "sensibilites": {}}
    for nom, (options, garde) in M.SENSIBILITES.items():
        rs = {i: r for i, r in refs.items() if garde(r)}
        x["sensibilites"][nom] = {n: {k: M.mesurer(M.comptes(rs, t, **options), k, M.comptes(rs, temoin, **options), tirages=0)["valeur"] for k in ("ouverture", "sens")} for n, t in systemes.items()}
    for j in RR.JUGES:
        rs = M.contre_un_juge(refs, j)
        x["sensibilites"][f"{j} seul"] = {n: {k: M.mesurer(M.comptes(rs, t), k, M.comptes(rs, temoin), tirages=0)["valeur"] for k in ("ouverture", "sens")} for n, t in systemes.items()}
    return x


# --- Devis ---------------------------------------------------------------------------------------------------------------------------------
def devis_lecteurs(fiches: list[Fiche], lecteurs: tuple[str, ...] = tuple(LECTEURS)) -> dict[str, dict[str, float]]:
    """Requetes reelles, mesurees une a une. `reserves` : somme des maxima ; si le plafond la couvre, il ne peut pas arreter la phase."""
    out = {}
    for n in lecteurs:
        envois = [envoi for f in fiches for _, envoi in requetes(n, f)]
        out[n] = {"appels": len(envois), "octets": sum(map(EM.octets, envois)), **{c: sum(cout_lecteur(n, x, c) for x in envois) for c in ("attendu", "haut")},
                  "reserves": sum(maximum_lecteur(n, x) for x in envois), "reserve_d_un_appel": max(maximum_lecteur(n, x) for x in envois)}
    return out


def items_en_litige(paire: str, fiches: list[Fiche], lus: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    a, c = source(paire)[0]
    couples = [(f, lus[a][f["id"]], lus[c][f["id"]]) for f in fiches]
    lits = [(f, ARB.litiges(x["lecture"], y["lecture"], f["uid"])) for f, x, y in couples if x["lecture"] and y["lecture"]]
    return [{**ARB.item(anonyme(f), y), "id": EM.neutre(f["uid"])} for f, y in lits if y]


def devis_arbitres(fiches: list[Fiche], refs: dict[str, Any], lus: dict[str, dict[str, Any]]) -> dict[str, dict[str, float]]:
    """Apres la phase lecteurs, sur les vrais litiges. Sortie attendue : celle des 9 lots deja payes. La destination de l'argent (quelques
    lots de plus) n'est connue qu'apres l'arbitrage : elle n'est pas comptee ici."""
    out = {}
    for p in paires_a_arbitrer(refs, Systemes(fiches, lus, {})):
        items = items_en_litige(p, fiches, lus)
        lots = [items[i:i + PX.TAILLE_LOT] for i in range(0, len(items), PX.TAILLE_LOT)]
        for a, m in ARBITRES.items():
            corps, t = [PX.borner(ARB.requete(m, lot, EFFORT)) for lot in lots], PX.TARIFS[m]
            entree = sum(map(EM.octets, corps)) / EM.OCTETS["attendu"]
            out[f"{p}@{a}"] = {"appels": len(corps), "octets": sum(map(EM.octets, corps)), "attendu": (entree * t["entree_max"] + PX.SORTIE_PAR_FICHE[m] * len(items) * t["prix"][1]) / 1e6,
                               "haut": (entree * t["entree_max"] + 2 * PX.SORTIE_PAR_FICHE[m] * len(items) * t["prix"][1]) / 1e6, "reserves": sum(map(PX.maximum, corps)),
                               "reserve_d_un_appel": max(map(PX.maximum, corps), default=0.0)}
    return out


def afficher(d: dict[str, dict[str, float]]) -> None:
    for n, x in {**d, "total": {k: sum(y[k] for y in d.values()) for k in ("appels", "octets", "attendu", "haut", "reserves")}}.items():
        print(f"  {n:16} {x['appels']:5.0f} appels, {x['octets'] / 1e6:5.1f} Mo ; attendu {x['attendu']:.3f} $, haut {x['haut']:.3f} $, somme des réserves {x['reserves']:.3f} $"
              + (f", un appel {x['reserve_d_un_appel']:.5f} $" if "reserve_d_un_appel" in x else ""))


# --- Commandes ----------------------------------------------------------------------------------------------------------------------------------
def empreintes(racine: Path) -> dict[str, Any]:
    return {"cloture": R.sha(CL.CLOTURE), "questionnaire": R.questionnaire()["empreinte"], "code": {f: R.sha(R.ICI / f) for f in CODE}}


def verifier_verrou(racine: Path) -> dict[str, Any]:
    v = R.lire_json(racine / SORTIE / "verrou.json")
    if not v:
        raise SystemExit("Confirmation fermée : aucun verrou.")
    e = empreintes(racine)
    if ecarts := [k for k in ("cloture", "questionnaire") if v["empreintes"][k] != e[k]] + [f for f, s in e["code"].items() if v["empreintes"]["code"].get(f) != s]:
        raise SystemExit(f"Confirmation fermée, modifié depuis le verrou : {', '.join(ecarts)}.")
    return v


def seul_a_lancer(dossier: Path) -> Any:
    """Un seul lancement payant a la fois : deux programmes paieraient les memes appels et ne verraient pas leurs depenses. Le systeme
    libere le verrou si le programme s'arrete."""
    dossier.mkdir(parents=True, exist_ok=True)
    f = (dossier / "lancement.lock").open("a+")
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        raise SystemExit("Aucun appel : un autre lancement du banc est en cours.") from None
    return f


def ouvrir_payant(racine: Path, phase: str, plafond: float, jeu: str, lire_prix: Callable[[str], Any] | None = None) -> Banc:
    """Tous les refus passent avant le premier appel : plafond, cloture, prix du jour, cles."""
    if not 0 < plafond <= PLAFONDS[phase]:
        raise SystemExit(f"Aucun appel : --max-cost attendu, au plus {PLAFONDS[phase]:.2f} $ pour cette phase.")
    CL.exiger(racine)
    if chers := prix_du_jour(lire_prix, phase != "lecteurs"):
        raise SystemExit("Aucun appel, prix à revoir : " + " ; ".join(chers))
    import pipeline_scoring_2027 as ps
    from llm_logging_2027 import LLMJournal
    ps.load_env_file(racine / ".env")
    modeles = [*LECTEURS.values(), *(ARBITRES.values() if phase != "lecteurs" else ())]
    cles = {v: os.getenv(v, "").strip() for v in {DX.variable_cle(m) for m in modeles}}
    if absentes := [v for v, c in cles.items() if not c]:
        raise SystemExit(f"Aucun appel : {', '.join(absentes)} manque.")
    dossier = racine / SORTIE
    main_mise = seul_a_lancer(dossier)
    journal = LLMJournal(dossier / "journaux" / f"{phase}_{datetime.now():%Y%m%d_%H%M%S}.jsonl", secrets=tuple(cles.values()))
    with (dossier / "lancements.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "phase": phase, "plafond": plafond, "empreintes": empreintes(racine)}, ensure_ascii=False) + "\n")
    return Banc(dossier / jeu, {"depenses": EM.Depenses(dossier / "depenses.jsonl"), "phase": phase, "plafond": plafond, "cles": cles, "journal": journal, "main_mise": main_mise,
                                "reseau": lambda m: E.appel_patient(E.PAUSE.get(m, 0.0))})


def rendre_compte(b: Banc, phase: str, plafond: float) -> int:
    b.ctx["journal"].close()   # type: ignore[index]
    b.ctx["main_mise"].close()   # type: ignore[index]
    d = b.ctx["depenses"]   # type: ignore[index]
    for n in dict.fromkeys(x["nom"] for x in b.appels.values()):
        xs = [x for x in b.appels.values() if x["nom"] == n]
        print(f"  {n:6} {len(xs)} réponses gardées, {d.total(phase, n):.4f} $ comptés dans la phase, {b.erreurs[n]} erreurs de suite")
    print(f"{b.neufs} appels faits, {d.total(phase):.4f} $ comptés sur {plafond:.2f} $.")
    return 0


def main(arguments: list[str] | None = None) -> int:
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("plan", "simuler", "lecteurs", "arbitres", "choisir", "sceller", "confirmer", "decider"))
    p.add_argument("--racine", required=True, type=Path)
    p.add_argument("--max-cost", type=float, default=0.0, help="plafond de la phase, tous lancements confondus ; 0 : aucun appel")
    p.add_argument("--systemes", nargs="*", default=None, help="sceller : systèmes proposés à confirmer ; par défaut ceux qui gagnent au moins 3 points au développement ; vide : témoin seul")
    a = p.parse_args(arguments)
    racine, dossier = a.racine.resolve(), a.racine.resolve() / SORTIE
    if a.action == "simuler":
        from referentiel_simulation_2027 import simuler
        return simuler(racine)
    if a.action == "plan":
        CL.exiger(racine)
        fiches, fait = fiches_de(racine, "developpement"), Banc(dossier / "developpement")
        print(f"Référentiel conforme à sa clôture. Phase lecteurs : {len(fiches)} fiches, {len(fait.appels)} réponses déjà gardées. Coût entier, sans compter ce qui est déjà fait.")
        afficher(devis_lecteurs(fiches))
        if len(fait.appels) >= len(LECTEURS) * len(fiches) * (len(E.LOTS) + 1):
            lus = lire_tout(fait, tuple(LECTEURS), fiches)
            print("Phase arbitres, sur les vrais litiges :")
            afficher(devis_arbitres(fiches, M.references(racine, "developpement")[0], lus))
        print("Prix du jour : " + (" ; ".join(prix_du_jour()) or "ceux de la réserve, ou moins chers") + f". Plafonds : {PLAFONDS}. Aucun appel.")
        return 0
    if a.action == "lecteurs":
        b = ouvrir_payant(racine, "lecteurs", a.max_cost, "developpement")
        lus = lire_tout(b, tuple(LECTEURS), fiches_de(racine, "developpement"))
        for n, t in lus.items():   # format seulement : aucune reference n'est lue dans cette phase
            print(f"  {n:6} {sum(bool(x and x['lecture']) for x in t.values())} lectures valides, {sum(bool(x and not x['lecture']) for x in t.values())} illisibles, {sum(x is None for x in t.values())} à reprendre")
        return rendre_compte(b, "lecteurs", a.max_cost)
    if a.action in ("arbitres", "choisir"):
        CL.exiger(racine)
        (refs, accord), difficiles, fiches = M.references(racine, "developpement"), M.references(racine, M.HORS_TIRAGE)[0], fiches_de(racine, "developpement")
        if a.action == "arbitres":
            b = ouvrir_payant(racine, "arbitres", a.max_cost, "developpement")
            s, noms = developper(b, fiches, refs)
            print("Paires arbitrées : " + ", ".join(n + (" (incomplète)" if s.arbitrees[n]["incomplet"] else "") for n in noms))
            return rendre_compte(b, "arbitres", a.max_cost)
        x = bilan(Banc(dossier / "developpement"), fiches, refs, accord, difficiles)
        R.ecrire_json(dossier / "developpement" / "temoin.json", x.pop("temoin"))   # chaine actuelle, pour l'essai du dialogue
        R.ecrire_json(dossier / "developpement" / "bilan.json", x)
        print(json.dumps({"proposes": x["proposes"], "familles": x["familles"]}, ensure_ascii=False, indent=1))
        return 0
    if a.action == "sceller":
        CL.exiger(racine)
        if (dossier / "verrou.json").exists():
            raise SystemExit("Verrou déjà posé : il ne se remplace pas.")
        x = R.lire_json(dossier / "developpement" / "bilan.json")
        if not x:
            raise SystemExit("Pas de bilan du développement : `choisir` d'abord.")
        v = verrou(x["proposes"], [n for n, y in x["proposes"].items() if y["confirmation_utile"]] if a.systemes is None else a.systemes, {**empreintes(racine), "bilan": R.sha(dossier / "developpement" / "bilan.json")})
        R.ecrire_json(dossier / "verrou.json", v)
        print(json.dumps(v["systemes"], ensure_ascii=False, indent=1) if v["systemes"] else "Verrou posé sans candidat : le témoin reste, la confirmation n'a pas à être payée pour le banc principal.")
        return 0
    v, fiches = verifier_verrou(racine), fiches_de(racine, "confirmation")
    if a.action == "confirmer":
        b = ouvrir_payant(racine, "confirmation", a.max_cost, "confirmation")
        temoin, _ = confirmation(b, fiches, v)
        print("Confirmation complète." if temoin else "Confirmation incomplète : relancer la même commande reprend sans repayer.")
        return rendre_compte(b, "confirmation", a.max_cost)
    CL.exiger(racine)
    if (dossier / "confirmation" / "decision.json").exists():
        raise SystemExit("Décision déjà écrite : la confirmation ne se mesure qu'une fois.")
    temoin, systemes = confirmation(Banc(dossier / "confirmation"), fiches, v)
    refs, accord = M.references(racine, "confirmation_scellee")
    x = decision(refs, accord, temoin, systemes)
    R.ecrire_json(dossier / "confirmation" / "temoin.json", temoin)
    R.ecrire_json(dossier / "confirmation" / "decision.json", x)
    print(json.dumps(x, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
