"""Fiches detaillees (une page par mesure, options « details » d'un parcours) : lecture sans modele et rattachement a la
mesure qu'elles decrivent (decision du 2026-12-14).

Une fiche donne une mesure, pas plus : resume de la campagne (description), premier paragraphe de detail (citation) et
constat qui l'introduit (cadre), tous lus dans la page. Les blocs d'actualite qui suivent sont coupes. La mesure deja
connue, reliee a la fiche par le titre du lien d'une page du site, garde son identifiant et prend ce texte en source
principale (nouvelle version, a reannoter). Une fiche sans lien sur attend un choix dans
donnees/rattachements_fiches_2027.json : {"choix": {adresse: {"uid": ..., "titre": "fiche" si la campagne a reecrit la mesure} | {"creer": theme} | {"ignorer": motif}}}.

Sans --appliquer, rien n'est ecrit dans la base. Aucun appel payant.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urldefrag, urljoin, urlparse

import programme_corpus_2027 as pc
import rapprochement_2027 as R

FICHIER_CHOIX = "rattachements_fiches_2027.json"
SUITE = ("La mesure dans l'actualité", "La mesure dans l’actualité", "À lire aussi")  # apres : sans rapport avec la mesure
PARAGRAPHE_MIN = 100
CITATION_MAX = 400
SEUIL_LIEN = 0.35  # titre de la mesure contre titre du lien : en dessous, le lien ne suffit pas
ACCROCHE = (r"(?:(?:propose|veut|souhaite|entend|compte|annonce|défend|promet|s[’']engage à|mise sur)"
            r"\s+(?!que\b|qu[’'])(?:de\s+|d[’'])?)?")


def net(texte: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", texte)).split())


def extrait(texte: str, maximum: int = CITATION_MAX) -> str:
    """Debut du paragraphe, par phrases entieres (au moins la premiere)."""
    fin = 0
    for m in re.finditer(r"[.!?…](?=\s|$)", texte):
        if fin and m.end() > maximum:
            break
        fin = m.end()
    return texte[:fin] if fin else texte


def description(resume: str, nom: str) -> str:
    """Resume de la campagne sans le nom ni son accroche : « X propose de former... » donne « Former... »."""
    phrases = re.split(r"(?<=[.!?…])\s+", resume)
    motif = re.compile("^" + re.escape(nom) + r"\s+" + ACCROCHE)
    courtes = []
    for p in phrases:
        if p.startswith("Découvrez "):
            continue
        debut = motif.match(p)
        if debut:
            p = p[debut.end():]
            if debut.group().rstrip().endswith(("de", "d'", "d’")):  # « propose de x et de y » : « x et y »
                p = re.sub(r"(\bet|,) (?:de |d[’'])(?=[^\W\d_]+(?:er|ir|re)\b)", r"\1 ", p)
        courtes.append(p[:1].upper() + p[1:])
    return " ".join(courtes)


def lire_fiche(corpus: Path, doc: dict[str, Any]) -> dict[str, Any] | None:
    """{titre, description, contexte, preuve, candidat} d'une fiche, ou None si la page n'a pas la forme attendue."""
    brut = pc.corpus_path(corpus, doc["raw_path"]).read_text(encoding="utf-8", errors="replace")
    titre = re.search(r"(?s)<h1[^>]*>(.*?)</h1>", brut)
    resume = re.search(r'<meta name="description" content="([^"]*)"', brut)
    segments = json.loads(pc.corpus_path(corpus, doc["text_path"]).read_text(encoding="utf-8"))["segments"]
    fin = next((i for i, s in enumerate(segments) if s["text"].strip().startswith(SUITE)), len(segments))
    for minimum in (PARAGRAPHE_MIN, 40):
        paragraphes = [(i, s) for i, s in enumerate(segments[:fin])
                       if len(s["text"]) >= minimum and s["text"].strip() != str(s.get("heading") or "").strip()]
        if paragraphes:
            break
    if not titre or not paragraphes:
        return None
    liaison = doc["bindings"][0]
    nom_page = R.normaliser(net(titre.group(1)))

    def intertitre(s):  # le titre de la page n'ouvre pas une section de detail
        return bool(s.get("heading")) and R.normaliser(s["heading"]) != nom_page

    detail = [x for x in paragraphes if intertitre(x[1])] or paragraphes
    cles = R.mots(net(resume.group(1))) if resume else set()
    index, principal = max(detail, key=lambda x: len(cles & R.mots(x[1]["text"])))  # a egalite, le premier
    citation = extrait(principal["text"])
    avant = [s for i, s in paragraphes if i < index and not intertitre(s)]
    preuve = pc.source_evidence(corpus, doc, {"candidate_id": liaison["candidate_id"], "evidence": {
        "document_id": doc["id"], "content_hash": doc["content_hash"], "segment_id": principal["id"], "page": None,
        "heading": principal.get("heading") or "", "quote": citation, "source_method": "local",
        "ocr_annotation_hashes": [], "start": 0, "end": len(citation)}})
    preuve["source_title"] = net(titre.group(1))
    preuve["position"] = {"document_id": doc["id"], "segment_index": index, "segment_total": len(segments), "page_count": 0}
    return {"titre": net(titre.group(1)), "candidat": liaison["candidate_id"],
            "description": description(net(resume.group(1)), liaison["candidate_name"]) if resume else citation,
            "contexte": extrait(avant[-1]["text"], pc.MAX_CONTEXT_CHARS)[:pc.MAX_CONTEXT_CHARS] if avant else "",
            "preuve": preuve}


def fiches_du_corpus(corpus: Path, manifeste: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """{adresse de la fiche: fiche lue} et adresses des fiches illisibles."""
    lues, illisibles = {}, []
    for doc in manifeste["documents"].values():
        if not doc.get("fiche") or doc.get("status") != "ready":
            continue
        f = lire_fiche(corpus, doc)
        if f is None:
            illisibles.append(doc["url"])
        else:
            lues[doc["url"]] = f
    return lues, illisibles


def titres_de_liens(corpus: Path, manifeste: dict[str, Any], base: dict[str, Any],
                    fiches: dict[str, Any]) -> dict[str, set[str]]:
    """Intitules sous lesquels les pages du site (copies actuelles et anciennes) renvoient a chaque fiche."""
    copies = {d.get("content_hash"): d.get("final_url") or d["url"] for d in manifeste["documents"].values()
              if d.get("format") == "html"}
    for m in base["mesures"]:
        for v in m["versions"]:
            for s in v.get("sources") or []:
                if s.get("content_hash") and s.get("source_url"):
                    copies.setdefault(s["content_hash"], s["source_url"])
    titres: dict[str, set[str]] = {url: {R.normaliser(f["titre"])} for url, f in fiches.items()}
    for empreinte, adresse in copies.items():
        chemin = corpus / "documents" / f"{empreinte}.bin"
        if not chemin.exists() or urldefrag(adresse)[0] in fiches:
            continue  # les « a lire aussi » d'une fiche ne nomment pas la mesure
        brut = chemin.read_bytes()
        if brut.startswith(b"%PDF"):
            continue
        for lien, interieur in re.findall(r'(?s)<a\b[^>]*?\bhref="([^"]+)"[^>]*>(.*?)</a>',
                                          brut.decode("utf-8", errors="replace")):
            url = urldefrag(urljoin(adresse, html.unescape(lien)))[0]
            texte = R.normaliser(net(interieur))
            if url in titres and len(texte) > 8:
                titres[url].add(texte)
    return titres


def _preuves(m: dict[str, Any]) -> list[dict[str, Any]]:
    return [*(s for v in m["versions"] for s in v.get("sources") or []),
            *((m.get("proposition") or {}).get("source_evidence") or [])]


def _correspond(citation: str, titre: str) -> bool:
    return (citation == titre or (len(titre) > 25 and titre in citation and len(citation) < len(titre) * 1.6)
            or (len(citation) > 25 and citation in titre and len(citation) > len(titre) * 0.7))


def _score(m: dict[str, Any], titres: set[str]) -> float:
    e = R.empreinte_texte(m["versions"][-1]["title"], "")
    return max(R.similarite(e, R.empreinte_texte(t, "")) for t in titres)


def _fiche_de(m: dict[str, Any]) -> str | None:
    """Adresse de la fiche qui est deja la source principale de la mesure."""
    s = (m["versions"][-1].get("sources") or [{}])[0]
    return s.get("source_url") if s.get("fiche") else None


def _inchangee(m: dict[str, Any], f: dict[str, Any]) -> bool:
    v = m["versions"][-1]
    return v.get("description") == f["description"] and v["sources"][0].get("quote") == f["preuve"]["quote"]


def planifier(base: dict[str, Any], fiches: dict[str, dict[str, Any]], titres: dict[str, set[str]],
              choix: dict[str, dict[str, str]]) -> dict[str, dict[str, Any]]:
    """{adresse: {action, uid?, theme?, methode, score?, proches?}} ; action : rattacher, creer, a_jour, ignorer ou
    en_attente. Une mesure ne prend qu'une fiche, une fiche qu'une mesure."""
    mesures = {m["uid"]: m for m in base["mesures"]}
    actives = [m for m in base["mesures"] if m["statut"] in ("active", "non_reprise")]
    plan: dict[str, dict[str, Any]] = {}
    prises: set[str] = set()

    def rattacher(url: str, uid: str, methode: str, score: float | None = None) -> None:
        action = "a_jour" if _fiche_de(mesures[uid]) == url and _inchangee(mesures[uid], fiches[url]) else "rattacher"
        plan[url] = {"action": action, "uid": uid, "methode": methode, **({"score": score} if score is not None else {})}
        prises.add(uid)

    for m in actives:  # fiches deja adoptees
        url = _fiche_de(m)
        if url in fiches and url not in plan:
            rattacher(url, m["uid"], "deja")
    for url, c in choix.items():
        if url not in fiches or url in plan:
            continue
        if "uid" in c:
            if c["uid"] not in mesures or mesures[c["uid"]]["candidate_id"] != fiches[url]["candidat"]:
                raise ValueError(f"Choix invalide pour {url} : mesure {c['uid']} inconnue de ce candidat.")
            if c["uid"] in prises:
                raise ValueError(f"Choix invalide pour {url} : {c['uid']} a deja une fiche.")
            rattacher(url, c["uid"], "choix")
            if c.get("titre") == "fiche":
                plan[url]["titre_fiche"] = True
        elif "creer" in c:
            plan[url] = {"action": "creer", "theme": c["creer"], "methode": "choix"}
        else:
            plan[url] = {"action": "ignorer", "motif": c.get("ignorer"), "methode": "choix"}
    paires = []
    for url, f in fiches.items():
        hote = urlparse(url).netloc
        for m in actives:
            if m["candidate_id"] != f["candidat"] or url in plan or m["uid"] in prises or _fiche_de(m):
                continue
            citations = {R.normaliser(s.get("quote")) for s in _preuves(m)
                         if urlparse(s.get("source_url") or "").netloc == hote and not s.get("fiche")}
            if any(_correspond(q, t) for t in titres[url] for q in citations):
                paires.append((_score(m, titres[url]), url, m["uid"]))
    for score, url, uid in sorted(paires, key=lambda x: (-x[0], x[1], x[2])):
        if score >= SEUIL_LIEN and url not in plan and uid not in prises:
            rattacher(url, uid, "lien", score)
    for url, f in fiches.items():
        if url not in plan:
            proches = sorted(((_score(m, titres[url]), m["uid"]) for m in actives
                              if m["candidate_id"] == f["candidat"] and m["uid"] not in prises),
                             key=lambda x: -x[0])[:3]
            plan[url] = {"action": "en_attente", "methode": "aucun lien sur", "proches": [uid for _, uid in proches]}
    return plan


def appliquer(base: dict[str, Any], fiches: dict[str, dict[str, Any]], plan: dict[str, dict[str, Any]],
              date: str | None = None) -> dict[str, int]:
    """Modifie la base en place. Les anciennes preuves restent, apres celle de la fiche."""
    import base_2027 as B
    date = date or B.maintenant()
    mesures = {m["uid"]: m for m in base["mesures"]}
    rapport = {"rattachees": 0, "creees": 0}
    for url, decision in sorted(plan.items()):
        f = fiches[url]
        if decision["action"] == "rattacher":
            m = mesures[decision["uid"]]
            v = m["versions"][-1]
            preuves = [f["preuve"]]
            for s in [*(v.get("sources") or []), *((m.get("proposition") or {}).get("source_evidence") or [])]:
                if not (s.get("fiche") and s.get("source_url") == f["preuve"]["source_url"]) and s not in preuves:
                    preuves.append(s)
            titre = f["titre"] if decision.get("titre_fiche") else v["title"]
            R._nouvelle_version(m, {"title": titre, "description": f["description"], "context": f["contexte"],
                                    "source_url": f["preuve"]["source_url"], "source_title": f["titre"],
                                    "source_date": None, "source_page": None, "source_evidence": preuves},
                                "fiche", date)
            m["statut"] = "active"
            rapport["rattachees"] += 1
        elif decision["action"] == "creer":
            cand = f["candidat"]
            n = base["compteurs"].get(cand, 0) + 1
            base["compteurs"][cand] = n
            uid = f"m-{cand}-{n:04d}"
            corpus_id = "fiche-" + pc.digest(url)[:24]
            base["mesures"].append({
                "uid": uid, "candidate_id": cand, "theme_id": decision["theme"], "statut": "active",
                "versions": [{"n": 1, "date": date, "title": f["titre"], "description": f["description"],
                              "empreinte": B.empreinte(f["titre"], f["description"]), "sources": [f["preuve"]]}],
                "file": [], "historique": {"corpus_id": corpus_id}, "ajoutee_le": date, "nouvelle": True,
                "a_annoter": True, "annotation": None,
                "proposition": {"id": corpus_id, "candidate_id": cand, "theme_id": decision["theme"],
                                "theme": decision["theme"], "title": f["titre"], "description": f["description"],
                                "context": f["contexte"], "source_url": f["preuve"]["source_url"],
                                "source_title": f["titre"], "source_date": None, "source_page": None,
                                "source_type": "document_programme", "source_evidence": [f["preuve"]],
                                "importance_sources": {"programme": None, "media": None, "votes": None}},
                "affichage": {"selection": "n8", "precision": None, "precision_llm": None}})
            rapport["creees"] += 1
    if any(rapport.values()):
        base["meta"]["mis_a_jour_le"] = date
    return rapport


def charger(c: dict[str, Path]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[str]]:
    """(base, fiches lues, plan, fiches illisibles) a partir des chemins du projet."""
    base = json.loads(c["base"].read_text(encoding="utf-8"))
    manifeste = json.loads((c["corpus"] / "manifest.json").read_text(encoding="utf-8"))
    fiches, illisibles = fiches_du_corpus(c["corpus"], manifeste)
    chemin = c["donnees"] / FICHIER_CHOIX
    choix = json.loads(chemin.read_text(encoding="utf-8"))["choix"] if chemin.exists() else {}
    plan = planifier(base, fiches, titres_de_liens(c["corpus"], manifeste, base, fiches), choix)
    return base, fiches, plan, illisibles


def rapport_texte(base: dict[str, Any], fiches: dict[str, Any], plan: dict[str, Any]) -> str:
    """Plan lisible : chaque fiche, la mesure visee et les textes avant et apres."""
    mesures = {m["uid"]: m for m in base["mesures"]}
    titres = {"rattacher": "Mesures existantes qui prennent le texte de leur fiche", "creer": "Mesures nouvelles",
              "en_attente": "Fiches en attente d'un choix", "ignorer": "Fiches ecartees", "a_jour": "Deja a jour"}
    lignes = ["# Rattachement des fiches detaillees", ""]
    for action, titre in titres.items():
        urls = sorted(u for u, d in plan.items() if d["action"] == action)
        if not urls:
            continue
        lignes += [f"## {titre} ({len(urls)})", ""]
        for url in urls:
            d, f = plan[url], fiches[url]
            lignes.append(f"### [{f['titre']}]({url})")
            if "uid" in d:
                v = mesures[d["uid"]]["versions"][-1]
                lignes += [f"- mesure : {d['uid']} « {v['title']} » ({d['methode']})",
                           f"- avant : {v.get('description')}", f"- apres : {f['description']}"]
                if d.get("titre_fiche"):
                    lignes.append(f"- nouveau titre : {f['titre']}")
            else:
                lignes.append(f"- resume : {f['description']}")
                if d.get("motif"):
                    lignes.append(f"- motif : {d['motif']}")
                for uid in d.get("proches") or []:
                    lignes.append(f"- proche : {uid} « {mesures[uid]['versions'][-1]['title']} »")
            lignes += [f"- citation : {f['preuve']['quote']}", ""]
    return "\n".join(lignes)


def resume(plan: dict[str, Any]) -> str:
    n = {a: sum(d["action"] == a for d in plan.values())
         for a in ("rattacher", "creer", "en_attente", "ignorer", "a_jour")}
    return (f"{len(plan)} fiches : {n['rattacher']} a rattacher, {n['creer']} mesures a creer, {n['en_attente']} en "
            f"attente d'un choix, {n['ignorer']} ecartees, {n['a_jour']} a jour.")


def main(argv: list[str] | None = None) -> int:
    import base_2027 as B
    from boussole_2027 import Verrou, chemins
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--racine", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--appliquer", action="store_true", help="ecrire dans la base (defaut : plan seul)")
    args = ap.parse_args(argv)
    c = chemins(args)
    base, fiches, plan, illisibles = charger(c)
    print(resume(plan))
    for url in illisibles:
        print(f"  fiche illisible : {url}")
    sortie = Path(args.racine) / "runs" / "rattachement_fiches_2027.md"
    sortie.parent.mkdir(exist_ok=True)
    sortie.write_text(rapport_texte(base, fiches, plan), encoding="utf-8")
    print(f"Detail : {sortie}")
    if not args.appliquer:
        print("Plan seul : la base n'est pas modifiee (--appliquer pour ecrire).")
        return 0
    with Verrou(c["verrou"], False):
        base, fiches, plan, _ = charger(c)
        print(json.dumps(appliquer(base, fiches, plan), ensure_ascii=False))
        B.ecrire_json(c["base"], base, c["sauvegardes"])
    print("Base ecrite. Suite gratuite : python boussole_2027.py mise-a-jour")
    return 0


if __name__ == "__main__":
    sys.exit(main())
