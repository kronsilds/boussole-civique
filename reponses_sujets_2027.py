"""Reponses des propositions aux questions des sujets.

Pour un sujet (sous-theme), des questions a reponses fermees (donnees/questions_sujets_2027.json, avec des regles de
codage par sujet). Chaque proposition du sujet porte un code par question : une lettre d'option, « X » (autre aspect du
sujet) ou « N » (ne tranche pas). Deux sources :
  - donnees/reponses_sujets_2027.json : codage initial et corrections de relecture (versionne, jamais reecrit par la chaine) ;
  - donnees/cache_reponses_sujets_2027.json : lectures des propositions nouvelles ou modifiees, faites par le modele de
    notation du .env, a l'aveugle (noms et partis masques, jamais l'identifiant de la mesure).
Une reponse exige le meme sujet, texte, questionnaire et consignes. Une lecture obsolete est a refaire.
Pour une correction, utiliser correction_de sur la version relue et ranger le resultat sous son uid dans « corrections ».

    python reponses_sujets_2027.py                                # plan : couverture, reste a lire, cout estime (gratuit)
    python reponses_sujets_2027.py --max-cost 0.2                 # lit les propositions pas encore lues (appel payant)
    python reponses_sujets_2027.py --essai 100 --max-cost 0.1     # relit des propositions deja codees et compare (payant)
    python reponses_sujets_2027.py --appliquer                    # pose les reponses sur l'export en cours (gratuit)

La chaine (boussole_2027.py mise-a-jour --complet, ou « sujets ») lit les propositions nouvelles puis pose les reponses
d'elle-meme. L'export recoit `q` (les questions) sur ses `sous_themes` et `rp` (les codes, dans l'ordre des questions) sur
ses propositions. Le site en deduit « meme reponse », « reponse opposee » (camps differents, definis par question) et « autre ».
"""
from __future__ import annotations

from texte_lecture_2027 import lecture, original
import argparse
import json
import os
import random
import sys
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, NamedTuple

import base_2027 as B
import modeles_2027 as M
import programme_corpus_2027 as pc
from commun_2027 import blind_item, blind_names, masquer_alias
from scoring_context_2027 import digest, request_json
from sous_themes_2027 import JETONS_PAR_CARACTERE, JETONS_RAISONNEMENT_PAR_LOT, PRIX_ENTREE, PRIX_SORTIE

RACINE = Path(__file__).resolve().parent
QUESTIONS = "questions_sujets_2027.json"
REPONSES = "reponses_sujets_2027.json"
CACHE = "cache_reponses_sujets_2027.json"
CACHE_ESSAI = "cache_essai_reponses_sujets_2027.json"  # relectures d'essai : jamais posees sur l'export
METHODE = "reponses-v1"
MASQUAGE = "blind_item-600+alias-v1"
HORS_OPTIONS = ("X", "N")
TAILLE_LOT = 20
JETONS_SORTIE_PAR_PROPOSITION = 24

CONSIGNE = (
    "Tu lis des propositions de programmes politiques sur un même sujet et tu choisis, pour chacune, sa réponse à une ou deux "
    "questions à réponses fermées. Tu ne connais pas leur auteur : n'utilise aucune connaissance sur les partis ou les "
    "candidats. Utilise uniquement le texte fourni (`title` et `quote`, la citation du programme). Classe ce que la mesure "
    "énonce, sans déduire l'intention de son auteur ni un effet probable.\n"
    "Pour chaque proposition et chaque question de `questions` (désignée par sa `cle`), réponds par la lettre d'une de ses "
    "`options`. Si le texte prend position sur un autre aspect du sujet, réponds \"X\". S'il touche à la question sans "
    "permettre de choisir une option, réponds \"N\". Lorsqu'il y a deux questions, réponds à chacune séparément. `regles`, "
    "quand il est donné, montre comment trancher les cas fréquents.\n"
    "Réponds uniquement par l'objet JSON {\"reponses\": [{\"id\": \"...\", \"<cle>\": \"<lettre>\"}]}, une entrée par "
    "identifiant reçu, avec une propriété par clé de question.")


class Lu(NamedTuple):
    questions: dict[str, list[dict[str, Any]]]
    regles: dict[str, str]
    initial: dict[str, dict[str, Any]]      # codage initial versionne
    corrections: dict[str, dict[str, Any]]
    modele: dict[str, dict[str, Any]]       # lectures payees par la chaine (cache)
    noms: set[str] | None = None
    libelles: dict[str, str] | None = None


class Lot(NamedTuple):
    st: str
    libelle: str
    rows: list[dict[str, Any]]
    items: list[dict[str, Any]]


def avec_contexte(lu: Lu, export: dict[str, Any]) -> Lu:
    return lu._replace(noms=blind_names(export.get("candidates") or []),
                       libelles={s["id"]: s.get("label") or s["id"] for s in export.get("sous_themes") or []})


def lire_tout(donnees: Path, export: dict[str, Any] | None = None) -> Lu | None:
    """None sans fichier de questions : le site ne montre alors aucune reponse."""
    fq = donnees / QUESTIONS
    if not fq.exists():
        return None
    q = json.loads(fq.read_text(encoding="utf-8"))
    brut = B.lire_json(donnees / REPONSES, {}) or {}
    lu = Lu(q["questions"], q.get("regles") or {}, brut.get("reponses") or {}, brut.get("corrections") or {},
            B.lire_json(donnees / CACHE, {}) or {})
    return avec_contexte(lu, export) if export is not None else lu


def empreinte_texte(row: dict[str, Any]) -> str:
    """Ce que le codeur a lu : titre et citation de la ligne d'export."""
    return digest([original(row, "title"), original(row, "quote")])[:16]


def consigne(qs: list[dict[str, Any]]) -> str:
    if len(qs) <= 2:
        return CONSIGNE
    return CONSIGNE.replace("une ou deux questions", "plusieurs questions").replace(
        "Lorsqu'il y a deux questions, réponds", "Réponds")


def empreinte_questions(qs: list[dict[str, Any]], regle: str | None = None) -> str:
    """Version de lecture. L'ordre des options compte, les camps et libellés d'affichage restent indépendants."""
    questions = [[q["cle"], q["question"], list(q["options"].items())] for q in qs]
    return digest([METHODE, MASQUAGE, consigne(qs), HORS_OPTIONS, regle or "", questions])[:16]


def signature(row: dict[str, Any], lu: Lu) -> dict[str, str]:
    st = row["st"]
    return {"st": st, "texte": empreinte_texte(row), "q": empreinte_questions(lu.questions[st], lu.regles.get(st))}


def contenu_lu(row: dict[str, Any], lu: Lu) -> str:
    st = row["st"]
    return digest([(lu.libelles or {}).get(st, st), lecture(item(row, lu.noms or set()))])[:16]


def correction_de(row: dict[str, Any], lu: Lu, codes: list[str], pourquoi: str) -> dict[str, Any]:
    if not valides(codes, lu.questions[row["st"]]) or not pourquoi.strip():
        raise ValueError("Codes invalides ou justification absente.")
    return {**signature(row, lu), "codes": codes, "pourquoi": pourquoi.strip()}


def valides(codes: Any, qs: list[dict[str, Any]]) -> bool:
    return (isinstance(codes, list) and len(codes) == len(qs)
            and all(isinstance(x, str) and (x in q["options"] or x in HORS_OPTIONS) for x, q in zip(codes, qs)))


def codes_de(row: dict[str, Any], lu: Lu) -> list[str] | None:
    """Chaque source doit correspondre à la version lue, y compris les corrections. Aucune migration à la volée."""
    st, uid = row.get("st"), row.get("id")
    qs = lu.questions.get(st)
    if not qs:
        return None
    attendu = signature(row, lu)
    for source in (lu.corrections, lu.initial, lu.modele):
        e = source.get(uid)
        if not isinstance(e, dict) or any(e.get(k) != v for k, v in attendu.items()):
            continue
        if source is lu.modele and (e.get("methode") != METHODE or e.get("vu") != contenu_lu(row, lu)):
            continue
        if valides(e.get("codes"), qs):
            return e["codes"]
    return None


def completer_export(export: dict[str, Any], donnees: Path) -> int:
    """Recalcule `q` et `rp`, après sous_themes_2027.completer_export. Efface les valeurs périmées. Renvoie le nombre
    de propositions qui ont recu leurs codes."""
    rows, sujets = export.get("proposals") or [], export.get("sous_themes") or []
    for r in rows:
        r.pop("rp", None)
    for s in sujets:
        s.pop("q", None)
    lu = lire_tout(donnees, export)
    if lu is None:
        return 0
    poses: Counter[str] = Counter()
    for r in rows:
        codes = codes_de(r, lu)
        if codes:
            r["rp"] = codes
            poses[r["st"]] += 1
    for s in sujets:  # un sujet sans aucune reponse posee ne montre pas sa question : ses colonnes seraient vides
        if poses[s["id"]]:
            s["q"] = lu.questions[s["id"]]
    return sum(poses.values())


def a_lire(export: dict[str, Any], lu: Lu) -> list[dict[str, Any]]:
    """Propositions d'un sujet a question, pas encore lues pour leur texte actuel. Celles qui ne pesent pas (`ro`,
    roles_2027) ne sont pas lues : leur fiche de reference l'est."""
    lu = avec_contexte(lu, export)
    return [r for r in export.get("proposals") or [] if not r.get("ro") and r.get("st") in lu.questions and codes_de(r, lu) is None]


# ---------- la lecture par le modele ----------

def item(row: dict[str, Any], noms: set[str]) -> dict[str, Any]:
    """Texte aveugle : titre et citation, sans le candidat ni l'identifiant de la mesure (il contient son nom)."""
    it = masquer_alias(blind_item({"id": digest(row["id"])[:10], "title": row.get("title"),
                                   "source_evidence": [{"quote": row.get("quote") or ""}]}, noms))
    return {k: it[k] for k in ("id", "title", "quote")}


def schema(qs: list[dict[str, Any]]) -> dict[str, Any]:
    proprietes = {"id": {"type": "string"},
                  **{q["cle"]: {"type": "string", "enum": [*q["options"], *HORS_OPTIONS]} for q in qs}}
    une = {"type": "object", "additionalProperties": False, "required": list(proprietes), "properties": proprietes}
    return {"type": "object", "additionalProperties": False, "required": ["reponses"],
            "properties": {"reponses": {"type": "array", "items": une}}}


def requete(modele: str, effort: str, sujet: str, qs: list[dict[str, Any]], regle: str | None,
            items: list[dict[str, Any]]) -> dict[str, Any]:
    corps: dict[str, Any] = {"sujet": sujet, "questions": [{k: q[k] for k in ("cle", "question", "options")} for q in qs]}
    if regle:
        corps["regles"] = regle
    corps["propositions"] = lecture(items)
    return {"model": modele, "max_tokens": {"low": 6000, "medium": 10000}.get(effort, 16000), "reasoning": {"effort": effort},
            "response_format": {"type": "json_schema", "json_schema": {"name": "reponses", "strict": True, "schema": schema(qs)}},
            "messages": [{"role": "user", "content": consigne(qs) + "\n" + json.dumps(corps, ensure_ascii=False)}]}


def lire(reponse: dict[str, Any], items: list[dict[str, Any]], qs: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Valider le lot entier avant toute écriture, sans accepter de doublon ou de sous-ensemble."""
    choix = (reponse.get("choices") or [{}])[0]
    if choix.get("finish_reason") != "stop":
        raise ValueError("Reponse interrompue.")
    recus = pc.parse_json_object((choix.get("message") or {}).get("content"), "Reponses").get("reponses")
    attendus, out = {x["id"] for x in items}, {}
    if not isinstance(recus, list) or not attendus or len(attendus) != len(items) or len(recus) != len(items):
        raise ValueError("Lot incomplet ou identifiants en double.")
    cles = ["id", *(q["cle"] for q in qs)]
    for r in recus:
        if (not isinstance(r, dict) or set(r) != set(cles) or not isinstance(r.get("id"), str)
                or r["id"] not in attendus or r["id"] in out):
            raise ValueError("Identifiant ou champs invalides.")
        codes = [r[q["cle"]] for q in qs]
        if not valides(codes, qs):
            raise ValueError("Code de réponse invalide.")
        out[r["id"]] = codes
    return out


def lots(export: dict[str, Any], rows: list[dict[str, Any]], noms: set[str]) -> list[Lot]:
    """Un sujet par requete : les questions n'y sont ecrites qu'une fois."""
    libelles = {s["id"]: s.get("label") or s["id"] for s in export.get("sous_themes") or []}
    par: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        par.setdefault(r["st"], []).append(r)
    out = []
    for st in sorted(par):
        for i in range(0, len(par[st]), TAILLE_LOT):
            paquet = par[st][i:i + TAILLE_LOT]
            out.append(Lot(st, libelles.get(st, st), paquet, [item(r, noms) for r in paquet]))
    return out


def corps_de(lot: Lot, lu: Lu, modele: str, effort: str) -> dict[str, Any]:
    return requete(modele, effort, lot.libelle, lu.questions[lot.st], lu.regles.get(lot.st), lot.items)


def estimation(paquets: list[Lot], lu: Lu, modele: str, effort: str) -> float:
    """Borne haute en dollars (prix Terra, prefixe non mis en cache)."""
    entree = sum(len(json.dumps(corps_de(x, lu, modele, effort), ensure_ascii=False)) for x in paquets) * JETONS_PAR_CARACTERE
    sortie = sum(JETONS_SORTIE_PAR_PROPOSITION * len(x.items) + JETONS_RAISONNEMENT_PAR_LOT for x in paquets)
    return round(entree * PRIX_ENTREE + sortie * PRIX_SORTIE, 4)


def lire_direct(paquets: list[Lot], lu: Lu, modele: str, effort: str, cle_api: str, journal: Any, max_cost: float,
                ranger: Any, appel: Any = None) -> dict[str, int]:
    """Appels directs sous plafond ; `ranger(uid, lecture)` recoit chaque lecture et la garde aussitot."""
    from update_corpus_2027 import journal_cost
    appel = appel or request_json
    stats, estime = {"lots": 0, "echecs": 0, "lues": 0, "arret_plafond": 0}, 0.0
    cout_lot = estimation(paquets, lu, modele, effort) / max(len(paquets), 1)
    date = datetime.now().isoformat(timespec="seconds")
    for lot in paquets:
        depense = max(estime, journal_cost(journal.path) if journal is not None else 0.0)
        if depense + cout_lot > max_cost:
            stats["arret_plafond"] = 1
            break
        estime = depense + cout_lot
        req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",
                                     data=json.dumps(corps_de(lot, lu, modele, effort), ensure_ascii=False).encode("utf-8"),
                                     headers={"Authorization": "Bearer " + cle_api, "Content-Type": "application/json"})
        stats["lots"] += 1
        qs = lu.questions[lot.st]
        try:
            res = lire(appel(req, 300, journal=journal, stage="reponses_sujets", proposal_ids=[x["id"] for x in lot.items]),
                       lot.items, qs)
        except (OSError, ValueError, KeyError) as exc:
            stats["echecs"] += 1
            print(f"ERREUR reponses ({lot.st}, {len(lot.rows)} propositions) : {exc}", file=sys.stderr)
            continue
        for row, it in zip(lot.rows, lot.items):
            if it["id"] in res:
                ranger(row["id"], {**signature(row, lu), "vu": digest([lot.libelle, it])[:16],
                                   "codes": res[it["id"]], "modele": modele, "effort": effort, "methode": METHODE,
                                   "date": date})
                stats["lues"] += 1
    return stats


def mots(question: dict[str, Any], code: str) -> str:
    return question["options"].get(code) or ("autre aspect du sujet" if code == "X" else "ne tranche pas")


def feuille(rows: list[dict[str, Any]], lu: Lu, nouvelles: dict[str, dict[str, Any]]) -> str:
    """Feuille de relecture des nouvelles lectures, une ligne par proposition."""
    texte = ["# Réponses lues par le modèle, à vérifier", "",
             f"{len(nouvelles)} propositions. Dans donnees/{REPONSES}, sous `corrections`, associer à l’identifiant "
             "le résultat de `correction_de(row, lu, codes, pourquoi)` sur le texte et les règles relus.", ""]
    for r in sorted((r for r in rows if r["id"] in nouvelles), key=lambda r: (r["st"], r["id"])):
        rep = " · ".join(f"{q['cle']}={c} ({mots(q, c)})" for q, c in zip(lu.questions[r["st"]], nouvelles[r["id"]]["codes"]))
        texte.append(f"- `{r['id']}` [{r['st']}] **{r.get('title')}** → {rep}")
    return "\n".join(texte) + "\n"


def cle_api_requise() -> str:
    cle = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not cle:
        raise ValueError("OPENROUTER_API_KEY manque ; aucun appel lance.")
    return cle


def completer_reponses(export: dict[str, Any], racine: Path, max_cost: float = 0.0, appel: Any = None) -> dict[str, Any] | None:
    """Etape de la chaine : lit les propositions nouvelles ou modifiees des sujets a question et les range dans le cache.
    Sans plafond : aucun appel, seulement le compte. L'export doit porter `st` (sous_themes_2027.completer_export). None sans
    fichier de questions."""
    donnees = racine / "donnees"
    lu = lire_tout(donnees, export)
    if lu is None:
        return None
    rows = a_lire(export, lu)
    stats: dict[str, Any] = {"a_lire": len(rows), "lues": 0, "estimation": 0.0}
    if not rows:
        return stats
    M.charger_env(racine)
    modele, effort = M.modele("notation"), M.modele("effort_notation")
    paquets = lots(export, rows, blind_names(export.get("candidates") or []))
    stats["estimation"] = estimation(paquets, lu, modele, effort)
    if max_cost <= 0:
        return stats
    cle_api = cle_api_requise()
    from llm_logging_2027 import LLMJournal
    from update_corpus_2027 import journal_cost
    journal = LLMJournal(secrets=(cle_api,))
    nouvelles: dict[str, dict[str, Any]] = {}

    def ranger(uid: str, lecture: dict[str, Any]) -> None:
        nouvelles[uid] = lu.modele[uid] = lecture
        B.ecrire_json(donnees / CACHE, lu.modele, compact=True)

    try:
        stats.update(lire_direct(paquets, lu, modele, effort, cle_api, journal, max_cost, ranger, appel))
        stats["cout"] = round(journal_cost(journal.path), 4)
    finally:
        journal.close()
    if nouvelles:
        sortie = racine / "runs" / f"reponses_sujets_{datetime.now():%Y-%m-%d_%H%M%S}.md"
        sortie.parent.mkdir(parents=True, exist_ok=True)
        sortie.write_text(feuille(rows, lu, nouvelles), encoding="utf-8")
        stats["a_verifier"] = str(sortie)
    return stats


def essai(export: dict[str, Any], racine: Path, n: int, graine: int, max_cost: float, appel: Any = None) -> str:
    """Relit n propositions du codage initial avec le modele de notation et compare, question par question. Rien n'est pose
    sur l'export. Sert a juger le modele avant de lui laisser lire les nouveautes."""
    donnees = racine / "donnees"
    tout = lire_tout(donnees, export)
    if tout is None:
        raise ValueError(f"{QUESTIONS} absent.")
    lu = tout._replace(modele={})  # la reference est le codage initial (et ses corrections), rien d'autre
    codees = [r for r in export.get("proposals") or [] if codes_de(r, lu)]
    echantillon = random.Random(graine).sample(codees, min(n, len(codees)))
    M.charger_env(racine)
    modele, effort = M.modele("notation"), M.modele("effort_notation")
    cache = B.lire_json(donnees / CACHE_ESSAI, {}) or {}

    def cle_de(r: dict[str, Any]) -> str:
        return digest([modele, effort, signature(r, lu), contenu_lu(r, lu)])

    reste = [r for r in echantillon if not valides(cache.get(cle_de(r)), lu.questions[r["st"]])]
    paquets = lots(export, reste, blind_names(export.get("candidates") or []))
    print(f"Essai : {len(echantillon)} propositions, {len(echantillon) - len(reste)} deja relues ; modele {modele} "
          f"(effort {effort}) ; estimation {estimation(paquets, lu, modele, effort) if paquets else 0.0} $.")
    if reste and max_cost > 0:
        cle_api = cle_api_requise()
        from llm_logging_2027 import LLMJournal
        journal = LLMJournal(secrets=(cle_api,))
        par_uid = {r["id"]: r for r in reste}

        def ranger(uid: str, lecture: dict[str, Any]) -> None:
            cache[cle_de(par_uid[uid])] = lecture["codes"]
            B.ecrire_json(donnees / CACHE_ESSAI, cache, compact=True)

        try:
            print(json.dumps(lire_direct(paquets, lu, modele, effort, cle_api, journal, max_cost, ranger, appel)))
        finally:
            journal.close()
    elif reste:
        print("Plan seulement : aucun appel (ajouter --max-cost X).")
    total, accord, opposes, ecarts = 0, 0, 0, []
    for r in echantillon:
        lecture = cache.get(cle_de(r))
        if not valides(lecture, lu.questions[r["st"]]):
            continue
        for q, a, b in zip(lu.questions[r["st"]], codes_de(r, lu), lecture):
            total += 1
            if a == b:
                accord += 1
                continue
            camp = lambda v: next((i for i, c in enumerate(q["camps"]) if v in c), -1)
            grave = camp(a) >= 0 and camp(b) >= 0 and camp(a) != camp(b)
            opposes += grave
            ecarts.append(f"- {'**CAMPS OPPOSÉS** ' if grave else ''}`{r['id']}` [{r['st']}, {q['cle']}] {r.get('title')} : "
                          f"codage initial {a} ({mots(q, a)}), modèle {b} ({mots(q, b)})")
    if not total:
        return "Aucune relecture a comparer."
    sortie = racine / "runs" / f"essai_reponses_{datetime.now():%Y-%m-%d_%H%M%S}.md"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    resume = f"{total} réponses comparées : {accord} identiques ({100 * accord / total:.0f} %), {opposes} dans des camps opposés."
    sortie.write_text(f"# Essai de lecture des réponses ({modele}, effort {effort})\n\n{resume}\n\n" + "\n".join(ecarts) + "\n",
                      encoding="utf-8")
    return f"{resume} Detail : {sortie}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--racine", default=str(RACINE))
    ap.add_argument("--max-cost", type=float, default=0.0, help="plafond en dollars ; sans lui, aucun appel")
    ap.add_argument("--essai", type=int, default=0, metavar="N", help="relit N propositions deja codees et compare")
    ap.add_argument("--graine", type=int, default=1)
    ap.add_argument("--appliquer", action="store_true", help="ecrit les reponses dans l'export (gratuit)")
    args = ap.parse_args(argv)
    racine = Path(args.racine)
    chemin = racine / "donnees" / "donnees_interface_2027.json"
    export = B.lire_json(chemin)
    if export is None:
        raise ValueError(f"{chemin} absent : « boussole_2027.py mise-a-jour » d'abord.")
    if args.essai:
        print(essai(export, racine, args.essai, args.graine, args.max_cost))
        return 0
    if args.max_cost > 0:
        print(json.dumps(completer_reponses(export, racine, args.max_cost), ensure_ascii=False))
    total = completer_export(export, racine / "donnees")
    par: dict[str, Counter[str]] = {}
    for r in export.get("proposals") or []:
        if r.get("st"):
            par.setdefault(r["st"], Counter())["lues" if "rp" in r else "pas lues"] += 1
    for s in export.get("sous_themes") or []:
        if "q" in s:
            c = par.get(s["id"], Counter())
            print(f"{s['id']:28} {len(s['q'])} question(s)  {c['lues']:4} lues  {c['pas lues']:3} pas encore lues")
    print(f"{total} propositions avec leurs reponses.")
    plan = completer_reponses(export, racine)
    if plan and plan["a_lire"]:
        print(f"Pas encore lues : {plan['a_lire']} propositions, estimation {plan['estimation']} $ (--max-cost pour les lire).")
    if args.appliquer or args.max_cost > 0:
        B.ecrire_json(chemin, export, compact=True)
        print(f"ecrit : {chemin}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
