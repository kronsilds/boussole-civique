"""Prepare le paquet de la constellation a mettre en ligne : une liste stricte de fichiers, controles avant envoi.

  python .\\paquet_constellation_2027.py           # refuse le paquet si un controle echoue (code 2)
  python .\\paquet_constellation_2027.py --extension runs/extension_donnees   # ajoute les donnees de l'extension de navigateur (jamais par defaut)
  python .\\paquet_constellation_2027.py --essai   # meme paquet, sans exiger les mentions legales (ne pas publier)

Seuls les fichiers publics listés ou générés partent, sans .env, base, caches ou journaux. Des sources ajoutees, seuls les
liens sont repris (le serveur s'en sert pour refuser un lien deja connu). robots.txt et sitemap.xml sont ecrits d'apres
l'adresse canonique de la page et la date de l'export. Aucun appel reseau.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import shutil
from pathlib import Path

from pages_candidats_2027 import adresse_canonique, chemins as pages_candidats
import presse_2027 as presse
from serveur_constellation_2027 import ANNEXES, ANNEXES_PAGES, DOSSIER_EXTENSION

FICHIERS = ("serveur_constellation_2027.py", "contributions_2027.py", "web/constellation_2027.html",
            "donnees/donnees_interface_2027.json", "web/partage_2027.png", "relecture_site_2027.py",
            "pages_candidats_2027.py", "recherche_semantique_2027.py", "mesure_2027.py",
            "programmes_site_2027.py", *ANNEXES, *ANNEXES_PAGES)
# Index 8 bits de la recherche par le sens (63 Mo) : les deux fichiers ou aucun ; omis quand le serveur a deja le meme.
INDEX_RECHERCHE = ("donnees/recherche_sens_2027.npy", "donnees/recherche_sens_2027.json")
# Seconde lecture humaine (relecture_site_2027.py preparer) : les deux fichiers ou aucun. Les liens des volontaires restent sur
# le PC ; le fichier des fiches n'en contient que les empreintes.
RELECTURE = ("web/relecture_2027.html", "donnees/relecture_2027.json")
SOURCES = "donnees/sources_2027.json"
DONNEES_EXTENSION = tuple(f"{DOSSIER_EXTENSION}/1/{n}" for n in ("lot.json.gz", "manifeste.json"))   # schema 1 (extension_2027.py donnees)
SORTIE = "deploiement/paquet"
ROBOTS, PLAN_SITE = "web/robots.txt", "web/sitemap.xml"
INTERDITS = {"chemin local (file://)": rb"file://", "cle OpenRouter": rb"sk-or-[\w-]{8,}",
             "nom de variable secrete": rb"OPENROUTER_API_KEY", "chemin Windows": rb"[A-Za-z]:\\+Users\\+"}


def controler(racine: Path, essai: bool = False) -> list[str]:
    """Liste des raisons de refuser la publication (vide si tout va bien)."""
    erreurs = [f"Fichier manquant : {f}" for f in (*FICHIERS, *presse.ENTREES) if not (racine / f).is_file()]
    if erreurs:
        return erreurs
    try:
        export = json.loads((racine / FICHIERS[3]).read_bytes())
    except ValueError as exc:
        return [f"Export illisible : {exc}"]
    if not export.get("proposals") or not export.get("candidates"):
        erreurs.append("Export vide : aucune proposition ou aucun candidat.")
    relecture = [f for f in RELECTURE if (racine / f).is_file()]
    if len(relecture) == 1:
        erreurs.append(f"Relecture incomplete : {relecture[0]} est seul, relancer « relecture_site_2027.py preparer ».")
    for f in (*FICHIERS[2:], presse.MODELE, *relecture):
        contenu = (racine / f).read_bytes()
        erreurs += [f"{nom} trouve dans {f}" for nom, motif in INTERDITS.items() if re.search(motif, contenu)]
    page = (racine / FICHIERS[2]).read_text(encoding="utf-8").casefold()
    if not essai and not all(mot in page for mot in ("mentions légales", "hébergeur")):
        erreurs.append("Mentions legales absentes de la page (titre « Mentions légales » et hébergeur attendus).")
    if not essai and not adresse_canonique((racine / FICHIERS[2]).read_text(encoding="utf-8")):
        erreurs.append('Adresse canonique absente de la page (<link rel="canonical" href="https://...">).')
    if not essai and "à compléter" in page:
        erreurs.append(f"Mentions legales incompletes : {page.count('à compléter')} champ(s) « À COMPLÉTER » dans la page.")
    return erreurs


def controler_extension(racine: Path, dossier: Path) -> list[str]:
    """Les donnees de l'extension partent seulement si elles viennent de l'export qui part avec elles."""
    try:
        lot, brut = ((dossier / "1" / f.rsplit("/", 1)[1]).read_bytes() for f in DONNEES_EXTENSION)
        dit = json.loads(brut)
        if dit["sha256"] != hashlib.sha256(lot).hexdigest() or dit["taille"] != len(lot):
            return ["Donnees de l'extension : le manifeste ne decrit pas ce lot."]
        if dit["instantane"] != hashlib.sha256((racine / FICHIERS[3]).read_bytes()).hexdigest():
            return ["Donnees de l'extension : elles viennent d'un autre export, relancer « extension_2027.py donnees »."]
        contenu = gzip.decompress(lot)
        return [f"{nom} trouve dans les donnees de l'extension" for nom, motif in INTERDITS.items() if re.search(motif, contenu)]
    except (OSError, ValueError, KeyError, TypeError, EOFError) as exc:
        return [f"Donnees de l'extension illisibles : {exc}"]


def construire(racine: Path, sortie: Path, index_distant: str | None = None, extension: Path | None = None) -> list[str]:
    """Copie la liste stricte dans `sortie` (videe d'abord) et ecrit les empreintes SHA256SUMS."""
    if sortie.exists():
        shutil.rmtree(sortie)
    fichiers = [*FICHIERS, *(f for f in RELECTURE if (racine / f).is_file())]
    if all((racine / f).is_file() for f in INDEX_RECHERCHE):
        if hashlib.sha256((racine / INDEX_RECHERCHE[1]).read_bytes()).hexdigest() != index_distant:
            fichiers += INDEX_RECHERCHE
    for f in fichiers:
        (sortie / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(racine / f, sortie / f)
    lu = json.loads((racine / SOURCES).read_text(encoding="utf-8")) if (racine / SOURCES).is_file() else {}
    liens = [{"url": a["url"]} for a in lu.get("ajouts") or [] if str(a.get("url") or "").startswith(("http://", "https://"))]
    (sortie / SOURCES).write_text(json.dumps({"ajouts": liens}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    publies = [*fichiers, SOURCES]
    for f in DONNEES_EXTENSION if extension else ():
        (sortie / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(extension / "1" / f.rsplit("/", 1)[1], sortie / f)
        publies.append(f)
    adresse = adresse_canonique((sortie / FICHIERS[2]).read_text(encoding="utf-8"))
    if adresse:
        export = json.loads((sortie / FICHIERS[3]).read_bytes())
        presse.generer(racine, sortie, export, adresse)
        publies += presse.publics()
        date = str(export.get("meta", {}).get("genere_le") or "")[:10]
        modifie = f"<lastmod>{date}</lastmod>" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) else ""
        robots = f"User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: {adresse}sitemap.xml\n"
        plan = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "".join(f"<url><loc>{adresse}{c.lstrip('/')}</loc>{modifie}</url>\n" for c in ["", "presse", *pages_candidats(export)])
                + "</urlset>\n")
        (sortie / ROBOTS).write_text(robots, encoding="utf-8", newline="\n")
        (sortie / PLAN_SITE).write_text(plan, encoding="utf-8", newline="\n")
        publies += [ROBOTS, PLAN_SITE]
    lignes = [f"{hashlib.sha256((sortie / f).read_bytes()).hexdigest()}  {f}\n" for f in publies]
    (sortie / "SHA256SUMS").write_bytes("".join(lignes).encode("ascii"))
    return publies


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--racine", type=Path, default=Path("."))
    parser.add_argument("--essai", action="store_true", help="N'exige pas les mentions legales (paquet a ne pas publier)")
    parser.add_argument("--index-distant", help="SHA-256 du recherche_sens_2027.json du serveur : index omis s'il est identique")
    parser.add_argument("--extension", type=Path, help="Dossier ecrit par « extension_2027.py donnees » : publie aussi les donnees de l'extension")
    args = parser.parse_args()
    erreurs = controler(args.racine, args.essai) + (controler_extension(args.racine, args.extension) if args.extension else [])
    if erreurs:
        print("Paquet refuse :")
        for e in erreurs:
            print(f"  - {e}")
        return 2
    sortie = args.racine / SORTIE
    publies = construire(args.racine, sortie, args.index_distant, args.extension)
    taille = sum((sortie / f).stat().st_size for f in publies) / 1e6
    print(f"Paquet pret dans {SORTIE} : {len(publies)} fichiers, {taille:.1f} Mo." + (" ESSAI : ne pas publier." if args.essai else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
