"""Controle de la base, sans appel ni modification (etape gratuite « controle » de mise-a-jour).

Les tests portent sur le code, pas sur les donnees : un defaut d'integration ancien a donne a 37 mesures le texte d'un
autre engagement sans que rien ne le signale (2026-12-14, runs/diagnostic_preuves_melangees.md). Quatre signalements,
a relire a la main :
- derive : le texte courant n'a presque plus de mot commun, citation principale comprise, avec la premiere version (ou
  avec la derniere reparation : une reparation n'est pas une derive) ;
- citation : une citation de la version courante sans mot commun avec le texte, ni courant ni d'origine ;
- doublon : des mesures actives d'un meme candidat a la description identique ;
- role : une reprise, une fiche incluse ou sans mesure dont un texte a change depuis la decision (roles_2027).

Seuils mesures sur la base le 2026-12-14 (15 400 mesures) : la regle de derive retrouvait 34 des 37 mesures detournees
avant reparation et en signalait 6 ensuite ; citations 11 (6 des 7 etrangeres retrouvees avant), groupes identiques 14. Seuls les cas apparus depuis le dernier
passage sont mis en avant (etat : donnees/controle_base_2027.json) ; le rapport complet est dans runs/.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import base_2027 as B
import rapprochement_2027 as R

SEUIL_DERIVE = .2    # part des racines communes (rapportee au plus petit des deux textes) en dessous de laquelle c'est une derive
RACINE = 5           # lettres gardees de chaque mot significatif : « retraite » et « retraites » se rejoignent
MONTRES = 20         # nouveaux cas listes dans le bilan ; tous sont dans le rapport
GENRES = {"derive": "texte éloigné de sa première version", "citation": "citation sans lien avec sa mesure",
          "doublon": "description identique entre mesures actives",
          "role": "répétition ou absence de mesure à redécider"}
PUBLIEES = ("active", "non_reprise")


def racines(*textes: Any) -> set[str]:
    # l'apostrophe typographique est effacee par normaliser : « l’école » donnerait « lecole », sans lien avec « école »
    return {w[:RACINE] for t in textes for w in R.mots(R.normaliser(str(t or "").replace("’", " ")))}


def _citation(e: dict[str, Any] | None) -> str:
    return " ".join(str((e or {}).get("quote") or "").split())


def _principale(v: dict[str, Any]) -> str:
    return _citation((v.get("sources") or [None])[0])


def _cas(genre: str, uids: list[str], cles: list[str], detail: str) -> dict[str, Any]:
    return {"genre": genre, "uids": uids, "cles": cles, "detail": detail}


def derives(mesures: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cas = []
    for m in mesures:
        versions = m["versions"]
        if m["statut"] not in PUBLIEES or len(versions) < 2:
            continue
        ref = next((v for v in reversed(versions) if v.get("nature") == "reparation"), versions[0])
        cur = versions[-1]
        a = racines(ref.get("title"), ref.get("description"), _principale(ref))
        b = racines(cur.get("title"), cur.get("description"), _principale(cur))
        if not (a and b) or len(a & b) / min(len(a), len(b)) >= SEUIL_DERIVE:
            continue
        if R._memes_mots(R.normaliser(_principale(ref)), R.normaliser(_principale(cur))):
            continue
        score = R.similarite(R.empreinte_texte(ref.get("title"), ref.get("description")),
                             R.empreinte_texte(cur.get("title"), cur.get("description")))
        if score >= R.SEUIL_PASSAGE:
            continue
        cas.append(_cas("derive", [m["uid"]], [f"derive:{m['uid']}:{B.empreinte(cur.get('title'), cur.get('description'))}"],
                        f"« {ref.get('title')} » (version {ref.get('n')}) → « {cur.get('title')} » "
                        f"(version {cur.get('n')}, similarité {score:.2f})"))
    return cas


def citations(mesures: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Les preuves de fiche detaillee ne sont pas jugees ; les anciennes qui les suivent le sont aussi contre la premiere
    version, dont elles viennent."""
    cas = []
    for m in mesures:
        if m["statut"] not in PUBLIEES:
            continue
        cur, origine = m["versions"][-1], m["versions"][0]
        texte = racines(cur.get("title"), cur.get("description"), origine.get("title"), origine.get("description"))
        if not texte:
            continue
        vues: set[str] = set()
        for e in cur.get("sources") or []:
            quote = _citation(e)
            mots = racines(quote)
            if e.get("fiche") or not mots or mots & texte or R.normaliser(quote) in vues:
                continue
            vues.add(R.normaliser(quote))
            cas.append(_cas("citation", [m["uid"]], [f"citation:{m['uid']}:{B.empreinte(quote, None)}"],
                            f"« {cur.get('title')} » ← « {quote[:200]} »"))
    return cas


def doublons(mesures: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groupes: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for m in mesures:
        texte = R.normaliser(m["versions"][-1].get("description"))
        if m["statut"] == "active" and texte:
            groupes.setdefault((m["candidate_id"], texte), []).append(m)
    cas = []
    for (_, texte), membres in groupes.items():
        if len(membres) < 2:
            continue
        uids = sorted(m["uid"] for m in membres)
        marque = B.empreinte(texte, None)  # une cle par membre : une mesure qui rejoint le groupe le rend nouveau
        cas.append(_cas("doublon", uids, [f"doublon:{u}:{marque}" for u in uids],
                        f"« {membres[0]['versions'][-1].get('description')} »"))
    return cas


def roles(base: dict[str, Any], donnees: Path) -> list[dict[str, Any]]:
    """Decisions de roles_2027 qui ne s'appliquent plus : en attendant, la proposition pese de nouveau."""
    import roles_2027 as RO
    decisions = RO.charger(donnees)
    if decisions is None:
        return []
    par = {m["uid"]: m for m in base["mesures"]}
    _, a_relire = RO.valables(decisions, base)
    return [_cas("role", [u], [f"role:{u}:{B.empreinte(par[u]['versions'][-1].get('title'), str(par[u]['versions'][-1].get('description')) + motif)}"],
                 f"{decisions[u]['role']} ; {motif}") for u, motif in sorted(a_relire.items())]


def controler(base: dict[str, Any], donnees: Path | None = None) -> list[dict[str, Any]]:
    mesures = base["mesures"]
    return [*derives(mesures), *citations(mesures), *doublons(mesures), *(roles(base, donnees) if donnees else [])]


def _ligne(x: dict[str, Any]) -> str:
    return f"{', '.join(f'`{u}`' for u in x['uids'])} : {x['detail']}"


def rapport(cas: list[dict[str, Any]], date: str, premier: bool) -> str:
    nouveaux = sum(x["nouveau"] for x in cas)
    lignes = ["# Contrôle de la base", "", f"{date}. {len(cas)} cas à relire, dont {nouveaux} nouveaux"
              + (" (premier passage)." if premier else " depuis le dernier passage."),
              "Signalements seulement : la base n'est pas modifiée, et un cas peut être une reformulation légitime."]
    for genre, titre in GENRES.items():
        siens = sorted((x for x in cas if x["genre"] == genre), key=lambda x: (not x["nouveau"], x["uids"]))
        lignes += ["", f"## {titre[0].upper()}{titre[1:]} : {len(siens)}"]
        if siens:
            lignes.append("")
            lignes += [f"- {'**nouveau** ' if x['nouveau'] else ''}{_ligne(x)}" for x in siens]
    return "\n".join(lignes) + "\n"


def passer(base: dict[str, Any], etat: Path, fichier: Path, depuis: str | None = None, date: str | None = None) -> dict[str, Any]:
    """Controle la base, ecrit le rapport et retient les cas vus (la base n'est pas touchee).

    Un cas est nouveau s'il n'etait pas au dernier passage ; `depuis` (debut de la chaine complete, qui controle
    plusieurs fois) garde nouveaux ceux apparus a un passage intermediaire du meme run."""
    date = date or B.maintenant()
    ancien = B.lire_json(etat)
    vus = (ancien or {}).get("cas", {})
    cas = controler(base, etat.parent)
    retenus: dict[str, str] = {}
    for x in cas:
        for cle in x["cles"]:
            retenus[cle] = vus.get(cle, date)
        x["nouveau"] = any(cle not in vus or bool(depuis) and vus[cle] >= depuis for cle in x["cles"])
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(rapport(cas, date, ancien is None), encoding="utf-8")
    B.ecrire_json(etat, {"le": date, "cas": retenus})
    par_genre = Counter(x["genre"] for x in cas)
    nouveaux = [x for x in cas if x["nouveau"]]
    return {"cas": {g: par_genre[g] for g in GENRES}, "total": len(cas), "nouveaux": len(nouveaux),
            "premier_passage": ancien is None, "rapport": str(fichier),
            "a_voir": [f"{GENRES[x['genre']]} : {_ligne(x)}" for x in nouveaux[:MONTRES]]}
