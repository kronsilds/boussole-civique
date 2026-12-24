"""Tableaux du corpus : fichiers ranges a cote des textes, reglages et verifications, file de controle, plan de migration.

`corpus_programmes/tableaux/<content_hash>.json` decrit les tableaux d'un document deja collecte (tableaux_2027). Le
texte, son empreinte, les positions des citations, le manifeste et les caches d'extraction ne sont ni lus autrement ni
reecrits : retirer ce dossier ramene exactement a l'etat d'avant.

`donnees/tableaux_2027.json` (versionne) porte les trois reglages, tous eteints au depart, et les verifications humaines :
- `collecte` : lire les tableaux apres chaque collecte (gratuit, sans appel) ;
- `extraction` : « non » ; « nouveaux », les morceaux jamais extraits recoivent leurs tableaux en Markdown et ceux deja
  payes gardent leur cache ; « tous », les morceaux a tableau deja extraits sont a refaire (payant) ;
- `affichage` : joindre a l'export les tableaux des passages publies.
"""
from __future__ import annotations

import json
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Iterable

import programme_corpus_2027 as pc
import tableaux_2027 as T

DOSSIER = "tableaux"
REGLAGES = {"collecte": False, "extraction": "non", "affichage": False}
MODES = ("non", "nouveaux", "tous")
DECISIONS = ("valide", "ecarte")
EN_PARALLELE = 6      # documents a lire avant d'ouvrir plusieurs processus


# --- Reglages et verifications ----------------------------------------------------------------------------------------

def charger(chemin: Path | None) -> dict[str, Any]:
    """Reglages et verifications ; tout est eteint si le fichier manque. Un reglage inconnu est refuse, pas ignore."""
    brut = json.loads(chemin.read_text(encoding="utf-8")) if chemin and chemin.exists() else {}
    reglages = {**REGLAGES, **brut.get("reglages", {})}
    if set(reglages) != set(REGLAGES) or not isinstance(reglages["collecte"], bool) or not isinstance(reglages["affichage"], bool) \
            or reglages["extraction"] not in MODES:
        raise ValueError(f"{chemin} : reglages attendus collecte (oui/non), affichage (oui/non), extraction ({', '.join(MODES)}).")
    if reglages["extraction"] != "non" and not reglages["collecte"]:
        raise ValueError(f"{chemin} : « extraction » demande « collecte », sinon les tableaux des nouveaux documents ne sont pas lus.")
    verifications = brut.get("verifications", [])
    for v in verifications:
        if not {"content_hash", "tableau", "empreinte", "par", "le"} <= set(v) or v.get("decision") not in (None, *DECISIONS):
            raise ValueError(f"{chemin} : verification incomplete ou inconnue ({v.get('tableau')}).")
    return {**reglages, "verifications": verifications}


def verifier(record: dict[str, Any], verifications: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Copie de la lecture avec les verifications humaines qui portent sur ce contenu exact. Une verification dont le
    tableau a change est listee dans `perimees`, jamais appliquee."""
    voulues = [v for v in verifications if v["content_hash"] == record["content_hash"]]
    tableaux, perimees = [], []
    par_id = {t["id"]: t for t in record["tableaux"]}
    for v in voulues:
        if v["tableau"] not in par_id or T.empreinte(par_id[v["tableau"]]) != v["empreinte"]:
            perimees.append(v)
    for t in record["tableaux"]:
        for v in voulues:
            if v["tableau"] != t["id"] or v in perimees:
                continue
            t = {**t, "verification": {k: v[k] for k in ("decision", "par", "le", "note") if v.get(k)}}
            if v.get("decision") == "valide" and t["places"]:
                t["etat"] = T.SUR
            elif v.get("decision") == "ecarte":
                t["etat"] = T.ECARTE
            if v.get("titre"):
                if t.get("titre"):
                    t["place_du_titre"] = {k: t["titre"][k] for k in ("debut", "fin") if k in t["titre"]}
                    t["sous_titre"] = " · ".join(x for x in (t["titre"]["texte"], t.get("sous_titre")) if x)
                t["titre"] = {"texte": v["titre"], "origine": "lu sur l'image de la page"}
        tableaux.append(t)
    return {**record, "tableaux": tableaux, "perimees": perimees}


# --- Fichiers a cote des textes ---------------------------------------------------------------------------------------

def chemin(root: Path, content_hash: str) -> Path:
    return pc.corpus_path(root, str(Path(DOSSIER) / f"{content_hash}.json"))


def hash_du_texte(root: Path, doc: dict[str, Any]) -> str | None:
    """Empreinte du texte collecte ; relue dans le fichier quand le manifeste ne la porte pas (fiches detaillees)."""
    if doc.get("text_hash") or not doc.get("text_path"):
        return doc.get("text_hash")
    texte = json.loads(pc.corpus_path(root, doc["text_path"]).read_text(encoding="utf-8"))
    return texte.get("text_hash") or pc.text_fingerprint(texte["segments"])


def lire(root: Path, doc: dict[str, Any], verifications: Iterable[dict[str, Any]] = ()) -> dict[str, Any] | None:
    """Tableaux d'un document ; None s'ils n'ont pas ete lus, ou l'ont ete sur un autre texte ou par une autre version."""
    fichier = chemin(root, doc["content_hash"]) if doc.get("content_hash") else None
    if fichier is None or not fichier.exists():
        return None
    record = json.loads(fichier.read_text(encoding="utf-8"))
    if record.get("version") != T.VERSION or record.get("text_hash") != hash_du_texte(root, doc) or record.get("content_hash") != doc["content_hash"]:
        return None
    return verifier(record, verifications)


def _outil(pdf: bool) -> str:
    if not pdf:
        return "html.parser"
    import pdfplumber
    return f"pdfplumber {pdfplumber.__version__}"


def lire_un(root: str, doc: dict[str, Any]) -> dict[str, Any]:
    """Lecture d'un document (fonction de premier niveau : elle part dans un autre processus)."""
    racine = Path(root)
    payload = pc.corpus_path(racine, doc["raw_path"]).read_bytes()
    texte = json.loads(pc.corpus_path(racine, doc["text_path"]).read_text(encoding="utf-8"))
    if doc["text_hash"] and doc["text_hash"] != (texte.get("text_hash") or pc.text_fingerprint(texte["segments"])):
        raise ValueError("le texte collecte ne correspond pas au manifeste")
    lu = T.lire_document(payload, texte["segments"])
    controler(lu["tableaux"], texte["segments"])
    return {"version": T.VERSION, "content_hash": doc["content_hash"], "text_hash": hash_du_texte(racine, doc),
            "outil": _outil(payload.lstrip().startswith(b"%PDF")), **lu}


def controler(tableaux: list[dict[str, Any]], segments: list[dict[str, Any]]) -> None:
    """Chaque cellule placee redonne, a sa place, le texte du segment : verifie a la lecture, pas suppose."""
    textes = {s["id"]: s["text"] for s in segments}
    for t in tableaux:
        for x in t["lignes"]:
            for c in [{"texte": x["libelle"], "debut": x.get("libelle_debut"), "fin": x.get("libelle_fin"), "segment_id": x.get("segment_id")}, *x["cellules"]]:
                if c.get("debut") is not None and T.normalise(textes[c.get("segment_id") or t["segment_id"]][c["debut"]:c["fin"]]) != c["texte"]:
                    raise ValueError(f"cellule mal placee dans {t['id']} {x['id']}")


def documents_a_lire(root: Path, manifest: dict[str, Any], doc_ids: Iterable[str], forcer: bool = False) -> list[dict[str, Any]]:
    """Un document par contenu, sans les fiches detaillees (lues sans modele par fiches_2027) ni ceux deja lus."""
    vus: dict[str, dict[str, Any]] = {}
    for i in doc_ids:
        d = manifest["documents"][i]
        if d.get("status") == "ready" and d.get("raw_path") and d.get("text_path") and (forcer or lire(root, d) is None):
            vus.setdefault(d["content_hash"], d)
    return list(vus.values())


def lire_corpus(root: Path, manifest: dict[str, Any], doc_ids: Iterable[str], *, ecrire: bool = True, forcer: bool = False,
                processus: int | None = None) -> dict[str, Any]:
    """Lit les tableaux des documents pas encore lus, sans appel. `ecrire=False` : rien n'est pose sur le disque.
    Rend {"lus", "echecs", "sans_outil", "records"}."""
    a_lire = documents_a_lire(root, manifest, doc_ids, forcer)
    sans_outil = []
    if not T.disponible():
        sans_outil = [d for d in a_lire if d.get("format") == "pdf"]
        a_lire = [d for d in a_lire if d.get("format") != "pdf"]
    a_lire.sort(key=lambda d: -(d.get("size") or pc.corpus_path(root, d["raw_path"]).stat().st_size))
    champs = ("content_hash", "text_hash", "raw_path", "text_path")
    envois = [{k: d.get(k) for k in champs} for d in a_lire]
    records, echecs = {}, []

    def ranger(d: dict[str, Any], resultat: Any) -> None:
        try:
            records[d["content_hash"]] = r = resultat()
            if ecrire:
                pc.save_json(chemin(root, d["content_hash"]), r)
        except (OSError, ValueError, KeyError, RuntimeError) as exc:
            echecs.append({"url": d.get("url"), "content_hash": d["content_hash"], "erreur": str(exc)})

    n = processus or max(1, min(8, (os.cpu_count() or 2) - 2))
    if n > 1 and sum(d.get("format") == "pdf" for d in a_lire) >= EN_PARALLELE:
        with ProcessPoolExecutor(n) as pool:
            for d, futur in [(d, pool.submit(lire_un, str(root), e)) for d, e in zip(a_lire, envois)]:
                ranger(d, futur.result)
    else:
        for d, e in zip(a_lire, envois):
            ranger(d, lambda e=e: lire_un(str(root), e))
    return {"lus": len(records), "echecs": echecs, "sans_outil": [d.get("url") for d in sans_outil], "records": records}


def resume(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    etats, genres, signaux = Counter(), Counter(), Counter()
    for r in records:
        for t in r["tableaux"]:
            etats[t["etat"]] += 1
            genres[t["genre"]] += t["etat"] != T.ECARTE
        for s in r["signalements"]:
            signaux[s["motifs"][0]] += 1
    return {"etats": dict(etats), "genres": dict(genres), "signalements": dict(signaux)}


# --- File de controle (gratuite) --------------------------------------------------------------------------------------

def a_controler(record: dict[str, Any]) -> list[dict[str, Any]]:
    """Ce qu'une personne doit regarder dans un document : grilles incertaines, pages signalees, verifications perimees."""
    lignes = [{"page": t["page"], "quoi": t["id"], "genre": t["genre"], "motifs": [m for m in t["motifs"] if m not in T.INFORMATIFS] or t["motifs"]}
              for t in record["tableaux"] if t["etat"] == T.A_VERIFIER]
    lignes += [{"page": s["page"], "quoi": s["segment_id"], "genre": s["genre"], "motifs": s["motifs"], "extrait": s["extrait"]}
               for s in record["signalements"] if s["motifs"][0] != "suite_de_nombres"]
    lignes += [{"page": None, "quoi": v["tableau"], "genre": "verification", "motifs": ["perimee"]} for v in record.get("perimees", [])]
    return sorted(lignes, key=lambda x: (x["page"] or 0, x["quoi"]))
