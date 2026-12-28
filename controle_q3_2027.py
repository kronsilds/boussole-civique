"""Contrôle humain du premier lot de la renotation q3, avant de payer le reste. Gratuit, n'écrit que dans `runs/controle_q3_2027/`.

    python controle_q3_2027.py tirer --racine DOSSIER                        # après le tri : 200 propositions, dans lot1.txt
    python boussole_2027.py --racine DOSSIER annoter --q2 --uids ...lot1.txt --max-cost X --plafond-total X      # PAYANT, sur accord ; n'applique rien
    python controle_q3_2027.py page --racine DOSSIER                         # relecture.html : 40 questions, une par proposition
    python controle_q3_2027.py bilan --racine DOSSIER --reponses FICHIER     # continuer, ou s'arrêter

Les 200 sont tirées au hasard, à proportion des candidats et des thèmes, sans les étalons (ils ont servi à écrire les questions). Les 40 questions
portent sur ce qui place une proposition sur un axe : 20 où les deux lecteurs sont d'accord (l'arbitre ne voit pas une erreur commune), 12
arbitrées, 8 où l'axe est jugé hors sujet. Olivier répond avant de voir la réponse retenue.

Règle fixée d'avance (28 décembre) : on continue avec 3 erreurs au plus sur 40, et 2 au plus parmi les 20 d'accord. Avec 3 % d'erreurs réelles le
lot passe 97 fois sur 100, avec 10 % 42 fois, avec 15 % 13 fois (`chances`). Ce contrôle attrape un problème général ; il ne mesure pas la justesse d'ensemble.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import types
from collections import Counter, defaultdict
from math import comb
from pathlib import Path
from typing import Any

import base_2027 as B
import lecture_q2_2027 as L
import questionnaire_q2_2027 as Q2
from scoring_context_2027 import digest

ICI = Path(__file__).resolve().parent
GRAINE, LOT = 20261229, 200
PLAN = {"accord": 20, "arbitree": 12, "hors_sujet": 8}
MAX_ERREURS, MAX_ACCORD = 3, 2
AXES = {"a_eco": "Économie", "a_soc": "Société", "a_sov": "Niveau de décision", "a_immigration": "Immigration", "a_droits": "Droits des étrangers", "a_ecolo": "Environnement",
        "a_institutions": "Institutions", "a_alliances": "Alliances", "a_defense": "Défense"}


def dossier(racine: Path) -> Path:
    return racine / "runs" / "controle_q3_2027"


def etalons() -> set[str]:
    return {u for f in ("etalons_q2_2027.json", "etalons_q3_2027.json") for u in B.lire_json(ICI / "donnees" / f)["etalons"]}


def tirer(mesures: list[dict[str, Any]], exclus: set[str], n: int = LOT, graine: int = GRAINE) -> list[str]:
    """Tirage systématique dans l'ordre candidat, thème, uid mélangés : chacun à proportion de ses propositions."""
    pop = [m for m in mesures if m["uid"] not in exclus and m["statut"] == "active"]
    rng = random.Random(graine)
    pop.sort(key=lambda m: (m["candidate_id"], str(m.get("theme_id")), digest([graine, m["uid"]])))
    pas = len(pop) / min(n, len(pop))
    depart = rng.random() * pas
    return [pop[int(depart + i * pas)]["uid"] for i in range(min(n, len(pop)))]


def choisir(resultats: dict[str, dict[str, Any]], graine: int = GRAINE) -> list[dict[str, Any]]:
    """Une question par proposition, en tournant entre les questions pour que les axes rares y soient."""
    paires: dict[str, dict[str, list[tuple[str, str]]]] = {k: defaultdict(list) for k in PLAN}
    for u, r in resultats.items():
        rep, disputees = r["reponses"], set(r.get("arbitrages") or {})
        for k in Q2.QUESTIONS_SENS:   # sans réponse retenue après un désaccord : l'arbitre a jugé que la question ne se pose pas
            if k in disputees or rep.get(k) is not None:
                paires["arbitree" if k in disputees else "accord"][k].append((u, k))
        for a in AXES:
            siennes = [k for k in Q2.QUESTIONS_SENS if Q2.QUESTIONS[k]["condition"] == a]
            if not any(rep.get(k) is not None or k in disputees for k in siennes):
                paires["hors_sujet"][a].append((u, a))
    rng, pris, out = random.Random(graine), set(), []
    for strate, voulu in sorted(PLAN.items(), key=lambda x: x[1]):   # la plus petite d'abord
        files = {k: rng.sample(v, len(v)) for k, v in sorted(paires[strate].items())}
        ordre, n = rng.sample(sorted(files), len(files)), 0
        while n < voulu and any(files.values()):
            for k in ordre:
                while files[k] and files[k][-1][0] in pris:
                    files[k].pop()
                if files[k] and n < voulu:
                    u, q = files[k].pop()
                    pris.add(u)
                    out.append({"uid": u, "question": q, "strate": strate, "retenue": "non" if q in AXES else resultats[u]["reponses"][q] or "hors"})
                    n += 1
    rng.shuffle(out)
    return out


def fiche(x: dict[str, Any], item: dict[str, Any], n: int) -> dict[str, Any]:
    """Ce que la page montre : le texte masqué, comme les modèles. La réponse retenue y est, montrée après celle d'Olivier ; la strate non."""
    q = x["question"]
    if q in Q2.CONDITIONS:
        d, axe = Q2.CONDITIONS[q], AXES[q]
        options = [["oui", "Oui", d["oui"]], ["non", "Non", d.get("non") or ""]]
    else:
        d, axe = Q2.QUESTIONS[q], AXES[Q2.QUESTIONS[q]["condition"]]
        options = [[k, "", t] for k, t in d["options"].items()] + [["hors", "", "La question ne se pose pas pour cette proposition"]]
    return {"id": f"q{n:02d}", "axe": axe, "question": d["question"], "options": [*options, ["?", "", "Je ne sais pas"]], "retenue": x["retenue"],
            **{k: item.get(k) or "" for k in ("title", "description", "quote", "passage")}}


def chances(taux: float, n: int = 40, maximum: int = MAX_ERREURS) -> float:
    """Probabilité d'avoir au plus `maximum` erreurs sur `n` si le vrai taux est `taux`."""
    return sum(comb(n, k) * taux**k * (1 - taux) ** (n - k) for k in range(maximum + 1))


def bilan(tires: list[dict[str, Any]], reponses: list[dict[str, Any]]) -> dict[str, Any]:
    """Une réponse différente ne compte comme erreur que si Olivier le confirme après avoir vu la réponse retenue."""
    par, out = {r["id"]: r for r in reponses}, {"erreurs": [], "sans_avis": [], "a_repondre": [], "alignees": [], "par_strate": {k: [0, 0] for k in PLAN}}
    for n, x in enumerate(tires, 1):
        r, i = par.get(f"q{n:02d}") or {}, f"q{n:02d}"
        choix, juge = r.get("choix"), r.get("juge")
        if not choix or choix not in ("?", x["retenue"]) and juge not in ("erreur", "defendable", "moi"):
            out["a_repondre"].append(i)
            continue
        if choix == "?":
            out["sans_avis"].append(i)
            continue
        if choix == x["retenue"] and r.get("premiere") not in (None, "?", choix):
            out["alignees"].append(i)   # première réponse différente, changée après avoir vu celle des modèles : à faire confirmer, le verdict ne le voit pas
        c = out["par_strate"][x["strate"]]
        c[1] += 1
        if choix != x["retenue"] and juge == "erreur":
            c[0] += 1
            out["erreurs"].append({"uid": x["uid"], "question": x["question"], "strate": x["strate"], "retenue": x["retenue"], "olivier": choix, "note": r.get("note") or ""})
    n = len(out["erreurs"])
    out["verdict"] = "incomplet" if out["a_repondre"] else "continuer" if n <= MAX_ERREURS and out["par_strate"]["accord"][0] <= MAX_ACCORD else "s'arrêter et comprendre"
    return out


def resultats_du_lot(c: dict[str, Path], uids: list[str], simulation: bool = False) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """uid -> réponse retenue, uid -> texte envoyé, relus du registre des appels. Lève si une proposition du lot n'est pas entièrement lue."""
    import appels_2027 as AP
    import renotation_q2_2027 as RQ
    base, decisions = B.lire_json(c["base"]), B.lire_json(c["decisions"], [])
    mesures = L.a_lire(base, decisions, set(uids))
    items = RQ.items_envoyes(c, base, decisions, mesures)
    contrats = AP.lire_contrats(c["contrats"])
    if simulation:
        import simulation_q2_2027 as SIM
        contrats = SIM.contrats()
    R = AP.Registre(c["appels"], simulation=simulation)
    try:
        ren = RQ.Renotation(base, decisions, mesures, items, R, contrats)
        res = {u: g for u, (g, _) in ren.resultats().items()}
    finally:
        R.fermer()
    if manquent := set(uids) - set(res):
        raise ValueError(f"{len(manquent)} propositions du lot ne sont pas encore lues en entier.")
    return res, {m["uid"]: it for m, it in zip(mesures, items, strict=True)}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("tirer", "page", "bilan"))
    p.add_argument("--racine", type=Path, required=True)
    p.add_argument("--reponses", type=Path)
    p.add_argument("--simulation", action="store_true", help="Registre d'une copie de simulation")
    a = p.parse_args(argv)
    import boussole_2027 as BO
    import modeles_2027 as M
    if not a.simulation:
        M.charger_env()   # les réponses du lot se retrouvent par le nom des modèles : ceux du .env, lus après l'import de lecture_q2_2027
        L.LECTEURS, L.ARBITRE, L.EFFORT_ARBITRE = (M.modele("lecteur1"), M.modele("lecteur2")), M.modele("arbitre"), M.modele("effort_arbitre")
    c, d = BO.chemins(types.SimpleNamespace(racine=str(a.racine))), dossier(a.racine)
    if a.action == "tirer":
        if (d / "lot1.txt").exists():
            raise SystemExit(f"Déjà tiré : {d / 'lot1.txt'}. Un second tirage choisirait ce qu'on veut voir.")
        base, decisions = B.lire_json(c["base"]), B.lire_json(c["decisions"], [])
        uids = tirer(L.a_lire(base, decisions), etalons())
        d.mkdir(parents=True, exist_ok=True)
        (d / "lot1.txt").write_text("\n".join(uids) + "\n", encoding="utf-8", newline="\n")
        par = Counter(u.split("-", 1)[1].rsplit("-", 1)[0] for u in uids)
        print(json.dumps({"tirees": len(uids), "candidats": len(par), "graine": GRAINE, "fichier": str(d / "lot1.txt")}, ensure_ascii=False))
    elif a.action == "page":
        if (d / "tirage.json").exists():
            raise SystemExit("Page déjà écrite : la refaire changerait les questions posées.")
        uids = (d / "lot1.txt").read_text(encoding="utf-8").split()
        res, items = resultats_du_lot(c, uids, a.simulation)
        tires = choisir(res)
        brut = json.dumps([fiche(x, items[x["uid"]], n) for n, x in enumerate(tires, 1)], ensure_ascii=False)
        html = (ICI / "web" / "controle_q3_2027.html").read_text(encoding="utf-8").replace("__EMP__", digest(brut)[:12]).replace("__DATA__", brut.replace("</", "<\\/"))
        (d / "relecture.html").write_text(html, encoding="utf-8", newline="\n")
        B.ecrire_json(d / "tirage.json", {"graine": GRAINE, "methode": L.METHODE, "fiches": tires})
        print(json.dumps({"questions": len(tires), "strates": Counter(x["strate"] for x in tires), "axes": Counter(x["question"] for x in tires), "page": str(d / "relecture.html")}, ensure_ascii=False))
    else:
        x = bilan(B.lire_json(d / "tirage.json")["fiches"], B.lire_json(a.reponses)["reponses"])
        B.ecrire_json(d / "bilan.json", x)
        print(json.dumps(x, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
