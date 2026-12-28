#!/usr/bin/env python3
"""Faux fournisseurs pour le banc Q2 v8 : le vrai chemin (requetes, reserve, cache, lecture, choix, verrou, decision) avec des reponses
fabriquees. Aucun reseau, aucune reference lue, rien de garde : les chiffres de qualite affiches ne disent rien des vrais modeles.

    python referentiel_banc_2027.py simuler --racine DOSSIER

Chaque texte a une « verite » inventee, tiree de son empreinte. Un faux lecteur la rend, sauf une part de ses reponses ; un faux arbitre
aussi. Les fausses references reprennent cette verite, avec la vraie repartition du tirage (composante et probabilite, sans reponse).
"""
from __future__ import annotations

import json
import random
import tempfile
import threading
from collections import Counter
from pathlib import Path
from typing import Any

import arbitrage_q2_2027 as ARB
import destination_q2_2027 as DE
import essai_destination_2027 as ED
import essai_modeles_q2_v8_2027 as EM
import essai_q2_2027 as E
import questionnaire_q2_2027 as Q2
import referentiel_banc_2027 as B
import referentiel_confrontation_2027 as CF
import referentiel_mesures_2027 as M
import referentiel_prix_2027 as PX
import referentiel_q2_2027 as R

ERREURS = {"ci/drex-max-v2": .02, "ci/pplx-decider-v1.2": .03, "ci/jev-1.16.0": .035, "ci/solon-1.0": .04, "openai/gpt-6.1-terra": .02, "meta/muse-ember-1.1": .05}   # deux a trois fiches en litige sur quatre, comme en vrai
OUVERT = .25                                             # part des blocs ouverts dans la verite inventee
OPTIONS = {**{c: (Q2.OUI, Q2.NON) for c in Q2.CONDITIONS}, **{k: tuple(q["options"]) for k, q in {**Q2.QUESTIONS, **Q2.COMPLEMENTS}.items()}}


def _texte(x: dict[str, Any]) -> str:
    return "|".join(str(x.get(k) or "") for k in ("title", "description", "quote"))


def verite(texte: str, k: str) -> str:
    rng = random.Random(f"{R.GRAINE}/verite/{texte}/{k}")
    return (Q2.OUI if rng.random() < OUVERT else Q2.NON) if k in Q2.CONDITIONS else rng.choice(OPTIONS[k])


def lue(modele: str, texte: str, k: str) -> str:
    v, rng = verite(texte, k), random.Random(f"{R.GRAINE}/{modele}/{texte}/{k}")
    return rng.choice([o for o in OPTIONS[k] if o != v]) if rng.random() < ERREURS[modele] else v


def reponse_lecteur(corps: dict[str, Any]) -> dict[str, Any]:
    modele, texte, out = "ci/" + corps["model"], _texte(json.loads(corps["input"])), []
    for q in corps["questions"]:
        k, v = q["name"], lue(modele, _texte(json.loads(corps["input"])), q["name"])
        if q["type"] == "predicate":
            out.append({"type": "predicate", "name": k, "probability": .85 if v == Q2.OUI else .15})
            continue
        n = OPTIONS[k].index(v)
        base = {"name": k, "confidence": .8}
        if q["type"] == "score":
            out.append({**base, "type": "score", "score": float(n), "probabilities": [{"value": n, "label": "", "probability": .8}]})
        else:
            out.append({**base, "type": "choice", "choice": v, "probabilities": [{"value": v, "probability": .8}]})
    court = next(n for n, m in B.LECTEURS.items() if m == modele)
    plus = (B.PRIX[court].get("plus") or {}).get("haut", 0) if random.Random(f"{texte}/{len(out)}").random() < .3 else 0   # supplement de Solon, une fois sur trois
    jetons = EM.octets(corps) / B.PRIX[court]["octets"] + plus
    return {"model": corps["model"], "answers": out, "usage": {"input_tokens": round(jetons)}, "billing": {"billed_cost_usd": f"{jetons * B.PRIX[court]['vu'] / 1e6:.6f}"}}


def reponse_arbitre(corps: dict[str, Any]) -> dict[str, Any]:
    modele, contenu = corps["model"], corps["messages"][0]["content"]
    if contenu.startswith(ARB.CONSIGNE):
        x = json.loads(contenu[len(ARB.CONSIGNE) + 1:])

        def une(m: dict[str, Any], k: str) -> str:
            t = _texte(m)
            pose = Q2.ouverte(Q2.QUESTIONS[k], lambda c: lue(modele, t, c) == Q2.OUI)
            return lue(modele, t, k) if pose else ARB.SANS_OBJET
        rendu = {"arbitrages": [{"id": m["id"], "litiges": [{"litige": y["litige"], "confiance": .8, "raison": "Réponse inventée.", "reponses": [{"question": k, "reponse": une(m, k)} for k in y["questions"]]}
                                                            for y in m["litiges"]]} for m in x["mesures"]]}
    else:
        x = json.loads(contenu[len(ED.CONSIGNE) + 1:])
        rendu = {"reviews": [{"id": m["id"], "value": lue(modele, _texte(m), DE.K), "confidence": .8} for m in x["mesures"]]}
    t = PX.TARIFS[modele]
    entree, sortie = EM.octets(corps) / EM.OCTETS["attendu"], PX.SORTIE_PAR_FICHE[modele] * len(x["mesures"])
    return {"provider": t["nom"], "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(rendu, ensure_ascii=False)}}],
            "usage": {"prompt_tokens": entree, "completion_tokens": sortie, "cost": (entree * t["entree_max"] + sortie * t["prix"][1]) / 1e6}}


class Reseau:
    """Remplace le client HTTP. Compte les envois : aucun corps ne doit partir deux fois. `panne` : numeros d'envoi qui echouent."""

    def __init__(self, panne: tuple[int, ...] = ()):
        self.envois, self.panne, self.verrou, self.n = Counter(), panne, threading.Lock(), 0

    def __call__(self, modele: str) -> Any:
        return self.envoyer

    def envoyer(self, req: Any, delai: float, **_: Any) -> dict[str, Any]:
        with self.verrou:
            self.n += 1
            n = self.n
            if n not in self.panne:
                self.envois[bytes(req.data)] += 1
        if n in self.panne:
            raise OSError("panne simulée")
        corps = json.loads(req.data)
        return reponse_lecteur(corps) if "input" in corps else reponse_arbitre(corps)


def contexte(d: Path, phase: str, plafond: float, reseau: Reseau) -> dict[str, Any]:
    return {"depenses": EM.Depenses(d / "depenses.jsonl"), "phase": phase, "plafond": plafond, "journal": None, "reseau": reseau,
            "cles": {"CHEAPER_API_KEY": "aucune", "OPENROUTER_API_KEY": "aucune"}}


def references(fiches: list[B.Fiche], tirage: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Fausses references des fiches du tirage, et un accord initial invente : la famille « revenus » sous le seuil, comme en vrai."""
    out = {}
    for f in fiches:
        t, x = _texte(E.etat(f["item"])), {}
        vraies = {c: verite(t, c) for c in Q2.CONDITIONS}
        for k in OPTIONS:
            q = {**Q2.QUESTIONS, **Q2.COMPLEMENTS}.get(k)
            pose = q is None or Q2.ouverte(q, lambda c: vraies[c] == Q2.OUI)
            v = verite(t, k) if pose and (k != DE.K or x["eco_depense"]["valeur"] in DE.CONCERNEES) else None
            x[k] = {"valeur": v, "statut": CF.CONSENSUS if v else CF.SANS_OBJET, "defendues": [v] if v else [], "scelles": {"dot": v, "claude": v}}
        out[f["id"]] = {"reponses": x, "auteur_reconnu": False, "extraction": {j: {"etat": "saine"} for j in ("dot", "claude")}, "uid": f["uid"],
                        **{k: tirage[f["uid"]].get(k) for k in ("composante", "domaine", "pi")}}
    return out, {f: {"taux": .55 if f == "revenus" else .8} for f in CF.FAMILLES}


def derouler(fiches: dict[str, list[B.Fiche]], tirage: dict[str, Any], d: Path, reseau: Reseau) -> dict[str, Any]:
    """Les trois phases, du premier appel a la decision, sous les plafonds demandes."""
    dev, conf = fiches["developpement"], fiches["confirmation"]
    b = B.Banc(d / "developpement", contexte(d, "lecteurs", B.PLAFONDS["lecteurs"], reseau))
    B.lire_tout(b, tuple(B.LECTEURS), dev)
    refs, accord = references([f for f in dev if f["jeu"] != M.HORS_TIRAGE], tirage)
    difficiles, _ = references([f for f in dev if f["jeu"] == M.HORS_TIRAGE], tirage)
    b = B.Banc(d / "developpement", contexte(d, "arbitres", B.PLAFONDS["arbitres"], reseau))
    B.developper(b, dev, refs)
    x = B.bilan(B.Banc(d / "developpement"), dev, refs, accord, difficiles)
    v = B.verrou(x["proposes"], list(x["proposes"]), {})
    B.confirmation(B.Banc(d / "confirmation", contexte(d, "confirmation", B.PLAFONDS["confirmation"], reseau)), conf, v)
    temoin, systemes = B.confirmation(B.Banc(d / "confirmation"), conf, v)
    refs_c, accord_c = references(conf, tirage)
    dep = EM.Depenses(d / "depenses.jsonl")
    return {"bilan": x, "verrou": v, "decision": B.decision(refs_c, accord_c, temoin, systemes), "depenses": dep,
            "phases": {p: {"appels": sum(y["phase"] == p for y in dep.lignes.values()), "dollars": dep.total(p), "reserve_max": max((y["reserve"] for y in dep.lignes.values() if y["phase"] == p), default=0.0)} for p in B.PLAFONDS}}


def simuler(racine: Path) -> int:
    fiches, tirage, reseau = {j: B.fiches_de(racine, j) for j in ("developpement", "confirmation")}, R.lire_json(racine / R.PRIVE / "tirage.json")["fiches"], Reseau()
    with tempfile.TemporaryDirectory() as d:
        x = derouler(fiches, tirage, Path(d), reseau)
    print("Simulation : vrais textes, réponses et références inventées, aucun appel. Les choix affichés ne disent rien des vrais modèles.")
    for p, y in x["phases"].items():
        print(f"  {p:12} {y['appels']:5} appels, {y['dollars']:.3f} $ comptés sur {B.PLAFONDS[p]:.2f} $, réserve d'un appel {y['reserve_max']:.4f} $")
    print(f"  Aucun corps envoyé deux fois : {max(reseau.envois.values()) == 1}. En litige : {({n: y['en_litige'] for n, y in x['bilan']['arbitrees'].items()})}")
    print(f"  Systèmes scellés : {json.dumps(x['verrou']['systemes'], ensure_ascii=False)}")
    r = x["decision"]["regle"]
    print("  Règle appliquée : " + (r if isinstance(r, str) else ", ".join(f"{n} {'remplace' if y['remplace_le_temoin'] else 'ne remplace pas'} le témoin" for n, y in r["systemes"].items())))
    return 0
