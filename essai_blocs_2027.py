"""Essai : l'ouverture des blocs (la condition oui/non decidee avant les questions du bloc) contre la relecture humaine,
et ce que changerait une regle plus souple. Rien n'est applique a la base.

Les 120 fiches du tirage au hasard sont relues par les deux lecteurs de production (memes questions v8, memes lots), dans
un cache a part (`donnees/cache_essai_blocs_2027.json`). Les reponses brutes gardent les probabilites des questions des
blocs fermes : on peut donc rejouer la condition. Trois regles, comparees au sens que l'humain a donne (economie et
ecologie, seuls axes a sens unique ou presque) :
- `gate` : la condition ferme le bloc (production) ;
- `mixte` : le bloc s'ouvre si la condition est remplie, ou si la reponse est non neutre avec une confiance d'au moins 0,8 ;
- `libre` : la condition est ignoree.

Sans `--max-cost`, plan seulement : aucun appel."""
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
import relecture_q2_2027 as RQ
from commun_2027 import blind_names

SEUIL = .5            # condition remplie
CONFIANCE = .8        # reponse non neutre d'un bloc ferme, retenue par la regle mixte
AXES = {"eco": ("eco_depense", "eco_marche", "eco_transfert"), "ecolo": ("env_sens",)}
BLOC = {"eco": "a_eco", "ecolo": "a_ecolo"}
REGLES = ("gate", "mixte", "libre")
# Cout estime par mesure et par lecteur (trois appels chez cheaperinference, journaux du 20 decembre) ; le cout reel prime.
COUTS = {"ci/drex-max-v2": .0004, "ci/pplx-decider-v1.2": .00015}
COUT_INCONNU = .0015


def sens_axe(axe: str, rep: dict[str, str | None]) -> int | None:
    """Signe (-1, 0, +1) de l'axe d'apres ses reponses ; None si une reponse manque (comme la production)."""
    qs = AXES[axe]
    if not all(rep.get(q) for q in qs):
        return None
    s = sum((Q2.POIDS_ECO[q] if axe == "eco" else 1) * Q2.sens(q, rep[q]) for q in qs)
    return 0 if abs(s) < 1e-9 else (1 if s > 0 else -1)


def condition(lecture: dict[str, Any], q: str) -> float:
    return max((lecture["conditions"].get(c, 0.0) for c in Q2.conditions_de(Q2.QUESTIONS[q])), default=1.0)


def reponse_brute(lecture: dict[str, Any], q: str) -> tuple[str, float] | None:
    try:
        return DX_option(lecture["brut"].get(q), q)
    except (ValueError, KeyError, TypeError):
        return None


def DX_option(ans: Any, q: str) -> tuple[str, float]:
    import essai_q2_2027 as E
    return E._option(ans, q, Q2.QUESTIONS[q])


def signe_lecture(axe: str, lecture: dict[str, Any], regle: str) -> int | None:
    """Signe de l'axe d'apres une lecture et une regle d'ouverture des blocs."""
    rep: dict[str, str | None] = {}
    fort = False
    for q in AXES[axe]:
        o = reponse_brute(lecture, q)
        ouvert = condition(lecture, q) >= SEUIL
        if o is None:
            continue
        valeur, conf = o
        non_neutre = Q2.sens(q, valeur) != 0
        if regle == "libre" or ouvert:
            rep[q] = valeur
        elif regle == "mixte" and non_neutre and conf >= CONFIANCE:
            rep[q] = valeur
            fort = True
    if regle == "mixte":   # un bloc ferme ne garde que ses reponses fortes : les autres valent le niveau du milieu
        if not any(condition(lecture, q) >= SEUIL for q in AXES[axe]) and not fort:
            return None
        for q in AXES[axe]:
            rep.setdefault(q, list(Q2.QUESTIONS[q]["options"])[len(Q2.QUESTIONS[q]["options"]) // 2])
    return sens_axe(axe, rep)


def signe_humain(axe: str, humain: dict[str, Any]) -> int | None:
    if BLOC[axe] not in (humain.get("blocs") or []):
        return None
    rep = {q: (humain.get(q) if humain.get(q) not in (None, "__sans_objet__", "__ne_sait_pas__") else None) for q in AXES[axe]}
    return sens_axe(axe, rep)


def analyser(humains: dict[str, dict[str, Any]], lectures: dict[str, dict[str, dict[str, Any]]]) -> dict[str, Any]:
    """humains : uid -> reponses humaines ; lectures : uid -> lecteur -> lecture. Mesures lues par les deux lecteurs."""
    uids = [u for u in humains if len(lectures.get(u) or {}) >= 2]
    # seuls les blocs que l'humain peut cocher (a_dispositif, a_particuliers et a_professionnels sont des questions a part)
    ouverture: dict[str, Counter] = {b: Counter() for b in sorted({b for h in humains.values() for b in (h.get('blocs') or [])})}
    for u in uids:
        ls = list(lectures[u].values())
        for b in ouverture:
            p = sum(l["conditions"].get(b, 0.0) for l in ls) / len(ls)
            ouverture[b][(b in (humains[u].get("blocs") or []), p >= SEUIL)] += 1
    axes: dict[str, Any] = {}
    for axe in AXES:
        res = {r: Counter() for r in REGLES}
        fausses_fermetures = []
        for u in uids:
            h = signe_humain(axe, humains[u])
            for x, l in lectures[u].items():
                for r in REGLES:
                    s = signe_lecture(axe, l, r)
                    cat = ("rien_ok" if h is None and s is None else "note_en_trop" if h is None else
                           "note_manquante" if s is None else "meme_signe" if s == h else "signe_oppose")
                    res[r][cat] += 1
                if BLOC[axe] in (humains[u].get("blocs") or []) and condition(l, AXES[axe][0]) < SEUIL:
                    libre = signe_lecture(axe, l, "libre")
                    fausses_fermetures.append({"uid": u, "lecteur": x, "humain": h, "libre": libre})
        axes[axe] = {"regles": {r: dict(c) for r, c in res.items()}, "fausses_fermetures": fausses_fermetures}
    return {"fiches": len(uids), "ouverture": {b: {f"{int(h)}{int(l)}": n for (h, l), n in c.items()} for b, c in ouverture.items()},
            "axes": axes}


def rapport(res: dict[str, Any]) -> str:
    md = ["# Ouverture des blocs : lectures contre relecture humaine", "",
          f"{res['fiches']} fiches du tirage au hasard, lues par les deux lecteurs de production, comparées à la relecture humaine. "
          "Essai : rien n'est appliqué.", "",
          "## Ouverture (humain / lecture, moyenne des deux conditions ≥ 0,5)", "",
          "| Bloc | les deux ouvrent | humain seul | lecture seule | les deux ferment |", "|---|---|---|---|---|"]
    tot: Counter = Counter()
    for b, c in res["ouverture"].items():
        tot.update(c)
        md.append(f"| {b} | {c.get('11', 0)} | {c.get('10', 0)} | {c.get('01', 0)} | {c.get('00', 0)} |")
    md.append(f"| **tous** | {tot['11']} | {tot['10']} | {tot['01']} | {tot['00']} |")
    for axe, a in res["axes"].items():
        md += ["", f"## Axe {axe} : sens de la lecture contre sens humain (une ligne par lecteur et par fiche)", "",
               "| Règle | rien (juste) | même signe | signe opposé | note en trop | note manquante |", "|---|---|---|---|---|---|"]
        for r in REGLES:
            c = a["regles"][r]
            md.append(f"| {r} | {c.get('rien_ok', 0)} | {c.get('meme_signe', 0)} | {c.get('signe_oppose', 0)} | "
                      f"{c.get('note_en_trop', 0)} | {c.get('note_manquante', 0)} |")
        ff = a["fausses_fermetures"]
        md += ["", f"Bloc ouvert par l'humain et fermé par un lecteur : {len(ff)} lectures ; la règle libre y retrouve le signe humain "
               f"{sum(1 for x in ff if x['libre'] == x['humain'])} fois."]
    return "\n".join(md) + "\n"


def charger(racine: Path):
    ps.load_env_file(racine / ".env")   # avant l'import des lecteurs : leurs modeles viennent du .env
    import lecture_q2_2027 as L
    dos = racine / RQ.DOSSIER / "aleatoire"
    donnees = json.loads((dos / "donnees.json").read_text(encoding="utf-8"))
    reps = RQ.lire_reponses(dos)
    humains = {f["uid"]: reps[f["id"]]["reponses"] for f in donnees["fiches"]
               if (reps.get(f["id"]) or {}).get("reponses", {}).get("blocs") is not None}
    c = BO.chemins(types.SimpleNamespace(racine=str(racine)))
    base, decisions = BO.charger_base(c), B.lire_json(c["decisions"], [])
    par = {m["uid"]: m for m in base["mesures"]}
    noms = blind_names(base.get("candidates") or [])
    lexique, masque = B.lire_json(c["lexique"], {}), CX.masqueur(noms)
    items = {u: L.item_lu(CX.item(par[u], noms, c["corpus"] / "texts", lexique, masque, A.reprises(par[u], decisions)))
             for u in humains if u in par}
    return L, c, humains, items


def executer(racine: Path, max_cost: float = 0.0, appel=None, sortie: Path | None = None) -> dict[str, Any]:
    L, c, humains, items = charger(racine)
    dec = L.decision()
    fichier = (sortie or c["donnees"]) / "cache_essai_blocs_2027.json"
    cache: dict[str, Any] = B.lire_json(fichier, {})
    a_lire = {m: [it for it in items.values() if dec.cle(m, it) not in cache] for m in L.LECTEURS}
    cout = lambda m: COUTS.get(m, COUT_INCONNU)   # noqa: E731
    estimation = sum(len(v) * cout(m) for m, v in a_lire.items())
    print(f"{len(items)} fiches relues par l'humain.")
    for m, v in a_lire.items():
        print(f"  {m} : {len(items) - len(v)} en cache, {len(v)} a lire, {len(v) * cout(m):.3f} $ environ.")
    print(f"Estimation : {estimation:.3f} $ (plafond {max_cost} $).")

    def ecrire(tmp: dict[str, Any]) -> None:
        cache.update(tmp)
        B.ecrire_json(fichier, cache)

    if max_cost <= 0:
        print("Aucun appel (--max-cost pour lancer) ; rapport sur les lectures deja en cache.")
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
                stats = DX.lire_direct(v, m, cle_api, journal, reste, ecrire, cout_estime=cout(m), methode=dec,
                                       appel=appel or E.appel_patient(E.PAUSE.get(m, 0.0)))
            finally:
                if journal is not None:
                    journal.close()
            if journal is not None:
                depense = CM.usage(journal.path).get("cout", 0.0)
                reste -= depense
                print(f"  {m} : {stats}, cout reel {depense:.4f} $")
    lectures = {u: {m: cache[dec.cle(m, it)] for m in L.LECTEURS if dec.cle(m, it) in cache} for u, it in items.items()}
    res = analyser(humains, lectures)
    dossier = sortie or c["runs"]
    dossier.mkdir(parents=True, exist_ok=True)
    if res["fiches"]:
        (dossier / "essai_blocs_2027.md").write_text(rapport(res), encoding="utf-8")
        print(f"Rapport : {dossier / 'essai_blocs_2027.md'} ({res['fiches']} fiches lues par les deux lecteurs)")
    return {"fiches": len(items), "estimation": estimation, "lues_par_les_deux": res["fiches"]}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--racine", default=".")
    p.add_argument("--max-cost", type=float, default=0.0, help="plafond total de ce run ; 0 = plan, aucun appel")
    args = p.parse_args()
    executer(Path(args.racine), args.max_cost)
    return 0


if __name__ == "__main__":
    sys.exit(main())
