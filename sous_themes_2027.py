"""Classement des propositions en sous-themes (decision du 2026-12-17, liste dans donnees/sous_themes_2027.json).

Chaque proposition active recoit au plus un sous-theme, choisi par un modele de texte (role « notation » du .env) a
l'aveugle : titre et description sans le nom du candidat, jamais l'identifiant de la mesure. Le sous-theme peut venir d'un
autre theme que celui de la proposition (decision du 2026-12-17) ; « aucun » est une reponse permise.

    python sous_themes_2027.py                                   # plan : mesures a classer, lots, cout estime (gratuit)
    python sous_themes_2027.py --echantillon 300 --graine 1      # plan sur un echantillon reparti par theme
    python sous_themes_2027.py --echantillon 300 --max-cost 0.5  # classe l'echantillon, plafond en dollars (appel payant)
    python sous_themes_2027.py --rapport                         # effectifs, pages possibles, feuille de relecture (gratuit)

Sans --max-cost, aucun appel. Cache par modele, effort, texte aveugle, liste et consigne dans
donnees/cache_sous_themes_2027.json : relancer ne repaie rien, changer la liste ou la consigne relit tout. Rien n'est ecrit
dans la base. Deux usages :
  - la chaine (boussole_2027.py mise-a-jour --complet, ou « sujets ») classe et applique d'elle-meme les seules mesures
    nouvelles ou dont le texte a change (completer_classement) ;
  - ce script reclasse tout apres un changement de liste ou de consigne, avec relecture d'un echantillon avant --appliquer.
"""
from __future__ import annotations

from texte_lecture_2027 import lecture
import argparse
import json
import os
import random
import sys
import urllib.request
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import base_2027 as B
import commun_2027 as rc
import modeles_2027 as M
import programme_corpus_2027 as pc
from commun_2027 import blind_item, blind_names, masquer_alias
from scoring_context_2027 import digest, request_json

METHODE = "sous-themes-v1"
TAILLE_LOT = 20
# Terra (OpenRouter, relevé le 2026-12-17) : 1 $ le million de jetons en entree, 5 $ en sortie ; batch : moitie.
PRIX_ENTREE, PRIX_SORTIE = 1e-6, 5e-6
JETONS_PAR_CARACTERE = 1 / 3.0          # estimation prudente du francais en JSON
JETONS_SORTIE_PAR_MESURE = 32           # identifiant, sous-theme, confiance
JETONS_RAISONNEMENT_PAR_LOT = 400       # effort « low »
CONF_FAIBLE = .6                        # sous ce seuil : a relire en priorite

CONSIGNE = (
    "Tu ranges des propositions de programmes politiques dans une liste de sous-thèmes. Tu ne connais pas leur auteur : "
    "n'utilise aucune connaissance sur les partis ou les candidats, et ne juge pas la position (pour ou contre), seulement le "
    "sujet.\n"
    "Pour chaque proposition de `propositions` (`id`, `theme`, `title`, `description`), choisis dans `sous_themes` le sous-thème "
    "qui est l'objet principal de la mesure. Préfère un sous-thème du même thème ; choisis un sous-thème d'un autre thème "
    "seulement si c'est clairement le sujet principal de la mesure. Réponds `null` si aucun sous-thème ne correspond, si la "
    "mesure est trop générale (un principe, un slogan, plusieurs sujets sans qu'aucun domine) ou si elle ne porte sur aucun "
    "sujet de la liste. Chaque sous-thème est donné avec son `libelle` et, parfois, des `exemples` : ce sont des indications "
    "de sujet, pas une liste fermée.\n"
    "Donne pour chaque proposition une `confiance` entre 0 et 1 (ta certitude que ce sous-thème est le bon, ou que `null` est "
    "le bon choix).\n"
    "Réponds uniquement par l'objet JSON {\"classements\": [{\"id\": \"...\", \"sous_theme\": \"...\", \"confiance\": 0.0}]}, "
    "une entrée par identifiant reçu.")


def fichier_liste(racine: Path) -> Path:
    return racine / "donnees" / "sous_themes_2027.json"


def charger_liste(racine: Path) -> dict[str, Any]:
    liste = B.lire_json(fichier_liste(racine))
    if not liste or not liste.get("sous_themes"):
        raise ValueError(f"{fichier_liste(racine)} absent ou vide.")
    return liste


def rubrique(liste: dict[str, Any]) -> list[dict[str, Any]]:
    """Liste envoyee au modele : identique pour toutes les requetes (le prefixe se met en cache chez le fournisseur)."""
    out = []
    for s in liste["sous_themes"]:
        x = {"id": s["id"], "theme": s["theme"], "libelle": s["label"]}
        if s.get("indice"):
            x["exemples"] = s["indice"]
        out.append(x)
    return out


def schema(liste: dict[str, Any]) -> dict[str, Any]:
    ids = [s["id"] for s in liste["sous_themes"]]
    c = {"type": "object", "additionalProperties": False, "required": ["id", "sous_theme", "confiance"],
         "properties": {"id": {"type": "string"}, "sous_theme": {"type": ["string", "null"], "enum": [*ids, None]},
                        "confiance": {"type": "number"}}}
    return {"type": "object", "additionalProperties": False, "required": ["classements"],
            "properties": {"classements": {"type": "array", "items": c}}}


def requete(modele: str, lot: list[dict[str, Any]], effort: str, liste: dict[str, Any]) -> dict[str, Any]:
    corps = {"sous_themes": rubrique(liste), "propositions": lecture(lot)}
    return {"model": modele, "max_tokens": {"low": 6000, "medium": 10000}.get(effort, 16000), "reasoning": {"effort": effort},
            "response_format": {"type": "json_schema", "json_schema": {"name": "sous_themes", "strict": True,
                                                                        "schema": schema(liste)}},
            "messages": [{"role": "user", "content": CONSIGNE + "\n" + json.dumps(corps, ensure_ascii=False)}]}


def item(m: dict[str, Any], noms: set[str]) -> dict[str, Any]:
    """Texte aveugle de la derniere version : titre et description, sans citation, identifiant court sans nom."""
    v = m["versions"][-1]
    it = blind_item({"id": m["uid"], "theme_id": m.get("theme_id"), "title": v["title"], "description": v["description"]}, noms)
    it.pop("quote", None)
    it = masquer_alias(it)
    it["id"] = rc.short_id(m["historique"]["corpus_id"])
    return it


def cle(modele: str, it: dict[str, Any], effort: str, liste: dict[str, Any]) -> str:
    return digest({"methode": METHODE, "modele": modele, "effort": effort, "item": it, "rubrique": rubrique(liste),
                   "consigne": CONSIGNE})


def lire(reponse: dict[str, Any], lot: list[dict[str, Any]], liste: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Reponse chat -> {id court: {sous_theme, confiance}}. Une entree hors liste ou sans confiance est ecartee."""
    choix = (reponse.get("choices") or [{}])[0]
    if choix.get("finish_reason") != "stop":
        raise ValueError("Reponse interrompue.")
    recus = pc.parse_json_object((choix.get("message") or {}).get("content"), "Sous-themes").get("classements")
    attendus, permis, out = {x["id"] for x in lot}, {s["id"] for s in liste["sous_themes"]}, {}
    for r in recus if isinstance(recus, list) else []:
        if not isinstance(r, dict) or r.get("id") not in attendus or r["id"] in out:
            continue
        st, conf = r.get("sous_theme"), r.get("confiance")
        if (st is not None and st not in permis) or isinstance(conf, bool) or not isinstance(conf, (int, float)) \
                or not 0 <= conf <= 1:
            continue
        out[r["id"]] = {"sous_theme": st, "confiance": round(float(conf), 2)}
    if not out:
        raise ValueError("Aucun classement valide.")
    return out


def mesures_publiees(base: dict[str, Any], export: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Mesures actives ou non reprises (publiees avec une marque) ; avec l'export, seulement celles qu'il publie."""
    publiees = {p["id"] for p in (export or {}).get("proposals") or []} if export else None
    return [m for m in base["mesures"] if m.get("statut") in ("active", "non_reprise") and (publiees is None or m["uid"] in publiees)]


def echantillon(mesures: list[dict[str, Any]], n: int, graine: int) -> list[dict[str, Any]]:
    """n mesures reparties a parts egales entre les themes (tirage reproductible), les plus petits themes entiers d'abord."""
    par = defaultdict(list)
    for m in mesures:
        par[m.get("theme_id")].append(m)
    rng, out = random.Random(graine), []
    themes = sorted(par, key=lambda t: (len(par[t]), str(t)))
    reste = n
    for i, t in enumerate(themes):
        part = min(len(par[t]), -(-reste // (len(themes) - i)))
        out += rng.sample(par[t], part)
        reste -= part
    return out


def lots(items: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    return [items[i:i + TAILLE_LOT] for i in range(0, len(items), TAILLE_LOT)]


def a_classer(mesures: list[dict[str, Any]], noms: set[str], modele: str, effort: str, liste: dict[str, Any],
              cache: dict[str, Any]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    out = []
    for m in mesures:
        it = item(m, noms)
        if cle(modele, it, effort, liste) not in cache:
            out.append((m, it))
    return out


def estimation(modele: str, effort: str, liste: dict[str, Any], paquets: list[list[dict[str, Any]]]) -> dict[str, float]:
    entree = sum(len(json.dumps(requete(modele, p, effort, liste), ensure_ascii=False)) for p in paquets) * JETONS_PAR_CARACTERE
    sortie = sum(JETONS_SORTIE_PAR_MESURE * len(p) + JETONS_RAISONNEMENT_PAR_LOT for p in paquets)
    direct = entree * PRIX_ENTREE + sortie * PRIX_SORTIE
    return {"jetons_entree": round(entree), "jetons_sortie": round(sortie), "direct": round(direct, 2),
            "batch": round(direct / 2, 2)}


def classer_direct(paquets: list[list[dict[str, Any]]], modele: str, effort: str, liste: dict[str, Any], cle_api: str,
                   journal: Any, cache: dict[str, Any], max_cost: float, cout_lot: float, appel=None) -> dict[str, int]:
    from update_corpus_2027 import journal_cost
    appel = appel or request_json
    stats, estime = {"lots": 0, "echecs": 0, "classees": 0, "arret_plafond": 0}, 0.0
    for lot in paquets:
        depense = max(estime, journal_cost(journal.path) if journal is not None else 0.0)
        if depense + cout_lot > max_cost:
            stats["arret_plafond"] = 1
            break
        estime = depense + cout_lot
        req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",
                                     data=json.dumps(requete(modele, lot, effort, liste), ensure_ascii=False).encode("utf-8"),
                                     headers={"Authorization": "Bearer " + cle_api, "Content-Type": "application/json"})
        stats["lots"] += 1
        try:
            res = lire(appel(req, 300, journal=journal, stage="sous_themes", proposal_ids=[x["id"] for x in lot]), lot, liste)
        except (OSError, ValueError, KeyError) as exc:
            stats["echecs"] += 1
            print(f"ERREUR sous-themes ({len(lot)} mesures) : {exc}", file=sys.stderr)
            continue
        for x in lot:
            if x["id"] in res:
                cache[cle(modele, x, effort, liste)] = res[x["id"]]
                stats["classees"] += 1
    return stats


def empreinte_texte(m: dict[str, Any]) -> str:
    """Texte courant. Après un « retour » (tri_q3_2027), celui qui a été écarté : le sujet et les rattachements ont été décidés dessus et le site
    les montre déjà avec le texte revenu."""
    v = m["versions"][-1]
    if v.get("nature") == "retour":
        v = m["versions"][-2]
    return digest([v.get("title"), v.get("description")])[:16]


def classement(mesures: list[dict[str, Any]], noms: set[str], modele: str, effort: str, liste: dict[str, Any],
               cache: dict[str, Any]) -> dict[str, list[Any]]:
    """uid -> [sous-theme ou None, empreinte du texte classe], puis les corrections de relecture de la liste."""
    out = {}
    for m in mesures:
        r = cache.get(cle(modele, item(m, noms), effort, liste))
        if r is not None:
            out[m["uid"]] = [r["sous_theme"], empreinte_texte(m)]
    for uid, sid in (liste.get("corrections") or {}).items():
        if uid in out:
            out[uid][0] = sid
    return out


def fichier_classement(racine: Path) -> Path:
    return racine / "donnees" / "classement_sous_themes_2027.json"


def a_completer(base: dict[str, Any], lus: dict[str, list[Any]], export: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Mesures publiables sans classement a jour : nouvelles, ou dont le texte a change. Un doublon possible
    (rapprochement incertain) que l'export precedent ne publie pas attend sa validation."""
    publiees = {p["id"] for p in (export or {}).get("proposals") or []}
    return [m for m in mesures_publiees(base, None)
            if (m["uid"] in publiees or not any(f["motif"] == "rapprochement_incertain" for f in m.get("file") or []))
            and (lus.get(m["uid"]) or [None, None])[1] != empreinte_texte(m)]


def completer_classement(racine: Path, base: dict[str, Any], max_cost: float = 0.0, appel=None) -> dict[str, Any] | None:
    """Etape de la chaine : classe les seules mesures nouvelles ou modifiees et les ajoute au classement applique. Le cache
    sert d'abord ; sans plafond, aucun appel, seulement le compte. None sans liste de sous-themes."""
    if not fichier_liste(racine).exists():
        return None
    lus = B.lire_json(fichier_classement(racine), {}) or {}
    manquantes = a_completer(base, lus, B.lire_json(racine / "donnees" / "donnees_interface_2027.json"))
    stats: dict[str, Any] = {"a_classer": 0, "appliquees": 0, "estimation": 0.0}
    if not manquantes:
        return stats
    M.charger_env(racine)
    modele, effort = M.modele("notation"), M.modele("effort_notation")
    liste = charger_liste(racine)
    cache_path = racine / "donnees" / "cache_sous_themes_2027.json"
    cache = B.lire_json(cache_path, {}) or {}
    noms = blind_names(base.get("candidates") or [])
    todo = a_classer(manquantes, noms, modele, effort, liste, cache)
    paquets = lots([it for _, it in todo])
    stats["a_classer"] = len(todo)
    if paquets:
        stats["estimation"] = estimation(modele, effort, liste, paquets)["direct"]
    if todo and max_cost > 0:
        cle_api = os.getenv("OPENROUTER_API_KEY", "").strip()
        if not cle_api:
            raise ValueError("OPENROUTER_API_KEY manque ; aucun appel lance.")
        from llm_logging_2027 import LLMJournal
        from update_corpus_2027 import journal_cost
        journal = LLMJournal(secrets=(cle_api,))
        try:
            stats.update(classer_direct(paquets, modele, effort, liste, cle_api, journal, cache, max_cost,
                                        stats["estimation"] / len(paquets), appel))
            stats["cout"] = round(journal_cost(journal.path), 4)
        finally:
            B.ecrire_json(cache_path, cache)
            journal.close()
    nouveaux = classement(manquantes, noms, modele, effort, liste, cache)
    if nouveaux:
        lus.update(nouveaux)
        B.ecrire_json(fichier_classement(racine), lus, compact=True)
        stats["appliquees"] = len(nouveaux)
    return stats


def completer_export(export: dict[str, Any], base: dict[str, Any], donnees: Path) -> int:
    """Pose `st` sur les lignes de l'export et la liste `sous_themes` (nom affiche, page publiable). Sans appel ; sans
    classement applique, l'export ne change pas. Une mesure dont le texte a change depuis son classement n'a pas de `st`."""
    fichier, liste_f = donnees / "classement_sous_themes_2027.json", donnees / "sous_themes_2027.json"
    rows = export.get("proposals") or []
    for r in rows:
        r.pop("st", None)
    export.pop("sous_themes", None)
    if not fichier.exists() or not liste_f.exists():
        return 0
    lus = json.loads(fichier.read_text(encoding="utf-8"))
    liste = json.loads(liste_f.read_text(encoding="utf-8"))
    etiquettes = {s["id"]: s for s in liste["sous_themes"]}
    mesures = {m["uid"]: m for m in base["mesures"]}
    effectifs, candidats, presents = Counter(), defaultdict(set), set()
    for r in rows:
        sid, marque = lus.get(r.get("id")) or (None, None)
        if sid in etiquettes and r.get("id") in mesures and empreinte_texte(mesures[r["id"]]) == marque:
            r["st"] = sid
            presents.add(sid)
            if not r.get("ro"):   # une reprise ou une fiche incluse n'aide pas un sujet a avoir sa page (roles_2027)
                effectifs[sid] += 1
                candidats[sid].add(r.get("c"))
    regles = liste["regles"]
    export["sous_themes"] = [
        {"id": i, "t": s["theme"], "label": s.get("titre") or s["label"],
         "page": len(candidats[i]) >= regles["page_candidats_min"] and effectifs[i] >= regles["page_propositions_min"]}
        for i, s in etiquettes.items() if i in presents]
    return sum(1 for r in rows if r.get("st"))


def rapport(base: dict[str, Any], mesures: list[dict[str, Any]], noms: set[str], modele: str, effort: str,
            liste: dict[str, Any], cache: dict[str, Any], n_feuille: int, graine: int) -> tuple[dict[str, Any], str]:
    """Effectifs et feuille de relecture a partir du cache seulement (gratuit)."""
    seuils = liste["regles"]
    etiquettes = {s["id"]: s for s in liste["sous_themes"]}
    lus = []
    for m in mesures:
        r = cache.get(cle(modele, item(m, noms), effort, liste))
        if r is not None:
            lus.append((m, r))
    par = defaultdict(list)
    for m, r in lus:
        par[r["sous_theme"]].append((m, r))
    pages, resume = [], []
    for sid, rows in sorted(par.items(), key=lambda kv: -len(kv[1])):
        cands = {m["candidate_id"] for m, _ in rows}
        ok = sid is not None and len(cands) >= seuils["page_candidats_min"] and len(rows) >= seuils["page_propositions_min"]
        resume.append((sid, len(rows), len(cands), ok))
        if ok:
            pages.append(sid)
    faibles = sum(1 for _, r in lus if r["confiance"] < CONF_FAIBLE)
    rng = random.Random(graine)
    feuille = rng.sample(lus, min(n_feuille, len(lus)))
    texte = [f"# Classement en sous-themes : feuille de relecture ({date.today().isoformat()})", "",
             f"Methode `{METHODE}`, modele `{modele}`, effort `{effort}`. {len(lus)} mesures classees sur {len(mesures)} "
             f"concernees ; {faibles} sous {CONF_FAIBLE} de confiance ; {sum(1 for _, r in lus if r['sous_theme'] is None)} sans "
             "sous-theme.", "",
             f"Pour chacune : le titre, la description, le sous-theme choisi et sa confiance. Ecrire **ok**, ou le bon sous-theme "
             "(identifiant de la liste), ou **aucun**.", ""]
    for i, (m, r) in enumerate(feuille, 1):
        v = m["versions"][-1]
        s = etiquettes.get(r["sous_theme"])
        texte += [f"{i}. **{v['title']}** ({m.get('theme_id')}, `{m['uid']}`)",
                  f"   {v['description'][:300]}",
                  f"   -> `{r['sous_theme']}` {('· ' + s['label']) if s else '(aucun)'} · confiance {r['confiance']} · reponse : ", ""]
    stats = {"classees": len(lus), "concernees": len(mesures), "confiance_faible": faibles,
             "sans_sous_theme": sum(1 for _, r in lus if r["sous_theme"] is None), "sous_themes_utilises": len(par) - (None in par),
             "sous_themes_avec_page": len(pages),
             "sans_aucune_mesure": sorted(set(etiquettes) - set(par))}
    return stats, "\n".join(texte)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--racine", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--echantillon", type=int, default=0, help="n mesures reparties entre les themes (defaut : toutes)")
    ap.add_argument("--graine", type=int, default=1)
    ap.add_argument("--max-cost", type=float, default=0.0, help="plafond en dollars ; sans lui, aucun appel")
    ap.add_argument("--rapport", action="store_true", help="effectifs et feuille de relecture depuis le cache (gratuit)")
    ap.add_argument("--feuille", type=int, default=60, help="taille de la feuille de relecture")
    ap.add_argument("--modele"), ap.add_argument("--effort")
    ap.add_argument("--appliquer", action="store_true", help="ecrit le classement lu par l'export (gratuit)")
    args = ap.parse_args(argv)
    racine = Path(args.racine)
    M.charger_env(racine)
    modele, effort = M.choisir("notation", args.modele), M.choisir("effort_notation", args.effort)
    liste = charger_liste(racine)
    base = B.lire_json(racine / "donnees" / "base_2027.json")
    if base is None:
        raise ValueError("donnees/base_2027.json absent.")
    cache_path = racine / "donnees" / "cache_sous_themes_2027.json"
    cache = B.lire_json(cache_path, {}) or {}
    noms = blind_names(base.get("candidates") or [])
    mesures = mesures_publiees(base, B.lire_json(racine / "donnees" / "donnees_interface_2027.json"))
    if args.echantillon:
        mesures = echantillon(mesures, args.echantillon, args.graine)
    applique = B.lire_json(fichier_classement(racine), {}) or {}
    a_jour = {m["uid"] for m in mesures if (applique.get(m["uid"]) or [None, None])[1] == empreinte_texte(m)}
    if args.appliquer:
        lus = classement(mesures, noms, modele, effort, liste, cache)
        # la cle du cache contient la liste : apres un changement de liste, le cache ne rend plus rien
        perdues = len(a_jour - set(lus))
        if perdues or args.echantillon and applique:
            raise ValueError(f"Refus : le cache ne couvre que {len(lus)} mesures et effacerait {perdues} classements valables. "
                             "Le classement en place reste inchange ; les seules nouveautes passent par « boussole_2027.py sujets ».")
        B.ecrire_json(fichier_classement(racine), lus, compact=True)
        print(f"Classement ecrit pour {len(lus)} mesures sur {len(mesures)} ; « mise-a-jour » le reporte dans l'export.")
        return 0
    if args.rapport:
        stats, feuille = rapport(base, mesures, noms, modele, effort, liste, cache, args.feuille, args.graine)
        sortie = racine / "runs" / f"sous_themes_{date.today().isoformat()}.md"
        sortie.parent.mkdir(parents=True, exist_ok=True)
        sortie.write_text(feuille, encoding="utf-8")
        print(json.dumps(stats, ensure_ascii=False, indent=1))
        print(f"Feuille de relecture : {sortie}")
        return 0
    todo = a_classer(mesures, noms, modele, effort, liste, cache)
    paquets = lots([it for _, it in todo])
    est = estimation(modele, effort, liste, paquets)
    print(f"Modele {modele} (effort {effort}) ; liste de {len(liste['sous_themes'])} sous-themes.")
    print(f"{len(mesures)} mesures concernees, {len(mesures) - len(todo)} deja classees (cache), {len(todo)} a classer en "
          f"{len(paquets)} lots de {TAILLE_LOT}.")
    nb = lambda n: f"{n:,}".replace(",", " ")
    if todo and len(a_jour) == len(mesures):
        print("Toutes ces mesures ont deja un classement applique et a jour : les relire n'est pas necessaire, et leur "
              "classement valide ne changerait qu'avec --appliquer.")
    print(f"Estimation : environ {nb(est['jetons_entree'])} jetons en entree, {nb(est['jetons_sortie'])} en sortie : "
          f"{est['direct']} $ en direct, {est['batch']} $ en batch (prix Terra du 2026-12-17, prefixe non mis en cache : "
          "borne haute).")
    if args.max_cost <= 0 or not todo:
        print("Plan seulement : aucun appel (ajouter --max-cost X pour classer)." if todo else "Rien a classer.")
        return 0
    cle_api = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not cle_api:
        raise ValueError("OPENROUTER_API_KEY manque ; aucun appel lance.")
    from llm_logging_2027 import LLMJournal
    from update_corpus_2027 import journal_cost
    journal = LLMJournal(secrets=(cle_api,))
    try:
        cout_lot = est["direct"] / max(len(paquets), 1)
        stats = classer_direct(paquets, modele, effort, liste, cle_api, journal, cache, args.max_cost, cout_lot)
        B.ecrire_json(cache_path, cache)
        print(f"Classement direct : {json.dumps(stats)} ; depense reelle {journal_cost(journal.path):.4f} $.")
    finally:
        journal.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
