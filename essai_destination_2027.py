"""Essai de la question A12 « destination de l'argent » (spec q2 v8, proposee, pas dans le questionnaire).

Lecture ciblee : les deux lecteurs (modeles de decision) lisent la seule question `eco_destination` sur les mesures
actives dont le budget public augmente ou reduit, l'arbitre tranche leurs desaccords. Rien n'est applique a la base :
lectures dans donnees/cache_essai_destination_2027.json, rapport dans runs/essai_destination_2027.md. Le rapport compare
les positions economiques actuelles a deux regles : A (spec : la depense vers les entreprises ou le regalien ne compte
pas) et B (variante : la depense vers les entreprises compte en sens inverse).

    python essai_destination_2027.py --racine <dossier> [--etalons] [--max-cost X]     (plan sans --max-cost)
"""
from __future__ import annotations

from texte_lecture_2027 import lecture
import argparse
import json
import os
import sys
import types
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import annotation_2027 as A
import base_2027 as B
import boussole_2027 as BO
import comparer_modeles_2027 as CM
import contexte_2027 as CX
import decisions_2027 as DX
import pipeline_scoring_2027 as ps
import programme_corpus_2027 as pc
import questionnaire_q2_2027 as Q2
from commun_2027 import blind_names, masquer_alias
from scoring_context_2027 import digest, number

METHODE = "essai-destination-1"
K = "eco_destination"
ENTREPRISES, REGALIEN = "entreprises_filieres", "regalien"
QUESTION = Path(__file__).with_name("donnees") / "etalons_q2_a12_2027.json"   # question en brouillon et ses etalons
# Bornes prudentes par mesure, au-dessus de ce que les journaux montrent. Un modele inconnu prend la borne la plus haute ; le cout reel du journal prime pendant le run.
COUTS = {"nace-ai/drex-max": .00015, "perplexity/pplx-decider-v1.2": .00006, "openai/gpt-6.1-terra": .0015,
         # cheaperinference : 0,000015 a 0,00007 $ factures par appel de 3 a 14 questions (journaux du 20 decembre)
         "ci/drex-max-v2": .0001, "ci/pplx-decider-v1.2": .00005}
COUT_INCONNU = .002
PART_DESACCORD = .15   # pour le plan, avant que les lectures existent
TAILLE_LOT = 20        # arbitre : mesures par requete
CONSIGNE = (
    "Tu tranches à l'aveugle : ne cherche pas à deviner le candidat. Pour chaque mesure, réponds à `question` en "
    "choisissant une clé de `options`, d'après `title`, `description`, `quote` et `passage` (contexte). `A` et `B` sont "
    "les réponses de deux lecteurs, qui diffèrent : choisis l'une d'elles ou une autre option. Réponds uniquement par "
    "l'objet JSON {\"reviews\": [{\"id\": \"...\", \"value\": \"...\", \"confidence\": 0.0}]}, une entrée par identifiant.")


def question() -> dict[str, Any]:
    return json.loads(QUESTION.read_text(encoding="utf-8"))["questions"][K]


# --- Lecteurs ----------------------------------------------------------------------------------------------------------

def methode_lecteur(q: dict[str, Any]) -> types.SimpleNamespace:
    import essai_q2_2027 as E
    qs = {K: {"type": "choice", "instructions": E.PREFIXE + q["question"], "criteria": dict(q["options"])}}

    def lire(reponse: dict[str, Any]) -> dict[str, Any]:
        val, conf = E._option(DX._answers(reponse).get(K), K, q)
        return {"value": val, "confidence": round(conf, 2)}

    return types.SimpleNamespace(
        requetes=lambda modele, it: [{"model": modele, "state": E.etat(it), "questions": qs}], lire=lire,
        ETAPE="essai_destination",
        cle=lambda modele, it: digest({"methode": METHODE, "modele": modele, "item": it, "regles": E.REGLES, "questions": qs}))


# --- Arbitre -----------------------------------------------------------------------------------------------------------

def methode_arbitre(q: dict[str, Any]) -> types.SimpleNamespace:
    options = list(q["options"])

    def requete(modele: str, lot: list[dict[str, Any]], effort: str) -> dict[str, Any]:
        entree = {"type": "object", "additionalProperties": False, "required": ["id", "value", "confidence"],
                  "properties": {"id": {"type": "string"}, "value": {"type": "string", "enum": options},
                                 "confidence": {"type": "number"}}}
        schema = {"type": "object", "additionalProperties": False, "required": ["reviews"],
                  "properties": {"reviews": {"type": "array", "items": entree}}}
        return {"model": modele, "max_tokens": 8000, "reasoning": {"effort": effort},
                "response_format": {"type": "json_schema", "json_schema": {"name": "destination", "strict": True, "schema": schema}},
                "messages": [{"role": "user", "content": CONSIGNE + "\n" + json.dumps(
                    {"question": q["question"], "options": q["options"], "mesures": lecture(lot)}, ensure_ascii=False)}]}

    def lire(reponse: dict[str, Any], lot: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        choix = (reponse.get("choices") or [{}])[0]
        if choix.get("finish_reason") != "stop":
            raise ValueError("Reponse interrompue.")
        recus = pc.parse_json_object((choix.get("message") or {}).get("content"), "Destination").get("reviews") or []
        attendus = {x["id"] for x in lot}
        out = {x["id"]: {"value": x["value"], "confidence": float(x["confidence"])} for x in recus
               if isinstance(x, dict) and x.get("id") in attendus and x.get("value") in options
               and number(x.get("confidence")) and 0 <= x["confidence"] <= 1}
        if not out:
            raise ValueError("Aucun arbitrage valide.")
        return out

    return types.SimpleNamespace(
        requete=requete, lire=lire, ETAPE="essai_destination_arbitre",
        cle=lambda modele, it, effort: digest({"methode": METHODE, "modele": modele, "effort": effort, "item": it,
                                               "question": q, "consigne": CONSIGNE}))


def item_arbitre(it: dict[str, Any], r1: str, r2: str) -> dict[str, Any]:
    """Les deux reponses anonymes, dans un ordre tire par mesure."""
    import arbitrage_q2_2027 as ARB
    a, b = (r2, r1) if ARB._echange(it["id"]) else (r1, r2)
    return {**it, "A": a, "B": b}


# --- Regles et positions -----------------------------------------------------------------------------------------------

def regle(r: dict[str, Any], destination: str | None, inverser: bool = False) -> dict[str, Any]:
    """Reponses d'une mesure sous la regle A (defaut) ou B (`inverser`). Une destination non lue ne change rien."""
    if destination == ENTREPRISES and inverser:
        return {**r, "eco_depense": {"augmente": "reduit", "reduit": "augmente"}.get(r.get("eco_depense"), r.get("eco_depense"))}
    if destination in (ENTREPRISES, REGALIEN):
        return {**r, "eco_depense": "inchange"}   # meme effet qu'une contribution nulle
    return r


def positions(mesures: list[dict[str, Any]], reponses: dict[str, dict[str, Any]], finales: dict[str, str]) -> dict[str, Any]:
    """Par candidat : moyenne de la note economique ponderee par l'importance (approximation de la carte, qui moyenne
    d'abord par theme), sous la regle actuelle, A et B."""
    somme: dict[str, dict[str, list[float]]] = defaultdict(lambda: {v: [0.0, 0.0, 0] for v in ("actuel", "A", "B")})
    for m in mesures:
        r = reponses.get(m["uid"])
        if not r:
            continue
        poids = (m.get("calculs") or {}).get("importance") or 50
        d = finales.get(m["uid"])
        for nom, rr in (("actuel", r), ("A", regle(r, d)), ("B", regle(r, d, inverser=True))):
            note = Q2.calculer(rr)[0].get("eco")
            if note is not None:
                x = somme[m["candidate_id"]][nom]
                x[0] += poids * note
                x[1] += poids
                x[2] += 1
    return {c: {v: (round(s / p, 1) if p else None, n) for v, (s, p, n) in d.items()} for c, d in somme.items()}


def rapport(q: dict[str, Any], mesures, reponses, lectures, arbitres, finales, etalons, noms_candidats, population: int) -> str:
    md = ["# Essai A12 : destination de l'argent", "",
          f"{len(finales)} mesures avec une réponse sur {population} concernées. Rien n'est appliqué à la base.", ""]
    deux = [u for u in lectures if len(lectures[u]) == 2]
    accord = sum(len(set(lectures[u].values())) == 1 for u in deux)
    if deux:
        md += [f"Lecteurs d'accord : {accord} sur {len(deux)} ({round(100 * accord / len(deux))} %). "
               f"Arbitrées : {len(arbitres)}.", ""]
    if finales:
        md += ["| Destination | Mesures |", "|---|---|"]
        md += [f"| {k} | {n} |" for k, n in Counter(finales.values()).most_common()] + [""]
    lus = [u for u in etalons if u in lectures or u in finales]
    if lus:
        justes: Counter = Counter()
        lues: Counter = Counter()
        for u in lus:
            for nom, v in [*lectures.get(u, {}).items(), *([("retenue", finales[u])] if u in finales else [])]:
                lues[nom] += 1
                justes[nom] += v in etalons[u]["attendu"][K]
        md += ["## Étalons", "", "| Lecture | Justes |", "|---|---|"]
        md += [f"| {n} | {justes[n]}/{lues[n]} |" for n in lues] + [""]
        ecarts = [f"| {etalons[u]['titre']} | {', '.join(etalons[u]['attendu'][K])} | {finales[u]} |"
                  for u in lus if u in finales and finales[u] not in etalons[u]["attendu"][K]]
        if ecarts:
            md += ["| Mesure manquée | Attendu | Retenu |", "|---|---|---|", *ecarts, ""]
    if len(finales) > len(etalons):
        md += ["## Position économique (-100 gauche, +100 droite)", "",
               "Moyenne pondérée par l'importance, approximation de la carte. A : entreprises et régalien ne comptent pas par "
               "la dépense. B : la dépense pour les entreprises compte en sens inverse."
               + ("" if len(finales) >= population else " **Lecture partielle** : les mesures non lues gardent la règle actuelle."),
               "", "| Candidat | Actuel | A | B | Mesures notées (actuel, A, B) |", "|---|---|---|---|---|"]
        pos = positions(mesures, reponses, finales)
        for c, v in sorted(pos.items(), key=lambda x: x[1]["actuel"][0] if x[1]["actuel"][0] is not None else 0):
            if v["actuel"][1] >= 10:
                md.append(f"| {noms_candidats.get(c, c)} | " + " | ".join(str(v[k][0]) for k in ("actuel", "A", "B"))
                          + f" | {v['actuel'][1]}, {v['A'][1]}, {v['B'][1]} |")
        md.append("")
    return "\n".join(md) + "\n"


# --- Run ---------------------------------------------------------------------------------------------------------------

def executer(racine: Path, max_cost: float = 0.0, etalons_seuls: bool = False, appel=None,
             sortie: Path | None = None) -> dict[str, Any]:
    """`appel` : API simulee (tests, aucun journal) ; `sortie` : dossier du cache et du rapport au lieu de la racine."""
    c = BO.chemins(types.SimpleNamespace(racine=str(racine)))
    ps.load_env_file(racine / ".env")   # avant l'import des lecteurs : leurs modeles viennent du .env
    import lecture_q2_2027 as L
    q = question()
    base, decisions = BO.charger_base(c), B.lire_json(c["decisions"], [])
    par = B.decisions_par_mesure(decisions)
    reponses = {}
    for m in base["mesures"]:
        a = m.get("annotation") or {}
        if m.get("statut") != "active" or a.get("version") != Q2.VERSION:
            continue
        r = {**a["reponses"], **B.vue(m, par.get(m["uid"], []))[1]["corrections"]}
        if r.get("degre"):
            reponses[m["uid"]] = r
    population = [u for u, r in reponses.items() if r.get("eco_depense") in ("augmente", "reduit")]
    etalons = json.loads(QUESTION.read_text(encoding="utf-8"))["etalons"]
    uids = [u for u in (etalons if etalons_seuls else [*etalons, *[u for u in population if u not in etalons]])]
    par_uid = {m["uid"]: m for m in base["mesures"]}
    noms = blind_names(base.get("candidates") or [])
    lexique, masque = B.lire_json(c["lexique"], {}), CX.masqueur(noms)
    items = {u: masquer_alias(CX.item(par_uid[u], noms, c["corpus"] / "texts", lexique, masque, A.reprises(par_uid[u], decisions)))
             for u in uids if u in par_uid}
    donnees = (sortie or c["donnees"]) / "cache_essai_destination_2027.json"
    cache: dict[str, Any] = B.lire_json(donnees, {})
    lecteur, arbitre = methode_lecteur(q), methode_arbitre(q)

    def etat():
        lectures = {u: {m: cache[k]["value"] for m in L.LECTEURS if (k := lecteur.cle(m, it)) in cache}
                    for u, it in items.items()}
        lectures = {u: v for u, v in lectures.items() if v}
        finales, litiges = {}, {}
        for u, v in lectures.items():
            if len(v) < 2:
                continue
            r1, r2 = (v[m] for m in L.LECTEURS)
            if r1 == r2:
                finales[u] = r1
                continue
            litiges[u] = item_arbitre(items[u], r1, r2)
            k = arbitre.cle(L.ARBITRE, litiges[u], L.EFFORT_ARBITRE)
            if k in cache:
                finales[u] = cache[k]["value"]
        return lectures, finales, litiges

    cout = lambda m: COUTS.get(m, COUT_INCONNU)   # noqa: E731
    lectures, finales, litiges = etat()
    a_lire = {m: [it for it in items.values() if lecteur.cle(m, it) not in cache] for m in L.LECTEURS}
    file = [it for u, it in litiges.items() if u not in finales]
    inconnues = sum(len(lectures.get(u, {})) < 2 for u in items)
    arbitrage = len(file) + round(PART_DESACCORD * inconnues)
    estimation = sum(len(v) * cout(m) for m, v in a_lire.items()) + arbitrage * cout(L.ARBITRE)
    print(f"{len(items)} mesures ({'etalons seuls' if etalons_seuls else f'{len(population)} concernees, etalons compris'}).")
    for m, v in a_lire.items():
        print(f"  {m} : {len(items) - len(v)} en cache, {len(v)} a lire, {len(v) * cout(m):.2f} $ au plus.")
    print(f"  arbitre {L.ARBITRE} ({L.EFFORT_ARBITRE}) : environ {arbitrage} desaccords, {arbitrage * cout(L.ARBITRE):.2f} $ au plus.")
    print(f"Estimation prudente : {estimation:.2f} $ (plafond {max_cost} $).")

    def ecrire(tmp: dict[str, Any]) -> None:
        cache.update(tmp)
        B.ecrire_json(donnees, cache)

    if max_cost <= 0:
        print("Aucun appel (--max-cost pour lancer) ; rapport sur les lectures deja en cache.")
    else:
        from llm_logging_2027 import LLMJournal
        reste = max_cost

        def lancer(modele: str, travail) -> None:
            nonlocal reste
            cle_api = os.getenv(DX.variable_cle(modele), "").strip() if appel is None else "essai"
            if not cle_api:
                raise SystemExit(f"{DX.variable_cle(modele)} manque ; aucun appel pour {modele}.")
            journal = None if appel else LLMJournal(secrets=(cle_api,))
            try:
                stats = travail(cle_api, journal)
            finally:
                if journal is not None:
                    journal.close()
            if journal is not None:
                depense = CM.usage(journal.path).get("cout", 0.0)
                reste -= depense
                print(f"  {modele} : {stats}, cout reel {depense:.4f} $")

        for m, v in a_lire.items():
            if v and reste > 0:
                lancer(m, lambda cle_api, journal, m=m, v=v: DX.lire_direct(
                    v, m, cle_api, journal, reste, ecrire, cout_estime=cout(m), methode=lecteur,
                    appel=appel or E_appel(m)))
        lectures, finales, litiges = etat()
        file = [it for u, it in litiges.items() if u not in finales]
        if file and reste > 0:
            lots = [file[i:i + TAILLE_LOT] for i in range(0, len(file), TAILLE_LOT)]
            lancer(L.ARBITRE, lambda cle_api, journal: CX.relire_direct(
                lots, L.ARBITRE, L.EFFORT_ARBITRE, cle_api, journal, cache, reste, ecrire=lambda _: ecrire({}),
                appel=appel, cout_estime=cout(L.ARBITRE), methode=arbitre))
        lectures, finales, litiges = etat()

    noms_courts = {m: m.split("/")[-1] for m in L.LECTEURS}
    texte = rapport(q, base["mesures"], reponses, {u: {noms_courts[m]: v for m, v in x.items()} for u, x in lectures.items()},
                    {u for u in litiges if u in finales}, finales, {u: e for u, e in etalons.items() if u in items},
                    {x["id"]: x.get("name", x["id"]) for x in base.get("candidates") or []}, len(population))
    dossier = sortie or c["runs"]
    dossier.mkdir(parents=True, exist_ok=True)
    fichier = dossier / ("essai_destination_etalons_2027.md" if etalons_seuls else "essai_destination_2027.md")
    if finales:
        fichier.write_text(texte, encoding="utf-8")
        print(f"Rapport : {fichier}")
    return {"mesures": len(items), "concernees": len(population), "reponses": len(finales), "estimation": estimation}


def E_appel(modele: str):
    """Appel qui respecte le debit du fournisseur et reessaie apres un HTTP 429."""
    import essai_q2_2027 as E
    return E.appel_patient(E.PAUSE.get(modele, 0.0))


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--racine", default=".")
    p.add_argument("--etalons", action="store_true", help="ne lire que les etalons de la question")
    p.add_argument("--max-cost", type=float, default=0.0, help="plafond total de ce run ; 0 = plan, aucun appel")
    args = p.parse_args()
    executer(Path(args.racine), args.max_cost, args.etalons)
    return 0


if __name__ == "__main__":
    sys.exit(main())
