"""Extension de navigateur : les contours et la fiche de l'Atlas sur le vrai site d'un candidat. Essai local, rien n'est publie.

    python extension_2027.py plan        [--sites a,b]                          ce qu'elle contiendrait (gratuit, rien n'est ecrit)
    python extension_2027.py assembler   [--sites a,b] [--atlas URL] [--sortie DOSSIER]

Le visiteur est sur le site du candidat, dans son propre navigateur : aucune page n'est recopiee, aucun relais, aucune consigne du site n'est
contournee. L'extension cherche dans la page affichee les citations deja publiees par l'Atlas, les entoure, et montre la fiche de la carte
dans le panneau lateral du navigateur. Ce qu'elle garantit, et que tests/test_extension_2027.py verifie :
- une seule permission, celle du panneau, et elle n'agit que sur les sites de la liste ;
- elle n'envoie rien : tout est dans son dossier, et sa politique de securite interdit au panneau de parler a un serveur ;
- le site garde ses liens, ses formulaires, ses demandes de cookies et ses scripts ; ni son texte ni ses balises ne sont changes ;
- aucun document de candidat n'est dans le dossier : des citations courtes et quelques mots autour, pour les situer.

Le code des contours est celui de la page de lecture (ancrage.js, programme_formes.js, contours.js, agent.js), celui de la fiche est celui
de la carte. Bibliotheque standard seule ; les donnees viennent de donnees/programmes/ (programmes_2027.py) et de l'export.
Mode d'emploi et limites : docs/notes/extension_2027.md."""
from __future__ import annotations

import argparse
import gzip
import json
import math
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

import pages_candidats_2027 as PC
import programmes_site_2027 as PG
import relais_site_2027 as RL

ICI = Path(__file__).parent
SOURCES = ICI / "web/extension"
SITES = ("lafrancehumaniste.fr", "melenchon2027.fr", "attalpresident.fr")   # l'essai : un site ouvert, deux qui refusent d'etre montres ailleurs
SORTIE, ATLAS = "runs/extension_atlas", "http://127.0.0.1:8032"
NOM, VERSION = "Atlas des programmes 2027 (essai)", "0.1.0"
COMMUNS = RL.SCRIPTS   # ancrage, formes, finition, agent
SCRIPTS_FICHE = tuple(s for s in PG.SCRIPTS if not s.startswith("programme_") and s != "programme.js") + ("programme_liens.js",)
FEUILLES_FICHE = (*PG.FEUILLES, "programme.css")
CSP = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src data:; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'")


def etoile(grand: float = 5.6, petit: float = 2.3) -> str:
    """La meme etoile creuse que sur la page de lecture (etoileBranches, rendu.js)."""
    pts = [(grand if i % 2 == 0 else petit, -math.pi / 2 + i * math.pi / 5) for i in range(10)]
    return "".join(f"{'L' if i else 'M'}{r * math.cos(a):.2f} {r * math.sin(a):.2f}" for i, (r, a) in enumerate(pts)) + "Z"


def adresse_nue(url: str) -> str:
    """Comme `nue` dans fond.js : sans www, sans ancre, sans barre finale."""
    u = urlsplit(url)
    return re.sub(r"/+$", "", re.sub(r"^www\.", "", (u.hostname or "")) + u.path) + (f"?{u.query}" if u.query else "")


def manifeste(sites: tuple[str, ...]) -> dict[str, Any]:
    ou = [f"https://{s}/*" for s in sites]
    return {"manifest_version": 3, "name": NOM, "version": VERSION, "minimum_chrome_version": "116",
            "description": "Entoure, sur le site d'un candidat, les propositions relevées par l'Atlas des programmes. N'envoie rien.",
            "icons": {str(n): f"icone-{n}.png" for n in (16, 32, 48, 128)},
            "action": {"default_title": "Pages annotées par l'Atlas", "default_popup": "pages.html"},
            "background": {"service_worker": "fond.js"},
            "content_scripts": [{"matches": ou, "js": ["contenu.js"], "run_at": "document_idle"}],
            # Panneau lateral du navigateur, a cote du site : aucun fichier de l'extension n'est ouvert aux pages.
            "permissions": ["sidePanel"],
            "content_security_policy": {"extension_pages": CSP}}


def contenu() -> str:
    """Le script du site, dans une seule fonction. `agent` y est une fonction a part, relancee a chaque page : ses ecoutes et ses minuteries
    passent par la porte, qui les arrete toutes ensemble."""
    lire = lambda f: (ICI / f).read_text(encoding="utf-8").replace('"use strict";', "", 1)
    css = RL.styles_contours((ICI / f).read_text(encoding="utf-8") for f in RL.STYLES).replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")
    *bibliotheque, agent = COMMUNS
    return ("(() => {\n\"use strict\";\nconst CHEZ_LUI = true, ETOILE_ATLAS = " + json.dumps(etoile()) + ", STYLES = `" + css + "`;\n"
            + "\n".join(map(lire, bibliotheque))
            + "\nfunction agent(PORTE, { ecouter: addEventListener, plusTard: setTimeout, souvent: setInterval, Observateur: MutationObserver }) {\n"
            + lire(agent) + "\n}\n" + (SOURCES / "porte.js").read_text(encoding="utf-8") + "\n})();\n")


def panneau(pictos: dict[str, str]) -> str:
    symboles = "".join(f'<symbol id="pi-{PC.e(t)}" viewBox="0 0 24 24">{d}</symbol>' for t, d in pictos.items())
    feuilles = "".join(f'<link rel="stylesheet" href="{f}">\n' for f in ("couleurs.css", *(f"atlas/{f}" for f in FEUILLES_FICHE), "panneau.css"))
    scripts = "".join(f'<script src="{s}" defer></script>\n' for s in ("adresse.js", *(f"atlas/{s}" for s in SCRIPTS_FICHE), "panneau.js"))
    return (f'<!doctype html>\n<html lang="fr" data-habillage="encre-papier">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width">\n'
            f'<title>Fiche de l’Atlas des programmes</title>\n{feuilles}{scripts}</head>\n<body>\n'
            f'<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">{symboles}</svg>\n</body>\n</html>\n')


def page_extension(pg: PG.Programmes, cle: str) -> dict[str, Any]:
    """Une page : ses propositions dans l'ordre, chacune avec sa citation et quelques mots autour. Rien d'autre du document."""
    d = pg.citations(cle)
    c = pg.corpus.candidats[d["c"]]
    return {"cle": cle, "titre": d["titre"], "url": d["url"], "collecte": (d["collecte"] or "")[:10],
            "candidat": {"id": d["c"], **{k: c.get(k) for k in ("name", "last_name", "color", "color_sombre", "status")}},
            "propositions": [{"id": p["id"], "title": p["title"], **({"ro": p["ro"]} if p.get("ro") else {}), **({"ref": p["ref"]["title"]} if p.get("ref") else {}),
                              **({"sans": 1} if p.get("ro") and not p.get("ref") else {}), "f": [{k: f[k] for k in ("q", "av", "ap") if k in f} for f in p["f"]]}
                             for p in d["propositions"]]}


def choisir(pg: PG.Programmes, sites: tuple[str, ...]) -> list[str]:
    """Les pages web de ces sites, dans leur derniere version, qui portent au moins une citation."""
    return [cle for cle, d in pg.documents.items()
            if d["format"] == "html" and not d.get("suivante") and urlsplit(d["url"]).hostname in sites and any(p["f"] for p in d["propositions"])]


def fichiers(racine: Path, sites: tuple[str, ...], atlas: str) -> dict[str, bytes]:
    export = (racine / "donnees/donnees_interface_2027.json").read_bytes()
    data = json.loads(export)
    pictos = PC.pictos((ICI / "web/constellation_2027.html").read_text(encoding="utf-8"))
    pg = PG.Programmes(racine)
    pg.actualiser(PC.Corpus(data, pictos), data)
    cles = choisir(pg, sites)
    if not cles:
        raise SystemExit("Aucune page préparée pour ces sites : lancer d'abord « programmes_2027.py generer » dans ce dossier.")
    pages = {cle: page_extension(pg, cle) for cle in cles}
    js = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    # Un livre en ligne a un seul titre pour toutes ses pages : la fin de l'adresse dit alors laquelle.
    titres = Counter((p["candidat"]["id"], p["titre"]) for p in pages.values())
    ou = lambda p: {"ou": " › ".join(unquote(urlsplit(p["url"]).path).strip("/").replace("-", " ").split("/")[-2:])} if titres[p["candidat"]["id"], p["titre"]] > 1 else {}
    candidats = sorted({p["candidat"]["id"]: p["candidat"]["name"] for p in pages.values()}.items(), key=lambda x: PC.cle_nom(pg.corpus.candidats[x[0]]))
    out = {"manifest.json": json.dumps(manifeste(sites), ensure_ascii=False, indent=1).encode("utf-8"), "contenu.js": contenu().encode("utf-8"),
           "panneau.html": panneau(pictos).encode("utf-8"), "couleurs.css": PC.COULEURS.strip().encode("utf-8"), "adresse.js": f"const ATLAS = {json.dumps(atlas)};\n".encode("utf-8"),
           "donnees/pages.json": js({"adresses": {adresse_nue(p["url"]): c for c, p in pages.items()}, "candidats": [{"id": i, "name": n} for i, n in candidats],
                                     "pages": [{"c": p["candidat"]["id"], "titre": p["titre"], "url": p["url"], "n": len(p["propositions"]), **ou(p)} for p in pages.values()]}),
           "donnees/atlas.json.gz": gzip.compress(export, 9, mtime=0)}
    out |= {f"donnees/pages/{c}.json": js(p) for c, p in pages.items()}
    out |= {f.name: f.read_bytes() for f in sorted(SOURCES.iterdir()) if f.is_file() and f.name != "porte.js"}
    out |= {f"atlas/{f}": (ICI / "web/constellation" / f).read_bytes() for f in (*FEUILLES_FICHE, *SCRIPTS_FICHE)}
    return out


def ecrire(dossier: Path, contenus: dict[str, bytes]) -> None:
    """Remplace un assemblage precedent, jamais un autre dossier."""
    if dossier.exists() and any(dossier.iterdir()):
        try:
            sien = json.loads((dossier / "manifest.json").read_text(encoding="utf-8")).get("name") == NOM
        except (OSError, ValueError):
            sien = False
        if not sien:
            raise SystemExit(f"{dossier} contient autre chose qu'un essai de l'extension : choisir un autre dossier.")
        shutil.rmtree(dossier)
    for nom, brut in contenus.items():
        (dossier / nom).parent.mkdir(parents=True, exist_ok=True)
        (dossier / nom).write_bytes(brut)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("action", choices=("plan", "assembler"))
    parser.add_argument("--racine", type=Path, default=ICI)
    parser.add_argument("--sites", default=",".join(SITES))
    parser.add_argument("--atlas", default=ATLAS, help="adresse ouverte par les liens de la fiche")
    parser.add_argument("--sortie", type=Path)
    args = parser.parse_args(argv)
    sites = tuple(s.strip().lower() for s in args.sites.split(",") if s.strip())
    if not sites or not set(sites) <= set(RL.FOURNISSEURS):
        parser.error("site inconnu ; sites possibles : " + ", ".join(sorted(RL.FOURNISSEURS)))
    if not re.fullmatch(r"https://[a-z0-9.-]+|http://127\.0\.0\.1:\d{2,5}", args.atlas):
        parser.error("--atlas : une adresse https, ou celle de ce PC, sans chemin.")
    contenus = fichiers(args.racine, sites, args.atlas)
    pages = json.loads(contenus["donnees/pages.json"])["pages"]
    for s in sites:
        ici = [p for p in pages if urlsplit(p["url"]).hostname == s]
        print(f"  {s} : {len(ici)} pages, {sum(p['n'] for p in ici)} propositions")
    print(f"{len(contenus)} fichiers, {sum(map(len, contenus.values())) / 1e6:.1f} Mo ; liens de la fiche vers {args.atlas}")
    if args.action == "assembler":
        dossier = args.sortie or args.racine / SORTIE
        ecrire(dossier, contenus)
        print(f"Extension assemblée dans {dossier}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
