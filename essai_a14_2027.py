"""Essai A14 (spec q2 v8) : une aide recentree n'augmente ni ne reduit la depense (`eco_depense` « inchange », `cout`
« sans_impact_notable »). Les 27 fiches etalons (donnees/etalons_q2_a14_2027.json, relues a l'aveugle le 24 decembre)
sont lues par les deux lecteurs de production avec la redaction actuelle (v8, `Q2.QUESTIONS`) puis avec la redaction A14
(textes du fichier d'etalons), sur les deux questions seulement, sans condition de bloc. Rien n'est applique a la base :
cache `donnees/cache_essai_a14_2027.json`, rapport `runs/essai_a14_2027.md`. L'arbitre (celui de l'essai de la destination,
`essai_destination_2027.methode_arbitre`) tranche les desaccords des deux lecteurs, question par question.

    python essai_a14_2027.py --racine <dossier> [--max-cost X]     (plan sans --max-cost : aucun appel)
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
from commun_2027 import blind_names
from scoring_context_2027 import digest

METHODE = "essai-a14-1"
CLES = ("eco_depense", "cout")
VARIANTES = ("v8", "a14", "a14b", "a14c")
NOMS = {"v8": "v8", "a14": "A14", "a14b": "A14b", "a14c": "A14c"}
# A14b : la clause de `cout` ne depend plus de l'absence de montant (elle contredisait « sans montant cite, estime »).
# A14c : en plus, `eco_depense` compare le total avant et apres (enveloppe constante) et nomme ce qui fait quand meme bouger le total.
CLAUSE_A14C = {
    "inchange": "aide ou avantage redirigé vers d'autres bénéficiaires ou d'autres usages à enveloppe constante : le texte ne dit "
                "pas que le total baisse ou augmente",
    "augmente": "aide ciblée qui s'ajoute à l'existant, ou exonération retirée à certains",
    "reduit": "aide ou exonération réduite, plafonnée ou supprimée pour certains, avec une économie annoncée"}
CLAUSE_A14B = ("aide ou avantage recentré ou redirigé vers d'autres bénéficiaires à enveloppe constante : le texte ne dit ni "
               "qu'il économise ni qu'il dépense davantage")
ETALONS = Path(__file__).with_name("donnees") / "etalons_q2_a14_2027.json"
CONTROLE = Path(__file__).with_name("donnees") / "controle_q2_a14_2027.json"   # 14 fiches jamais vues, relues a l'aveugle
# Cout estime par fiche, variante et lecteur (un appel de deux questions) ; le cout reel du journal prime.
COUTS = {"ci/drex-max-v2": .0001, "ci/pplx-decider-v1.2": .00005}
COUT_INCONNU = .0005
COUT_ARBITRE = .0015   # borne prudente par fiche (journaux du 22 decembre) ; le cout reel du journal prime
TAILLE_LOT = 20


def charger(controle: bool = False) -> dict[str, Any]:
    """Etalons valides, ou fiches du controle (jamais vues) dont la relecture humaine tient lieu d'attendu."""
    etalons = json.loads(ETALONS.read_text(encoding="utf-8"))
    if not controle:
        return etalons
    c = json.loads(CONTROLE.read_text(encoding="utf-8"))
    humaines = c.get("reponses_humaines") or {}
    return {"questions": etalons["questions"], "etalons": {
        u: {"titre": titre, "attendu": {k: [v] for k, v in (humaines.get(u) or {}).get("reponses", {}).items()
                                        if k in CLES and not str(v).startswith("__")}} for u, titre in c["fiches"].items()}}


def questions_variante(variante: str, etalons: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Les deux questions (texte et options) de la redaction actuelle ou de la redaction A14."""
    if variante == "v8":
        return {k: {"question": Q2.QUESTIONS[k]["question"], "options": dict(Q2.QUESTIONS[k]["options"])} for k in CLES}
    qs = {k: {"question": etalons["questions"][k]["question"], "options": dict(etalons["questions"][k]["options"])}
          for k in CLES}
    if variante in ("a14b", "a14c"):
        o = qs["cout"]["options"]
        o["sans_impact_notable"] = o["sans_impact_notable"].split(" ; aide ou avantage")[0] + " ; " + CLAUSE_A14B
    if variante == "a14c":
        o = qs["eco_depense"]["options"]
        o["inchange"] = o["inchange"].split(" ; aide ou avantage")[0] + " ; " + CLAUSE_A14C["inchange"]
        o["augmente"] += " ; " + CLAUSE_A14C["augmente"]
        o["reduit"] += " ; " + CLAUSE_A14C["reduit"]
    return qs


def methode(variante: str, etalons: dict[str, Any]) -> types.SimpleNamespace:
    import essai_q2_2027 as E
    qs = questions_variante(variante, etalons)
    specs = {k: {"type": "score", "criteria": list(q["options"].values()),
                 "instructions": E.PREFIXE + q["question"] + (E.RAPPEL_SENS if k in Q2.QUESTIONS_SENS else "")}
             for k, q in qs.items()}

    def lire(reponse: dict[str, Any]) -> dict[str, Any]:
        brut = DX._answers(reponse)
        out = {}
        for k in CLES:
            val, conf = E._option(brut.get(k), k, qs[k])
            out[k] = {"value": val, "confidence": round(conf, 2)}
        return out

    return types.SimpleNamespace(
        requetes=lambda modele, it: [{"model": modele, "state": E.etat(it), "questions": specs}], lire=lire,
        ETAPE="essai_a14",
        cle=lambda modele, it: digest({"methode": METHODE, "variante": variante, "modele": modele, "item": it,
                                       "regles": E.REGLES, "questions": specs}))


def analyser(etalons: dict[str, Any], lectures: dict[str, dict[str, dict[str, dict[str, Any]]]]) -> dict[str, Any]:
    """lectures : variante -> uid -> lecteur -> {question: {value, confidence}}. Compte, par variante, lecteur et question,
    les reponses egales a l'etalon (`attendu`, liste de reponses admises) ; l'accord des lecteurs ; les fiches qui changent."""
    res: dict[str, Any] = {"justes": {}, "accord": {}, "changent": [], "changent_b": [], "changent_c": []}
    for v in VARIANTES:
        for uid, par_lecteur in lectures.get(v, {}).items():
            att = etalons["etalons"][uid]["attendu"]
            for lecteur, r in par_lecteur.items():
                for k in att:
                    c = res["justes"].setdefault((v, lecteur, k), [0, 0])
                    c[1] += 1
                    c[0] += r[k]["value"] in att[k]
            if len(par_lecteur) == 2:
                for k in att:
                    c = res["accord"].setdefault((v, k), [0, 0])
                    c[1] += 1
                    c[0] += len({r[k]["value"] for r in par_lecteur.values()}) == 1
    for cle, (va, vb) in (("changent", ("v8", "a14")), ("changent_b", ("a14", "a14b")), ("changent_c", ("a14b", "a14c"))):
        for uid in etalons["etalons"]:
            a, b = lectures.get(va, {}).get(uid, {}), lectures.get(vb, {}).get(uid, {})
            for lecteur in a.keys() & b.keys():
                for k in etalons["etalons"][uid]["attendu"]:
                    if a[lecteur][k]["value"] != b[lecteur][k]["value"]:
                        res[cle].append({"uid": uid, "lecteur": lecteur, "question": k, va: a[lecteur][k]["value"],
                                         vb: b[lecteur][k]["value"]})
    return res


def retenues(etalons: dict[str, Any], lectures: dict[str, Any], arbitres: dict[str, Any],
             fausses: list[tuple[str, str, str, str]] | None = None) -> dict[tuple[str, str], list[int]]:
    """Reponse retenue (accord des lecteurs ou, a defaut, arbitre) contre l'etalon : (variante, question) -> [justes, retenues,
    arbitrees, desaccords sans arbitrage]. `arbitres` : variante -> question -> uid -> valeur. `fausses` recoit
    (variante, question, uid, valeur retenue) des reponses retenues differentes de l'etalon."""
    out: dict[tuple[str, str], list[int]] = {}
    for v in VARIANTES:
        for uid, par_lecteur in lectures.get(v, {}).items():
            if len(par_lecteur) < 2:
                continue
            for k, attendu in etalons["etalons"][uid]["attendu"].items():
                valeurs = {r[k]["value"] for r in par_lecteur.values()}
                c = out.setdefault((v, k), [0, 0, 0, 0])
                if len(valeurs) == 1:
                    val = next(iter(valeurs))
                elif (val := arbitres.get(v, {}).get(k, {}).get(uid)) is None:
                    c[3] += 1
                    continue
                else:
                    c[2] += 1
                c[1] += 1
                c[0] += val in attendu
                if val not in attendu and fausses is not None:
                    fausses.append((v, k, uid, val))
    return out


def rapport(etalons: dict[str, Any], res: dict[str, Any], ret: dict[tuple[str, str], list[int]] | None = None,
            fausses: list[tuple[str, str, str, str]] | None = None) -> dict[str, Any] | str:
    md = ["# Essai A14 : une aide recentrée", "",
          "Étalons relus le 24 décembre, deux lecteurs de production, deux questions, redaction actuelle (v8) contre redaction A14. "
          "Rien n'est appliqué.", "", "## Réponses égales à l'étalon", "", "| Lecteur | Question | " + " | ".join(NOMS.values()) + " |", "|---|---|" + "---|" * len(VARIANTES)]
    for lecteur, k in sorted({(x[1], x[2]) for x in res["justes"]}):
        x = [res["justes"].get((v, lecteur, k), [0, 0]) for v in VARIANTES]
        md.append(f"| {lecteur} | {k} | " + " | ".join(f"{a[0]}/{a[1]}" for a in x) + " |")
    md += ["", "## Accord des deux lecteurs (sans arbitre)", "", "| Question | " + " | ".join(NOMS.values()) + " |", "|---|" + "---|" * len(VARIANTES)]
    for k in CLES:
        x = [res["accord"].get((v, k), [0, 0]) for v in VARIANTES]
        md.append(f"| {k} | " + " | ".join(f"{a[0]}/{a[1]}" for a in x) + " |")
    if ret:
        md += ["", "## Réponse retenue (accord des lecteurs, sinon arbitre) contre l'étalon", "",
               "| Question | " + " | ".join(NOMS.values()) + " |", "|---|" + "---|" * len(VARIANTES)]
        for k in CLES:
            x = [ret.get((v, k), [0, 0, 0, 0]) for v in VARIANTES]
            md.append(f"| {k} | " + " | ".join(f"{a[0]}/{a[1]} ({a[2]} arbitrées)" for a in x) + " |")
        if fausses:
            md += ["", "Réponses retenues différentes de l'étalon, rédaction A14c :", "", "| Fiche | Question | Retenu | Étalon |", "|---|---|---|---|"]
            md += [f"| {etalons['etalons'][u]['titre']} | {k} | {val} | {', '.join(etalons['etalons'][u]['attendu'][k])} |"
                   for v, k, u, val in fausses if v == VARIANTES[-1]]
    md += ["", f"## Lectures qui changent avec la rédaction A14 ({len(res['changent'])})", "",
           "| Fiche | Lecteur | Question | v8 | A14 | Étalon |", "|---|---|---|---|---|---|"]
    for x in res["changent"]:
        e = etalons["etalons"][x["uid"]]
        md.append(f"| {e['titre']} | {x['lecteur']} | {x['question']} | {x['v8']} | {x['a14']} | {', '.join(e['attendu'][x['question']])} |")
    md += ["", f"## Lectures qui changent entre A14 et A14b ({len(res['changent_b'])})", "",
           "| Fiche | Lecteur | Question | A14 | A14b | Étalon |", "|---|---|---|---|---|---|"]
    for x in res["changent_b"]:
        e = etalons["etalons"][x["uid"]]
        md.append(f"| {e['titre']} | {x['lecteur']} | {x['question']} | {x['a14']} | {x['a14b']} | {', '.join(e['attendu'][x['question']])} |")
    md += ["", f"## Lectures qui changent entre A14b et A14c ({len(res['changent_c'])})", "",
           "| Fiche | Lecteur | Question | A14b | A14c | Étalon |", "|---|---|---|---|---|---|"]
    for x in res["changent_c"]:
        e = etalons["etalons"][x["uid"]]
        md.append(f"| {e['titre']} | {x['lecteur']} | {x['question']} | {x['a14b']} | {x['a14c']} | {', '.join(e['attendu'][x['question']])} |")
    return "\n".join(md) + "\n"


def executer(racine: Path, max_cost: float = 0.0, appel=None, sortie: Path | None = None, controle: bool = False) -> dict[str, Any]:
    c = BO.chemins(types.SimpleNamespace(racine=str(racine)))
    ps.load_env_file(racine / ".env")   # avant l'import des lecteurs : leurs modeles viennent du .env
    import lecture_q2_2027 as L
    import essai_q2_2027 as E
    etalons = charger(controle)
    base, decisions = BO.charger_base(c), B.lire_json(c["decisions"], [])
    par = {m["uid"]: m for m in base["mesures"]}
    noms = blind_names(base.get("candidates") or [])
    lexique, masque = B.lire_json(c["lexique"], {}), CX.masqueur(noms)
    items = {u: L.item_lu(CX.item(par[u], noms, c["corpus"] / "texts", lexique, masque, A.reprises(par[u], decisions)))
             for u in etalons["etalons"] if u in par}
    fichier = (sortie or c["donnees"]) / "cache_essai_a14_2027.json"
    cache: dict[str, Any] = B.lire_json(fichier, {})
    ms = {v: methode(v, etalons) for v in VARIANTES}
    cout = lambda m: COUTS.get(m, COUT_INCONNU)   # noqa: E731
    a_lire = {(v, m): [it for it in items.values() if ms[v].cle(m, it) not in cache] for v in VARIANTES for m in L.LECTEURS}
    estimation = sum(len(x) * cout(m) for (v, m), x in a_lire.items())
    print(f"{len(items)} fiches etalons sur {len(etalons['etalons'])}.")
    for (v, m), x in a_lire.items():
        print(f"  {v} {m} : {len(items) - len(x)} en cache, {len(x)} a lire, {len(x) * cout(m):.4f} $ environ.")
    print(f"Estimation : {estimation:.4f} $ (plafond {max_cost} $).")

    def ecrire(tmp: dict[str, Any]) -> None:
        cache.update(tmp)
        B.ecrire_json(fichier, cache)

    from llm_logging_2027 import LLMJournal
    reste = max_cost
    if max_cost <= 0:
        print("Aucun appel (--max-cost pour lancer) ; rapport sur les lectures deja en cache.")
    else:
        for (v, m), x in a_lire.items():
            if not x or reste <= 0:
                continue
            cle_api = os.getenv(DX.variable_cle(m), "").strip() if appel is None else "essai"
            if not cle_api:
                raise SystemExit(f"{DX.variable_cle(m)} manque ; aucun appel pour {m}.")
            journal = None if appel else LLMJournal(secrets=(cle_api,))
            try:
                stats = DX.lire_direct(x, m, cle_api, journal, reste, ecrire, cout_estime=cout(m), methode=ms[v],
                                       appel=appel or E.appel_patient(E.PAUSE.get(m, 0.0)))
            finally:
                if journal is not None:
                    journal.close()
            if journal is not None:
                depense = CM.usage(journal.path).get("cout", 0.0)
                reste -= depense
                print(f"  {v} {m} : {stats}, cout reel {depense:.4f} $")
    import essai_destination_2027 as ED
    qs = {v: questions_variante(v, etalons) for v in VARIANTES}
    arb = {(v, k): ED.methode_arbitre(qs[v][k]) for v in VARIANTES for k in CLES}

    def desaccords() -> dict[tuple[str, str], list[dict[str, Any]]]:
        out: dict[tuple[str, str], list[dict[str, Any]]] = {}
        for v in VARIANTES:
            for u, it in items.items():
                keys = [ms[v].cle(m, it) for m in L.LECTEURS]
                if not all(k in cache for k in keys):
                    continue
                for k in CLES:
                    r1, r2 = (cache[x][k]["value"] for x in keys)
                    if r1 != r2:
                        out.setdefault((v, k), []).append(ED.item_arbitre(it, r1, r2))
        return out

    file = {vk: [it for it in lots if arb[vk].cle(L.ARBITRE, it, L.EFFORT_ARBITRE) not in cache]
            for vk, lots in desaccords().items()}
    a_arbitrer = sum(len(x) for x in file.values())
    print(f"Arbitre {L.ARBITRE} ({L.EFFORT_ARBITRE}) : {a_arbitrer} desaccords a trancher, {a_arbitrer * COUT_ARBITRE:.4f} $ au plus.")
    if max_cost > 0 and a_arbitrer and reste > 0:
        cle_api = os.getenv(DX.variable_cle(L.ARBITRE), "").strip() if appel is None else "essai"
        if not cle_api:
            raise SystemExit(f"{DX.variable_cle(L.ARBITRE)} manque ; aucun arbitrage.")
        journal = None if appel else LLMJournal(secrets=(cle_api,))
        try:
            for vk, lots in file.items():
                if not lots or reste <= 0:
                    continue
                CX.relire_direct([lots[i:i + TAILLE_LOT] for i in range(0, len(lots), TAILLE_LOT)], L.ARBITRE, L.EFFORT_ARBITRE,
                                 cle_api, journal, cache, reste,
                                 ecrire=lambda _: ecrire({}), appel=appel, cout_estime=COUT_ARBITRE, methode=arb[vk])
        finally:
            if journal is not None:
                journal.close()
        if journal is not None:
            print(f"  arbitre : cout reel {CM.usage(journal.path).get('cout', 0.0):.4f} $")
    uid_de = {it["id"]: u for u, it in items.items()}
    arbitres: dict[str, Any] = {}
    for (v, k), lots in desaccords().items():
        for it in lots:
            if (jugement := cache.get(arb[(v, k)].cle(L.ARBITRE, it, L.EFFORT_ARBITRE))):
                arbitres.setdefault(v, {}).setdefault(k, {})[uid_de[it["id"]]] = jugement["value"]
    noms_courts = {m: m.split("/")[-1] for m in L.LECTEURS}
    lectures = {v: {u: {noms_courts[m]: cache[k] for m in L.LECTEURS if (k := ms[v].cle(m, it)) in cache}
                    for u, it in items.items()} for v in VARIANTES}
    lectures = {v: {u: x for u, x in d.items() if x} for v, d in lectures.items()}
    res = analyser(etalons, lectures)
    dossier = sortie or c["runs"]
    dossier.mkdir(parents=True, exist_ok=True)
    if res["justes"]:
        fausses: list[tuple[str, str, str, str]] = []
        ret = retenues(etalons, lectures, arbitres, fausses)
        (dossier / ("essai_a14_controle_2027.md" if controle else "essai_a14_2027.md")).write_text(rapport(etalons, res, ret, fausses), encoding="utf-8")
        print(f"Rapport : {dossier / ('essai_a14_controle_2027.md' if controle else 'essai_a14_2027.md')}")
    return {"fiches": len(items), "estimation": estimation, "res": res}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--racine", default=".")
    p.add_argument("--max-cost", type=float, default=0.0, help="plafond total de ce run ; 0 = plan, aucun appel")
    p.add_argument("--controle", action="store_true", help="les 14 fiches du controle (relecture humaine) au lieu des 27 etalons")
    args = p.parse_args()
    executer(Path(args.racine), args.max_cost, controle=args.controle)
    return 0


if __name__ == "__main__":
    sys.exit(main())
