"""`boussole_2027.py tableaux ...` : etat, migration a blanc, file de controle, requete avant/apres, audit, echantillon Q2.

Toutes ces commandes sont gratuites et sans appel. `migrer` et `valider` n'ecrivent que des fichiers a cote (tableaux
lus, decisions) ; rien ne touche au corpus, a la base ni aux caches.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import base_2027 as B
import programme_corpus_2027 as pc
import tableaux_2027 as T
import tableaux_corpus_2027 as TC
import tableaux_extraction_2027 as TX

COUT_EXTRACTION = .00384   # par morceau, moyenne de 2 295 appels d'extraction de Haiku 5.5 dans les journaux
OK_IMAGE = ("cellules", "page")


def _themes(c: dict[str, Path]) -> dict[str, str]:
    brut = B.lire_json(c["themes"], {})
    return {str(t["id"]): str(t.get("label", t["id"])) for t in (brut.get("themes", []) if isinstance(brut, dict) else brut)}


def _modele(manifest: dict[str, Any]) -> str:
    """Modele du corpus existant, celui des cles de cache ; le .env n'est pas lu."""
    noms = Counter((d.get("extraction") or {}).get("model") for d in manifest["documents"].values())
    return next((m for m, _ in noms.most_common() if m), "")


def _choisis(manifest: dict[str, Any], demandes: list[str] | None) -> list[str]:
    ids = [i for i, d in manifest["documents"].items() if d.get("status") == "ready" and d.get("text_path")]
    if not demandes:
        return ids
    choisis = [i for i in ids if any(i.startswith(x) for x in demandes)]
    if not choisis:
        raise ValueError("Aucun document pret ne commence par cet identifiant.")
    return choisis


def invariants(root: Path, manifest: dict[str, Any]) -> dict[str, str]:
    """Empreintes de ce qui ne doit pas changer : manifeste, textes, extractions (contenu), documents bruts (nom, qui est
    leur empreinte, et taille)."""
    def dossier(nom: str, contenu: bool) -> str:
        h = hashlib.sha256()
        for f in sorted((root / nom).glob("*")) if (root / nom).exists() else []:
            h.update(f.name.encode() + (hashlib.sha256(f.read_bytes()).digest() if contenu else str(f.stat().st_size).encode()))
        return h.hexdigest()[:16]
    return {"manifeste": hashlib.sha256((root / "manifest.json").read_bytes()).hexdigest()[:16], "textes": dossier("texts", True),
            "extractions": dossier("extractions", True), "documents": dossier("documents", False)}


def records_de(c: dict[str, Path], manifest: dict[str, Any], ids: list[str], reglages: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], int]:
    """Lectures a jour, lues sur le disque ou refaites en memoire si elles manquent (rien n'est ecrit)."""
    root = c["corpus"]
    refaits = TC.lire_corpus(root, manifest, ids, ecrire=False)["records"]
    out = {}
    for i in ids:
        d = manifest["documents"][i]
        r = TC.lire(root, d, reglages["verifications"]) or (
            TC.verifier(refaits[d["content_hash"]], reglages["verifications"]) if d["content_hash"] in refaits else None)
        if r:
            out[i] = r
    return out, len(refaits)


def morceaux(c: dict[str, Path], manifest: dict[str, Any], records: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Morceaux d'extraction touches par un tableau sur, et ce que chaque reglage ferait refaire."""
    root, themes, n, docs = c["corpus"], _themes(c), Counter(), set()
    modele_corpus = _modele(manifest)
    for i, r in records.items():
        d = manifest["documents"][i]
        if d.get("fiche"):
            continue
        chunks = pc.document_chunks(json.loads(pc.corpus_path(root, d["text_path"]).read_text(encoding="utf-8")))
        n["total"] += len(chunks)
        envois = TX.preparer(chunks, r)
        for chunk in chunks:
            e = envois.get(chunk["id"])
            if e and e["change"]:
                cle = pc.extraction_key(d, chunk, (d.get("extraction") or {}).get("model") or modele_corpus, themes)
                n["touches"] += 1
                n["deja_extraits"] += pc.corpus_path(root, str(Path("extractions") / f"{cle}.json")).exists()
                docs.add(i)
            elif e:
                n["incertains"] += 1
    return {**{k: n[k] for k in ("total", "touches", "deja_extraits", "incertains")}, "documents": len(docs)}


def cmd(c: dict[str, Path], args: argparse.Namespace) -> int:
    reglages, manifest = TC.charger(c["tableaux"]), pc.load_manifest(c["corpus"])
    return {"plan": plan, "migrer": migrer, "controle": controle, "valider": valider, "payload": payload, "audit": audit,
            "echantillon": echantillon}[args.action](c, args, reglages, manifest)


def plan(c, args, reglages, manifest) -> int:
    ids = _choisis(manifest, args.document)
    a_lire = TC.documents_a_lire(c["corpus"], manifest, ids)
    print(f"Tableaux (representation v{T.VERSION}) : collecte {'en marche' if reglages['collecte'] else 'eteinte'}, extraction "
          f"« {reglages['extraction']} », affichage {'en marche' if reglages['affichage'] else 'eteint'} ({c['tableaux']}).")
    print(f"  {len(ids)} documents prets, {len(a_lire)} contenus pas encore lus"
          + ("" if T.disponible() else " ; pdfplumber absent : python -m pip install pdfplumber (HTML seul en attendant)"))
    print(f"  {len(reglages['verifications'])} verification(s) humaine(s). Suite : tableaux migrer (a blanc), puis migrer --ecrire.")
    return 0


def migrer(c, args, reglages, manifest) -> int:
    ids = _choisis(manifest, args.document)
    avant = invariants(c["corpus"], manifest)
    bilan = TC.lire_corpus(c["corpus"], manifest, ids, ecrire=args.ecrire, forcer=args.forcer)
    r = TC.resume(bilan["records"].values())
    print(f"{'Ecrits' if args.ecrire else 'A blanc'} : {bilan['lus']} contenus lus. Grilles {json.dumps(r['etats'])}, "
          f"signalements {json.dumps(r['signalements'])}.")
    for e in bilan["echecs"]:
        print(f"  ECHEC {e['content_hash'][:12]} : {e['erreur']}")
    if bilan["sans_outil"]:
        print(f"  {len(bilan['sans_outil'])} PDF non lus : python -m pip install pdfplumber")
    records = {i: TC.verifier(bilan["records"][manifest["documents"][i]["content_hash"]], reglages["verifications"])
               for i in ids if manifest["documents"][i]["content_hash"] in bilan["records"]}
    m = morceaux(c, manifest, records)
    print(f"  extraction : {m['touches']} morceaux sur {m['total']} contiennent un tableau sur ({m['documents']} documents), dont "
          f"{m['deja_extraits']} deja extraits. « nouveaux » n'en refait aucun ; « tous » les referait pour environ "
          f"{m['touches'] * COUT_EXTRACTION:.2f} $. {m['incertains']} morceaux ont un tableau ou une page a verifier.")
    apres = invariants(c["corpus"], manifest)
    if avant != apres:
        raise ValueError(f"Le corpus a change pendant la lecture : {[k for k in avant if avant[k] != apres[k]]}")
    print("  manifeste, textes, extractions et documents bruts : inchanges (empreintes comparees avant et apres).")
    if not args.ecrire:
        print("Rien n'est ecrit. Pour poser les fichiers a cote des textes : tableaux migrer --ecrire")
    return 2 if bilan["echecs"] else 0


def rejets(c: dict[str, Path], manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """Propositions ecartees a l'extraction pour un tableau, avec leur motif (caches des morceaux courants)."""
    out = []
    for i, d in manifest["documents"].items():
        for chunk in (d.get("extraction") or {}).get("chunks", []):
            f = pc.corpus_path(c["corpus"], chunk["path"])
            if f.exists():   # le compte du manifeste disparait quand le morceau est repris du cache : on lit le cache
                out += [{"document": i, **r} for r in json.loads(f.read_text(encoding="utf-8")).get("rejected_proposals", [])
                        if str(r.get("reason", "")).startswith(TX.MOTIF)]
    return out


def controle(c, args, reglages, manifest) -> int:
    records, _ = records_de(c, manifest, _choisis(manifest, args.document), reglages)
    lignes, n = [""# Tableaux à vérifier"", "", f"{datetime.now():%Y-%m-%d %H:%M}, sans appel. Rien de ce qui suit n'est affiché ni envoyé au modèle "
                 "comme tableau. `tableaux valider DOCUMENT TABLEAU` après comparaison avec la page.", ""], Counter()
    for i, r in records.items():
        cas = TC.a_controler(r)
        if not cas:
            continue
        d = manifest["documents"][i]
        lignes += [f"## {i[:8]} · {', '.join(sorted({b['candidate_id'] for b in d['bindings']}))}", "", d["url"], ""]
        for x in cas:
            n[x["motifs"][0]] += 1
            lignes.append(f"- p. {x['page'] or '-'} · {x['quoi']} · {x['genre']} : " + " ; ".join(T.MOTIFS.get(m, m) for m in x["motifs"]))
        lignes.append("")
    ecartees = rejets(c, manifest)
    if ecartees:
        lignes += ["## Propositions écartées à l'extraction", ""] + [
            f"- {r['document'][:8]} · {r['title']} : {r['reason']} {json.dumps(r.get('tableau'), ensure_ascii=False)}" for r in ecartees]
    print(f"{sum(n.values())} cas a verifier dans {sum(x.startswith('## ') for x in lignes)} documents : {json.dumps(dict(n), ensure_ascii=False)} ; "
          f"{len(ecartees)} proposition(s) ecartee(s).")
    if args.rapport:
        args.rapport.parent.mkdir(parents=True, exist_ok=True)
        args.rapport.write_text("\n".join(lignes) + "\n", encoding="utf-8")
        print(f"Rapport : {args.rapport}")
    return 0


def valider(c, args, reglages, manifest) -> int:
    """Une personne a compare le tableau a la page : elle le valide, l'ecarte, ou en donne le titre dessine."""
    ids = _choisis(manifest, [args.doc])
    if len(ids) != 1:
        raise ValueError(f"{len(ids)} documents commencent par {args.doc} : donner un identifiant plus long.")
    if not (args.decision or args.titre):
        raise ValueError("Donner --decision valide|ecarte, --titre, ou les deux.")
    records, _ = records_de(c, manifest, ids, {"verifications": []})
    t = next((t for t in records[ids[0]]["tableaux"] if t["id"] == args.tableau), None)
    if t is None:
        raise ValueError(f"Tableau inconnu : {args.tableau}")
    if args.decision == "valide" and not t["places"]:
        raise ValueError("Ce tableau n'a pas pu etre retrouve dans le texte collecte : il ne peut pas etre valide tel quel.")
    fichier = B.lire_json(c["tableaux"], {}) or {}
    h = manifest["documents"][ids[0]]["content_hash"]
    v = {"content_hash": h, "document": ids[0], "tableau": t["id"], "page": t["page"], "empreinte": T.empreinte(t),
         **({"decision": args.decision} if args.decision else {}), **({"titre": args.titre} if args.titre else {}),
         "par": args.par, "le": f"{datetime.now():%Y-%m-%d}", **({"note": args.note} if args.note else {})}
    fichier["verifications"] = [x for x in fichier.get("verifications", []) if (x["content_hash"], x["tableau"]) != (h, t["id"])] + [v]
    B.ecrire_json(c["tableaux"], {"version": 1, "reglages": {k: reglages[k] for k in TC.REGLAGES}, "verifications": fichier["verifications"]})
    print(f"Enregistre dans {c['tableaux']} : {t['id']}, p. {t['page']}. Le relire en Markdown :\n\n{T.markdown(t)}")
    return 0


def payload(c, args, reglages, manifest) -> int:
    """Requete d'extraction d'un document, morceau par morceau, avant et apres. Rien n'est envoye."""
    ids = _choisis(manifest, [args.doc])
    records, _ = records_de(c, manifest, ids[:1], reglages)
    d = manifest["documents"][ids[0]]
    texte = json.loads(pc.corpus_path(c["corpus"], d["text_path"]).read_text(encoding="utf-8"))
    chunks = pc.document_chunks(texte)
    envois = TX.preparer(chunks, records[ids[0]])
    outline = list(dict.fromkeys(s["heading"] for s in texte["segments"] if s.get("heading")))[:100]
    modele, themes = _modele(manifest), _themes(c)
    sortie = []
    for chunk in chunks:
        e = envois.get(chunk["id"])
        if (args.morceau and chunk["id"] != args.morceau) or not (e and e["change"]):
            continue
        avant, apres = (pc.extraction_payload(d, chunk, modele, themes, outline, 32768, x) for x in (None, e))
        sortie.append({"morceau": chunk["id"], "cle_avant": pc.extraction_key(d, chunk, modele, themes),
                       "cle_apres": pc.extraction_key(d, chunk, modele, themes, e), "avant": avant, "apres": apres})
        print(f"{chunk['id']} : {len(json.dumps(avant, ensure_ascii=False))} -> {len(json.dumps(apres, ensure_ascii=False))} caracteres, "
              f"{len(e['tables'])} table(s), lignes {json.dumps(e['lignes'])}")
    print(f"{len(sortie)} morceau(x) change(s) sur {len(chunks)} ; les autres gardent leur requete et leur cle.")
    if args.sortie:
        pc.save_json(args.sortie, sortie)
        print(f"Requetes ecrites dans {args.sortie} (aucun envoi).")
    return 0


# --- Audit reproductible ----------------------------------------------------------------------------------------------

def fiches_par_place(base: dict[str, Any], hashes: set[str]) -> dict[tuple[str, str], list[tuple[str, int, int]]]:
    """(contenu, segment) -> (uid, debut, fin) des citations des mesures actives, toutes sources comprises."""
    out: dict[tuple[str, str], list[tuple[str, int, int]]] = {}
    for m in base["mesures"]:
        if m["statut"] in ("rejetee", "remplacee"):
            continue
        for s in m["versions"][-1].get("sources") or []:
            if s.get("content_hash") in hashes and s.get("segment_id"):
                out.setdefault((s["content_hash"], s["segment_id"]), []).append((m["uid"], int(s.get("start") or 0), int(s.get("end") or 0)))
    return out


def audit(c, args, reglages, manifest) -> int:
    """Registre des grilles et des pages signalees : page, methode, etat, confiance, provenance et fiches touchees. `--images` :
    constats faits en regardant les pages ; eux seuls valent « confirme »."""
    ids = _choisis(manifest, args.document)
    records, _ = records_de(c, manifest, ids, reglages)
    constats = {(x["content_hash"], x["page"], x.get("tableau")): x for x in (B.lire_json(args.images, []) if args.images else [])}
    base = B.lire_json(c["base"], {"mesures": []})
    places = fiches_par_place(base, {r["content_hash"] for r in records.values()})
    astra = {x["uid"] for x in (B.lire_json(args.astra, []) if args.astra else [])}
    registre, vus = [], set()
    for i, r in records.items():
        if r["content_hash"] in vus:
            continue
        vus.add(r["content_hash"])
        d = manifest["documents"][i]
        commun = {"document": i, "candidats": sorted({b["candidate_id"] for b in d["bindings"]}), "url": d["url"], "content_hash": r["content_hash"],
                  "provenance": {"outil": r["outil"], "version": r["version"], "text_hash": r["text_hash"]}}
        for t in r["tableaux"]:
            zones = t["places"] or ([{"segment_id": t["segment_id"], "debut": 0, "fin": 0}] if t["segment_id"] else [])
            dedans = sorted({u for z in t["places"] for u, a, b in places.get((r["content_hash"], z["segment_id"]), []) if a < z["fin"] and z["debut"] < b})
            page = sorted({u for z in zones for u, *_ in places.get((r["content_hash"], z["segment_id"]), [])})
            vu = constats.get((r["content_hash"], t["page"], t["id"]))
            registre.append({**commun, "page": t["page"], "objet": t["id"], "genre": t["genre"], "methode": t["methode"], "etat": t["etat"],
                             "motifs": t["motifs"], "lignes": len(t["lignes"]), "colonnes": len(t["lignes"][0]["cellules"]) + 1 if t["lignes"] else 0,
                             "confiance": "confirme" if vu and vu["image"] in OK_IMAGE else "deux lectures d'accord" if t["etat"] == T.SUR else "a verifier",
                             "constat": vu, "empreinte": T.empreinte(t), "places": t["places"], "repetitions": t.get("repetitions", []),
                             "fiches_dans_le_tableau": dedans, "fiches_de_la_page": page})
        for s in r["signalements"]:
            vu = constats.get((r["content_hash"], s["page"], None))
            registre.append({**commun, "page": s["page"], "objet": s["segment_id"], "genre": s["genre"], "methode": "signal", "etat": "signale",
                             "motifs": s["motifs"], "confiance": "confirme" if vu else "signal", "constat": vu, "extrait": s["extrait"],
                             "fiches_de_la_page": sorted({u for u, *_ in places.get((r["content_hash"], s["segment_id"]), [])})})
    surs = [x for x in registre if x["etat"] == T.SUR]
    touchees = {u for x in surs for u in x["fiches_dans_le_tableau"]}
    synthese = {
        "contenus_lus": len(vus), "pages_pdf": sum(len(json.loads(pc.corpus_path(c["corpus"], manifest["documents"][i]["text_path"]).read_text(encoding="utf-8"))["segments"])
                                                   for i in {r["content_hash"]: i for i, r in records.items()}.values() if manifest["documents"][i].get("format") == "pdf"),
        "grilles": dict(Counter(f"{x['genre']} · {x['etat']}" for x in registre if x["methode"] != "signal")),
        "signalements": dict(Counter(x["motifs"][0] for x in registre if x["methode"] == "signal")),
        "surs_confirmes_sur_l_image": sum(x["confiance"] == "confirme" for x in surs), "surs": len(surs),
        "constats": dict(Counter(x["constat"]["nature"] for x in registre if x.get("constat"))),
        "fiches_citant_un_tableau_sur": len(touchees), "fiches_dans_le_registre_astra": len(touchees & astra),
        "extraction": morceaux(c, manifest, records)}
    print(json.dumps(synthese, ensure_ascii=False, indent=1))
    if args.sortie:
        B.ecrire_json(args.sortie, {"genere_le": f"{datetime.now():%Y-%m-%d}", "synthese": synthese, "registre": registre})
        print(f"Registre : {args.sortie} ({len(registre)} entrees)")
    return 0


# --- Echantillon apparie pour les lecteurs Q2 (prepare, jamais lance) ---------------------------------------------------

def variantes(m: dict[str, Any], segments: list[dict[str, Any]], record: dict[str, Any], textes: Path) -> dict[str, Any] | None:
    """Trois passages de la meme mesure, encore non masques : A, celui d'aujourd'hui ; B, la meme fenetre, les memes mots, les lignes entieres
    du tableau mises en colonnes (effet du format) ; C, le tableau complet avec titre, unite et colonnes (effet du fond)."""
    import contexte_2027 as CX
    src = m["versions"][-1]["sources"][0]
    rang = {s["id"]: n for n, s in enumerate(segments)}
    i = rang.get(src.get("segment_id"))
    if i is None or segments[i]["text"][src["start"]:src["end"]] != src["quote"]:
        return None
    a = CX.passage(m, textes, lambda t: t)
    avant = "\n".join(s["text"] for s in segments[max(0, i - 1):i])
    bloc = avant + "\n" + segments[i]["text"] + "\n" + "\n".join(s["text"] for s in segments[i + 1:i + 2])
    base = {segments[i]["id"]: len(avant) + 1}
    if i:
        base[segments[i - 1]["id"]] = 0
    if i + 1 < len(segments):
        base[segments[i + 1]["id"]] = len(avant) + 1 + len(segments[i]["text"]) + 1
    centre = base[src["segment_id"]] + src["start"]
    d, f = max(0, centre - CX.FENETRE), min(len(bloc), centre + len(src["quote"]) + CX.FENETRE)
    if bloc[d:f].strip() != a:
        return None
    remplacements_b, remplacements_c, ids, coupes = [], [], [], 0
    for t in record["tableaux"]:
        if t["etat"] != T.SUR or not all(z["segment_id"] in base for z in t["places"]):
            continue
        x, y = min(base[z["segment_id"]] + z["debut"] for z in t["places"]), max(base[z["segment_id"]] + z["fin"] for z in t["places"])
        if not (x < f and d < y):
            continue
        entieres = [(l["id"], *next((base[z["segment_id"]] + z["debut"], base[z["segment_id"]] + z["fin"]) for z in T.zones_ligne(t, l))) for l in t["lignes"]]
        entieres = [e for e in entieres if d <= e[1] and e[2] <= f]
        ids.append(t["id"])
        coupes += len(t["lignes"]) - len(entieres)
        if entieres:   # sans numeros de ligne ni en-tetes ajoutes : les en-tetes visibles dans la fenetre y restent a leur place
            corps = T.markdown({**t, "entetes": [], "entetes_groupes": None}, [e[0] for e in entieres], reperes=False, entete=False)
            remplacements_b.append((entieres[0][1], entieres[-1][2], "\n" + corps + "\n"))
        remplacements_c.append((max(x, 0), y, "\n" + T.markdown(t, reperes=False) + "\n"))
    if not ids:
        return None

    def poser(remplacements: list[tuple[int, int, str]]) -> str:
        debut, fin = min([d, *(r[0] for r in remplacements)]), max([f, *(r[1] for r in remplacements)])
        texte = bloc[debut:fin]
        for p, q, s in sorted(remplacements, reverse=True):
            texte = texte[:p - debut] + s + texte[q - debut:]
        return texte.strip()
    return {"tableaux": ids, "lignes_hors_fenetre": coupes, "A": a, "B": poser(remplacements_b), "C": poser(remplacements_c)}


def echantillon(c, args, reglages, manifest) -> int:
    """Mesures dont le passage lu en q2 touche un tableau sur, en trois variantes, et des temoins sans tableau. Aucun appel."""
    import random

    import contexte_2027 as CX
    import lecture_q2_2027 as L
    from commun_2027 import blind_names
    base = B.lire_json(c["base"], None)
    if base is None:
        raise ValueError(f"{c['base']} absent.")
    records, _ = records_de(c, manifest, _choisis(manifest, None), reglages)
    par_hash = {r["content_hash"]: r for r in records.values()}
    masque = CX.masqueur(blind_names(base.get("candidates") or []))
    textes, segments, cas, temoins = c["corpus"] / "texts", {}, [], []
    for m in base["mesures"]:
        src = (m["versions"][-1].get("sources") or [{}])[0] or {}
        r = par_hash.get(src.get("content_hash"))
        if m["statut"] != "active" or not r or not (m.get("annotation") or {}).get("reponses"):
            continue
        surs = [t for t in r["tableaux"] if t["etat"] == T.SUR]
        if not surs:
            temoins.append(m["uid"])
            continue
        h = src["content_hash"]
        if h not in segments:
            segments[h] = json.loads((textes / f"{h}.json").read_text(encoding="utf-8"))["segments"]
        v = variantes(m, segments[h], r, textes)
        if v is None:
            continue
        dans = any(z["segment_id"] == src["segment_id"] and z["debut"] < src["end"] and src["start"] < z["fin"] for t in surs for z in t["places"])
        rep = m["annotation"]["reponses"]
        cas.append({"uid": m["uid"], "candidat": m["candidate_id"], "strate": "citation dans le tableau" if dans else "citation en prose",
                    "tableaux": v["tableaux"], "lignes_hors_fenetre": v["lignes_hors_fenetre"], "chiffree_actuel": rep.get("chiffree"),
                    "reponses_actuelles": {"methode": m["annotation"].get("methode"), "date": m["annotation"].get("date")},
                    "passages": {k: masque(v[k]) for k in "ABC"}})
    h = random.Random(args.graine)
    choisis = []
    for strate, part in (("citation en prose", args.n // 2), ("citation dans le tableau", args.n - args.n // 2)):
        groupe: dict[str, list[dict[str, Any]]] = {}
        for x in sorted((x for x in cas if x["strate"] == strate), key=lambda x: x["uid"]):
            groupe.setdefault(x["candidat"], []).append(x)
        for g in groupe.values():
            h.shuffle(g)
        pris: list[dict[str, Any]] = []
        while len(pris) < part and any(groupe.values()):   # un candidat apres l'autre : aucun ne domine l'echantillon
            for k in sorted(groupe):
                if groupe[k] and len(pris) < part:
                    pris.append(groupe[k].pop())
        choisis += pris
    choisis = [{"id": f"e{n:02d}", **x} for n, x in enumerate(choisis, 1)]   # l'uid contient le nom du candidat : il ne part pas
    temoins = sorted(h.sample(sorted(temoins), min(args.temoins, len(temoins))))
    lectures = len(choisis) * 4 + len(temoins) * 2   # A deux fois (bruit d'un lecteur a l'autre passage), B, C ; temoins : A deux fois
    arbitres = [m for m in base["mesures"] if (m.get("annotation") or {}).get("version") == "q2"]
    part_arbitree = sum(bool(m["annotation"].get("arbitrages")) for m in arbitres) / max(len(arbitres), 1)
    couts = {"lecteurs": round(lectures * (L.COUTS[L.LECTEUR1] + L.COUTS[L.LECTEUR2]), 2), "arbitre_au_plus": round(lectures * L.COUTS[L.ARBITRE], 2)}
    plan_ = {"cree_le": f"{datetime.now():%Y-%m-%d}", "graine": args.graine, "candidats_possibles": len(cas),
             "strates_possibles": dict(Counter(x["strate"] for x in cas)), "mesures": len(choisis), "temoins": temoins,
             "lectures_par_lecteur": lectures, "appels_lecteurs": lectures * 2, "cout_estime": couts, "part_arbitree_en_base": round(part_arbitree, 3),
             "comparaisons": {"A contre A": "bruit d'une lecture a l'autre", "A contre B": "effet du format seul, memes mots",
                              "B contre C": "effet du fond : colonnes, unite, titre et lignes que la fenetre coupait",
                              "temoins A contre A": "bruit hors tableau"},
             "mesures_a_relever": ["accord des deux lecteurs", "reponse a « chiffree » et montant retenu, contre le tableau lu a l'image", "blocs ouverts",
                                   "part envoyee a l'arbitre", "cout et duree"]}
    print(json.dumps({k: v for k, v in plan_.items() if k != "temoins"}, ensure_ascii=False, indent=1))
    print("Aucun appel n'est lance. Les passages sont masques comme ceux des lecteurs ; les fiches des relectures humaines ne sont pas modifiees.")
    if args.sortie:
        B.ecrire_json(args.sortie, {**plan_, "items": choisis})
        print(f"Echantillon : {args.sortie}")
    return 0


def options(sub: Any) -> None:
    p = sub.add_parser("tableaux", help="Tableaux des documents : lecture, controle, migration a blanc, audit (gratuit, aucun appel)")
    va = p.add_subparsers(dest="action", required=True)
    for nom, aide in (("plan", "Reglages et documents pas encore lus"), ("migrer", "Lit les tableaux des documents deja collectes ; a blanc sans --ecrire"),
                      ("controle", "Tableaux et pages a verifier, propositions ecartees"), ("audit", "Registre des grilles et des pages signalees")):
        q = va.add_parser(nom, help=aide)
        q.add_argument("--document", action="append", metavar="ID", help="Debut d'identifiant du manifeste (repetable)")
        if nom == "migrer":
            q.add_argument("--ecrire", action="store_true", help="Pose les fichiers dans corpus_programmes/tableaux (rien d'autre ne change)")
            q.add_argument("--forcer", action="store_true", help="Relit aussi les documents deja lus")
        if nom == "controle":
            q.add_argument("--rapport", type=Path, help="Fichier .md du rapport")
        if nom == "audit":
            q.add_argument("--images", type=Path, help="Constats faits sur les images des pages (JSON)")
            q.add_argument("--astra", type=Path, help="Registre des fiches deja signalees (docs/notes/audit_parasites_2027.json)")
            q.add_argument("--sortie", type=Path)
    q = va.add_parser("valider", help="Enregistre la verification d'une personne, apres comparaison avec la page")
    q.add_argument("doc", metavar="DOCUMENT")
    q.add_argument("tableau", metavar="TABLEAU", help="ex. s00004-t1")
    q.add_argument("--decision", choices=TC.DECISIONS)
    q.add_argument("--titre", help="Titre dessine dans la page, absent du texte du document")
    q.add_argument("--par", required=True)
    q.add_argument("--note")
    q = va.add_parser("payload", help="Requete d'extraction avant et apres, sans envoi")
    q.add_argument("doc", metavar="DOCUMENT")
    q.add_argument("--morceau")
    q.add_argument("--sortie", type=Path)
    q = va.add_parser("echantillon", help="Echantillon apparie A/B/C pour les lecteurs q2, avec son cout estime (aucun appel)")
    q.add_argument("--n", type=int, default=40)
    q.add_argument("--temoins", type=int, default=10)
    q.add_argument("--graine", type=int, default=20261223)
    q.add_argument("--sortie", type=Path)
