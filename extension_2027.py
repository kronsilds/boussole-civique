"""Extension de navigateur : les contours et la fiche de l'Atlas sur le vrai site d'un candidat. Rien n'est publie d'ici.

    python extension_2027.py plan        [--sites a,b]                          ce qu'elle contiendrait (gratuit, rien n'est ecrit)
    python extension_2027.py assembler   [--sites a,b] [--atlas URL] [--sortie DOSSIER]      essai sur ce PC, liens vers l'apercu local
    python extension_2027.py publique    [--export FICHIER] [--sortie DOSSIER]               version a deposer dans un magasin, et son archive zip
    python extension_2027.py donnees     [--export FICHIER] [--sortie DOSSIER]               les donnees seules, a publier a cote de l'Atlas (rien n'est envoye)

Le visiteur est sur le site du candidat, dans son propre navigateur : aucune page n'est recopiee, aucun relais, aucune consigne du site n'est
contournee. L'extension cherche dans la page affichee les citations deja publiees par l'Atlas, les entoure, et montre la fiche de la carte
dans le panneau lateral du navigateur. Ce qu'elle garantit, et que tests/test_extension_2027.py verifie :
- deux permissions, le panneau et une minuterie, et elle n'agit que sur les sites de la liste ;
- elle n'envoie rien. Son code est dans son dossier. Ses donnees y sont aussi, et l'Atlas peut en publier de plus recentes : un lot unique, le meme pour
  tous, demande a heure fixe et jamais a cause d'une page visitee (coffre.js, lot.js) ;
- le site garde ses liens, ses formulaires, ses demandes de cookies et ses scripts ; ni son texte ni ses balises ne sont changes ;
- aucun document de candidat n'est dans le dossier : des citations courtes et quelques mots autour, pour les situer.

La version publique est faite avec les donnees du site en ligne (telechargees de son adresse, ou --export), pas avec celles de ce PC : une fiche
et ses liens doivent dire la meme chose que l'Atlas.

Un PDF est demande par le navigateur du visiteur a celui qui le publie, jamais a l'Atlas, et dessine dans une page de l'extension (lecteur.js).

Le code des contours est celui de la page de lecture (ancrage.js, programme_formes.js, contours.js, agent.js), celui de la fiche est celui
de la carte. Bibliotheque standard seule ; les donnees viennent de donnees/programmes/ (programmes_2027.py) et de l'export.
Mode d'emploi et limites : docs/notes/extension_2027.md."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import re
import sys
import unicodedata
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import unquote, urlsplit

import pages_candidats_2027 as PC
import programmes_site_2027 as PG
import relais_site_2027 as RL
import serveur_constellation_2027 as SV

ICI = Path(__file__).parent
SOURCES = ICI / "web/extension"
# Liste fermee, sans « www. » (les deux formes sont acceptees) : l'extension n'agit nulle part ailleurs. `plan` dit les sites qui y manquent.
# Ecrite dans pages_candidats_2027.py, parce que la page de confidentialite, sur le site, la montre.
SITES = PC.SITES_EXTENSION
HOTES_PDF = PC.HOTES_PDF   # qui publie les PDF : lus par lecteur.js, avec une autorisation demandee au premier document de chacun
TITRES = {"attalpresident.fr/programme/france-puissante": "Une France puissante", "edouardphilippe.fr/programme": "Le programme"}   # plusieurs documents, un titre
MEDIAS = {"lcp.fr"}   # un media, pas le site d'un candidat : seulement ses pages connues
SORTIE, ATLAS = "runs/extension_atlas", "http://127.0.0.1:8032"
PUBLIQUE = "runs/extension_atlas_publique"
NOM_PUBLIC, VERSION = "Atlas des programmes 2027", "1.2.4"
NOM = f"{NOM_PUBLIC} (essai)"
DESCRIPTION = "Entoure, sur les sites des candidats à la présidentielle, les propositions relevées par l'Atlas. N'envoie rien de vos lectures."   # 132 signes au plus
EXPORT = "donnees/donnees_interface_2027.json"
MOTS = 44   # lettres gardees de chaque cote d'une citation ambigue : ancrage.js en compare 40
COMMUNS = RL.SCRIPTS   # ancrage, formes, finition, agent
PDFJS = Path("web/programme_direct") / PG.PDFJS
SCRIPTS_LECTEUR = ("adresse.js", "coffre.js", "activation.js", "pdf/ancrage.js", "atlas/programme_formes.js", "pdf/contours.js", "pdf/pdf.js", "porte.js", "lecteur.js")
FEUILLES_LECTEUR = ("couleurs.css", "atlas/polices.css", "atlas/programme.css", "pdf/contours.css", "pdf/direct.css", "lecteur.css")
SCRIPTS_FICHE = tuple(s for s in PG.SCRIPTS if not s.startswith("programme_") and s != "programme.js") + ("programme_liens.js", "programme_miroir.js")
FEUILLES_FICHE = (*PG.FEUILLES, "programme.css")
# Les donnees, separees du code : un lot complet, publie a une adresse fixe par version du schema. Un changement que les extensions installees ne
# sauraient pas lire demande un SCHEMA de plus (donc une autre adresse) ; une regle de rendu nouvelle, une EXTENSION_MIN plus grande.
SCHEMA, EXTENSION_MIN = 1, "1.2.0"
ADRESSE, MANIFESTE, LOT = SV.DONNEES_EXTENSION, "manifeste.json", "lot.json.gz"
SORTIE_DONNEES = "runs/extension_donnees"
CHAMPS = frozenset("id c t st sel title desc ds dv quote qs qd url src page date imp imp_src prec prec_llm v cat conf meth lec expl tags px maj badge ind rp ro rv tbv votes sup d rev rel revision citation_presente".split())
EXECUTABLE = re.compile(r"^\s*(javascript|vbscript|data|file|blob|filesystem|chrome[\w-]*|about):|<\s*/?\s*(script|iframe|object|embed|svg|img|style|link|meta|base|form)\b", re.I)
js = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
# Le lecteur de PDF a besoin de ses hotes et de WebAssembly (images JPEG 2000). Le panneau et la liste se les interdisent (RESERVE).
RESERVE = "<meta http-equiv=\"Content-Security-Policy\" content=\"connect-src 'self'; script-src 'self'\">"
CSP = ("default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src data:; connect-src {}; "
       "base-uri 'none'; form-action 'none'")


def etoile(grand: float = 5.6, petit: float = 2.3) -> str:
    """La meme etoile creuse que sur la page de lecture (etoileBranches, rendu.js)."""
    pts = [(grand if i % 2 == 0 else petit, -math.pi / 2 + i * math.pi / 5) for i in range(10)]
    return "".join(f"{'L' if i else 'M'}{r * math.cos(a):.2f} {r * math.sin(a):.2f}" for i, (r, a) in enumerate(pts)) + "Z"


def adresse_nue(url: str) -> str:
    """Comme `nue` dans fond.js : sans www, sans ancre, sans barre finale."""
    u = urlsplit(url)
    return re.sub(r"/+$", "", re.sub(r"^www\.", "", (u.hostname or "")) + u.path) + (f"?{u.query}" if u.query else "")


def site(url: str) -> str:
    return (urlsplit(url).hostname or "").removeprefix("www.")


def origines(hote: str) -> list[str]:
    """Les adresses a autoriser pour un hote : avec et sans www, car un site renvoie souvent de l'une a l'autre."""
    nu = hote.removeprefix("www.")
    return [f"https://{h}/*" for h in ([nu, f"www.{nu}"] if nu.count(".") == 1 else [hote])]


def manifeste(sites: tuple[str, ...], adresses: Iterable[str] = (), nom: str = NOM, atlas: str = "", pdf: Iterable[str] = (), donnees: str = "", site_atlas: str = "") -> dict[str, Any]:
    ou = [f"https://{w}{s}/*" for s in sites if s not in MEDIAS for w in ("", "www.")]
    ou += [f"https://{w}{a}*" for a in sorted(adresses) if a.partition("/")[0] in MEDIAS for w in ("", "www.")]
    return {"manifest_version": 3, "name": nom, "version": VERSION, "minimum_chrome_version": "116",
            "description": DESCRIPTION, **({"homepage_url": atlas + "/"} if atlas else {}),
            "icons": {str(n): f"icone-{n}.png" for n in (16, 32, 48, 128)},
            "action": {"default_title": "Pages annotées par l'Atlas", "default_popup": "pages.html"},
            "background": {"service_worker": "fond.js"},
            "content_scripts": [{"matches": ou, "js": ["contenu.js"], "run_at": "document_idle"},
                                 {"matches": list(dict.fromkeys([*ou, *([site_atlas + "/*"] if site_atlas else [])])), "js": ["navigation.js", "pdf_liens.js"], "run_at": "document_idle"}],
            # Panneau lateral du navigateur, a cote du site : aucun fichier de l'extension n'est ouvert aux pages.
            # « alarms » : chercher de nouvelles donnees a heure fixe, et non quand une page est visitee.
            "permissions": ["alarms", "sidePanel"],
            # Demandees une par une, quand le visiteur ouvre un premier PDF chez cet hote ; jamais a l'installation.
            **({"optional_host_permissions": sorted(pdf)} if pdf else {}),
            "side_panel": {"default_path": "panneau.html"},
            "content_security_policy": {"extension_pages": CSP.format(" ".join(["'self'", *([donnees] if donnees else []), *sorted(o.removesuffix("/*") for o in pdf)]))}}


def contenu() -> str:
    """Le script du site, dans une seule fonction. `agent` y est une fonction a part, relancee a chaque page : ses ecoutes et ses minuteries
    passent par la porte, qui les arrete toutes ensemble."""
    lire = lambda f: (ICI / f).read_text(encoding="utf-8").replace('"use strict";', "", 1)
    css = RL.styles_contours((ICI / f).read_text(encoding="utf-8") for f in RL.STYLES).replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")
    *bibliotheque, agent = COMMUNS
    return ("(() => {\n\"use strict\";\nconst CHEZ_LUI = true, ETOILE_ATLAS = " + json.dumps(etoile()) + ", STYLES = `" + css + "`;\n"
            + "\n".join(map(lire, bibliotheque))
            + "\nfunction agent(PORTE, { ecouter: addEventListener, plusTard: setTimeout, souvent: setInterval, Observateur: MutationObserver }) {\n"
            + lire(agent) + "\n}\n" + "\n".join((SOURCES / f).read_text(encoding="utf-8") for f in ("porte.js", "ronde.js")) + "\n})();\n")


def panneau(pictos: dict[str, str]) -> str:
    symboles = "".join(f'<symbol id="pi-{PC.e(t)}" viewBox="0 0 24 24">{d}</symbol>' for t, d in pictos.items())
    feuilles = "".join(f'<link rel="stylesheet" href="{f}">\n' for f in ("couleurs.css", *(f"atlas/{f}" for f in FEUILLES_FICHE), "panneau.css"))
    scripts = "".join(f'<script src="{s}" defer></script>\n' for s in ("adresse.js", "coffre.js", "activation.js", "navigation.js", *(f"atlas/{s}" for s in SCRIPTS_FICHE), "panneau.js"))
    return (f'<!doctype html>\n<html lang="fr" data-habillage="encre-papier">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width">\n{RESERVE}\n'
            f'<title>Fiche de l’Atlas des programmes</title>\n{feuilles}{scripts}</head>\n<body>\n'
            f'<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">{symboles}</svg>\n</body>\n</html>\n')


def lettres(t: str) -> str:
    """Sans blancs, signes invisibles ni traits d'union : ce qui peut s'ecrire autrement d'une page a l'autre ne distingue rien."""
    return re.sub(r"[\s\u00ad\u200b\u2060\ufeff\u2010-\u2014-]+", "", re.sub("[\u2018\u2019]", "'", unicodedata.normalize("NFKC", t)))


def autour(f: dict[str, Any], texte: str) -> dict[str, str]:
    """Les mots de chaque cote d'une citation, seulement s'ils servent : citation tres courte, repetee dans le document, introuvable telle quelle,
    ou qui coupe un mot. Partout ailleurs la citation suffit, et rien de plus du document n'est emporte."""
    av, ap, q = f.get("av", ""), f.get("ap", ""), lettres(f["q"])
    coupe = (av[-1:] + f["q"][:1]).isalnum() and av or (f["q"][-1:] + ap[:1]).isalnum() and ap
    if len(q) >= 12 and not coupe and texte.find(q) >= 0 and texte.find(q) == texte.rfind(q):
        return {}
    droite = re.compile(r"\s*(?:\S\s*){0,%d}" % MOTS)
    return {"av": droite.match(av[::-1])[0][::-1], "ap": droite.match(ap)[0]}


def lecteur() -> str:
    """La page qui montre un PDF a son adresse d'origine (lecteur.js)."""
    return ('<!doctype html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width">\n<title>PDF annoté</title>\n'
            + "".join(f'<link rel="stylesheet" href="{f}">\n' for f in FEUILLES_LECTEUR) + "".join(f'<script src="{s}" defer></script>\n' for s in SCRIPTS_LECTEUR) + "</head>\n<body>\n</body>\n</html>\n")


def page_extension(pg: PG.Programmes, cle: str) -> dict[str, Any]:
    """Une page : ses propositions dans l'ordre, chacune avec sa citation. Rien d'autre du document, sauf les mots qui departagent deux passages."""
    d = pg.citations(cle)
    texte = lettres("".join(s["t"] for n in range(1, len(d["pages"]) + 1) for s in json.loads((pg.dossier / cle / f"texte-{n}.json").read_text(encoding="utf-8"))))
    c = pg.corpus.candidats[d["c"]]
    return {"cle": cle, "titre": d["titre"], "url": d["url"], "collecte": (d["collecte"] or "")[:10],
            "candidat": {"id": d["c"], **{k: c.get(k) for k in ("name", "last_name", "color", "color_sombre", "status")}},
            "propositions": [{"id": p["id"], "title": p["title"], **({"ro": p["ro"]} if p.get("ro") else {}), **({"ref": p["ref"]["title"]} if p.get("ref") else {}),
                              **({"sans": 1} if p.get("ro") and not p.get("ref") else {}), "f": [{"q": f["q"], **({"p": f["p"]} if d["format"] == "pdf" else {}), **autour(f, texte)} for f in p["f"]]}
                             for p in d["propositions"] if p["f"]]}   # sans passage : citation changee depuis, la page n'a rien a montrer


def reunir(pages: list[dict[str, Any]]) -> dict[str, Any]:
    """Une adresse, une page : plusieurs documents ont pu y etre lus (onglets, versions). Le plus fourni passe d'abord ; une proposition n'y
    est qu'une fois, avec les passages que les autres documents lui ajoutent. Celles que la page n'a plus restent sans contour, et c'est dit."""
    premiere, *autres = sorted(pages, key=lambda p: -len(p["propositions"]))
    par = {p["id"]: p for p in premiere["propositions"]}
    for page in autres:
        for p in page["propositions"]:
            deja = par.setdefault(p["id"], p)
            if deja is not p:
                deja["f"] += [f for f in p["f"] if f["q"] not in {x["q"] for x in deja["f"]}]
    return {**premiere, "propositions": list(par.values())}


def lisibles(pg: PG.Programmes, format_: str) -> dict[str, int]:
    """Les documents de ce format, dans leur derniere version, et le nombre de propositions de l'export qu'on y retrouve (une au moins)."""
    n = Counter(cle for cles in pg.places.values() for cle in set(cles))
    return {cle: n[cle] for cle, d in pg.documents.items() if d["format"] == format_ and not d.get("suivante") and n[cle]}


def fiches_publiques(data: dict[str, Any]) -> dict[str, Any]:
    """Ce que la fiche montre, et rien de plus : liste fermee. Sans les longs passages qui entourent une citation : on lit deja le document."""
    meta = data.get("meta") or {}
    q2 = meta.get("questionnaire_q2") or {}
    return {"meta": {**{k: meta[k] for k in ("genere_le", "lecture", "roles") if k in meta}, "questionnaire_q2": {k: q2[k] for k in ("questions", "complements") if k in q2},
                    "formules_q2": {k: meta["formules_q2"][k] for k in ("revenus", "deux_lecteurs") if k in (meta.get("formules_q2") or {})}},
            "schema": data["schema"], "themes": data["themes"], "sous_themes": data["sous_themes"], "candidates": data["candidates"],
            "proposals": [{k: v for k, v in p.items() if k in CHAMPS} for p in data["proposals"]]}


def refusables(v: Any, ou: str = "") -> list[str]:
    """Les textes que l'extension refuserait (verifierValeurs, lot.js) : les trouver ici, avant qu'un lot entier soit refuse chez tout le monde."""
    if isinstance(v, str):
        return [ou] if len(v) > 60000 or EXECUTABLE.search(v) else []
    paires = v.items() if isinstance(v, dict) else ((x.get("id", i) if isinstance(x, dict) else i, x) for i, x in enumerate(v)) if isinstance(v, list) else ()
    return [r for k, x in paires for r in refusables(x, f"{ou}/{k}")]


def sans_contour(pg: PG.Programmes, data: dict[str, Any], places: dict[str, list[str]], liste: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Publier les fiches non ancrées aussi, avec une raison vérifiable ; jamais inventer un contour."""
    absentes = {p["id"]: p for p in data["proposals"] if p["id"] not in places}
    connues = {d["cle"] for d in liste}
    par_adresse = {adresse_nue(d["url"]): d["cle"] for d in liste if not d.get("pdf")}
    releve: dict[str, list[tuple[str | None, bool]]] = {}
    for cle, doc in pg.documents.items():
        page = cle if cle in connues else par_adresse.get(adresse_nue(doc["url"])) if doc["format"] == "html" else None
        for p in doc["propositions"]:
            if p["id"] in absentes:
                releve.setdefault(p["id"], []).append((page, bool(p.get("f"))))
    out = []
    for uid, p in absentes.items():
        l = releve.get(uid, [])
        raison = ("hors_catalogue" if pg.places.get(uid) else "citation_modifiee" if any(f for _, f in l)
                  else "ancrage_non_verifie" if l else "source_non_preparee")
        out.append({"id": uid, "c": p["c"], "titre": p["title"], "raison": raison, "cles": sorted({c for c, _ in l if c})})
    return out


def lot(racine: Path, export: bytes) -> dict[str, Any]:
    """Le meme export donne toujours le meme lot, donc la meme version : sinon, tout le monde le retelechargerait pour rien.
    Toutes les donnees de l'extension, tirees d'un seul export de l'Atlas : les fiches, les pages connues, leurs citations et leurs sujets. Le
    meme lot pour tout le monde, quels que soient les sites de l'extension installee (coffre.js laisse de cote ceux qu'elle ne connait pas)."""
    data = json.loads(export)
    pg = PG.Programmes(racine)
    pg.actualiser(PC.Corpus(data, {}), data)
    groupes: dict[str, list[dict[str, Any]]] = {}
    for cle in lisibles(pg, "html"):
        url = pg.documents[cle]["url"]
        if site(url) in SITES:
            groupes.setdefault(adresse_nue(url), []).append(page_extension(pg, cle))
    if not groupes:
        raise SystemExit("Aucune page préparée pour ces sites : lancer d'abord « programmes_2027.py generer » dans ce dossier.")
    adresses = {a: reunir(g) | ({"titre": TITRES[a]} if a in TITRES else {}) for a, g in groupes.items()}
    pages = {p["cle"]: p for p in adresses.values()}
    # Dans le lecteur du navigateur, rien ne se dessine sur un PDF : celui de l'extension va le chercher ou il est publie. Un hote inconnu est
    # laisse de cote (`plan` le dit) : il faut d'abord l'ajouter a la liste, que montre la page de confidentialite.
    documents = {cle: page_extension(pg, cle) for cle in lisibles(pg, "pdf") if site(pg.documents[cle]["url"]) in HOTES_PDF}
    # Un livre en ligne a un seul titre pour toutes ses pages : la fin de l'adresse dit alors laquelle.
    titres = Counter((p["candidat"]["id"], p["titre"]) for p in pages.values())
    ou = lambda p: {"ou": " › ".join(unquote(urlsplit(p["url"]).path).strip("/").replace("-", " ").split("/")[-2:])} if titres[p["candidat"]["id"], p["titre"]] > 1 else {}
    # Pour choisir le second document du miroir : les sujets de chaque page, ceux de chaque candidat dans tous ses textes, et ou lire une proposition.
    places: dict[str, list[str]] = {}
    liste = []
    for cle, p in (pages | documents).items():
        p["url"] = PG.sans_ancre(p["url"])
        vus: dict[str, set[str]] = {}
        for x in p["propositions"]:
            places.setdefault(x["id"], []).append(cle)
            if (r := pg.corpus.porteuse(x["id"])) and r.get("st"):
                vus.setdefault(r["st"], set()).add(r["id"])
        liste.append({"cle": cle, "c": p["candidat"]["id"], "titre": p["titre"], "url": p["url"], "n": len(p["propositions"]), "s": {s: len(l) for s, l in sorted(vus.items())},
                      **({"pdf": 1} if cle in documents else ou(p))})
    non_situees = sans_contour(pg, data, places, liste)
    fiches = pg.corpus.candidats
    candidats = [{"id": i, **{k: fiches[i].get(k) for k in ("name", "last_name", "color", "color_sombre", "status")}} for i in sorted({x["c"] for x in [*liste, *non_situees]}, key=lambda i: PC.cle_nom(fiches[i]))]
    corps = {"schema": SCHEMA, "date": str(data["meta"]["genere_le"]), "instantane": hashlib.sha256(export).hexdigest(),
             "adresses": {a: p["cle"] for a, p in adresses.items()}, "candidats": candidats, "pages": liste, "sujets": {c: dict(sorted(l.items())) for c, l in sorted(pg.index()["sujets"].items())}, "places": places,
             "documents": pages | documents, "atlas": fiches_publiques(data), "sans_contour": non_situees}
    corps["nombres"] = {"fiches": len(corps["atlas"]["proposals"]), "pages": len(liste), "propositions": sum(x["n"] for x in liste),
                        "passages": sum(len(x["f"]) for d in corps["documents"].values() for x in d["propositions"]), "sans_contour": len(non_situees)}
    if mauvais := refusables(corps):
        raise SystemExit("Textes que l'extension refuserait (balise ou adresse exécutable), à corriger dans l'Atlas : " + ", ".join(mauvais[:10]))
    return {"version": f"{corps['date'][:10]}-{hashlib.sha256(js(corps)).hexdigest()[:12]}", **corps}


def publier_lot(contenu_: dict[str, Any]) -> dict[str, bytes]:
    """Les deux fichiers publies : le lot, et le petit manifeste qui dit lequel c'est. Leurs adresses ne changent jamais (lot.js)."""
    brut = js(contenu_)
    zippe = gzip.compress(brut, 9, mtime=0)
    return {MANIFESTE: js({"schema": SCHEMA, "version": contenu_["version"], "date": contenu_["date"], "instantane": contenu_["instantane"], "extension_min": EXTENSION_MIN,
                           "sha256": hashlib.sha256(zippe).hexdigest(), "taille": len(zippe), "taille_brute": len(brut)}), LOT: zippe}


def fichiers(racine: Path, sites: tuple[str, ...], atlas: str, export: bytes | None = None, publique: bool = False) -> dict[str, bytes]:
    donnees = lot(racine, export or (racine / EXPORT).read_bytes())
    pictos = PC.pictos((ICI / "web/constellation_2027.html").read_text(encoding="utf-8"))
    pdf = {o for h in HOTES_PDF for o in origines(h)}   # tous les hotes de la liste : un nouveau PDF chez eux n'attend pas une nouvelle version
    marque = manifeste(sites, donnees["adresses"], *((NOM_PUBLIC, atlas) if publique else (NOM, "")), pdf, f"{atlas}{ADRESSE}{SCHEMA}/", atlas)
    reglages = {"ATLAS": atlas, "ETOILE_ATLAS": etoile()}
    out = {"manifest.json": json.dumps(marque, ensure_ascii=False, indent=1).encode("utf-8"), "contenu.js": contenu().encode("utf-8"),
           "panneau.html": panneau(pictos).encode("utf-8"), "lecteur.html": lecteur().encode("utf-8"), "couleurs.css": PC.COULEURS.strip().encode("utf-8"),
           "adresse.js": "".join(f"const {k} = {json.dumps(v, ensure_ascii=False)};\n" for k, v in reglages.items()).encode("utf-8")}
    out |= {f"donnees/{n}": v for n, v in publier_lot(donnees).items()}   # le meme lot que celui publie : de quoi marcher des l'installation, et sans reseau
    out |= {f.name: f.read_bytes() for f in sorted(SOURCES.iterdir()) if f.is_file() and f.name != "ronde.js"}
    out |= {f"pdf/{f}": (PG.DOSSIER_DIRECT / f).read_bytes() for f in ("ancrage.js", "contours.js", "pdf.js", "contours.css", "direct.css")}
    out |= {f"pdfjs/{f.relative_to(ICI / PDFJS).as_posix()}": f.read_bytes() for f in sorted((ICI / PDFJS).rglob("*")) if f.is_file()}
    out["atlas/programme_formes.js"] = (ICI / "web/constellation/programme_formes.js").read_bytes()
    out |= {f"atlas/{f}": (ICI / "web/constellation" / f).read_bytes() for f in (*FEUILLES_FICHE, *SCRIPTS_FICHE)}
    return out


def sites_absents(racine: Path) -> list[str]:
    """Sites des documents prepares que la liste ne connait pas : un nouveau candidat, un site qui a change d'adresse."""
    docs = json.loads((racine / PG.DOSSIER / PG.INDEX).read_text(encoding="utf-8"))["documents"]
    ici = lambda format_: {site(d["url"]) for d in docs if d["format"] == format_ and not d.get("suivante")}
    return sorted(ici("html") - set(SITES) | ici("pdf") - set(HOTES_PDF))


def ecrire(dossier: Path, contenus: dict[str, bytes]) -> None:
    """Remplace un assemblage precedent, jamais un autre dossier."""
    if dossier.exists() and any(dossier.iterdir()):
        try:
            sien = json.loads((dossier / "manifest.json").read_text(encoding="utf-8")).get("name") in (NOM, NOM_PUBLIC)
        except (OSError, ValueError):
            sien = False
        if not sien:
            raise SystemExit(f"{dossier} contient autre chose que l'extension : choisir un autre dossier.")
        for f in [f for f in dossier.rglob("*") if f.is_file()]:   # ce qui n'a pas change n'est pas reecrit : un disque lent y passait la minute
            if f.relative_to(dossier).as_posix() not in contenus:
                f.unlink()
    for nom, brut in contenus.items():
        f = dossier / nom
        if f.is_file() and f.stat().st_size == len(brut) and f.read_bytes() == brut:
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(brut)


def archiver(cible: Path, contenus: dict[str, bytes]) -> None:
    """Le zip que demandent les magasins, manifest.json a la racine. Memes fichiers, meme archive : les dates n'y sont pas."""
    with zipfile.ZipFile(cible, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for nom, brut in sorted(contenus.items()):
            z.writestr(zipfile.ZipInfo(nom, (2027, 1, 1, 0, 0, 0)), brut, zipfile.ZIP_DEFLATED)


def export_en_ligne(atlas: str) -> bytes:
    """L'export que le site montre aujourd'hui. Une seule demande, a notre propre site."""
    demande = urllib.request.Request(f"{atlas}/{EXPORT}", headers={"Accept-Encoding": "gzip"})
    with urllib.request.urlopen(demande, timeout=60) as r:
        brut = r.read()
        return gzip.decompress(brut) if r.headers.get("Content-Encoding") == "gzip" else brut


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("action", choices=("plan", "assembler", "publique", "donnees"))
    parser.add_argument("--racine", type=Path, default=ICI)
    parser.add_argument("--sites", default=",".join(SITES))
    parser.add_argument("--atlas", help=f"adresse ouverte par les liens de la fiche ({ATLAS}, ou celle du site pour « publique »)")
    parser.add_argument("--export", type=Path, help="export deja telecharge du site public, pour « publique » et « donnees »")
    parser.add_argument("--sortie", type=Path)
    args = parser.parse_args(argv)
    publique = args.action == "publique"
    atlas = args.atlas or ((PC.adresse_canonique((ICI / "web/constellation_2027.html").read_text(encoding="utf-8")) or "").rstrip("/") if publique else ATLAS)
    sites = tuple(s.strip().lower() for s in args.sites.split(",") if s.strip())
    if not sites or not set(sites) <= set(SITES):
        parser.error("site inconnu ; sites possibles : " + ", ".join(SITES))
    if not re.fullmatch(r"https://[a-z0-9.-]+" + ("" if publique else r"|http://127\.0\.0\.1:\d{2,5}"), atlas):
        parser.error("--atlas : une adresse https, ou celle de ce PC pour un essai, sans chemin.")
    export = (args.export.read_bytes() if args.export else export_en_ligne(atlas)) if publique else None
    if args.action == "donnees":
        dossier = (args.sortie or args.racine / SORTIE_DONNEES) / str(SCHEMA)
        contenu_ = lot(args.racine, args.export.read_bytes() if args.export else (args.racine / EXPORT).read_bytes())
        publies = publier_lot(contenu_)
        dossier.mkdir(parents=True, exist_ok=True)
        for nom in (LOT, MANIFESTE):   # le manifeste en dernier : il ne nomme jamais un lot absent
            (dossier / f"{nom}.tmp").write_bytes(publies[nom])
            (dossier / f"{nom}.tmp").replace(dossier / nom)
        print(f"Données {contenu_['version']} : {contenu_['nombres']}, {len(publies[LOT]) / 1e6:.1f} Mo, dans {dossier}. Rien n'est envoyé.")
        return 0
    contenus = fichiers(args.racine, sites, atlas, export, publique)
    contenu_ = json.loads(gzip.decompress(contenus[f"donnees/{LOT}"]))
    pages = contenu_["pages"]
    for s in sites:
        ici = [p for p in pages if not p.get("pdf") and site(p["url"]) == s]
        print(f"  {s} : {len(ici)} page{'s' * (len(ici) > 1)}, {sum(p['n'] for p in ici)} propositions")
    print(f"{len({p['c'] for p in pages if not p.get('pdf')})} candidats sur leur site ; {sum(p.get('pdf', 0) for p in pages)} PDF, lus a leur adresse d'origine ; {len({p['c'] for p in pages})} candidats en tout")
    if oubli := sites_absents(args.racine):
        print("Sites absents de la liste, donc sans contours : " + ", ".join(oubli))
    print(f"Données {contenu_['version']}, {len(contenus[f'donnees/{LOT}']) / 1e6:.1f} Mo ; {contenu_['nombres']['fiches']} fiches")
    print(f"{len(contenus)} fichiers, {sum(map(len, contenus.values())) / 1e6:.1f} Mo ; liens de la fiche vers {atlas}")
    passages = [f for d in contenu_["documents"].values() for p in d["propositions"] for f in p["f"]]
    print(f"{len(passages)} passages, dont {sum('av' in f for f in passages)} avec quelques mots autour, pour les départager")
    if args.action != "plan":
        dossier = args.sortie or args.racine / (PUBLIQUE if publique else SORTIE)
        ecrire(dossier, contenus)
        print(f"Extension assemblée dans {dossier}")
    if publique:
        archive = dossier.with_name(f"{dossier.name}-{VERSION}-beta.zip")
        archiver(archive, contenus)
        print(f"Archive à déposer : {archive} ({archive.stat().st_size / 1e6:.1f} Mo)")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
