"""Lecture à l'aveugle de la page de vérification des coûts (`runs/relecture_q2_2027/couts/`) par des modèles forts.

Les fiches sont celles de la page « Coût et financement » (48 fiches tirées au hasard par tranche de coût publiée, noms
masqués). Chaque modèle reçoit la fiche (titre, résumé, citation, passage, point du programme, thème, lexique) sans la
réponse publiée, et répond aux deux questions de la page : `cout` et `financement`, par lots de 6 fiches. Rien n'est
appliqué à la base ni à l'export. Lectures dans `runs/relecture_q2_2027/couts/llm/cache.json`, journal d'appels dans
`logs/llm_couts_<modele>.jsonl` (ignorés par git).

    python essai_couts_llm_2027.py --racine <dossier>                                  # plan : aucun appel
    python essai_couts_llm_2027.py --racine <dossier> --modele openai/gpt-6.2-sol:low --max-cost 0.20 --unitaire 0.0035
    python essai_couts_llm_2027.py --racine <dossier> --bilan                          # compare au site (gratuit)

Repères du 2026-12-20 (48 fiches, effort bas, lots de 6) : GPT-6.2 Sol 0,128 $, Gemini 4 Argon 0,233 $ ; Claude Opus 5.5
coûte autant qu'Argon par jeton. `--unitaire` est le coût estimé par fiche, qui règle le plafond avant que le journal ne
donne le coût réel : 0,0035 (Sol) et 0,0055 (Argon) ont tenu.
"""
from __future__ import annotations

from texte_lecture_2027 import lecture
import argparse
import json
import os
import sys
import types
from collections import Counter
from pathlib import Path
from typing import Any

import base_2027 as B
import comparer_modeles_2027 as CM
import contexte_2027 as CX
from scoring_context_2027 import digest

DOSSIER = Path("runs") / "relecture_q2_2027" / "couts"
METHODE = "couts-llm-v1"
NSP = "__ne_sait_pas__"
LOT = 6
MODELES = (("openai/gpt-6.2-sol", "low"), ("google/gemini-4-argon", "low"))
NOMS = {"openai/gpt-6.2-sol": "Sol", "google/gemini-4-argon": "Argon", "anthropic/claude-opus-5.5": "Opus"}
CONSIGNE = (
    "Tu relis à l'aveugle des propositions extraites de programmes politiques pour l'élection présidentielle française, "
    "sans connaître leur auteur (noms masqués). Pour chaque fiche, tu réponds à deux questions sur son coût pour les "
    "finances publiques et son financement. Chaque fiche donne `titre`, `description`, `citation`, le `passage` du "
    "document autour de la citation, parfois le `point` du programme (`avant`, `apres`) et le `lexique`. Si le passage "
    "chiffre la mesure, appuie-toi sur ce chiffre ; sinon estime d'après le nombre de personnes concernées et des "
    "dispositifs comparables. Réponds `__ne_sait_pas__` seulement si tu ne peux vraiment pas situer l'ordre de grandeur. "
    "Les clés d'options sont à recopier telles quelles. `raison` : une phrase très courte (15 mots au plus) donnant "
    "l'ordre de grandeur et son appui. Réponds seulement par l'objet JSON du schéma, une entrée par fiche, avec son `id`.")
CHAMPS = ("titre", "description", "citation", "passage", "point", "theme", "lexique")


def charger(racine: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    d = json.loads((racine / DOSSIER / "donnees.json").read_text(encoding="utf-8"))
    qs = {k: {"libelle": q["libelle"], "question": q["question"], "options": q["options"]} for k, q in d["questions"].items()}
    items = {}
    for f in d["fiches"]:
        m = d["mesures"][f["uid"]]
        items[f["id"]] = {"id": f["id"], **{k: m[k] for k in CHAMPS if m.get(k)}}
    return d, qs, items


def permis(q: dict[str, Any]) -> list[str]:
    return [o[0] for o in q["options"]] + [NSP]


def requete_de(qs: dict[str, Any]):
    def requete(modele: str, lot: list[dict[str, Any]], effort: str) -> dict[str, Any]:
        entree = {"type": "object", "additionalProperties": False, "required": ["id", "cout", "financement", "raison"],
                  "properties": {"id": {"type": "string", "enum": [x["id"] for x in lot]},
                                 "cout": {"type": "string", "enum": permis(qs["cout"])},
                                 "financement": {"type": "string", "enum": permis(qs["financement"])},
                                 "raison": {"type": "string"}}}
        schema = {"type": "object", "additionalProperties": False, "required": ["reviews"],
                  "properties": {"reviews": {"type": "array", "items": entree}}}
        return {"model": modele, "max_tokens": 16000, "reasoning": {"effort": effort},
                "response_format": {"type": "json_schema", "json_schema": {"name": "lecture_couts", "strict": True, "schema": schema}},
                "messages": [{"role": "user", "content": CONSIGNE + "\n" + json.dumps({"questions": qs, "fiches": lecture(lot)}, ensure_ascii=False)}]}
    return requete


def lire_de(qs: dict[str, Any]):
    def lire(reponse: dict[str, Any], lot: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        import programme_corpus_2027 as pc
        choix = (reponse.get("choices") or [{}])[0]
        if choix.get("finish_reason") not in ("stop", "end_turn"):
            raise ValueError(f"Réponse interrompue ({choix.get('finish_reason')}).")
        x = pc.parse_json_object((choix.get("message") or {}).get("content"), "Lecture coûts")
        out = {}
        for r in x.get("reviews") or []:
            if r.get("cout") in permis(qs["cout"]) and r.get("financement") in permis(qs["financement"]):
                out[r["id"]] = {"cout": r["cout"], "financement": r["financement"], "raison": str(r.get("raison") or "")[:200]}
        if set(out) != {i["id"] for i in lot}:
            raise ValueError("fiches manquantes dans la réponse")
        return out
    return lire


def methode(qs: dict[str, Any]) -> types.SimpleNamespace:
    """Objet attendu par `contexte_2027.relire_direct` (requete, lire, cle, ETAPE)."""
    return types.SimpleNamespace(
        requete=requete_de(qs), lire=lire_de(qs), ETAPE="couts_llm",
        cle=lambda m, it, e: digest({"methode": METHODE, "modele": m, "effort": e, "item": it, "q": qs, "c": CONSIGNE}))


def executer(racine: Path, confs: list[tuple[str, str]] | None = None, max_cost: float = 0.0, unitaire: float = 0.004,
             appel=None) -> dict[str, Any]:
    """Lit les fiches manquantes de chaque modèle sous le plafond `max_cost` (par modèle). Plan sans plafond."""
    _, qs, items = charger(racine)
    meth = methode(qs)
    sortie = racine / DOSSIER / "llm"
    cache_path = sortie / "cache.json"
    cache = B.lire_json(cache_path, {})
    bilan = {}
    for modele, effort in confs or list(MODELES):
        a_lire = [it for it in items.values() if meth.cle(modele, it, effort) not in cache]
        print(f"{modele}:{effort} : {len(items) - len(a_lire)} en cache, {len(a_lire)} à lire ; "
              f"estimation {len(a_lire) * unitaire:.3f} $ (plafond {max_cost}).")
        bilan[modele] = {"a_lire": len(a_lire)}
        if not a_lire or max_cost <= 0:
            continue
        from llm_logging_2027 import LLMJournal
        import pipeline_scoring_2027 as ps
        ps.load_env_file(racine / ".env")
        cle_api = os.getenv("OPENROUTER_API_KEY", "").strip() if appel is None else "essai"
        if not cle_api:
            raise SystemExit("OPENROUTER_API_KEY manque.")
        sortie.mkdir(parents=True, exist_ok=True)
        journal = LLMJournal(racine / "logs" / f"llm_couts_{modele.split('/')[-1]}.jsonl", secrets=(cle_api,))
        try:
            lots = [a_lire[i:i + LOT] for i in range(0, len(a_lire), LOT)]
            stats = CX.relire_direct(lots, modele, effort, cle_api, journal, cache, max_cost,
                                     ecrire=lambda c: B.ecrire_json(cache_path, c), cout_estime=unitaire, methode=meth,
                                     appel=appel)
        finally:
            journal.close()
        usage = CM.usage(journal.path)
        print(f"  {stats}, coût réel {usage.get('cout', 0):.4f} $")
        bilan[modele].update(stats=stats, cout=usage.get("cout", 0))
    return bilan


# --- Comparaison au site (gratuite) ------------------------------------------------------------------------------------

def groupe(v: str) -> str:
    if v.startswith("gain"):
        return "gain"
    if v == "sans_impact_notable":
        return "sans_impact"
    if v in ("cout_faible", "cout_modere"):
        return "cout<1Md"
    if v in ("cout_important", "cout_massif"):
        return "cout>1Md"
    return v


STRATES = {"cout_plus_d_un_milliard": "cout>1Md", "cout_moins_d_un_milliard": "cout<1Md", "sans_impact": "sans_impact", "gain": "gain"}


def lectures(racine: Path, confs: list[tuple[str, str]] | None = None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Une ligne par fiche : réponses publiées et lecture de chaque modèle (None si pas lue)."""
    d, qs, items = charger(racine)
    meth = methode(qs)
    cache = B.lire_json(racine / DOSSIER / "llm" / "cache.json", {})
    confs = confs or list(MODELES)
    lignes = []
    for f in d["fiches"]:
        ligne = {"id": f["id"], "strate": f.get("strate"), "pub_c": f["questions"][0]["attendu"][0],
                 "pub_f": f["questions"][1]["attendu"][0]}
        for modele, effort in confs:
            ligne[NOMS.get(modele, modele)] = cache.get(meth.cle(modele, items[f["id"]], effort))
        lignes.append(ligne)
    return d, lignes


def analyse(racine: Path, confs: list[tuple[str, str]] | None = None) -> str:
    d, lignes = lectures(racine, confs)
    ordre = [o[0] for o in d["questions"]["cout"]["options"]]
    noms = [NOMS.get(m, m) for m, _ in confs or list(MODELES)]
    lus = [n for n in noms if all(r[n] for r in lignes)]
    md = ["# Lecture des coûts par des modèles forts", "", f"{len(lignes)} fiches. Rien n'est appliqué à la base.", "",
          "| Modèle | Coût exact | Même tranche | À un cran | Financement | Ne sait pas |", "|---|---|---|---|---|---|"]
    for n in lus:
        ex = sum(r[n]["cout"] == r["pub_c"] for r in lignes)
        gr = sum(groupe(r[n]["cout"]) == groupe(r["pub_c"]) for r in lignes)
        cran = sum(r[n]["cout"] in ordre and abs(ordre.index(r[n]["cout"]) - ordre.index(r["pub_c"])) <= 1 for r in lignes)
        fi = sum(r[n]["financement"] == r["pub_f"] for r in lignes)
        md.append(f"| {n} | {ex}/{len(lignes)} | {gr}/{len(lignes)} | {cran}/{len(lignes)} | {fi}/{len(lignes)} | "
                  f"{sum(r[n]['cout'] == NSP for r in lignes)} |")
    eff = d.get("effectifs") or {}
    total = sum(eff.values())
    if total and lus:
        md += ["", "Accord de tranche repondéré par la taille de chaque tranche du site : "
               + ", ".join(f"{n} {sum(eff[s] / total * sum(groupe(r[n]['cout']) == g for r in lignes if r['strate'] == s) / max(1, sum(r['strate'] == s for r in lignes)) for s, g in STRATES.items() if s in eff):.0%}" for n in lus) + "."]
    if len(lus) == 2:
        a, b = lus
        md += ["", f"{a} et {b} : même tranche sur {sum(groupe(r[a]['cout']) == groupe(r[b]['cout']) for r in lignes)}/{len(lignes)} fiches, "
               f"même financement sur {sum(r[a]['financement'] == r[b]['financement'] for r in lignes)}/{len(lignes)}."]
    for n in lus:
        croix = Counter((groupe(r["pub_c"]), groupe(r[n]["cout"])) for r in lignes)
        md += ["", f"{n}, tranche du site -> tranche lue : " + ", ".join(f"{x}->{y} {c}" for (x, y), c in sorted(croix.items()))]
    return "\n".join(md) + "\n"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--racine", default=".")
    p.add_argument("--modele", action="append", default=[], help="modèle[:effort] (défaut : Sol et Argon, effort bas)")
    p.add_argument("--max-cost", type=float, default=0.0, help="plafond par modèle ; 0 = plan, aucun appel")
    p.add_argument("--unitaire", type=float, default=0.004, help="coût estimé par fiche, avant que le journal ne donne le réel")
    p.add_argument("--bilan", action="store_true", help="compare les lectures en cache au site (gratuit)")
    a = p.parse_args()
    racine = Path(a.racine)
    confs = [tuple((t.split(":") + ["low"])[:2]) for t in a.modele] or None
    if a.bilan:
        texte = analyse(racine, confs)
        sortie = racine / DOSSIER / "llm"
        sortie.mkdir(parents=True, exist_ok=True)
        (sortie / "analyse.md").write_text(texte, encoding="utf-8")
        _, lignes = lectures(racine, confs)
        (sortie / "lectures.json").write_text(json.dumps(lignes, ensure_ascii=False, indent=1), encoding="utf-8")
        print(texte)
        return 0
    executer(racine, confs, a.max_cost, a.unitaire)
    return 0


if __name__ == "__main__":
    sys.exit(main())
