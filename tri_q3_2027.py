"""Tri des textes modifiés et des doublons possibles avant la renotation q3 (décision d'Olivier, 28 décembre 2026).

Pour chaque proposition de `donnees/tri_q3_2027.json` :
- nouveau : le texte courant remplace celui du site ;
- ancien  : le texte du site redevient le texte courant (nouvelle version « retour »). `complete` garde l'empreinte du texte écarté : une
  collecte qui le relit à l'identique ne le remet pas. Son sujet et ses rattachements le suivent (`sous_themes_2027.empreinte_texte`) ;
             `version` choisit un autre texte de la même fiche ;
- publier : une proposition cachée comme doublon possible paraît ;
- rattacher : elle paraît, avec sa source et sa citation, mais renvoie à la fiche qui compte (`role`, `vers` : roles_2027) et ne pèse pas ;
- toute autre valeur : rien ne change.
« nouveau », « publier » et « rattacher » sont des décisions « tri », jamais « validation » : la fiche ne dit pas qu'une personne a relu.
`separees` : un engagement écrasé par un autre dans la même fiche redevient une fiche. `roles` : rattachements à changer, ou à garder malgré un
texte reformulé ; `rattachements_tombes`, dans le résultat, dit ceux qui ne tiennent plus. `acceptes` : phrases qui peuvent ne plus être citées,
avec la raison ; toute autre phrase perdue (conservation_2027) arrête l'application.

Chaque décision garde l'empreinte de ce qui a été lu (`vu`). Si la base a changé depuis, `plan` dit quelles décisions sont à reprendre et lesquelles
manquent, et rien ne s'applique. Une décision `a_confirmer` par Olivier arrête aussi l'application.

À lancer juste avant la renotation : jusqu'à sa fin, l'export local montre les nouveaux textes avec leurs anciennes notes. Ne rien publier entre
les deux. Aucun appel.

    python tri_q3_2027.py preparer FICHIER --etat DOSSIER [--reponses R.json] [--corrections C.json]   # écrit donnees/tri_q3_2027.json (dépôt)
        # DOSSIER : la base et l'export sur lesquels les décisions ont été prises
    python tri_q3_2027.py plan --racine DOSSIER                         # ce qui changerait
    python tri_q3_2027.py appliquer --racine DOSSIER                    # copie nommée, vérification, puis écriture
    python tri_q3_2027.py annuler --racine DOSSIER                      # remet l'état d'avant, tant que rien d'autre n'a changé
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import sys
import types
from collections import Counter
from pathlib import Path
from typing import Any

import application_q2_2027 as AQ
import base_2027 as B
import conservation_2027 as CO
import rapprochement_2027 as RP
import roles_2027 as RO
import sous_themes_2027 as ST

FICHIER = Path(__file__).resolve().parent / "donnees" / "tri_q3_2027.json"
AUTEUR = "tri-q3"
TEXTE, CACHEE = ("nouveau", "ancien"), ("publier", "rattacher")
# Ce qu'une ligne de l'export doit garder quand sa mesure n'est pas triée ; `px` (même sujet ailleurs) dépend des autres propositions.
VOISINAGE = frozenset({"px"})
# Une réponse d'Olivier admet ces corrections : « déjà dite » veut bien dire rattachée à celle qui le dit.
COMPATIBLES = {"egal": (*TEXTE, *CACHEE), "?": (*TEXTE, *CACHEE), "deja": ("deja", "rattacher")}


def preparer(tri: dict[str, Any], reponses: dict[str, Any] | None = None, corrections: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Décisions à appliquer. Une réponse d'Olivier l'emporte ; « je ne sais pas » laisse la proposition comme elle est. Une correction qui la
    contredit est refusée, sauf si elle attend sa confirmation (`a_confirmer`) ou l'a reçue (`accord`)."""
    lignes = {x["uid"]: x for x in [*tri["revision"], *tri["doublons"]]}
    relues = {r["id"]: r for r in (reponses or {}).get("reponses") or [] if r.get("choix")}
    if inconnues := set(relues) - set(lignes):
        raise ValueError(f"Réponses sur des propositions absentes du tri : {sorted(inconnues)[:3]}")
    out = {}
    for u, x in lignes.items():
        d, choix = x["decision"], (relues.get(u) or {}).get("choix")
        if choix and choix != "egal":
            d = "attente" if choix == "?" else choix
        k = (corrections or {}).get(u) or {}
        if k and choix and k["decision"] != choix and k["decision"] not in COMPATIBLES.get(choix, ()) and not (k.get("a_confirmer") or k.get("accord")):
            raise ValueError(f"{u} : la correction ({k['decision']}) contredit la réponse d'Olivier ({choix}).")
        d = k.get("decision", d)
        if d not in (TEXTE if "avant" in x else (*CACHEE, "deja")) and d not in ("attente", "relire") or (d == "rattacher") != bool(k.get("vers")):
            raise ValueError(f"{u} : décision impossible ({d}).")
        out[u] = {"decision": d, "raison": k.get("raison") or (x["raison"] if d == x["decision"] else "réponse d'Olivier"), **({"relue": True} if choix else {}),
                  **{c: k[c] for c in ("role", "vers", "version", "a_confirmer", "accord") if k.get(c)}}
    if inconnues := set(corrections or {}) - set(lignes):
        raise ValueError(f"Corrections sur des propositions absentes du tri : {sorted(inconnues)[:3]}")
    for u, x in lignes.items():   # un texte découpé et ses morceaux cachés vont ensemble
        for v in x.get("paquet") or []:
            if out[u]["decision"] != "nouveau" and out[v]["decision"] == "publier" and not out[v].get("relue"):
                out[v] = {"decision": "attente", "raison": f"son ancien texte reste entier dans {u}"}
            elif out[u]["decision"] == "nouveau" and out[v]["decision"] not in CACHEE:
                raise ValueError(f"{u} : son texte est découpé, mais le morceau {v} ne serait pas publié.")
    return out


def _lu(t: Any) -> str:
    return (B.ei.short(t, 800) or "").casefold()


def version_publiee(m: dict[str, Any], ligne: dict[str, Any]) -> dict[str, Any]:
    """Version de la mesure dont le site montre le texte. Sans correspondance exacte : refus."""
    titre, desc = B.empreinte(B.original(ligne, "title"), None), _lu(B.original(ligne, "desc"))
    for v in reversed(m["versions"]):
        if B.empreinte(v.get("title"), None) == titre and _lu(v.get("description")) == desc:
            return v
    raise ValueError(f"{m['uid']} : le texte du site ne correspond à aucune version.")


def _publie(r: dict[str, Any] | None) -> str | None:
    return B.empreinte(B.original(r, "title"), str([_lu(B.original(r, "desc")), B.original(r, "quote")])) if r else None


def _vu(m: dict[str, Any], r: dict[str, Any] | None) -> list[Any]:
    """Ce qu'une décision a comparé : le texte courant et celui du site."""
    return [m["versions"][-1]["empreinte"], _publie(r)]


def marquer(tri: dict[str, Any], base: dict[str, Any], export: dict[str, Any]) -> dict[str, Any]:
    """Pose les empreintes de l'état sur lequel les décisions ont été prises."""
    mesures, lignes = {m["uid"]: m for m in base["mesures"]}, {r["id"]: r for r in export["proposals"]}
    for u, x in tri["decisions"].items():
        x["vu"] = _vu(mesures[u], lignes.get(u))
    for x in tri["separees"]:
        x["vu"] = _vu(mesures[x["de"]], lignes.get(x["de"]))
    lies = {u for x in _rattachements(tri).values() for u in x["vers"]} | set(tri["roles"])
    return {**tri, "lies": {u: ST.empreinte_texte(mesures[u]) for u in sorted(lies)}}


def _rattachements(tri: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """uid -> rôle et fiches visées : doublons qui paraissent, et rattachements existants à changer."""
    return {**{u: x for u, x in tri["decisions"].items() if x["decision"] == "rattacher"}, **tri["roles"]}


def etat(base: dict[str, Any], export: dict[str, Any], tri: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Ce qui a bougé depuis le tri. `a_reprendre` : décision prise sur un autre état ; `jamais_triees` : textes changés ou doublons apparus depuis."""
    mesures, lignes = {m["uid"]: m for m in base["mesures"]}, {r["id"]: r for r in export["proposals"]}
    bloquees = {m["uid"] for m in base["mesures"] if m["statut"] not in ("rejetee", "remplacee") and {f["motif"] for f in m.get("file") or []} & B.BLOQUANTS}
    out = {}
    for u, x in tri["decisions"].items():
        m, r = mesures.get(u), lignes.get(u)
        if x["decision"] not in (*TEXTE, *CACHEE):
            continue
        if m is None or u not in bloquees or (x["decision"] in TEXTE) != (r is not None) or (r and r.get("badge") != "en_revision" and not r.get("revision")):
            out[u] = "n'est plus en attente"
        elif x.get("vu") and x["vu"] != _vu(m, r):
            out[u] = "le texte a changé"
    for x in tri["separees"]:
        m = mesures.get(x["de"])
        if m is None or x["vu"] != _vu(m, lignes.get(x["de"])):
            out[x["de"]] = "la fiche à séparer a changé"
    for u, e in tri["lies"].items():
        if u not in mesures or mesures[u]["statut"] not in ("active", "non_reprise") or ST.empreinte_texte(mesures[u]) != e:
            out[u] = "la fiche rattachée ou de référence a changé"
    return {"a_reprendre": out, "jamais_triees": {u: mesures[u]["versions"][-1]["title"] for u in sorted(bloquees - set(tri["decisions"]))}}


def _identifiant(m: dict[str, Any], n: int) -> str:
    """Identifiant du corpus qui a donné la version `n`. L'intégration écrit les rattachements et les versions dans le même ordre."""
    if n == 1:
        return m["historique"]["corpus_id"]
    date = m["versions"][n - 1]["date"]
    soeurs = [v["n"] for v in m["versions"] if v["date"] == date and v["n"] > 1]
    ids = [r["corpus_id"] for r in m.get("rapprochements") or [] if r["date"] == date]
    if len(ids) != len(soeurs):
        raise ValueError(f"{m['uid']} : identifiant de la version {n} introuvable.")
    return ids[soeurs.index(n)]


def separer(base: dict[str, Any], x: dict[str, Any], date: str) -> str:
    """Nouvelle fiche, depuis une version écrasée (`version`) ou un morceau de citation jamais extrait (`texte` : titre, resume, citation).
    Elle garde sa source et emporte son identifiant du corpus : la prochaine collecte la reconnaît, au lieu de la rendre à l'ancienne fiche."""
    m = next(y for y in base["mesures"] if y["uid"] == x["de"])
    cand, h = m["candidate_id"], m["historique"]
    n = base["compteurs"][cand] = base["compteurs"].get(cand, 0) + 1
    uid, trace = f"m-{cand}-{n:04d}", {"uid": m["uid"], "date": date}
    if x.get("version"):
        v = m["versions"][x["version"] - 1]
        titre, resume, sources, cid = v["title"], v["description"], copy.deepcopy(v["sources"]), _identifiant(m, x["version"])
        trace["version"] = v["n"]
        if cid == h["corpus_id"]:   # l'ancienne fiche garde l'identifiant de son texte courant
            h["corpus_id"] = _identifiant(m, len(m["versions"]))
            if h["corpus_id"] == cid:
                raise ValueError(f"{m['uid']} : un seul identifiant pour deux textes.")
        h["alias"] = [a for a in h.get("alias") or [] if a not in (cid, h["corpus_id"])]
        h.setdefault("alias_retires", []).append(cid)
    else:
        titre, resume, q = (x["texte"][k] for k in ("titre", "resume", "citation"))
        s = next((s for v in reversed(m["versions"]) for s in v["sources"] if q in (s.get("quote") or "")), None)
        if s is None:
            raise ValueError(f"{m['uid']} : « {q[:60]} » n'est dans aucune de ses citations.")
        s, i = copy.deepcopy(s), s["quote"].index(q)
        sources, cid = [{**s, "quote": q, **({"start": s["start"] + i, "end": s["start"] + i + len(q)} if s.get("start") is not None else {})}], f"tri-q3-{uid}"
    s = sources[0]
    p = {**copy.deepcopy(m["proposition"]), "id": cid, "title": titre, "description": resume, "context": None, "source_evidence": sources,
         "source_url": s.get("source_url"), "source_title": s.get("source_title"), "source_date": s.get("source_date"), "source_page": s.get("page")}
    base["mesures"].append({
        "uid": uid, "candidate_id": cand, "theme_id": m["theme_id"], "statut": "active",
        "versions": [{"n": 1, "date": date, "title": titre, "description": resume, "empreinte": B.empreinte(titre, resume), "sources": sources}],
        # sans identifiant du corpus, aucune collecte ne peut la retrouver : elle ne doit pas passer pour retirée du programme
        "file": [], "historique": {"corpus_id": cid, "separee_de": trace, **({} if x.get("version") else {"conservee": date})}, "ajoutee_le": date, "nouvelle": True,
        "a_annoter": True, "proposition": p, "annotation": None, "affichage": {"selection": m["affichage"].get("selection") or "n8", "precision": None, "precision_llm": None}})
    return uid


def poser_roles(roles: dict[str, Any], tri: dict[str, Any], base: dict[str, Any], nouvelles: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Fichier des rôles complété. `nouvelles` : fiches séparées qui ont elles aussi un rôle."""
    mesures, out = {m["uid"]: m for m in base["mesures"]}, copy.deepcopy(roles)
    for u, x in {**_rattachements(tri), **{u: x for u, x in nouvelles.items() if x.get("role")}}.items():
        vers = x.get("vers") or []
        out["roles"][u] = {"role": x["role"], "vers": vers, "textes": {y: ST.empreinte_texte(mesures[y]) for y in (u, *vers)}}
    return out


def revenir(m: dict[str, Any], v: dict[str, Any], date: str, citation: str = "") -> None:
    """Remet le texte `v` comme texte courant, sans effacer celui qu'il remplace. `citation` : celle que le site montre, à garder en tête."""
    ecarte = m["versions"][-1]
    sources = sorted(v.get("sources") or [], key=lambda x: B.ei.short(x.get("quote"), 500) != citation)
    s = (sources or [{}])[0]
    p = {"title": v["title"], "description": v["description"], "source_evidence": sources, "context": None,
         "source_url": s.get("source_url"), "source_title": s.get("source_title"), "source_date": s.get("source_date"), "source_page": s.get("page")}
    RP._nouvelle_version(m, p, "retour", date)
    m["versions"][-1]["complete"] = ecarte["empreinte"]
    # Les redites déjà jugées « même » le restent face au texte rétabli : sans cela, relire leur document lui donnerait leur formulation.
    verdicts = {r["corpus_id"]: r for r in m.get("rapprochements") or [] if r.get("corpus_id")}
    m.setdefault("rapprochements", []).extend({"methode": "tri", "score": None, "date": date, "corpus_id": c, "verdict": "meme", "cible": m["uid"]}
                                              for c, r in verdicts.items() if r["verdict"] == "meme")


def trier(base: dict[str, Any], journal: list[dict[str, Any]], export: dict[str, Any], tri: dict[str, Any], date: str) -> tuple[Counter, dict[str, dict[str, Any]]]:
    """Modifie `base` et `journal` en mémoire. Refuse un état qui n'est plus celui du tri. Rend aussi les fiches séparées (uid -> demande)."""
    mesures, lignes, faits = {m["uid"]: m for m in base["mesures"]}, {r["id"]: r for r in export["proposals"]}, Counter()
    if any(d["type"] == "tri" for d in journal):
        raise ValueError("Tri déjà appliqué.")
    if x := etat(base, export, tri)["a_reprendre"]:
        raise ValueError(f"L'état a changé depuis le tri pour {len(x)} fiches ({', '.join(f'{u} : {m}' for u, m in list(x.items())[:3])}…). Refaire le tri de ces fiches.")
    nouvelles = {separer(base, x, date): x for x in tri["separees"]}   # avant les retours : une version se désigne par son numéro
    if nouvelles:
        faits["separee"] = len(nouvelles)
    for u, x in tri["decisions"].items():
        d = x["decision"]
        if d not in (*TEXTE, *CACHEE):
            continue
        m, r = mesures[u], lignes.get(u)
        if d == "ancien":
            v = m["versions"][x["version"] - 1] if x.get("version") else version_publiee(m, r)
            revenir(m, v, date, "" if x.get("version") else B.original(r, "quote"))
        # « ancien » aussi : il peut rester un doublon possible, et le texte vient d'être choisi sans relecture
        B.nouvelle_decision(journal, base, u, "tri", valeur=d, motif=x["raison"], auteur="olivier" if x.get("relue") else AUTEUR, date=date)
        faits[d] += 1
    return faits, nouvelles


def verifier(avant: dict[str, Any], apres: dict[str, Any], tri: dict[str, Any], base: dict[str, Any], nouvelles: dict[str, dict[str, Any]] | None = None,
             textes: dict[str, str] | None = None) -> dict[str, Any]:
    """Compare les deux exports. Lève `AQ.Ecarts` ; rien n'est alors écrit."""
    la, lb = ({r["id"]: r for r in e["proposals"]} for e in (avant, apres))
    decisions, nouvelles = tri["decisions"], nouvelles or {}
    par = {d: {u for u, x in decisions.items() if x["decision"] == d} for d in (*TEXTE, *CACHEE)}
    touchees, courant, out = par["nouveau"] | par["ancien"], {m["uid"]: m["versions"][-1] for m in base["mesures"]}, []
    ajoutees = par["publier"] | par["rattacher"] | set(nouvelles)
    if set(lb) - set(la) != ajoutees or set(la) - set(lb):
        out.append(f"lignes : {len(set(lb) - set(la))} ajoutées pour {len(ajoutees)} prévues, {len(set(la) - set(lb))} perdues")
    for u, x in {**_rattachements(tri), **{u: x for u, x in nouvelles.items() if x.get("role")}}.items():
        y = lb.get(u) or {}
        if y.get("ro") != x["role"] or x.get("vers") and y.get("rv") != x["vers"][0]:
            out.append(f"{u} : rattachement absent de l'export ({y.get('ro')} vers {y.get('rv')})")
        vus, v = {u}, y.get("rv")   # la fiche visée peut être rattachée à son tour : au bout, une fiche doit compter
        while v in lb and lb[v].get("rv") and v not in vus:
            vus.add(v)
            v = lb[v]["rv"]
        if x.get("vers") and (v not in lb or lb[v].get("ro") not in (None, RO.A_CLASSER)):
            out.append(f"{u} : aucune fiche ne porte cet engagement au bout du rattachement ({v})")
    for r in CO.pertes(avant, apres, textes):
        if (r["present"] is None or r["present"]) and r["uid"] not in tri["acceptes"]:
            out.append(f"{r['uid']} : plus citée nulle part, « {(r['present'] or r['manque'])[0][:110]} »")
    for u in set(la) & set(lb):
        x, y = la[u], lb[u]
        if u not in touchees:
            permis = VOISINAGE | ({"ro", "rv"} if u in tri["roles"] else set())
            out += [f"{u} : {k} changé sans raison" for k in {*x, *y} - permis if x.get(k) != y.get(k)]
        elif decisions[u].get("version"):
            if _lu(B.original(y, "desc")) != _lu(courant[u]["description"]):
                out.append(f"{u} : la version {decisions[u]['version']} n'est pas revenue")
        elif u in par["ancien"]:   # une citation peut revenir entière, avec le numéro que le site avait coupé
            out += [f"{u} : {k} n'est pas revenu tel quel" for k in ("title", "desc", "quote") if (B.original(x, k) or "") not in ((B.original(y, k) or "",) if k != "quote" else B.original(y, k) or "")]
            out += [f"{u} : {k} perdu" for k in ("st", "t", "rp") if x.get(k) != y.get(k)]
    for u in touchees | ajoutees:
        y = lb.get(u) or {}
        if y.get("badge") not in ("non_relue", "non_reprise") or (y.get("lec") or {}).get("val"):
            out.append(f"{u} : badge {y.get('badge')}, une relecture humaine serait annoncée")
        if u not in par["ancien"] and _lu(B.original(y, "desc")) != _lu(courant[u]["description"]):
            out.append(f"{u} : le texte courant n'est pas celui publié")
    if out:
        raise AQ.Ecarts(out)
    return {"lignes": len(lb), "en_revision": sum(r.get("badge") == "en_revision" for r in lb.values()), "sans_sujet_avant": sum(not r.get("st") for r in la.values()),
            "sans_sujet": sum(not r.get("st") for r in lb.values()), "comptent_avant": sum(not r.get("ro") for r in la.values()),
            "comptent": sum(not r.get("ro") for r in lb.values()), "a_classer": sum(r.get("ro") == RO.A_CLASSER for r in lb.values())}


def appliquer(c: dict[str, Path], tri: dict[str, Any], ecrire: bool = True) -> dict[str, Any]:
    """Copie nommée, calcul en mémoire, vérification, puis écriture (journal des décisions, rôles, export, base). `ecrire` False : rien n'est écrit."""
    import boussole_2027 as BO
    tri = {"separees": [], "roles": {}, "acceptes": {}, "lies": {}, **tri}
    base, journal, export = B.lire_json(c["base"]), B.lire_json(c["decisions"], []), B.lire_json(c["export"])
    nombres, etapes, sans = {}, ["calculs", "file", "export", "controle", "bilan"], {}

    class Plan(Exception):
        pass

    def reference(_: dict[str, Any], x: dict[str, Any]) -> None:   # même code, même base, sans le tri : l'export du disque peut venir d'un code plus ancien
        sans.update(json.loads(json.dumps(x, ensure_ascii=False)))
        raise Plan

    def controle(neuve: dict[str, Any], apres: dict[str, Any]) -> None:
        nombres.update(verifier(sans, json.loads(json.dumps(apres, ensure_ascii=False)), tri, neuve, nouvelles, textes))
        if tmp.get("roles"):   # un texte reformulé fait tomber un rattachement : la fiche pèserait de nouveau, sans que personne l'ait décidé
            nombres["rattachements_tombes"] = RO.valables(RO.charger(tmp["roles"]), neuve, {r["id"] for r in apres["proposals"]})[1]
        if not ecrire:
            raise Plan
    try:
        BO.executer(c, etapes, base=B.lire_json(c["base"]), verifier=reference)
    except Plan:
        pass
    faits, nouvelles = trier(base, journal, export, tri, B.maintenant())
    textes = CO.programmes(c["corpus"], {r["c"] for r in export["proposals"]}) if (c["corpus"] / "manifest.json").exists() else None
    d = AQ.instantane(c, "avant-tri-q3") if ecrire else None
    # le journal et les rôles ne sont remplacés qu'une fois tout vérifié
    tmp, f = {**c, "decisions": c["decisions"].with_name("decisions_tri.tmp.json"), "roles": c["donnees"] / "roles_tri.tmp"}, c["donnees"] / RO.FICHIER
    B.ecrire_json(tmp["decisions"], journal)
    roles = B.lire_json(f)
    if roles is None:
        if _rattachements(tri):
            raise ValueError(f"{RO.FICHIER} absent : aucun rattachement possible.")
        del tmp["roles"]
    else:
        tmp["roles"].mkdir(exist_ok=True)
        (tmp["roles"] / f.name).write_text(json.dumps(poser_roles(roles, tri, base, nouvelles), ensure_ascii=False, indent=1), encoding="utf-8")
    try:
        BO.executer(tmp, etapes, changement_methode=set(tri["decisions"]) | set(nouvelles), base=base, verifier=controle)
        anciens = f.read_bytes().decode("utf-8") if roles is not None else None
        if roles is not None:
            (tmp["roles"] / f.name).replace(f)
        tmp["decisions"].replace(c["decisions"])
    except Plan:
        pass
    finally:
        tmp["decisions"].unlink(missing_ok=True)
        if roles is not None:
            shutil.rmtree(tmp["roles"], ignore_errors=True)
    if d:   # empreintes d'après : `annuler` refuse si quelque chose a bougé depuis
        B.ecrire_json(_apres(c), {"copie": d.name, "fichiers": {x: AQ.empreinte(c[x]) for x in ("base", "export", "decisions")},
                                  **({"roles": {"avant": anciens, "apres": AQ.empreinte(f)}} if roles is not None else {})})
    return {"faits": dict(faits), "fiches_separees": {u: x["de"] for u, x in nouvelles.items()}, **nombres, "copie": str(d) if d else None}


def _apres(c: dict[str, Path]) -> Path:
    return AQ.dossier(c) / "tri-q3-apres.json"


def annuler(c: dict[str, Path]) -> str:
    """Remet la base, l'export, les nouveautés, le journal et les rôles d'avant le tri. Refusé si l'un d'eux a changé depuis."""
    x = B.lire_json(_apres(c))
    if not x:
        raise ValueError("Aucun tri appliqué ici.")
    f, roles = c["donnees"] / RO.FICHIER, x.get("roles")
    if changes := [k for k, e in x["fichiers"].items() if AQ.empreinte(c[k]) != e] + (["roles"] if roles and AQ.empreinte(f) != roles["apres"] else []):
        raise ValueError(f"Modifié depuis le tri : {', '.join(changes)}. Annuler perdrait ces changements.")
    AQ._remettre(AQ.dossier(c) / x["copie"], c, AQ.FICHIERS)
    if roles:
        f.write_bytes(roles["avant"].encode("utf-8"))
    import recherche_semantique_2027 as RS
    RS.publier(B.lire_json(c["export"]), B.lire_json(c["base"]), c["donnees"])   # l'index de la recherche suit l'export
    _apres(c).unlink()
    return x["copie"]


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    s = sub.add_parser("preparer")
    s.add_argument("fichier", type=Path)
    s.add_argument("--etat", type=Path, required=True)
    s.add_argument("--reponses", type=Path)
    s.add_argument("--corrections", type=Path)
    for nom in ("plan", "appliquer", "annuler"):
        sub.add_parser(nom).add_argument("--racine", type=Path, required=True)
    a = p.parse_args(argv)
    if a.action == "preparer":
        k = B.lire_json(a.corrections) if a.corrections else {}
        x = preparer(B.lire_json(a.fichier), B.lire_json(a.reponses) if a.reponses else None, k.get("decisions"))
        tri = {"meta": {"date": B.maintenant(), "reponses": sum(bool(v.get("relue")) for v in x.values()), "comptes": dict(Counter(v["decision"] for v in x.values()))},
               "decisions": x, "separees": k.get("separees") or [], "roles": k.get("roles") or {}, "acceptes": k.get("acceptes") or {}}
        B.ecrire_json(FICHIER, marquer(tri, B.lire_json(a.etat / "base_2027.json"), B.lire_json(a.etat / "donnees_interface_2027.json")))
        print(json.dumps(B.lire_json(FICHIER)["meta"], ensure_ascii=False))
        return 0
    import boussole_2027 as BO
    c, tri = BO.chemins(types.SimpleNamespace(racine=str(a.racine))), B.lire_json(FICHIER)
    if a.action == "appliquer" and not tri["meta"]["reponses"]:
        print("Refusé : l'échantillon n'a pas encore été relu par Olivier (relancer `preparer` avec --reponses).")
        return 2
    attend = {u: x["a_confirmer"] for u, x in [*tri["decisions"].items(), *tri["roles"].items(), *((x["de"], x) for x in tri["separees"])] if x.get("a_confirmer")}
    if a.action != "annuler":
        x = etat(B.lire_json(c["base"]), B.lire_json(c["export"]), tri)
        print(f"Décisions encore valables : {sum(y['decision'] in (*TEXTE, *CACHEE) for y in tri['decisions'].values()) - len(set(x['a_reprendre']) & set(tri['decisions']))} ; "
              f"à reprendre : {len(x['a_reprendre'])} ; jamais triées : {len(x['jamais_triees'])} ; à confirmer par Olivier : {len(attend)}.")
        for u, motif in [*x["a_reprendre"].items(), *((u, f"jamais triée : {t}") for u, t in x["jamais_triees"].items()), *((u, f"à confirmer : {q}") for u, q in attend.items())]:
            print(f"  {u} : {motif}")
        if x["a_reprendre"] or a.action == "appliquer" and (attend or x["jamais_triees"]):
            print("Refusé : compléter le tri d'abord." if a.action == "appliquer" else "Aperçu impossible avant de reprendre ces fiches.")
            return 2
    with BO.Verrou(c["verrou"], False):
        if a.action == "annuler":
            print(f"Remis dans l'état de {annuler(c)}.")
            return 0
        print(json.dumps(appliquer(c, tri, a.action == "appliquer"), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
