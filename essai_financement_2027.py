"""Essai de la rédaction A13 de la question `financement` (spec q2 v8, retenue le 2026-12-20, pas dans le questionnaire).

Les deux lecteurs de production (modèles de décision) lisent la seule question `financement`, rédigée comme dans
`donnees/etalons_q2_a13_2027.json`, sur les 30 étalons relus à l'aveugle par l'utilisateur. Le rapport compte les
réponses retrouvées par chaque lecteur, par la réponse publiée (ancienne rédaction) et par le premier lecteur seul
(c'est lui que la production retient : le financement n'est pas arbitré). Rien n'est appliqué à la base : lectures dans
donnees/cache_essai_financement_2027.json, rapport dans runs/essai_financement_2027.md.

    python essai_financement_2027.py --racine <dossier> [--precision] [--max-cost X]     (plan sans --max-cost)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import types
from collections import Counter
from pathlib import Path
from typing import Any

import annotation_2027 as A
import base_2027 as B
import boussole_2027 as BO
import comparer_modeles_2027 as CM
import contexte_2027 as CX
import decisions_2027 as DX
import pipeline_scoring_2027 as ps
import questionnaire_q2_2027 as Q2
from commun_2027 import blind_names, masquer_alias
from scoring_context_2027 import digest

METHODE = "essai-financement-1"
K = "financement"
FICHIER = Path(__file__).with_name("donnees") / "etalons_q2_a13_2027.json"
# Bornes prudentes par appel d'une question (journaux du 20 décembre : 0,000015 à 0,00007 $ chez cheaperinference).
COUTS = {"ci/drex-max-v2": .0001, "ci/pplx-decider-v1.2": .00005, "nace-ai/drex-max": .00015, "perplexity/pplx-decider-v1.2": .00006}
COUT_INCONNU = .002
PRECISION = " Un montant ou un coût n'est pas un financement : il faut une recette, une économie, un redéploiement ou un emprunt."   # variante testée le 2026-12-20


def charger() -> tuple[dict[str, Any], dict[str, Any]]:
    f = json.loads(FICHIER.read_text(encoding="utf-8"))
    q = f["questions"][K]
    return {**q, "options": dict(q["options"])}, f["etalons"]   # clés d'options -> texte, comme `Q2.QUESTIONS`


def methode_lecteur(q: dict[str, Any]) -> types.SimpleNamespace:
    import essai_q2_2027 as E
    qs = {K: {"type": "choice", "instructions": E.PREFIXE + q["question"], "criteria": dict(q["options"])}}

    def lire(reponse: dict[str, Any]) -> dict[str, Any]:
        val, conf = E._option(DX._answers(reponse).get(K), K, q)
        return {"value": val, "confidence": round(conf, 2)}

    return types.SimpleNamespace(
        requetes=lambda modele, it: [{"model": modele, "state": E.etat(it), "questions": qs}], lire=lire,
        ETAPE="essai_financement",
        cle=lambda modele, it: digest({"methode": METHODE, "modele": modele, "item": it, "regles": E.REGLES, "questions": qs}))


def publiees(base: dict[str, Any], decisions: list[Any], uids: list[str]) -> dict[str, str]:
    """Réponse publiée (ancienne rédaction) : « rien n'est dit » si le coût n'est pas posé, comme sur le site."""
    par = B.decisions_par_mesure(decisions)
    out = {}
    for m in base["mesures"]:
        if m["uid"] in uids:
            a = m.get("annotation") or {}
            r = {**(a.get("reponses") or {}), **B.vue(m, par.get(m["uid"], []))[1]["corrections"]}
            out[m["uid"]] = r.get(K) or "(non posée)"
    return out


def rapport(etalons: dict[str, Any], lectures: dict[str, dict[str, str]], publie: dict[str, str]) -> str:
    uids = list(etalons)
    noms = sorted({n for v in lectures.values() for n in v})
    md = ["# Essai A13 : rédaction de la question `financement`", "",
          f"{len(uids)} étalons relus à l'aveugle par l'utilisateur. Rien n'est appliqué à la base.", "",
          "| Lecture | Réponses retrouvées |", "|---|---|"]
    juste = lambda u, v: v in etalons[u]["attendu"]   # noqa: E731
    for n in noms:
        lus = [u for u in uids if n in lectures.get(u, {})]
        md.append(f"| {n} (nouvelle rédaction) | {sum(juste(u, lectures[u][n]) for u in lus)}/{len(lus)} |")
    md.append(f"| réponse publiée (ancienne rédaction) | {sum(juste(u, publie.get(u)) for u in uids)}/{len(uids)} |")
    deux = [u for u in uids if len(lectures.get(u, {})) == len(noms) == 2]
    if deux:
        md += ["", f"Les deux lecteurs d'accord : {sum(len(set(lectures[u].values())) == 1 for u in deux)}/{len(deux)}."]
    ecarts = [u for u in uids if any(not juste(u, v) for v in lectures.get(u, {}).values())]
    if ecarts:
        md += ["", "| Étalon | Attendu | " + " | ".join(noms) + " | Publiée |", "|---|---|" + "---|" * (len(noms) + 1)]
        for u in ecarts:
            md.append(f"| {etalons[u]['titre'][:60]} | {'/'.join(etalons[u]['attendu'])} | "
                      + " | ".join(lectures[u].get(n, "") for n in noms) + f" | {publie.get(u)} |")
    return "\n".join(md) + "\n"


def executer(racine: Path, max_cost: float = 0.0, appel=None, sortie: Path | None = None, variante: bool = False) -> dict[str, Any]:
    c = BO.chemins(types.SimpleNamespace(racine=str(racine)))
    ps.load_env_file(racine / ".env")   # avant l'import des lecteurs : leurs modèles viennent du .env
    import lecture_q2_2027 as L
    q, etalons = charger()
    if variante:
        q = {**q, "question": q["question"] + PRECISION}
    base, decisions = BO.charger_base(c), B.lire_json(c["decisions"], [])
    par_uid = {m["uid"]: m for m in base["mesures"]}
    noms = blind_names(base.get("candidates") or [])
    lexique, masque = B.lire_json(c["lexique"], {}), CX.masqueur(noms)
    items = {u: masquer_alias(CX.item(par_uid[u], noms, c["corpus"] / "texts", lexique, masque, A.reprises(par_uid[u], decisions)))
             for u in etalons if u in par_uid}
    donnees = (sortie or c["donnees"]) / ("cache_essai_financement_variante_2027.json" if variante else "cache_essai_financement_2027.json")
    cache: dict[str, Any] = B.lire_json(donnees, {})
    lecteur = methode_lecteur(q)
    cout = lambda m: COUTS.get(m, COUT_INCONNU)   # noqa: E731
    a_lire = {m: [it for it in items.values() if lecteur.cle(m, it) not in cache] for m in L.LECTEURS}
    estimation = sum(len(v) * cout(m) for m, v in a_lire.items())
    print(f"{len(items)} étalons.")
    for m, v in a_lire.items():
        print(f"  {m} : {len(items) - len(v)} en cache, {len(v)} à lire, {len(v) * cout(m):.4f} $ au plus.")
    print(f"Estimation prudente : {estimation:.4f} $ (plafond {max_cost} $).")

    def ecrire(tmp: dict[str, Any]) -> None:
        cache.update(tmp)
        B.ecrire_json(donnees, cache)

    if max_cost <= 0:
        print("Aucun appel (--max-cost pour lancer) ; rapport sur les lectures déjà en cache.")
    else:
        from llm_logging_2027 import LLMJournal
        import essai_q2_2027 as E
        reste = max_cost
        for m, v in a_lire.items():
            if not v or reste <= 0:
                continue
            cle_api = os.getenv(DX.variable_cle(m), "").strip() if appel is None else "essai"
            if not cle_api:
                raise SystemExit(f"{DX.variable_cle(m)} manque ; aucun appel pour {m}.")
            journal = None if appel else LLMJournal(secrets=(cle_api,))
            try:
                stats = DX.lire_direct(v, m, cle_api, journal, reste, ecrire, cout_estime=cout(m), methode=lecteur,
                                       appel=appel or E.appel_patient(E.PAUSE.get(m, 0.0)))
            finally:
                if journal is not None:
                    journal.close()
            if journal is not None:
                depense = CM.usage(journal.path).get("cout", 0.0)
                reste -= depense
                print(f"  {m} : {stats}, coût réel {depense:.5f} $")
    courts = {m: m.split("/")[-1] for m in L.LECTEURS}
    lectures = {u: {courts[m]: cache[k]["value"] for m in L.LECTEURS if (k := lecteur.cle(m, it)) in cache} for u, it in items.items()}
    lectures = {u: v for u, v in lectures.items() if v}
    texte = rapport({u: e for u, e in etalons.items() if u in items}, lectures, publiees(base, decisions, list(items)))
    dossier = sortie or c["runs"]
    dossier.mkdir(parents=True, exist_ok=True)
    if lectures:
        fichier = dossier / ("essai_financement_variante_2027.md" if variante else "essai_financement_2027.md")
        fichier.write_text(texte, encoding="utf-8")
        print(f"Rapport : {fichier}")
    return {"etalons": len(items), "lectures": len(lectures), "estimation": estimation}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--racine", default=".")
    p.add_argument("--max-cost", type=float, default=0.0, help="plafond total de ce run ; 0 = plan, aucun appel")
    p.add_argument("--precision", action="store_true", help="variante : « un montant ou un coût n'est pas un financement »")
    args = p.parse_args()
    executer(Path(args.racine), args.max_cost, variante=args.precision)
    return 0


if __name__ == "__main__":
    sys.exit(main())
