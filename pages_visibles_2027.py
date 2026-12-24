"""Page ou une citation de PDF se voit vraiment (aucun appel ; correction a l'export seulement).

Une page de PDF peut contenir le texte d'autres pages sans le montrer : hors du cadre, ou dans le cadre mais coupe par un
masque ou couvert. pypdf lit tout, et une mesure renvoie alors a une page ou sa citation ne se voit pas. Ce script compare
chaque citation au texte visible de chaque page (pdfplumber, facultatif) : une lettre est visible si elle est dans le cadre
et laisse une trace sur l'image de la page. Les pages a corriger vont dans donnees/pages_visibles_2027.json (versionne) ;
l'export y prend la page et le lien `#page=N` de la fiche. La base, le corpus et les relectures gardent la page collectee.

    python pages_visibles_2027.py             # controle et rapport dans runs/ (gratuit, rien d'autre n'est ecrit)
    python pages_visibles_2027.py --ecrire    # enregistre les pages corrigees, lues par le prochain export

Citation visible sur plusieurs pages : celle dont le texte voisin est aussi celui qui entoure la citation cachee, puis la
plus proche ; les autres sont notees (`aussi`). Citation visible nulle part : listee pour une personne, rien n'est change.
Sa decision s'ecrit a la main dans `choix` du meme fichier (contenu, page, texte, visible, motif, date) ; --ecrire la garde.
Limite : un texte cache pose juste sous un autre dessin passe pour visible.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from os.path import commonprefix
from pathlib import Path
from typing import Any, Iterator

import export_interface_2027 as ei
from dates_2027 import sans_ancre
from texte_lecture_2027 import original

FICHIER = "pages_visibles_2027.json"
FORMAT = 1
MARGE = 1.0          # points : une lettre qui touche le bord reste visible
ECHELLE = 2          # pixels par point de l'image de la page
CONTRASTE = 16       # ecart de teinte (sur 255) autour d'une lettre a partir duquel quelque chose est dessine
PART_VISIBLE = .9    # part des lettres d'une citation qui doivent se voir : une virgule pale ne la cache pas
LOT = 25             # pages lues par un meme processus
VOISINAGE = 300      # caracteres compares de chaque cote pour reconnaitre le meme passage
PROCHE = .85         # ressemblance a partir de laquelle un passage visible est signale pour une citation introuvable
ICI, AILLEURS, NULLE_PART, INDETERMINE = "visible_ici", "visible_ailleurs", "visible_nulle_part", "indetermine"
CHOISIE = "choisie_a_la_main"
SIGNES = {ord("’"): "'", ord("‘"): "'", ord("‐"): "-", ord("‑"): "-", ord("–"): "-", ord("—"): "-",
          0xAD: None, 0x200B: None, 0x2060: None, 0xFEFF: None}

# Une page : ses caracteres sans espaces, et pour chacun 1 s'il se voit, 0 sinon.
Page = tuple[str, bytes]


def serrer(texte: str | None) -> str:
    """Texte sans espaces ni signes invisibles : pypdf et pdfplumber ne coupent pas les mots de la meme facon."""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", texte or "").translate(SIGNES))


def signature(citation: str | None) -> str:
    return hashlib.sha256(serrer(citation).encode("utf-8")).hexdigest()[:16]


# --- Export ---------------------------------------------------------------------------------------------------------

def lire(donnees: Path) -> dict[str, Any]:
    fichier = donnees / FICHIER
    if not fichier.exists():
        return {"documents": {}}
    brut = json.loads(fichier.read_text(encoding="utf-8"))
    if brut.get("format") != FORMAT:
        raise ValueError(f"{FICHIER} : format inconnu.")
    return brut


def _cle(choix: dict[str, Any]) -> tuple[str, int, str]:
    return choix["contenu"], choix["page"], signature(choix["texte"])


def charger(donnees: Path) -> dict[tuple[str, int, str], int]:
    """(contenu du PDF, page collectee, citation) -> page visible, le choix d'une personne d'abord. Vide sans fichier :
    l'export ne change pas."""
    brut = lire(donnees)
    return {**{(contenu, x["page"], x["citation"]): x["visible"]
               for contenu, d in brut["documents"].items() for x in d.get("corrections") or []},
            **{_cle(x): x["visible"] for x in brut.get("choix") or []}}


def enregistrer(donnees: Path, resultat: dict[str, Any]) -> None:
    """Remplace les pages calculees et garde les choix faits a la main."""
    import base_2027 as B
    choix = lire(donnees).get("choix")
    B.ecrire_json(donnees / FICHIER, {
        "format": FORMAT, "note": "Ecrit par pages_visibles_2027.py --ecrire, sauf `choix` (decisions d'une personne, gardees) ; lu a "
                                  "l'export seulement. `citation` : empreinte du texte cite.",
        "outil": resultat["outil"], **({"choix": choix} if choix else {}), "documents": resultat["documents"]})


def sources_de(m: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """Sources qu'une fiche peut montrer : celles de chaque version (une fiche en attente de validation garde l'ancienne),
    puis celles de la proposition, parfois absentes des versions."""
    for v in reversed(m["versions"]):
        yield from v.get("sources") or []
    yield from (m.get("proposition") or {}).get("source_evidence") or []


def source_affichee(row: dict[str, Any], m: dict[str, Any]) -> dict[str, Any] | None:
    """Source dont une ligne de l'export montre la citation, le document et la page."""
    citation, url = original(row, "quote"), sans_ancre(row.get("url"))
    return next((s for s in sources_de(m) if s.get("page") == row.get("page") and ei.short(s.get("quote"), 500) == citation
                 and url == (sans_ancre(s.get("source_url")) if str(s.get("source_url")).startswith("http") else "")), None)


def corriger(row: dict[str, Any], m: dict[str, Any], pages: dict[tuple[str, int, str], int]) -> None:
    """Page et lien d'une ligne de l'export, apres base_2027.aligner_source."""
    s = source_affichee(row, m) if pages and row.get("page") and row.get("quote") else None
    visible = s and pages.get((s.get("content_hash"), s["page"], signature(s["quote"])))
    if visible:
        row["page"] = visible
        if row.get("url"):   # un document sans lien public garde seulement son numero de page
            row["url"] = f"{sans_ancre(row['url'])}#page={visible}"


# --- Lecture des PDF ------------------------------------------------------------------------------------------------

def lire_pages(chemin: str, debut: int = 0, fin: int | None = None) -> list[Page]:
    """Caracteres de chaque page dans l'ordre du fichier, celui de pypdf. pdfplumber n'est demande qu'ici."""
    import logging

    import pdfplumber
    logging.getLogger("pdfminer").setLevel(logging.ERROR)
    pages = []
    with pdfplumber.open(chemin) as pdf:
        for page in pdf.pages[debut:fin]:
            x0, y0, x1, y1 = page.cropbox
            image = page.to_image(resolution=72 * ECHELLE, antialias=True).original.convert("RGB")
            texte, vus = [], bytearray()
            for c in page.chars:
                t = serrer(c["text"])
                x, y = (c["x0"] + c["x1"]) / 2, (c["top"] + c["bottom"]) / 2
                visible = x0 - MARGE <= x <= x1 + MARGE and y0 - MARGE <= y <= y1 + MARGE \
                    and _dessinee(image, c["x0"] - x0, c["top"] - y0, c["x1"] - x0, c["bottom"] - y0)
                texte.append(t)
                vus += bytes([visible]) * len(t)
            pages.append(("".join(texte), bytes(vus)))
            page.close()
    return pages


def _dessinee(image: Any, x0: float, y0: float, x1: float, y1: float) -> bool:
    """La teinte change-t-elle a l'emplacement d'une lettre ? Un fond uni dit que rien n'y est dessine."""
    boite = (max(0, int(x0 * ECHELLE) - 1), max(0, int(y0 * ECHELLE) - 1),
             min(image.width, int(x1 * ECHELLE) + 2), min(image.height, int(y1 * ECHELLE) + 2))
    return boite[0] < boite[2] and boite[1] < boite[3] and \
        max(haut - bas for bas, haut in image.crop(boite).getextrema()) >= CONTRASTE


def _lire_lot(lot: tuple[str, int]) -> list[Page]:
    return lire_pages(lot[0], lot[1], lot[1] + LOT)


def lire_documents(chemins: dict[str, Path], processus: int | None = None) -> dict[str, list[Page]]:
    import pypdfium2
    lots = []
    for h, chemin in chemins.items():
        with pypdfium2.PdfDocument(chemin) as pdf:
            lots += [(h, (str(chemin), n)) for n in range(0, len(pdf), LOT)]
    n = processus or max(1, min(12, (os.cpu_count() or 2) // 2))
    pages: dict[str, list[Page]] = {h: [] for h in chemins}
    if n > 1 and len(lots) > 1:
        with ProcessPoolExecutor(min(n, len(lots))) as pool:
            lues = list(pool.map(_lire_lot, [lot for _, lot in lots]))
    else:
        lues = [_lire_lot(lot) for _, lot in lots]
    for (h, _), suite in zip(lots, lues):
        pages[h] += suite
    return pages


def _places(page: Page, citation: str) -> Iterator[tuple[int, bool]]:
    texte, vus = page
    i = texte.find(citation) if citation else -1
    while i >= 0:
        yield i, sum(vus[i:i + len(citation)]) >= PART_VISIBLE * len(citation)
        i = texte.find(citation, i + 1)


def _commun(a: str, i: int, b: str, j: int, n: int) -> int:
    """Caracteres identiques autour de deux copies d'une citation de longueur n."""
    avant = commonprefix([a[max(0, i - VOISINAGE):i][::-1], b[max(0, j - VOISINAGE):j][::-1]])
    return len(avant) + len(commonprefix([a[i + n:i + n + VOISINAGE], b[j + n:j + n + VOISINAGE]]))


def situer(pages: list[Page], page: int, citation: str) -> dict[str, Any]:
    """Ou se voit une citation collectee page `page`. `commun` : caracteres voisins retrouves autour d'elle."""
    q = serrer(citation)
    if not 1 <= page <= len(pages):
        return {"etat": INDETERMINE}
    texte = pages[page - 1][0]
    ici = list(_places(pages[page - 1], q))
    if any(visible for _, visible in ici):
        return {"etat": ICI}
    if not ici:   # pdfplumber a lu cette page autrement que pypdf
        return {"etat": INDETERMINE}
    ailleurs = {}
    for n, autre in enumerate(pages, 1):
        communs = [_commun(texte, i, autre[0], j, len(q)) for j, visible in _places(autre, q) if visible for i, _ in ici]
        if communs and n != page:
            ailleurs[n] = max(communs)
    if not ailleurs:
        return {"etat": NULLE_PART, "proche": _proche(pages, q)}
    choix = min(ailleurs, key=lambda n: (-ailleurs[n], abs(n - page), n))
    return {"etat": AILLEURS, "visible": choix, "commun": ailleurs[choix], "aussi": sorted(set(ailleurs) - {choix})}


def _proche(pages: list[Page], q: str) -> dict[str, Any] | None:
    """Passage visible presque identique, pour aider la personne qui decide ; jamais applique."""
    from difflib import SequenceMatcher
    mieux = None
    for n, (texte, vus) in enumerate(pages, 1):
        reste = bytearray(vus)
        for i, _ in _places((texte, vus), q):   # la copie cachee elle-meme, dont des lettres peuvent croiser un autre dessin
            reste[i:i + len(q)] = bytes(len(q))
        vu = "".join(c for c, v in zip(texte, reste) if v)
        ancre = SequenceMatcher(None, vu, q, autojunk=False).find_longest_match()
        debut = max(0, ancre.a - ancre.b)
        part = SequenceMatcher(None, vu[debut:debut + len(q)], q, autojunk=False).ratio()
        if part >= PROCHE and (mieux is None or part > mieux["part"]):
            mieux = {"page": n, "part": round(part, 3)}
    return mieux


# --- Controle de la base --------------------------------------------------------------------------------------------

def _lue_sur_image(s: dict[str, Any]) -> bool:
    return str(s.get("source_method", "")).startswith("openrouter:")


def citations(base: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """Sources des mesures publiables tirees d'un PDF lu par pypdf. Une page lue par OCR l'est sur son image : elle se voit."""
    for m in base["mesures"]:
        if m["statut"] not in ("rejetee", "remplacee"):
            for s in sources_de(m):
                if s.get("page") and s.get("quote") and s.get("content_hash") and not _lue_sur_image(s):
                    yield s


def _empreinte_lues(cles: set[tuple[int, str]]) -> str:
    return hashlib.sha256(json.dumps(sorted(cles)).encode("ascii")).hexdigest()[:16]


def _par_document(base: dict[str, Any]) -> dict[str, set[tuple[int, str]]]:
    par: dict[str, set[tuple[int, str]]] = {}
    for s in citations(base):
        par.setdefault(s["content_hash"], set()).add((s["page"], signature(s["quote"])))
    return par


def a_controler(base: dict[str, Any], donnees: Path) -> int:
    """PDF jamais compares, ou dont les citations ont change depuis (lecture de la base seule, sans pdfplumber)."""
    fichier = donnees / FICHIER
    connus = json.loads(fichier.read_text(encoding="utf-8"))["documents"] if fichier.exists() else {}
    return sum((connus.get(h) or {}).get("lues") != _empreinte_lues(cles) for h, cles in _par_document(base).items())


def controler(base: dict[str, Any], corpus: Path, processus: int | None = None) -> dict[str, Any]:
    """Compare chaque citation aux pages visibles de son PDF. Rend {"outil", "documents" (a enregistrer), "vus"
    ((contenu, page, citation) -> resultat de `situer`), "absents"}."""
    import pdfplumber
    par = _par_document(base)
    chemins = {h: corpus / "documents" / f"{h}.bin" for h in par}
    absents = sorted(h for h, p in chemins.items() if not p.exists())
    pages = lire_documents({h: p for h, p in chemins.items() if h not in absents}, processus)
    vus, urls = {}, {}
    for s in citations(base):
        h, cle = s["content_hash"], (s["content_hash"], s["page"], signature(s["quote"]))
        if h in pages and cle not in vus:
            vus[cle] = situer(pages[h], s["page"], s["quote"])
            urls[h] = sans_ancre(s.get("source_url"))
    documents = {}
    for h in sorted(pages):
        documents[h] = d = {"url": urls[h]} if urls[h].startswith("http") else {}   # une adresse locale n'a pas a sortir
        d["lues"] = _empreinte_lues(par[h])
        corrections = [{"page": p, "citation": q, "visible": x["visible"], **({"aussi": x["aussi"]} if x["aussi"] else {})}
                       for (contenu, p, q), x in sorted(vus.items(), key=lambda kv: kv[0]) if contenu == h and x["etat"] == AILLEURS]
        if corrections:
            d["corrections"] = corrections
    return {"outil": f"pdfplumber {pdfplumber.__version__}", "documents": documents, "vus": vus, "absents": absents}


def appliquer_choix(resultat: dict[str, Any], choix: list[dict[str, Any]]) -> int:
    """Reporte les choix d'une personne dans le resultat. Rend le nombre de ceux qui ne visent plus aucune citation."""
    for x in choix:
        if _cle(x) in resultat["vus"]:
            resultat["vus"][_cle(x)] = {**resultat["vus"][_cle(x)], "etat": CHOISIE, "visible": x["visible"]}
    return sum(_cle(x) not in resultat["vus"] for x in choix)


def fiches(resultat: dict[str, Any], base: dict[str, Any], lignes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Chaque ligne de l'export qui montre une page de PDF, avec l'endroit ou sa citation se voit."""
    mesures, out = {m["uid"]: m for m in base["mesures"]}, []
    for r in lignes:
        if r.get("page"):
            s = source_affichee(r, mesures[r["id"]])
            vu = {"etat": INDETERMINE} if s is None else {"etat": ICI} if _lue_sur_image(s) else \
                resultat["vus"].get((s.get("content_hash"), s["page"], signature(s["quote"])), {"etat": INDETERMINE})
            out.append({"uid": r["id"], "page": r["page"], "url": sans_ancre(r.get("url")), "source": r.get("src"),
                        "citation": r.get("quote") or "", "cle": s and signature(s["quote"]), **vu})
    return out


def cachees_ailleurs(resultat: dict[str, Any], base: dict[str, Any], montrees: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Citations visibles nulle part dans les sources que les fiches ne montrent pas (autre source, version precedente)."""
    fiche, out = {(c["uid"], c["page"], c["cle"]) for c in montrees}, {}
    for m in base["mesures"]:
        if m["statut"] in ("rejetee", "remplacee"):
            continue
        for s in sources_de(m):
            cle = (m["uid"], s.get("page"), signature(s.get("quote")))
            vu = resultat["vus"].get((s.get("content_hash"), *cle[1:]))
            if vu and vu["etat"] == NULLE_PART and cle not in fiche:
                out[cle] = {"uid": m["uid"], "page": s["page"], "url": sans_ancre(s.get("source_url")), "source": s.get("source_title"),
                            "citation": s["quote"], **vu}
    return list(out.values())


def rapport(resultat: dict[str, Any], montrees: list[dict[str, Any]], autres: list[dict[str, Any]]) -> str:
    compte = Counter(c["etat"] for c in montrees)
    lignes = ["# Pages où les citations se voient", "",
              f"{len(montrees)} fiches publiées montrent une page de PDF ({len(resultat['documents'])} fichiers lus, {resultat['outil']}).", "",
              f"- citation visible à la page indiquée : {compte[ICI]}",
              f"- visible sur une autre page : {compte[AILLEURS]}", f"- visible nulle part : {compte[NULLE_PART]}",
              f"- visible nulle part, page choisie par une personne : {compte[CHOISIE]}",
              f"- indéterminé : {compte[INDETERMINE]}", ""]
    if resultat["absents"]:
        lignes += ["PDF absents du corpus : " + ", ".join(h[:8] for h in resultat["absents"]), ""]
    for etat, titre, cas in ((AILLEURS, "Visible sur une autre page : corrigé à l'export", montrees),
                             (CHOISIE, "Visible nulle part : page choisie par une personne, corrigée à l'export", montrees),
                             (NULLE_PART, "Visible nulle part : à décider, rien n'est changé", montrees),
                             (NULLE_PART, "Visible nulle part, dans une source que la fiche ne montre pas", autres),
                             (INDETERMINE, "Indéterminé : à regarder, rien n'est changé", montrees)):
        liste = sorted((c for c in cas if c["etat"] == etat), key=lambda c: (c["url"], c["page"], c.get("visible", 0), c["uid"]))
        lignes += [f"## {titre}", ""] + ([] if liste else ["Aucune.", ""])
        for url in dict.fromkeys(c["url"] for c in liste):
            groupe = [c for c in liste if c["url"] == url]
            lignes += [f"### {groupe[0]['source']} ({len(groupe)})", "", url or "Sans lien public.", "",
                       "| Fiche | Indiquée | Visible | Citation |", "| --- | --- | --- | --- |"]
            for c in groupe:
                ou = f"p. {c['visible']}" if etat in (AILLEURS, CHOISIE) else "—"
                if c.get("aussi"):
                    ou += " (aussi p. " + ", ".join(map(str, c["aussi"])) + ")"
                if c.get("proche"):
                    ou += f" (texte proche p. {c['proche']['page']}, {int(c['proche']['part'] * 100)} %)"
                citation = c["citation"] if len(c["citation"]) <= 140 else c["citation"][:139].rstrip() + "…"
                lignes.append(f"| {c['uid']} | p. {c['page']} | {ou} | {citation.replace('|', '/')} |")
            lignes.append("")
    toutes = Counter(x["etat"] for x in resultat["vus"].values())
    lignes += ["## Toutes les citations comparées", "",
               "Une fiche montre une source, la base en garde souvent plusieurs. Citations distinctes : "
               + ", ".join(f"{e.replace('_', ' ')} {n}" for e, n in toutes.most_common()) + ".", ""]
    return "\n".join(lignes)


def lignes_sans_correction(c: dict[str, Path], base: dict[str, Any]) -> list[dict[str, Any]]:
    """Fiches telles que l'export les montrerait sans correction de page (calcul en memoire)."""
    import base_2027 as B
    from boussole_2027 import export_precedent
    return B.exporter(base, B.calculer(base, B.lire_json(c["decisions"], [])), export_precedent(c, base))["proposals"]


def main(argv: list[str] | None = None) -> int:
    from boussole_2027 import charger_base, chemins
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--racine", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--ecrire", action="store_true", help=f"enregistrer donnees/{FICHIER} (defaut : rapport seul)")
    args = ap.parse_args(argv)
    c = chemins(args)
    try:
        base = charger_base(c)
        choix = lire(c["donnees"]).get("choix") or []
        resultat = controler(base, c["corpus"])
    except ModuleNotFoundError as exc:
        if exc.name != "pdfplumber":
            raise
        print("pdfplumber manque : python -m pip install -r requirements.txt", file=sys.stderr)
        return 2
    perdus = appliquer_choix(resultat, choix)
    montrees = fiches(resultat, base, lignes_sans_correction(c, base))
    compte = Counter(x["etat"] for x in montrees)
    print("Fiches qui montrent une page de PDF : " + ", ".join(f"{e} {compte[e]}" for e in (ICI, AILLEURS, CHOISIE, NULLE_PART, INDETERMINE)))
    sortie = c["runs"] / f"pages_visibles_{datetime.now():%Y-%m-%d}.md"
    sortie.parent.mkdir(exist_ok=True)
    sortie.write_text(rapport(resultat, montrees, cachees_ailleurs(resultat, base, montrees)), encoding="utf-8")
    print(f"Detail : {sortie}")
    if resultat["absents"]:
        print(f"{len(resultat['absents'])} PDF cites sont absents du corpus : non compares.")
    if perdus:
        print(f"{perdus} choix fait(s) a la main ne vise(nt) plus aucune citation : a revoir dans donnees/{FICHIER}.")
    if not args.ecrire:
        print(f"Rapport seul (--ecrire pour enregistrer donnees/{FICHIER}).")
        return 0
    enregistrer(c["donnees"], resultat)
    print("Pages enregistrees. Suite gratuite : python boussole_2027.py mise-a-jour")
    return 0


if __name__ == "__main__":
    sys.exit(main())
