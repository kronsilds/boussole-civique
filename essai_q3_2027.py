#!/usr/bin/env python3
"""Essai de la grille q3 sur les etalons, avec le trio choisi (PPLX + Jev, arbitre Muse). Rien n'est applique a la base, a l'export ni aux
caches : tout reste dans `runs/essai_q3_2027/`. Note : docs/notes/grille_q3_2027.md.

    python essai_q3_2027.py plan    --racine DOSSIER                  # gratuit : fiches, appels, cout attendu, prix du jour
    python essai_q3_2027.py simuler --racine DOSSIER                  # gratuit : vrais textes, reponses inventees, aucun reseau
    python essai_q3_2027.py lancer  --racine DOSSIER --max-cost X     # PAYANT, plafond commun a tous les lancements
    python essai_q3_2027.py mesurer --racine DOSSIER                  # gratuit : ecarts avec les reponses attendues

Moteur : `referentiel_banc_2027.Banc` (cout maximal reserve avant chaque appel, reponse gardee avant d'etre lue, jamais redemandee). Textes
envoyes : ceux de la renotation (`renotation_q2_2027.items_envoyes`), donc nettoyes et masques.

Ce qui est mesure, fixe avant l'appel : la reponse finale du trio, comparee aux reponses attendues, a part pour (1) `degre` et `eco_marche`,
textes neufs de q3, (2) tout le reste sauf les revenus, qui ne servent pas en q3 (apres coup : axes et descriptif separes, trois exemples perimes a part). Meme compte sur la note actuelle de la base, pour situer. Les
etalons ont servi a ecrire les questions : ils disent si un texte est mal compris, jamais la justesse d'ensemble.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import types
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import base_2027 as BA
import essai_modeles_q2_v8_2027 as EM
import essai_q2_2027 as E
import questionnaire_2027 as Q1
import questionnaire_q2_2027 as Q2
import referentiel_banc_2027 as B

SORTIE, PHASE, PLAFOND = Path("runs") / "essai_q3_2027", "etalons_q3", .30   # accord d'Olivier du 2026-12-28 ; un --max-cost plus haut est refuse
LECTEURS, SYSTEME = ("pplx", "jev"), "pplx+jev@muse"
NEUVES = ("degre", "eco_marche")
REVENUS = {*Q1.CLASSES_REVENU, "a_menages", "statut_menages"}
# Constate apres la lecture (28 decembre) : le texte actuel ne dit plus ce que l'etalon attendait. Comptes a part, jamais effaces.
PERIMES = {"m-philippe-0019": "regroupement familial aujourd'hui, service national dans l'étalon", "m-dupont-aignan-0004": "prix du gaz aujourd'hui, crédit d'impôt dans l'étalon",
           "m-villepin-0163": "« sans vote de confiance » n'est plus dans le texte"}
AXES = {*Q2.QUESTIONS_SENS, "a_eco", "a_soc", "a_sov", "a_immigration", "a_droits", "a_ecolo", "a_institutions", "a_alliances", "a_defense"}
COUT_FICHE = .0528 / 60   # facture de la confirmation du banc, 28 decembre : deux lecteurs, destination et Muse


def etalons() -> dict[str, dict[str, Any]]:
    """uid -> {attendu, titre, lot}. « q3 » : valides par Olivier le 28 decembre, avant les resultats."""
    out = {}
    for lot, nom in (("q2", "etalons_q2_2027.json"), ("q3", "etalons_q3_2027.json")):
        for u, x in BA.lire_json(Path(__file__).with_name("donnees") / nom)["etalons"].items():
            out[u] = {"titre": x["titre"], "attendu": x["attendu"], "lot": lot}
    return out


def fiches(racine: Path) -> tuple[list[B.Fiche], dict[str, dict[str, Any]]]:
    import boussole_2027 as BO
    import renotation_q2_2027 as RQ
    c = BO.chemins(types.SimpleNamespace(racine=str(racine)))
    base = BA.lire_json(c["base"])
    par_uid, voulus = {m["uid"]: m for m in base["mesures"]}, etalons()
    mesures = [par_uid[u] for u in sorted(voulus, key=EM.neutre) if u in par_uid]
    items = RQ.items_envoyes(c, base, BA.lire_json(c["decisions"], []), mesures)
    return [{"id": EM.neutre(m["uid"]), "uid": m["uid"], "item": it} for m, it in zip(mesures, items, strict=True)], {m["uid"]: m for m in mesures}


def derouler(b: B.Banc, fs: list[B.Fiche]) -> dict[str, Any]:
    return B.arbitrer(b, SYSTEME, fs, B.lire_tout(b, LECTEURS, fs))


def reponse(r: dict[str, Any], k: str) -> Any:
    """Une condition est remplie si une question qu'elle seule ouvre a une reponse."""
    return any(r.get(q) is not None for q, x in Q2.QUESTIONS.items() if x["condition"] in (k, (k,))) if k in Q2.CONDITIONS else r.get(k)


def ecarts(r: dict[str, Any] | None, attendu: dict[str, Any]) -> list[tuple[str, Any, Any]]:
    out = []
    for k, voulu in attendu.items():
        v = reponse(r or {}, k)
        if k not in REVENUS and ((v != voulu) if k in Q2.CONDITIONS else (v not in voulu)):
            out.append((k, voulu, v))
    return out


def bilan(finales: dict[str, dict[str, Any] | None], voulus: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """`finales` : uid -> reponses. Comptes par lot et par famille ; une fiche illisible compte comme fausse partout."""
    out: dict[str, Any] = {"comptes": {}, "ecarts": []}
    for u, r in finales.items():
        x = voulus[u]
        faux = {k: (v, o) for k, v, o in ecarts(r, x["attendu"])}
        for k in x["attendu"]:
            if k in REVENUS:
                continue
            famille = "exemples périmés" if u in PERIMES else f"{x['lot']} | {k}" if k in NEUVES else "axes" if k in AXES else "public, moyens, descriptif"
            c = out["comptes"].setdefault(famille, [0, 0])
            c[0], c[1] = c[0] + (k not in faux), c[1] + 1
        out["ecarts"] += [{"uid": u, "titre": x["titre"], "lot": x["lot"], "question": k, "attendu": v, "obtenu": o} for k, (v, o) in faux.items()]
    return out


def contexte(racine: Path, plafond: float) -> dict[str, Any]:
    """Tous les refus passent avant le premier appel : plafond, prix du jour, cles, autre lancement."""
    if not 0 < plafond <= PLAFOND:
        raise SystemExit(f"Aucun appel : --max-cost attendu, au plus {PLAFOND:.2f} $.")
    if chers := B.prix_du_jour():
        raise SystemExit("Aucun appel, prix à revoir : " + " ; ".join(chers))
    import decisions_2027 as DX
    import pipeline_scoring_2027 as ps
    from llm_logging_2027 import LLMJournal
    ps.load_env_file(racine / ".env")
    cles = {v: os.getenv(v, "").strip() for v in {DX.variable_cle(m) for m in (*(B.LECTEURS[n] for n in LECTEURS), B.ARBITRES["muse"])}}
    if absentes := [v for v, c in cles.items() if not c]:
        raise SystemExit(f"Aucun appel : {', '.join(absentes)} manque.")
    d = racine / SORTIE
    return {"main_mise": B.seul_a_lancer(d), "depenses": EM.Depenses(d / "depenses.jsonl"), "phase": PHASE, "plafond": plafond, "cles": cles,
            "journal": LLMJournal(d / "journaux" / f"{datetime.now():%Y%m%d_%H%M%S}.jsonl", secrets=tuple(cles.values())), "reseau": lambda m: E.appel_patient(E.PAUSE.get(m, 0.0))}


def main(arguments: list[str] | None = None) -> int:
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("plan", "simuler", "lancer", "mesurer"))
    p.add_argument("--racine", required=True, type=Path)
    p.add_argument("--max-cost", type=float, default=0.0)
    a = p.parse_args(arguments)
    racine, voulus = a.racine.resolve(), etalons()
    fs, mesures = fiches(racine)
    if a.action == "plan":
        titres = [u for u, m in mesures.items() if m["versions"][-1]["title"] != voulus[u]["titre"]]
        print(f"{len(fs)} fiches sur {len(voulus)} étalons, {len(fs) * len(LECTEURS) * (len(E.LOTS) + 1)} appels de lecteurs, puis Muse sur les litiges. Statuts : {dict(Counter(m['statut'] for m in mesures.values()))}.")
        print(f"Titre changé depuis l'étalon : {len(titres)} {titres[:8]}")
        print(f"Attendu : {len(fs) * COUT_FICHE:.2f} $, plafond {PLAFOND:.2f} $. Déjà compté : {EM.Depenses(racine / SORTIE / 'depenses.jsonl').total(PHASE):.4f} $. Prix du jour : {' ; '.join(B.prix_du_jour()) or 'ceux de la réserve, ou moins chers'}. Aucun appel.")
        return 0
    if a.action == "simuler":
        import referentiel_simulation_2027 as S
        with tempfile.TemporaryDirectory() as t:
            reseau, d = S.Reseau(panne=(7,)), Path(t)
            derouler(B.Banc(d, S.contexte(d, PHASE, PLAFOND, reseau)), fs)   # une panne : la relance reprend sans repayer
            x = derouler(B.Banc(d, S.contexte(d, PHASE, PLAFOND, reseau)), fs)
            n = derouler(B.Banc(d), fs)
            print(f"Simulation : complète {not x['incomplet']}, relue sans réseau à l'identique {n == x}, {reseau.n} envois, doubles {sum(v > 1 for v in reseau.envois.values())}, "
                  f"{EM.Depenses(d / 'depenses.jsonl').total(PHASE):.4f} $ inventés, {x['en_litige']} litiges. Les réponses sont inventées : aucune justesse n'a de sens ici.")
        return 0
    d = racine / SORTIE
    if a.action == "lancer":
        ctx = contexte(racine, a.max_cost)
        b = B.Banc(d, ctx)
        x = derouler(b, fs)
        print("Essai incomplet : relancer la même commande reprend sans repayer." if x["incomplet"] else f"Essai complet, {x['en_litige']} fiches envoyées à l'arbitre.")
        return B.rendre_compte(b, PHASE, a.max_cost)
    b = B.Banc(d)
    x = derouler(b, fs)
    if x["incomplet"] or b.manquants:
        raise SystemExit(f"Il manque {b.manquants} réponses : reprendre `lancer`. Aucune mesure partielle.")
    trio = bilan({f["uid"]: x["reponses"][f["id"]] for f in fs}, voulus)
    # la note actuelle date d'avant la v8 : seules les questions qu'elle a posees se comparent
    actuel = bilan({u: (m.get("annotation") or {}).get("reponses") for u, m in mesures.items() if (m.get("annotation") or {}).get("reponses")}, voulus)
    actuel["comptes"] = {k: x for k, x in actuel["comptes"].items() if k == "axes" or k.split(" | ")[-1] in NEUVES}
    BA.ecrire_json(d / "bilan.json", {"methode": E.METHODE, "systeme": SYSTEME, "illisibles": sum(r is None for r in x["reponses"].values()), "en_litige": x["en_litige"], "trio": trio, "note_actuelle": actuel})
    print(json.dumps({"trio": trio["comptes"], "note actuelle de la base": actuel["comptes"], "illisibles": sum(r is None for r in x["reponses"].values())}, ensure_ascii=False, indent=1))
    for e in trio["ecarts"]:
        print(f"- [{e['lot']}] {e['uid']} {e['titre']} | {e['question']} : attendu {e['attendu']}, obtenu {e['obtenu']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
