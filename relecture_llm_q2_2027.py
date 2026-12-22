"""Relecture d'essai par des modeles forts : les fiches de la relecture au hasard (relecture_aleatoire_q2_2027.py),
lues par des LLM comme par le relecteur humain, puis comparees aux reponses publiees, aux deux lecteurs de production,
entre elles et a la relecture humaine quand elle existe.

  python .\\relecture_q2_2027.py relecture-llm                          # plan : aucun appel, estimation, rapport du cache
  python .\\relecture_q2_2027.py relecture-llm --max-cost 5             # lectures manquantes, plafond total du run
  python .\\relecture_q2_2027.py relecture-llm --fiches 20 --modeles anthropic/claude-opus-5.5:medium
  python .\\relecture_q2_2027.py relecture-llm --tirage axes [--max-cost 15]  # tirage complementaire par axe

Chaque modele recoit exactement ce que voit le relecteur humain : la fiche masquee (titre, resume, citation, passage,
lexique ; noms et alias masques) et les questions de la page (fidelite, dispositif, blocs, degre, portee, sens des
blocs coches, revenus), avec « je ne sais pas » et « ne s'applique pas ». Aucune reponse de modele de production ne lui
est montree. Une fiche par appel ; ses reponses sont mises au format de la page (questions ouvertes par ses propres
blocs), si bien que le bilan de la relecture humaine s'applique tel quel.

Fiches : celles deja relues par un humain (reponses.json ou export/reponses/), puis un tirage systematique dans
l'ordre du tirage (strates candidat x arbitrage) jusqu'a --fiches. Rien n'est ecrit dans la base, les decisions ni
l'export ; ces lectures n'entrent dans aucun calcul publie. Sorties : runs/relecture_q2_2027/aleatoire/llm/
(cache.json, analyse.json, analyse.md). `--tirage axes` : memes lectures sur le tirage complementaire par axe
(runs/relecture_q2_2027/axes/llm/), avec en plus une analyse par axe (bloc publie confirme ou non, sens de ses
questions, accord des modeles), saisies humaines comprises. Sans --fiches : toutes les fiches du tirage.
"""
from __future__ import annotations

from texte_lecture_2027 import lecture
import json
import os
import types
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
from typing import Any

import relecture_aleatoire_q2_2027 as RA
from scoring_context_2027 import digest

DOSSIER = RA.DOSSIER / "llm"
METHODE = "relecture-llm-v1"
FICHES = 20
MODELES = (("anthropic/claude-opus-5.5", "medium"), ("openai/gpt-6.2-sol", "medium"), ("google/gemini-4-argon", "medium"))
# Cout par fiche avant le premier appel (borne prudente : ~8 000 jetons lus, jusqu'a ~5 000 ecrits avec le
# raisonnement) ; le cout reel du journal prime ensuite.
COUT_PAR_FICHE = {"anthropic/claude-opus-5.5": .14, "openai/gpt-6.2-sol": .07, "google/gemini-4-argon": .07}
COUT_DEFAUT = .15
NOMS = {"anthropic/claude-opus-5.5": "Claude Opus 5.5", "openai/gpt-6.2-sol": "GPT-6.2 Sol", "google/gemini-4-argon": "Gemini 4 Argon"}
SPECIALES = (RA.NSP, RA.SANS_OBJET)
SANS_SO = ("fidelite", "a_dispositif")          # comme la page : questions qui se posent a toute mesure

CONSIGNE = (
    "Tu relis à l'aveugle une proposition extraite d'un programme politique pour l'élection présidentielle française, "
    "sans connaître son auteur : les noms de personnes et de partis sont masqués. Ne cherche pas à deviner l'auteur ; "
    "juge seulement le texte. Tu réponds aux mêmes questions qu'un relecteur humain, dont les réponses servent à mesurer "
    "la justesse d'annotations faites par d'autres modèles.\n"
    "La fiche donne le titre et le résumé de la proposition (`titre`, `description`), écrits par un modèle d'extraction, "
    "la citation du programme dont ils sont tirés (`citation`), le passage du document autour de la citation "
    "(`passage`) et, s'il existe, le lexique propre à l'auteur (`lexique`).\n"
    "Ordre des questions, comme sur la page du relecteur :\n"
    "1. `fidelite` : le titre et le résumé rendent-ils fidèlement la citation ? Juge l'extraction, pas la mesure.\n"
    "2. `a_dispositif` : oui ou non, selon les définitions données.\n"
    "3. `blocs` : la liste des blocs que la mesure touche (définitions oui / non de chaque bloc) ; liste vide si aucun.\n"
    "4. `degre` : toujours.\n"
    "5. Les autres questions portent un champ `si` : elles ne se posent que si l'un de ces blocs est dans ta liste "
    "`blocs`. Pour une question qui ne se pose pas, réponds \"__sans_objet__\" (la réponse sera ignorée). Pour `revenus`, "
    "donne un niveau à chacune des cinq classes si le bloc a_menages est coché, sinon \"__sans_objet__\" partout.\n"
    "Réponses spéciales : \"__ne_sait_pas__\" quand la fiche ne permet pas de trancher ; \"__sans_objet__\" quand une "
    "question qui se pose ne s'applique pourtant pas à cette mesure (pas pour `fidelite` ni `a_dispositif`). Les clés "
    "des options sont à recopier telles quelles.\n"
    "`commentaire` : une à trois phrases sur ce qui a décidé les réponses difficiles (et, si le résumé n'est pas fidèle, "
    "ce qui manque ou change).\n"
    "Réponds seulement par l'objet JSON du schéma.")


def modeles(textes: list[str] | None) -> list[tuple[str, str]]:
    if not textes:
        return list(MODELES)
    out = []
    for t in textes:
        m, _, e = t.partition(":")
        out.append((m, e or "medium"))
    return out


def nom(modele: str) -> str:
    return NOMS.get(modele, modele.split("/")[-1])


# --- Fiches ------------------------------------------------------------------------------------------------------------
def choisir(donnees: dict[str, Any], humaines: dict[str, Any], n: int | None) -> list[dict[str, Any]]:
    """Fiches relues par un humain d'abord (ordre du tirage), puis tirage systematique dans le reste jusqu'a n."""
    if n is None:
        return list(donnees["fiches"])
    relues = [f for f in donnees["fiches"] if (humaines.get(f["id"]) or {}).get("reponses")]
    if n <= len(relues):
        return relues[:n]
    reste = [f for f in donnees["fiches"] if f not in relues]
    k = n - len(relues)
    if k >= len(reste):
        return relues + reste
    pas = len(reste) / k if k else 0
    return relues + [reste[int(i * pas + pas / 2)] for i in range(k)]


def item(donnees: dict[str, Any], f: dict[str, Any]) -> dict[str, Any]:
    m = donnees["mesures"][f["uid"]]
    return {"id": f["id"], **{k: m.get(k) for k in ("titre", "description", "citation", "passage", "lexique") if m.get(k)}}


# --- Requete et lecture ------------------------------------------------------------------------------------------------
def _options(q: dict[str, Any]) -> list[str]:
    return [o[0] for o in q.get("options") or []]


def schema(questions: dict[str, Any]) -> dict[str, Any]:
    """Toutes les questions obligatoires (aucun null : une question qui ne se pose pas vaut « sans objet »)."""
    props: dict[str, Any] = {}
    for k, q in questions.items():
        if k == "blocs":
            props[k] = {"type": "array", "items": {"type": "string", "enum": [b["k"] for b in q["blocs"]]}}
        elif k == "revenus":
            props[k] = {"type": "object", "additionalProperties": False, "required": [c["k"] for c in q["classes"]],
                        "properties": {c["k"]: {"type": "string", "enum": _options(q) + list(SPECIALES)} for c in q["classes"]}}
        else:
            props[k] = {"type": "string", "enum": _options(q) + ([RA.NSP] if k in SANS_SO else list(SPECIALES))}
    props["commentaire"] = {"type": "string"}
    return {"type": "object", "additionalProperties": False, "required": list(props), "properties": props}


def requete(modele: str, lot: list[dict[str, Any]], effort: str, questions: dict[str, Any]) -> dict[str, Any]:
    (fiche,) = lecture(lot)
    return {"model": modele, "max_tokens": {"low": 16000, "medium": 32000}.get(effort, 48000), "reasoning": {"effort": effort},
            "response_format": {"type": "json_schema", "json_schema": {"name": "relecture", "strict": True, "schema": schema(questions)}},
            "messages": [{"role": "user", "content": CONSIGNE + "\n" + json.dumps(
                {"questions": questions, "fiche": {k: v for k, v in fiche.items() if k != "id"}}, ensure_ascii=False)}]}


def en_saisie(x: dict[str, Any], questions: dict[str, Any]) -> dict[str, Any]:
    """Reponse du modele -> reponses au format de la page : seulement les questions ouvertes par ses propres blocs.
    Une reponse hors options ou manquante sur une question ouverte leve ValueError."""
    blocs_ok = [b["k"] for b in questions["blocs"]["blocs"]]
    if not isinstance(x.get("blocs"), list) or any(b not in blocs_ok for b in x["blocs"]):
        raise ValueError("blocs invalides")
    blocs = [b for b in blocs_ok if b in set(x["blocs"])]
    rep: dict[str, Any] = {"blocs": blocs}
    for k, q in questions.items():
        if k == "blocs" or (q.get("si") and not set(q["si"]) & set(blocs)):
            continue
        permis = _options(q) + ([RA.NSP] if k in SANS_SO else list(SPECIALES))
        if k == "revenus":
            r = x.get("revenus") if isinstance(x.get("revenus"), dict) else {}
            for c in q["classes"]:
                if r.get(c["k"]) not in permis:
                    raise ValueError(f"revenus.{c['k']} invalide")
                rep[c["k"]] = r[c["k"]]
        else:
            if x.get(k) not in permis:
                raise ValueError(f"{k} invalide : {x.get(k)!r}")
            rep[k] = x[k]
    return rep


def lire(reponse: dict[str, Any], lot: list[dict[str, Any]], questions: dict[str, Any]) -> dict[str, dict[str, Any]]:
    import programme_corpus_2027 as pc
    choix = (reponse.get("choices") or [{}])[0]
    if choix.get("finish_reason") not in ("stop", "end_turn"):
        raise ValueError(f"Reponse interrompue ({choix.get('finish_reason')}).")
    x = pc.parse_json_object((choix.get("message") or {}).get("content"), "Relecture LLM")
    (fiche,) = lot
    return {fiche["id"]: {"fiche": fiche["id"], "reponses": en_saisie(x, questions),
                          "commentaires": {"fiche": str(x.get("commentaire") or "")[:600]}}}


def cle(modele: str, it: dict[str, Any], effort: str, questions: dict[str, Any]) -> str:
    return digest({"methode": METHODE, "modele": modele, "effort": effort, "item": it, "questions": questions, "consigne": CONSIGNE})


def methode(questions: dict[str, Any]) -> types.SimpleNamespace:
    """Objet attendu par contexte_2027.relire_direct (requete, lire, cle, ETAPE)."""
    return types.SimpleNamespace(requete=lambda m, lot, e: requete(m, lot, e, questions),
                                 lire=lambda r, lot: lire(r, lot, questions),
                                 cle=lambda m, it, e: cle(m, it, e, questions), ETAPE="relecture_llm")


# --- Analyse -----------------------------------------------------------------------------------------------------------
def famille(k: str) -> str:
    return "dispositif" if k == "a_dispositif" else "blocs" if k in RA.BLOCS else "revenus" if k in RA.CLASSES else \
        "sens" if k in RA.Q2.QUESTIONS_SENS else k


FAMILLES = (("dispositif", "Dispositif"), ("blocs", "Blocs (touché ou non)"), ("degre", "Degré"), ("portee", "Portée"),
            ("sens", "Sens"), ("revenus", "Revenus"))
SOURCES = (("lecteur1", "lecteur 1"), ("lecteur2", "lecteur 2"), ("publiee", "publiée"))


def _cumul(lignes: list[dict[str, Any]]) -> dict[str, dict[str, Counter]]:
    out: dict[str, dict[str, Counter]] = defaultdict(lambda: defaultdict(Counter))
    for l in lignes:
        for s, _ in SOURCES:
            if l[s] is not None:
                for f in (famille(l["k"]), "tout"):
                    out[f][s]["lues"] += 1
                    out[f][s]["justes"] += l[s]
    return out


def _accord(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Counter]:
    out: dict[str, Counter] = defaultdict(Counter)
    for k in set(a) & set(b):
        for f in (famille(k), "tout"):
            out[f]["lues"] += 1
            out[f]["justes"] += RA.egales(k, a[k], b[k])
    return out


def _valeur(ref: dict[str, Any], source: str, k: str) -> Any:
    r = ref.get(source)
    if r is None:
        return None
    return RA.bloc_ouvert(r, k) if k in RA.BLOCS or k == "a_dispositif" else r.get(k)


def analyser(donnees: dict[str, Any], refs: dict[str, Any], tires: dict[str, Any], fiches: list[dict[str, Any]],
             lectures: dict[str, dict[str, Any]], humaines: dict[str, Any]) -> dict[str, Any]:
    """`lectures` : nom du relecteur LLM -> {id fiche: saisie} ; `humaines` : saisies humaines (meme format)."""
    juges: dict[str, dict[str, dict[str, Any]]] = {n: {} for n in lectures}
    fid: dict[str, Counter] = defaultdict(Counter)
    for n, rep in lectures.items():
        for f in fiches:
            s = (rep.get(f["id"]) or {}).get("reponses")
            if s:
                juges[n][f["id"]] = RA.humain(s)
                fid[n][s.get("fidelite")] += 1
    juges["humain"] = {f["id"]: RA.humain(humaines[f["id"]]["reponses"]) for f in fiches
                       if (humaines.get(f["id"]) or {}).get("reponses")}
    for f in fiches:
        if f["id"] in juges["humain"]:
            fid["humain"][humaines[f["id"]]["reponses"].get("fidelite")] += 1
    llm = list(lectures)
    # Consensus : questions ou tous les modeles lus repondent la meme chose
    consensus: dict[str, dict[str, Any]] = {}
    for f in fiches:
        hs = [juges[n].get(f["id"]) for n in llm]
        if len(llm) < 2 or any(h is None for h in hs):
            continue
        consensus[f["id"]] = {k: hs[0][k] for k in set.intersection(*(set(h) for h in hs))
                              if all(RA.egales(k, hs[0][k], h[k]) for h in hs[1:])}
    juges["consensus"] = consensus
    justesse, ecarts = {}, []
    for n, par_fiche in juges.items():
        lignes = []
        for f in fiches:
            h = par_fiche.get(f["id"])
            if h is None or f["uid"] not in refs:
                continue
            ls = RA.comparaisons(h, refs[f["uid"]])
            lignes += ls
            if n == "consensus":
                for l in ls:
                    if l["publiee"] is False:
                        ecarts.append({"fiche": f["id"], "uid": f["uid"], "titre": donnees["mesures"][f["uid"]].get("titre"),
                                       "question": l["k"], "consensus": l["humain"],
                                       "publiee": _valeur(refs[f["uid"]], "publiee", l["k"]),
                                       "humain": juges["humain"].get(f["id"], {}).get(l["k"], "—"),
                                       "arbitree": bool((tires.get(f["uid"]) or {}).get("arbitree")),
                                       "commentaires": {nm: ((lectures[nm].get(f["id"]) or {}).get("commentaires") or {}).get("fiche")
                                                        for nm in llm}})
        justesse[n] = {fa: {s: RA._taux(c) for s, c in d.items()} for fa, d in _cumul(lignes).items()}
    accords = {}
    for a, b in combinations([*llm, "humain"], 2):
        c: dict[str, Counter] = defaultdict(Counter)
        for f in fiches:
            if f["id"] in juges[a] and f["id"] in juges[b]:
                for fa, x in _accord(juges[a][f["id"]], juges[b][f["id"]]).items():
                    c[fa].update(x)
        accords[f"{a} / {b}"] = {fa: RA._taux(x) for fa, x in c.items()}
    par_axe = analyser_axes(refs, tires, fiches, juges, llm)
    return {"genere_le": datetime.now(timezone.utc).isoformat(timespec="seconds"), "methode": METHODE,
            "fiches": [f["id"] for f in fiches], "lues": {n: len(v) for n, v in juges.items()},
            "arbitrees": sum(bool((tires.get(f["uid"]) or {}).get("arbitree")) for f in fiches),
            "justesse": justesse, "accords": accords, "fidelite": {n: dict(c) for n, c in fid.items()},
            "ecarts_consensus": ecarts, **({"par_axe": par_axe} if par_axe else {})}


def analyser_axes(refs: dict[str, Any], tires: dict[str, Any], fiches: list[dict[str, Any]],
                  juges: dict[str, dict[str, dict[str, Any]]], llm: list[str]) -> dict[str, Any]:
    """Tirage par axe : pour les fiches tirees au titre d'un bloc (que la reponse publiee ouvre), la part ou chaque
    relecteur confirme le bloc, la justesse publiee des questions de sens du bloc, et l'accord des modeles sur ces
    questions. Vide pour le tirage au hasard (pas d'axe)."""
    out: dict[str, Any] = {}
    for b in sorted({(tires.get(f["uid"]) or {}).get("axe") for f in fiches} - {None}):
        qs = {b, *RA.SENS_DU_BLOC.get(b, ())}
        fs = [f for f in fiches if (tires.get(f["uid"]) or {}).get("axe") == b]
        d: dict[str, Any] = {"fiches": len(fs)}
        for n, par_fiche in juges.items():
            c = Counter()
            for f in fs:
                h = par_fiche.get(f["id"])
                if h is None or f["uid"] not in refs:
                    continue
                for l in RA.comparaisons(h, refs[f["uid"]]):
                    if l["k"] in qs and l["publiee"] is not None:
                        s = "bloc_" if l["k"] == b else "sens_"
                        c[s + "lues"] += 1
                        c[s + "justes"] += l["publiee"]
            d[n] = {"bloc": RA._taux(c, "bloc_"), "sens": RA._taux(c, "sens_")}
        acc = Counter()
        for x, y in combinations(llm, 2):
            for f in fs:
                hx, hy = juges[x].get(f["id"]), juges[y].get(f["id"])
                if hx is None or hy is None:
                    continue
                for k in qs & set(hx) & set(hy):
                    if k != b and hx[k] is not None and hy[k] is not None:
                        acc["lues"] += 1
                        acc["justes"] += RA.egales(k, hx[k], hy[k])
        d["accord_modeles_sens"] = RA._taux(acc)
        out[b] = d
    return out


def _cell(t: dict[str, Any] | None) -> str:
    return "—" if not t else f"{t['justes']}/{t['lues']} ({round(100 * t['taux'])} %)"


def markdown(a: dict[str, Any], couts: dict[str, Any] | None = None) -> str:
    md = ["# Relecture d'essai par des modèles forts (fiches de la relecture au hasard, q2)", "",
          f"{len(a['fiches'])} fiches, dont {a['arbitrees']} arbitrées ; lues : "
          + ", ".join(f"{n} {k}" for n, k in a["lues"].items()) + ". Essai : rien n'est appliqué ni publié.", "",
          "Chaque modèle reçoit la fiche masquée et les questions de la page du relecteur humain, sans les réponses de "
          "production. « Consensus » : les questions où tous les modèles répondent la même chose.", ""]
    if couts:
        md += ["Coût réel : " + ", ".join(f"{n} {c.get('cout', 0):.3f} $" for n, c in couts.items()) + ".", ""]
    md += ["## Justesse des réponses de production, chaque relecteur pris pour référence", "",
           "Réponses justes / jugées (toutes familles), pour le lecteur 1, le lecteur 2 et la réponse publiée.", "",
           "| Référence | " + " | ".join(l for _, l in SOURCES) + " |", "|---|" + "---|" * len(SOURCES)]
    for n, d in a["justesse"].items():
        md.append(f"| {n} | " + " | ".join(_cell((d.get("tout") or {}).get(s)) for s, _ in SOURCES) + " |")
    md += ["", "### Réponse publiée, par famille", "", "| Référence | " + " | ".join(l for _, l in FAMILLES) + " |",
           "|---|" + "---|" * len(FAMILLES)]
    for n, d in a["justesse"].items():
        md.append(f"| {n} | " + " | ".join(_cell((d.get(f) or {}).get("publiee")) for f, _ in FAMILLES) + " |")
    md += ["", "## Accord entre relecteurs (questions jugées par les deux)", "",
           "| Paire | Tout | " + " | ".join(l for _, l in FAMILLES) + " |", "|---|---|" + "---|" * len(FAMILLES)]
    for p, d in a["accords"].items():
        if d:
            md.append(f"| {p} | {_cell(d.get('tout'))} | " + " | ".join(_cell(d.get(f)) for f, _ in FAMILLES) + " |")
    md += ["", "## Fidélité du résumé", "", "| Relecteur | " + " | ".join(RA.FIDELITE) + " | ne sait pas |",
           "|---|" + "---|" * (len(RA.FIDELITE) + 1)]
    for n, c in a["fidelite"].items():
        md.append(f"| {n} | " + " | ".join(str(c.get(k, 0)) for k in (*RA.FIDELITE, RA.NSP)) + " |")
    if a.get("par_axe"):
        noms = [n for n in a["lues"] if n != "humain" or any((d.get("humain") or {}).get("bloc") for d in a["par_axe"].values())]
        md += ["", "## Par axe (tirage complémentaire)", "",
               "Fiches tirées parce que la réponse publiée ouvre le bloc. « Bloc » : part des fiches où le relecteur "
               "confirme que la mesure touche ce bloc ; « sens » : réponses publiées justes aux questions de sens du bloc, "
               "quand le relecteur les a ouvertes.", "",
               "| Axe | Fiches | " + " | ".join(f"{n} : bloc | {n} : sens" for n in noms) + " | Accord des modèles (sens) |",
               "|---|---|" + "---|---|" * len(noms) + "---|"]
        for b, d in a["par_axe"].items():
            md.append(f"| {b} | {d['fiches']} | " + " | ".join(
                f"{_cell((d.get(n) or {}).get('bloc'))} | {_cell((d.get(n) or {}).get('sens'))}" for n in noms)
                + f" | {_cell(d.get('accord_modeles_sens'))} |")
    if a["ecarts_consensus"]:
        md += ["", "## Où tous les modèles contredisent la réponse publiée", "",
               "| Mesure | Question | Modèles | Publiée | Humain | Arbitrée |", "|---|---|---|---|---|---|"]
        for e in a["ecarts_consensus"]:
            md.append(f"| {e['titre']} ({e['uid']}) | {e['question']} | {e['consensus']} | {e['publiee']} | {e['humain']} | "
                      f"{'oui' if e['arbitree'] else 'non'} |")
    return "\n".join(md) + "\n"


# --- Commande ----------------------------------------------------------------------------------------------------------
def executer(racine: Path, n: int | None = FICHES, confs: list[tuple[str, str]] | None = None, max_cost: float = 0.0,
             refs_fn=RA.references, appel=None, tirage: str = "aleatoire") -> dict[str, Any]:
    import base_2027 as B
    import comparer_modeles_2027 as CM
    import contexte_2027 as CX
    dossier = racine / RA.dossier_de(tirage)
    sortie = dossier / "llm"
    donnees = json.loads((dossier / "donnees.json").read_text(encoding="utf-8"))
    tirage = json.loads((dossier / "tirage.json").read_text(encoding="utf-8"))
    tires = {x["uid"]: x for x in tirage["fiches"]}
    humaines = RA.lire_reponses(dossier)
    fiches = choisir(donnees, humaines, n)
    questions = donnees.get("questions_v7") or donnees["questions"]   # page passee en v8 : questions v7 figees, cle du cache
    meth = methode(questions)
    confs = confs or list(MODELES)
    cache_path = sortie / "cache.json"
    cache = B.lire_json(cache_path, {})
    items = {f["id"]: item(donnees, f) for f in fiches}
    a_lire = {conf: [items[f["id"]] for f in fiches if meth.cle(conf[0], items[f["id"]], conf[1]) not in cache] for conf in confs}
    estimation = sum(len(v) * COUT_PAR_FICHE.get(c[0], COUT_DEFAUT) for c, v in a_lire.items())
    print(f"{len(fiches)} fiches ({sum(f['id'] in humaines for f in fiches)} relues par un humain, "
          f"{sum(bool((tires.get(f['uid']) or {}).get('arbitree')) for f in fiches)} arbitrees).")
    for c, v in a_lire.items():
        print(f"  {nom(c[0])} ({c[1]}) : {len(fiches) - len(v)} en cache, {len(v)} a lire.")
    print(f"Estimation prudente : {estimation:.2f} $ (plafond {max_cost} $).")
    couts: dict[str, Any] = B.lire_json(sortie / "couts.json", {})   # cumul des runs payes
    if any(a_lire.values()) and max_cost <= 0:
        print("Aucun appel (--max-cost pour lancer) ; analyse des lectures deja en cache.")
    elif any(a_lire.values()):
        import pipeline_scoring_2027 as ps
        from llm_logging_2027 import LLMJournal
        ps.load_env_file(racine / ".env")
        cle_api = os.getenv("OPENROUTER_API_KEY", "").strip()
        if not cle_api:
            raise SystemExit("OPENROUTER_API_KEY manque ; aucun appel lance.")
        reste = max_cost
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        for conf, v in a_lire.items():
            if not v or reste <= 0:
                continue
            journal = LLMJournal(racine / "logs" / f"llm_relecture_{stamp}_{conf[0].split('/')[-1]}.jsonl", secrets=(cle_api,))
            try:
                stats = CX.relire_direct([[x] for x in v], conf[0], conf[1], cle_api, journal, cache, reste,
                                         ecrire=lambda c: B.ecrire_json(cache_path, c), appel=appel,
                                         cout_estime=COUT_PAR_FICHE.get(conf[0], COUT_DEFAUT), methode=meth)
            finally:
                journal.close()
            u = CM.usage(journal.path)
            reste -= u.get("cout", 0.0)
            prec = couts.get(nom(conf[0]), {})
            couts[nom(conf[0])] = {k: round(prec.get(k, 0) + x, 6) for k, x in
                                   {**u, "lues": stats["relues"], "echecs": stats["echecs"]}.items()}
            sortie.mkdir(parents=True, exist_ok=True)
            B.ecrire_json(sortie / "couts.json", couts)
            print(f"  {nom(conf[0])} : {stats['relues']} lues, {stats['echecs']} echecs, cout reel {u.get('cout', 0):.4f} $")
    lectures = {nom(c[0]): {f["id"]: cache[k] for f in fiches if (k := meth.cle(c[0], items[f["id"]], c[1])) in cache}
                for c in confs}
    refs = refs_fn(racine, {f["uid"] for f in fiches})
    a = analyser(donnees, refs, tires, fiches, lectures, humaines)
    if couts:
        a["couts"] = couts
    sortie.mkdir(parents=True, exist_ok=True)
    B.ecrire_json(sortie / "analyse.json", a)
    (sortie / "analyse.md").write_text(markdown(a, couts), encoding="utf-8")
    print(f"Analyse : {sortie / 'analyse.md'}")
    return a
