"""Programmes annotes : situe chaque proposition dans le document d'ou vient sa citation (gratuit, hors ligne, aucun appel).

    python programmes_2027.py plan        [--sources DOSSIER]   # etat des documents de la liste ; rien n'est ecrit
    python programmes_2027.py generer     [--sources DOSSIER]   # ancres, images des pages, instantanes HTML inertes
    python programmes_2027.py controler   [--sources DOSSIER]   # refait tout en memoire et compare a ce qui est ecrit
    python programmes_2027.py ressources  [--sources DOSSIER]   # feuilles de style et images qui manquent aux pages HTML
    python programmes_2027.py ajouter CONTENU [--sources DOSSIER]   # inscrit un document (empreinte du contenu) dans la liste
    python programmes_2027.py ajouter --tous  [--sources DOSSIER]   # inscrit tous les documents dont vient une proposition publiee

La liste des documents (donnees/programmes_2027.json) est versionnee ; ce qui en est tire (donnees/programmes/) contient des
documents de tiers : ignore par git, refuse dans le paquet, montre seulement par un serveur local ouvert avec --programmes.
`--sources` : dossier principal, pour une copie de travail qui n'a ni la base ni le corpus. Il n'est que lu.

Regles : une ancre est posee si la citation se retrouve mot pour mot a la place notee dans la base, et si chaque lettre du
document lui correspond. Sinon elle n'est pas posee et sa raison est ecrite : rien n'est approche sans le dire. Les
elements lus par le site sont dans programmes_site_2027.py, sans dependance.

Une entree par document, dans sa derniere version archivee. Une citation relevee dans une version precedente (`anciens`) y est
reprise si elle s'y retrouve mot pour mot, une seule fois, et sa page le dit. Ce qui a disparu depuis garde une entree a part :
l'ancienne version (`suivante` : celle qui l'a remplacee), avec ces seules propositions.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import re
import sys
import time
from bisect import bisect_right
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urljoin, urlsplit

import export_interface_2027 as ei
import pages_visibles_2027 as PV
from programme_corpus_2027 import ProgrammeHTML
from programmes_site_2027 import DOSSIER, FORMAT, INDEX, LISTE, empreinte_citation
from texte_lecture_2027 import original

VERSION = 3                 # a augmenter quand la facon de situer ou de dessiner change
LARGEURS = (1100, 2200)     # pixels des deux images d'une page (la seconde sert au zoom et aux ecrans denses)
RESSOURCES = "ressources"   # corpus_programmes/ressources/ : index.json {url: {sha256, type}} et un fichier par empreinte
SECOURS = "style-secours"
RAISONS = {
    "citation_absente": "la citation ne se retrouve pas à la place notée dans la base",
    "lu_sur_image": "le texte de cette page a été lu sur son image : sa place exacte n’est pas connue",
    "texte_different": "le document se lit autrement que le texte collecté, et la citation n’y est pas une seule fois",
    "cachee": "le passage est dans le fichier, mais il ne se voit pas sur la page",
    "hors_page": "le passage est dans le titre ou les données de la page, pas dans ce qu’elle affiche",
    "autre_version": "ce passage vient d’une version précédente, et n’est plus dans celle-ci",
    "page_pivotee": "la page est tournée : sa géométrie n’est pas lue",
}


# --- Ce que la base dit d'un document ---------------------------------------------------------------------------------

def lire(chemin: Path) -> Any:
    return json.loads(chemin.read_text(encoding="utf-8"))


def octets(x: Any) -> bytes:
    """JSON compact, toujours ecrit de la meme facon : deux generations identiques donnent les memes fichiers."""
    return (json.dumps(x, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


class Sources:
    """Base, export et corpus d'un dossier principal, lus une fois."""

    def __init__(self, racine: Path, ici: Path | None = None):
        """`ici` : dossier de travail ; ses styles et images archives passent avant ceux du dossier principal, qui n'est que lu."""
        self.racine, self.corpus = racine, racine / "corpus_programmes"
        locales = (ici or racine) / "corpus_programmes" / RESSOURCES
        self.ressources = locales if locales.is_dir() else self.corpus / RESSOURCES
        self.base = lire(racine / "donnees/base_2027.json")
        self.export = lire(racine / "donnees/donnees_interface_2027.json")
        self.manifeste = lire(self.corpus / "manifest.json")["documents"]
        self.lignes = {p["id"]: p for p in self.export["proposals"]}
        self.pages_visibles = PV.charger(racine / "donnees")
        self.par_contenu: dict[str, list[dict[str, Any]]] = {}
        for m in self.base["mesures"]:
            ligne = self.lignes.get(m["uid"])
            if not ligne:
                continue
            for contenu in dict.fromkeys(s.get("content_hash") for s in version_montree(m, ligne).get("sources") or []):
                if contenu:
                    self.par_contenu.setdefault(contenu, []).append(m)

    def contenu(self, empreinte: str) -> bytes:
        octets_lus = (self.corpus / "documents" / f"{empreinte}.bin").read_bytes()
        if hashlib.sha256(octets_lus).hexdigest() != empreinte:
            raise ValueError(f"Contenu {empreinte[:12]} : le fichier archivé ne correspond plus à son empreinte.")
        return octets_lus

    def texte(self, empreinte: str) -> dict[str, Any]:
        t = lire(self.corpus / "texts" / f"{empreinte}.json")
        if t.get("content_hash") != empreinte:
            raise ValueError(f"Texte {empreinte[:12]} : il décrit un autre contenu.")
        return t

    def releve(self, m: dict[str, Any], contenu: str) -> str | None:
        """Jour ou ce contenu a ete collecte, d'apres les sources de la mesure."""
        return next((s.get("collected_at") for v in reversed(m["versions"]) for s in v.get("sources") or [] if s.get("content_hash") == contenu), None)


def version_montree(m: dict[str, Any], ligne: dict[str, Any]) -> dict[str, Any]:
    """Version dont l'export montre la citation (une fiche en attente garde l'ancienne), sinon la derniere."""
    citation = original(ligne, "quote")
    return next((v for v in reversed(m["versions"]) if any(ei.short(s.get("quote"), 500) == citation for s in v.get("sources") or [])),
                m["versions"][-1])


def fragments(m: dict[str, Any], ligne: dict[str, Any], contenu: str) -> list[dict[str, Any]]:
    """Passages de ce document qui portent la mesure, dans l'ordre de la base. Un passage repris dans un autre ne compte pas
    deux fois. `montre` : celui dont la fiche ecrit la citation."""
    vus = []
    for s in version_montree(m, ligne).get("sources") or []:
        if s.get("content_hash") == contenu and s.get("quote"):
            vus.append({"segment": s["segment_id"], "page": s.get("page"), "debut": s["start"], "fin": s["end"], "citation": s["quote"],
                        "ocr": str(s.get("source_method") or "").startswith("openrouter:"),
                        "montre": ei.short(s["quote"], 500) == original(ligne, "quote")})
    gardes = []
    for i, f in enumerate(vus):
        plus_large = [g for j, g in enumerate(vus) if j != i and g["segment"] == f["segment"] and g["debut"] <= f["debut"] and f["fin"] <= g["fin"]
                      and ((g["fin"] - g["debut"]) > (f["fin"] - f["debut"]) or j < i)]
        if plus_large:
            for g in plus_large:
                g["montre"] = g["montre"] or f["montre"]
        else:
            gardes.append(f)
    # La phrase coupee par un changement de page : sa suite, ou son debut, sur la page voisine (suites_citations_2027.py).
    if any(f["montre"] and f["page"] for f in gardes):
        for champ, place in (("qd", 0), ("qs", len(gardes) + 1)):
            if ligne.get(champ):
                texte, page = ligne[champ]
                gardes.insert(place, {"segment": None, "page": page, "debut": None, "fin": None, "citation": texte, "ocr": False,
                                      "montre": True, "suite": True})
    return gardes


def repris(m: dict[str, Any], ligne: dict[str, Any], ancien: str, segments: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    """Les passages d'une version precedente, a leur place dans celle-ci : mot pour mot, et une seule fois dans tout le document.
    None si le passage que montre la fiche ne s'y retrouve pas."""
    out = []
    for f in fragments(m, ligne, ancien):
        la = [s for s in segments if f["citation"] in s["text"]]
        if len(la) == 1 and la[0]["text"].count(f["citation"]) == 1:
            debut = la[0]["text"].index(f["citation"])
            out.append({**f, "segment": la[0]["id"], "page": la[0].get("page"), "debut": debut, "fin": debut + len(f["citation"])})
        elif f.get("suite"):
            continue
        elif f["montre"]:
            return None
        else:
            out.append({**f, "segment": None, "debut": None, "fin": None, "autre": True})
    return out or None


def passages(entree: dict[str, Any], src: Sources) -> list[tuple[dict[str, Any], list[dict[str, Any]], str | None]]:
    """Mesures d'un document et leurs passages ; pour celles d'une version precedente, le jour ou elle a ete lue."""
    contenu, out = entree["contenu"], []
    suivante = src.texte(entree["suivante"])["segments"] if entree.get("suivante") else None
    ailleurs = {m["uid"] for m in src.par_contenu.get(entree.get("suivante"), [])}
    for m in src.par_contenu.get(contenu, []):
        ligne = src.lignes[m["uid"]]
        if suivante is None or not (m["uid"] in ailleurs or repris(m, ligne, contenu, suivante)):
            out.append((m, fragments(m, ligne, contenu), None))
    vues, segments = {m["uid"] for m, *_ in out}, src.texte(contenu)["segments"]
    for ancien in entree.get("anciens") or []:
        for m in src.par_contenu.get(ancien, []):
            if m["uid"] not in vues and (f := repris(m, src.lignes[m["uid"]], ancien, segments)):
                vues.add(m["uid"])
                out.append((m, f, src.releve(m, ancien)))
    return out


# --- Place exacte des lettres -------------------------------------------------------------------------------------------

def serrees(texte: str) -> tuple[str, list[int]]:
    """Texte sans espaces, et la place de chaque caractere garde dans le texte de depart."""
    places = [i for i, c in enumerate(texte) if not c.isspace()]
    return "".join(texte[i] for i in places), places


def lignes_de(boites: Iterable[tuple[float, float, float, float]]) -> list[list[float]]:
    """Une boite par ligne de texte, du premier au dernier caractere cite : ni trou entre deux mots, ni rectangle geant."""
    lignes: list[list[float]] = []
    for x0, y0, x1, y1 in boites:
        if lignes:
            a = lignes[-1]
            haut = max(1e-6, min(a[3] - a[1], y1 - y0))
            if min(a[3], y1) - max(a[1], y0) > .5 * haut and x0 >= a[2] - 1.5 * haut and x0 - a[2] < 4 * haut:
                a[0], a[1], a[2], a[3] = min(a[0], x0), min(a[1], y0), max(a[2], x1), max(a[3], y1)
                continue
        lignes.append([x0, y0, x1, y1])
    return lignes


class LecturePDF:
    """Caracteres de chaque page avec leur boite et leur visibilite, dans l'ordre du fichier (celui du texte collecte)."""

    def __init__(self, contenu: bytes):
        import logging

        import pdfplumber
        logging.getLogger("pdfminer").setLevel(logging.ERROR)
        self.pdf = pdfplumber.open(io.BytesIO(contenu))
        self.lues: dict[int, dict[str, Any]] = {}

    def __len__(self) -> int:
        return len(self.pdf.pages)

    def taille(self, n: int) -> tuple[float, float]:
        x0, y0, x1, y1 = self.pdf.pages[n - 1].cropbox
        return x1 - x0, y1 - y0

    def page(self, n: int) -> dict[str, Any]:
        if n not in self.lues:
            p = self.pdf.pages[n - 1]
            x0, y0, x1, y1 = p.cropbox
            image = p.to_image(resolution=72 * PV.ECHELLE, antialias=True).original.convert("RGB")
            texte, boites, vus = [], [], []
            for c in p.chars:
                lettres = PV.serrer(c["text"])
                boite = (c["x0"] - x0, c["top"] - y0, c["x1"] - x0, c["bottom"] - y0)
                vu = PV._dessinee(image, *boite)
                texte.append(lettres)
                boites += [boite] * len(lettres)
                vus += [vu] * len(lettres)
            self.lues[n] = {"texte": "".join(texte), "boites": boites, "vus": vus, "l": x1 - x0, "h": y1 - y0, "rotation": p.rotation or 0}
            p.close()
        return self.lues[n]

    def situer(self, n: int, citation: str, texte: str | None, debut: int | None) -> tuple[list[list[float]] | None, str | None]:
        """Boites des lignes de la citation, ou la raison de ne pas la situer. Le texte collecte et les lettres de la page sont
        identiques : la place notee dans la base donne les lettres. Sinon, seulement si la citation n'y figure qu'une fois."""
        if not 1 <= n <= len(self):
            return None, "texte_different"
        page, cherche = self.page(n), PV.serrer(citation)
        if page["rotation"]:
            return None, "page_pivotee"
        place = None
        if texte is not None and debut is not None and PV.serrer(texte) == page["texte"]:
            avant = len(PV.serrer(texte[:debut]))
            if page["texte"][avant:avant + len(cherche)] == cherche:
                place = avant
        if place is None:
            if not cherche or page["texte"].count(cherche) != 1:
                return None, "texte_different"
            place = page["texte"].index(cherche)
        fin = place + len(cherche)
        if sum(page["vus"][place:fin]) < PV.PART_VISIBLE * len(cherche):
            return None, "cachee"
        lignes = lignes_de(b for b, vu in zip(page["boites"][place:fin], page["vus"][place:fin]) if vu)
        return [[round(100 * a / page["l"], 3), round(100 * b / page["h"], 3), round(100 * c / page["l"], 3), round(100 * d / page["h"], 3)]
                for a, b, c, d in lignes], None


def images_pdf(contenu: bytes) -> list[dict[int, bytes]]:
    """Image de chaque page aux deux largeurs (WebP), dessinee depuis le PDF archive. L'ecriture des images prend l'essentiel du temps :
    quatre a la fois, et une compression moyenne (3 % de poids en plus, trois fois moins de temps)."""
    from concurrent.futures import ThreadPoolExecutor

    import pypdfium2

    def ecrire(image: Any) -> bytes:
        tampon = io.BytesIO()
        image.save(tampon, "WEBP", quality=82, method=2)
        return tampon.getvalue()

    pages = []
    with pypdfium2.PdfDocument(contenu) as pdf, ThreadPoolExecutor(4) as pool:
        for page in pdf:
            large, haut = page.get_size()
            facteur = 1.5 if large > haut else 1     # une double page porte deux colonnes de texte
            rendu = page.render(scale=LARGEURS[-1] * facteur / large).to_pil().convert("RGB")
            tailles = {}
            for l in LARGEURS:
                cible = round(l * facteur)
                image = rendu if cible == rendu.width else rendu.resize((cible, round(rendu.height * cible / rendu.width)), 3)
                tailles[l] = pool.submit(ecrire, image)
            pages.append(tailles)
        return [{l: f.result() for l, f in tailles.items()} for tailles in pages]


# --- Instantane HTML inerte ----------------------------------------------------------------------------------------------

BALISES = frozenset("""a abbr address article aside b blockquote br button caption center cite code col colgroup dd del details dfn div dl
dt em figcaption figure footer h1 h2 h3 h4 h5 h6 header hgroup hr i img ins kbd label li main mark menu nav ol p picture pre q s samp
section small span strike strong sub summary sup table tbody td tfoot th thead time tr u ul var wbr
svg g path circle ellipse line polyline polygon rect""".split())
VIDES = frozenset("br col hr img wbr path circle ellipse line polyline polygon rect".split())
# Leur contenu part avec elles : du code, un document etranger, une saisie, ou un doublon pour navigateur sans script.
JETEES = frozenset("""script style noscript template iframe frame frameset object embed applet audio video canvas select textarea datalist
math title head map dialog xmp plaintext noembed noframes""".split())
ATTRIBUTS = frozenset("class id lang dir colspan rowspan scope alt width height align valign start reversed value type open hidden".split())
ATTRIBUTS_SVG = frozenset("""viewbox d cx cy r rx ry x y x1 y1 x2 y2 points fill stroke stroke-width stroke-linecap stroke-linejoin
fill-rule clip-rule transform opacity fill-opacity stroke-opacity preserveaspectratio""".split())
SVG = frozenset("svg g path circle ellipse line polyline polygon rect".split())
# Un SVG archive n'entre que comme image (<img>, fond) : le navigateur n'y execute aucun script et n'y charge rien.
IMAGES = {"image/png", "image/jpeg", "image/webp", "image/gif", "image/svg+xml"}
DATA = re.compile(r"data:(?:image/(?:png|jpe?g|gif|webp)|font/(?:woff2?|ttf|otf)|application/(?:font-woff2?|x-font-(?:woff|ttf)))(?:;[\w=-]+)*;base64,[A-Za-z0-9+/=\s]*", re.I)
URL_CSS = re.compile(r"""url\(\s*(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)'|([^)"']*))\s*\)""", re.I)
FENETRE = 8   # pixels d'un « vh » : le cadre a la hauteur de la page, un bloc « 100vh » le ferait grandir sans fin

# Sous les styles du document : seulement de quoi lire une page dont les feuilles manquent.
STYLE_SECOURS = """html{font:16px/1.6 "Segoe UI",system-ui,sans-serif;color:#1d1b17;background:#fff}body{max-width:860px;margin:0 auto;padding:24px 28px}
h1,h2,h3,h4{line-height:1.25}img,svg{max-width:100%}svg{width:20px;height:20px}ul,ol{padding-left:24px}nav ul{padding:0;list-style:none}
nav li{display:inline-block;margin-right:12px;font-size:13px}button{font:inherit;text-align:left;border:0;background:none;padding:0}table{border-collapse:collapse}td,th{padding:4px 8px;border:1px solid #ddd}"""
# Base que Tailwind pose par script : sans elle, les blocs debordent de leur case.
STYLE_BASE_SCRIPT = "*,*::before,*::after{box-sizing:border-box}button{border:0;background:none;padding:0;font:inherit;color:inherit}"
# Apres eux : rien ne bouge, rien ne se colle, rien n'attend un script pour paraitre.
STYLE_INERTE = """html{overflow:hidden!important}body{overflow:visible!important}html,body{height:auto!important;max-height:none!important}*,*::before,*::after{animation:none!important;transition:none!important}
.elementor-invisible{visibility:visible!important}a,button,summary{cursor:default!important}
[data-atlas-vu]{opacity:1!important;visibility:visible!important;transform:none!important;filter:none!important}
[data-atlas-lisible]{color:#1d1b17!important;-webkit-text-fill-color:currentcolor!important}
[data-atlas-deplie]{display:revert!important;height:auto!important;max-height:none!important;overflow:visible!important}
.atlas-image{display:inline-block;max-width:100%;padding:6px 10px;border:1px dashed #a49c8c;color:#6b655a;font:12px/1.4 system-ui,sans-serif}"""


class Ressources:
    """Feuilles de style, images et polices deja archivees sur ce PC. Aucun telechargement : ce qui manque est liste."""

    def __init__(self, dossier: Path):
        self.dossier = dossier
        index = self.dossier / "index.json"
        self.connues: dict[str, dict[str, Any]] = lire(index) if index.is_file() else {}
        self.manquantes: dict[str, str] = {}   # adresse -> nature
        self.reprises: set[str] = set()

    def lire(self, url: str, nature: str) -> tuple[bytes, str] | None:
        fiche = self.connues.get(url)
        if fiche and re.fullmatch(r"[0-9a-f]{64}", str(fiche.get("sha256"))):
            fichier = self.dossier / fiche["sha256"]
            contenu = fichier.read_bytes() if fichier.is_file() else b""
            if hashlib.sha256(contenu).hexdigest() == fiche["sha256"]:
                self.reprises.add(url)
                return contenu, str(fiche.get("type") or "")
        if urlsplit(url).scheme in ("http", "https"):
            self.manquantes[url] = nature
        return None

    def en_donnees(self, url: str, nature: str) -> str | None:
        import base64
        lu = self.lire(url, nature)
        if not lu or lu[1] not in (IMAGES if nature == "image" else {"font/woff2", "font/woff"}):
            return None
        return f"data:{lu[1]};base64,{base64.b64encode(lu[0]).decode('ascii')}"


def css_inerte(css: str, base: str, ressources: Ressources | None = None, profondeur: int = 0) -> str:
    """Feuille de style sans rien qui charge, execute ou colle a l'ecran. La politique du serveur (CSP) l'interdit aussi : ceci est la
    premiere des deux barrieres, pas la seule."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    # Une suite \75 rl( s'ecrit url( : la decoder avant de filtrer, sinon elle passerait.
    css = re.sub(r"\\([0-9a-fA-F]{1,6})\s?", lambda m: chr(int(m[1], 16)) if 0x20 <= int(m[1], 16) < 0x7F and chr(int(m[1], 16)).isalnum() else m[0], css)

    def importer(m: re.Match[str]) -> str:
        cible = re.search(r"""["'(]\s*["']?([^"')]+)""", m[0])
        if ressources and cible and profondeur < 3:
            url = urljoin(base, cible[1].strip())
            lu = ressources.lire(url, "style")
            if lu:
                return css_inerte(lu[0].decode("utf-8", "replace"), url, ressources, profondeur + 1)
        return ""

    polices = {"lues": 0, "absentes": 0}

    def adresse(m: re.Match[str]) -> str:
        brut = next((g for g in m.groups() if g is not None), "").strip()
        if DATA.fullmatch(brut):
            return 'url("' + re.sub(r"\s", "", brut) + '")'
        if ressources and brut and not brut.lower().startswith(("data:", "#", "javascript:")):
            url = urljoin(base, brut)
            suffixe = urlsplit(url).path.rsplit(".", 1)[-1].lower()
            nature = "police" if suffixe in ("woff", "woff2", "ttf", "otf", "eot") else "image"
            donnees = ressources.en_donnees(url, nature)
            if nature == "police":
                polices["lues" if donnees else "absentes"] += 1
            if donnees:
                return f'url("{donnees}")'
        return "none"

    css = re.sub(r"@import\b[^;]*;?", importer, css, flags=re.I)
    css = re.sub(r"@(?:charset|namespace)\b[^;]*;?", "", css, flags=re.I)
    css = URL_CSS.sub(adresse, css)
    if polices["absentes"] and not polices["lues"]:   # police d'icones absente : ses signes seraient des carres vides
        css = re.sub(r"""(content\s*:\s*)(["'])(?:\\[ef][0-9a-f]{3}|[\ue000-\uf8ff])\2""", r'\1""', css, flags=re.I)
    css = re.sub(r'url\(\s*(?!"data:)', "x-retire(", css, flags=re.I)   # adresse mal fermee : rien ne reste a interpreter
    css = re.sub(r"(?:-webkit-)?image-set\s*\(|\bsrc\s*\(|\bimage\s*\(|\bexpression\s*\(|\bpaint\s*\(|-moz-binding|\bbehavior\s*:", lambda m: "x-retire" + ("(" if m[0].endswith("(") else ":" if m[0].endswith(":") else ""), css, flags=re.I)
    css = re.sub(r"(position\s*:\s*)(?:fixed|(?:-webkit-)?sticky)", r"\1relative", css, flags=re.I)
    css = re.sub(r"(?<![\w.-])(-?\d*\.?\d+)[sld]?vh\b", lambda m: f"{float(m[1]) * FENETRE:g}px", css, flags=re.I)
    return css.replace("</", "<\\/").replace("<!--", "").replace("-->", "")


class Instantane(ProgrammeHTML):
    """La page archivee, relue par le meme lecteur que la collecte (memes segments, dans le meme ordre), et reecrite avec une liste
    fermee de balises et d'attributs. Chaque texte sait de quel segment il vient : la place d'une citation est donc exacte."""

    def __init__(self, base: str, ressources: Ressources):
        super().__init__()
        self.base, self.ressources = base, ressources
        self.sortie: list[Any] = []          # morceaux de HTML, ou le numero d'un texte
        self.textes: list[str] = []
        self.caches: set[int] = set()        # textes lus mais jamais affiches (titre d'onglet)
        self.origines: list[list[int]] = []  # par segment : ses textes
        self.lus: list[int] = []
        self.lus_titre: list[int] = []
        self.jetee: list[str] = []
        self.styles: list[str] = []
        self.style_en_cours: tuple[list[str], str] | None = None
        self.html, self.corps = "", ""
        self.feuilles = {"internes": 0, "externes": 0, "reprises": 0}
        self.images_absentes = 0
        self.style_par_script = False   # des styles que la page fabrique en s'executant : aucun fichier a archiver

    # -- meme decoupage que la collecte, avec la provenance
    def flush(self) -> None:
        avant, lus, self.lus = len(self.segments), self.lus, []
        super().flush()
        if len(self.segments) > avant:
            self.origines.append(lus)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        titre = self.heading_tag
        super().handle_starttag(tag, attrs)
        if self.heading_tag and (self.heading_tag != titre or not self.heading_parts):
            self.lus_titre = []
        self._ouvrir(tag, attrs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        super().handle_starttag(tag, attrs)
        super().handle_endtag(tag)
        if tag not in JETEES:
            self._ouvrir(tag, attrs, ferme=True)

    def handle_endtag(self, tag: str) -> None:
        avant, dans_titre = len(self.segments), tag == self.heading_tag and not self.ignored
        if dans_titre:
            super().handle_endtag(tag)
            if len(self.segments) > avant:
                self.origines.append(self.lus_titre)
            self.lus_titre = []
        else:
            super().handle_endtag(tag)
        if self.jetee:
            if tag == self.jetee[-1]:
                self.jetee.pop()
                if tag == "style" and self.style_en_cours:
                    morceaux, media = self.style_en_cours
                    self._style("".join(morceaux), self.base, media)
                    self.feuilles["internes"] += 1
                    self.style_en_cours = None
            return
        if tag in BALISES and tag not in VIDES:
            self.sortie.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if self.style_en_cours is not None and self.jetee and self.jetee[-1] == "style":
            self.style_en_cours[0].append(data)
        numero = len(self.textes)
        lu = not self.ignored
        if lu:
            (self.lus_titre if self.heading_tag else self.lus).append(numero)
        super().handle_data(data)
        if self.jetee and not lu:
            return
        self.textes.append(data)
        if self.jetee:
            self.caches.add(numero)
        else:
            self.sortie.append(numero)

    # -- reecriture
    def _style(self, css: str, base: str, media: str) -> None:
        propre = css_inerte(css, base, self.ressources)
        media = re.sub(r"[^\w\s(),:.-]", "", media or "").strip()
        self.styles.append(f"@media {media}{{{propre}}}" if media and media.lower() != "all" else propre)

    def _attributs(self, tag: str, attrs: list[tuple[str, str | None]]) -> str:
        permis, ecrits = ATTRIBUTS | (ATTRIBUTS_SVG if tag in SVG else frozenset()), ""
        for nom, valeur in dict(attrs).items():
            if nom == "style" and valeur:
                propre = css_inerte(valeur, self.base, self.ressources).replace("{", "").replace("}", "")
                ecrits += f' style="{html.escape(propre)}"'
            elif nom in permis and not (tag == "button" and nom == "type"):
                if tag in SVG and re.search(r"url\s*\(|javascript:", valeur or "", re.I):
                    continue
                ecrits += f' {nom}="{html.escape(valeur or "")}"'
        return ecrits + (' type="button"' if tag == "button" else "") + (" open" if tag == "details" and " open" not in ecrits else "")

    def _ouvrir(self, tag: str, attrs: list[tuple[str, str | None]], ferme: bool = False) -> None:
        d = dict(attrs)
        if self.jetee:
            if tag == self.jetee[-1]:
                self.jetee.append(tag)
            elif self.jetee[-1] == "head" and tag == "link":
                self._lien(d)
            elif self.jetee[-1] == "head" and tag in ("style", "script", "title", "noscript", "template"):
                self._jeter(tag, d)
            elif self.jetee[-1] == "head" and tag == "body":   # tete jamais refermee
                self.jetee.pop()
                self.corps = self._attributs("div", attrs)
            return
        if tag == "link":
            return self._lien(d)
        if tag == "html":
            self.html = self._attributs("div", attrs)
        elif tag == "body":
            self.corps = self._attributs("div", attrs)
        elif tag in JETEES:
            if not ferme and tag not in ("embed", "frame"):   # sans balise de fin : rien ne suit a jeter
                self._jeter(tag, d)
        elif tag == "img":
            self._image(d, attrs)
        elif tag in BALISES:
            self.sortie.append(f"<{tag}{self._attributs(tag, attrs)}{'/' if ferme and tag in SVG else ''}>")

    def _jeter(self, tag: str, d: dict[str, str | None]) -> None:
        self.jetee.append(tag)
        if tag == "script" and "tailwind" in (d.get("src") or "").lower():
            self.style_par_script = True
        if tag == "style":
            self.style_en_cours = ([], d.get("media") or "")

    def _lien(self, d: dict[str, str | None]) -> None:
        if "stylesheet" not in (d.get("rel") or "").lower().split() or not d.get("href"):
            return
        self.feuilles["externes"] += 1
        url = urljoin(self.base, (d["href"] or "").strip())
        lu = self.ressources.lire(url, "style")
        if lu:
            self.feuilles["reprises"] += 1
            self._style(lu[0].decode("utf-8", "replace"), url, d.get("media") or "")

    def _image(self, d: dict[str, str | None], attrs: list[tuple[str, str | None]]) -> None:
        brut = (d.get("src") or d.get("data-src") or "").strip()
        source = re.sub(r"\s", "", brut) if DATA.fullmatch(brut) else None
        if not source and brut and not brut.lower().startswith("data:"):
            source = self.ressources.en_donnees(urljoin(self.base, brut), "image")
        if source:
            self.sortie.append(f'<img src="{html.escape(source)}"{self._attributs("img", attrs)}>')
            return
        self.images_absentes += 1
        if (d.get("alt") or "").strip():
            self.sortie.append(f'<span class="atlas-image">Image non archivée : {html.escape(d["alt"].strip()[:160])}</span>')

    def terminer(self) -> "Instantane":
        self.close()
        self.flush()
        return self

    # -- ancres
    def situer(self, i: int, debut: int, fin: int) -> list[tuple[int, int, int]] | None:
        """(texte, debut, fin) des morceaux de page qui portent les caracteres [debut, fin[ du segment i."""
        texte = self.segments[i]["text"]
        serre, places = serrees(texte)
        lettres = [(n, j) for n in self.origines[i] for j, c in enumerate(self.textes[n]) if not c.isspace()]
        if "".join(self.textes[n][j] for n, j in lettres) != serre:
            return None
        a, b = bisect_right(places, debut - 1), bisect_right(places, fin - 1)
        morceaux: list[list[int]] = []
        for n, j in lettres[a:b]:
            if morceaux and morceaux[-1][0] == n:
                morceaux[-1][2] = j + 1
            else:
                morceaux.append([n, j, j + 1])
        return [tuple(m) for m in morceaux]  # type: ignore[misc]

    def ecrire(self, ancres: dict[int, list[tuple[int, int, int]]]) -> str:
        """La page entiere ; `ancres` : numero de proposition -> ses morceaux, entoures d'un repere sans effet sur la mise en page."""
        par_texte: dict[int, list[tuple[int, int, int]]] = {}
        for numero, morceaux in ancres.items():
            for n, a, b in morceaux:
                par_texte.setdefault(n, []).append((a, b, numero))
        corps = []
        for x in self.sortie:
            if isinstance(x, str):
                corps.append(x)
                continue
            texte, reperes = self.textes[x], par_texte.get(x, [])
            bornes = sorted({0, len(texte), *(b for r in reperes for b in r[:2])})
            for a, b in zip(bornes, bornes[1:]):
                qui = " ".join(str(r[2]) for r in sorted(reperes, key=lambda r: r[2]) if r[0] <= a and b <= r[1])
                morceau = html.escape(texte[a:b], quote=False)
                corps.append(f'<span data-ancre="{qui}">{morceau}</span>' if qui else morceau)
        manque = self.feuilles["externes"] > self.feuilles["reprises"]
        return ("<!doctype html>\n<html" + self.html + '><head><meta charset="utf-8"><title>Instantané du document</title>'
                + (f'<style class="{SECOURS}">{STYLE_SECOURS}</style>' if manque else "")
                + (f'<style class="{SECOURS}">{STYLE_BASE_SCRIPT}</style>' if self.style_par_script else "")
                + "".join(f"<style>{s}</style>" for s in self.styles) + f"<style>{STYLE_INERTE}</style></head><body{self.corps}>"
                + "".join(corps) + "</body></html>\n")


# --- Un document ---------------------------------------------------------------------------------------------------------

def images_deja(lieu: Path | None, contenu: str, pages: int) -> list[dict[int, bytes]] | None:
    """Images d'une generation precedente du meme contenu, avec la meme version : les refaire prend l'essentiel du temps."""
    fiche = lieu / "document.json" if lieu else None
    if not fiche or not fiche.is_file():
        return None
    lue, noms = lire(fiche), [{l: lieu / f"page-{n}-{l}.webp" for l in LARGEURS} for n in range(1, pages + 1)]
    if lue.get("contenu") != contenu or lue.get("version_outil") != VERSION or not all(f.is_file() for p in noms for f in p.values()):
        return None
    return [{l: f.read_bytes() for l, f in p.items()} for p in noms]


def construire(entree: dict[str, Any], src: Sources, deja: Path | None = None) -> tuple[dict[str, Any], dict[str, bytes]]:
    """Le document annote : sa fiche, et ses fichiers (nom -> octets). Leve ValueError si une preuve ne tient pas.
    `deja` : dossier genere, dont les images d'un contenu inchange sont reprises."""
    if urlsplit(entree["url"]).scheme not in ("http", "https"):
        raise ValueError(f"{entree['cle']} : l'adresse du document n'est pas un lien public.")   # elle devient un lien dans la page
    contenu, brut, texte = entree["contenu"], src.contenu(entree["contenu"]), src.texte(entree["contenu"])
    segments = texte["segments"]
    rang = {s["id"]: i for i, s in enumerate(segments)}
    fichiers: dict[str, bytes] = {}
    pdf = LecturePDF(brut) if texte["format"] == "pdf" else None
    page_html = None
    if pdf is None:
        ressources = Ressources(src.ressources)
        page_html = Instantane(entree["url"], ressources)
        page_html.feed(brut.decode("utf-8", errors="replace"))
        page_html.terminer()
        fidele = [s["text"] for s in page_html.segments] == [s["text"] for s in segments]
    propositions, ancres_html = [], {}
    for m, siens, lu in passages(entree, src):
        ligne = src.lignes[m["uid"]]
        situes, manques = [], []
        for f in siens:
            s = segments[rang[f["segment"]]] if f["segment"] in rang else None
            if s is None and f.get("suite"):   # suite sur la page voisine : connue par son texte, donc une seule fois ou pas du tout
                s = next((x for x in segments if x.get("page") == f["page"]), None)
                if s and s["text"].count(f["citation"]) == 1:
                    f["debut"] = s["text"].index(f["citation"])
                    f["fin"] = f["debut"] + len(f["citation"])
                    f["segment"] = s["id"]
            place = {"p": f["page"] or 1, "s": f["segment"], "d": f["debut"], "f": f["fin"], "q": f["citation"],
                     **({"m": 1} if f["montre"] else {}), **({"suite": 1} if f.get("suite") else {})}
            if s is None or f["debut"] is None or s["text"][f["debut"]:f["fin"]] != f["citation"]:
                manques.append({**place, "raison": "autre_version" if f.get("autre") else "citation_absente"})
                continue
            place["i"] = rang[s["id"]]   # le texte restitue la situe toujours : meme quand la page d'origine ne le permet pas
            if pdf is not None:
                visible = src.pages_visibles.get((contenu, f["page"], PV.signature(f["citation"])), f["page"])
                boites, raison = (None, "lu_sur_image") if f["ocr"] else pdf.situer(
                    visible, f["citation"], s["text"] if visible == f["page"] else None, f["debut"])
                if boites:
                    place["b"] = boites
                    if visible != f["page"]:
                        place["p"] = visible
                else:
                    place["raison"] = raison
            else:
                morceaux = page_html.situer(place["i"], f["debut"], f["fin"]) if fidele else None
                if morceaux is None:
                    place["raison"] = "texte_different"
                elif all(n in page_html.caches for n, _, _ in morceaux):
                    place["raison"] = "hors_page"
                else:
                    place["n"] = 1
                    ancres_html.setdefault(len(propositions), []).extend(morceaux)
            situes.append(place)
        if situes or manques:
            propositions.append({"id": m["uid"], "e": empreinte_citation(ligne), "f": situes, **({"x": manques} if manques else {}), **({"lu": lu[:10]} if lu else {})})
    # Ordre de lecture : la premiere place connue. Le numero d'une ancre HTML suit la proposition.
    ordre = sorted(range(len(propositions)), key=lambda k: min(((f["i"], f["d"]) for f in propositions[k]["f"]), default=(10 ** 9, 0)) + (propositions[k]["id"],))
    propositions = [propositions[k] for k in ordre]
    nouveau = {ancien: neuf for neuf, ancien in enumerate(ordre)}
    if pdf is not None:
        images = images_deja(deja and deja / entree["cle"], contenu, len(pdf)) or images_pdf(brut)
        pages = []
        for n in range(1, len(pdf) + 1):
            l, h = pdf.taille(n)   # sans lire les lettres d'une page que rien ne cite
            pages.append({"n": n, "l": round(l, 2), "h": round(h, 2)})
            for largeur, octets_image in images[n - 1].items():
                fichiers[f"page-{n}-{largeur}.webp"] = octets_image
            fichiers[f"texte-{n}.json"] = octets([{"i": i, "t": s["text"]} for i, s in enumerate(segments) if s.get("page") == n])
        rendu = {"etat": "original"}
    else:
        pages = [{"n": 1}]
        fichiers["texte-1.json"] = octets([{"i": i, "t": s["text"], **({"h": 1} if s["heading"] and s["heading"] == s["text"] else {})}
                                           for i, s in enumerate(segments)])
        fichiers["instantane.html"] = page_html.ecrire({nouveau[k]: v for k, v in ancres_html.items()}).encode("utf-8")
        f = page_html.feuilles
        manque = f["externes"] > f["reprises"] or page_html.images_absentes or page_html.style_par_script or ressources.manquantes
        rendu = {"etat": "partiel" if manque else "complet", "feuilles": f, "images_absentes": page_html.images_absentes,
                 "polices_absentes": sum(n == "police" for n in ressources.manquantes.values()),
                 **({"style_par_script": True} if page_html.style_par_script else {}), "manquantes": dict(sorted(ressources.manquantes.items()))}
        if not fidele:
            rendu["texte_different"] = True
    courant = src.manifeste.get(entree["document_id"]) or {}
    collecte = next((s.get("collected_at") for m in src.par_contenu.get(contenu, []) for v in reversed(m["versions"])
                     for s in v.get("sources") or [] if s.get("content_hash") == contenu), None)
    manques_rendu = rendu.pop("manquantes", {})
    fiche = {"cle": entree["cle"], "c": entree["candidat"], "titre": entree["titre"], "url": entree["url"], "date": entree.get("date"),
             "version_outil": VERSION, "format": texte["format"], "contenu": contenu, "document_id": entree["document_id"],
             "collecte": (courant.get("downloaded_at") if courant.get("content_hash") == contenu else collecte) or None,
             "remplace": bool(courant) and courant.get("content_hash") != contenu, **({"suivante": entree["cle"].rsplit("-", 1)[0]} if entree.get("suivante") else {}),
             "rendu": rendu, "pages": pages, "propositions": propositions}
    fichiers["document.json"] = octets(fiche)
    return {**fiche, "manquantes": manques_rendu}, fichiers


def etat(p: dict[str, Any], original_demande: bool = True) -> str:
    """« complet » : tous ses passages sont situes ; « partiel » : une partie ; « absent » : aucun."""
    places = [f for f in p["f"] if not original_demande or "b" in f or "n" in f]
    total = len(p["f"]) + len(p.get("x") or [])
    return "absent" if not places else "complet" if len(places) == total else "partiel"


def cle_de(candidat: str, document_id: str, ancienne: str = "") -> str:
    """`ancienne` : contenu d'une version remplacee, inscrite a part."""
    return f"{candidat}-{document_id[:6]}" + (f"-{ancienne[:4]}" if ancienne else "")


def index_de(fiches: list[dict[str, Any]]) -> dict[str, Any]:
    return {"format": FORMAT, "version": VERSION, "documents": [
        {**{k: f[k] for k in ("cle", "c", "titre", "url", "date", "format", "contenu", "document_id", "collecte", "remplace", "rendu")},
         "pages": len(f["pages"]), "propositions": len(f["propositions"]),
         "situees": sum(etat(p) == "complet" for p in f["propositions"]), "partielles": sum(etat(p) == "partiel" for p in f["propositions"])}
        for f in fiches]}


def verifier_cle(entree: dict[str, Any]) -> None:
    if entree["cle"] != cle_de(entree["candidat"], entree["document_id"], entree["contenu"] if entree.get("suivante") else ""):
        raise ValueError(f"Clé inattendue : {entree['cle']}.")


def tout_construire(liste: list[dict[str, Any]], src: Sources, deja: Path | None = None) -> tuple[list[dict[str, Any]], dict[str, bytes]]:
    fiches, fichiers = [], {}
    for entree in liste:
        verifier_cle(entree)
        fiche, siens = construire(entree, src, deja)
        fiches.append(fiche)
        fichiers.update({f"{entree['cle']}/{nom}": o for nom, o in siens.items()})
    fichiers[INDEX] = octets(index_de(fiches))
    return fiches, fichiers


# Un document a la fois, dans plusieurs processus : les images d'un corpus entier ne tiendraient pas en memoire.
_SRC: Sources | None = None


def _ouvrir(sources: Path, ici: Path) -> None:
    global _SRC
    _SRC = Sources(sources, ici)


def _traiter(entree: dict[str, Any], sortie: Path, action: str) -> tuple[dict[str, Any], int, int, list[str]]:
    """Construit un document, puis l'ecrit (« generer ») ou le compare a ce qui est ecrit (« controler »). Rend sa fiche, le nombre et le
    poids de ses fichiers, et les ecarts. « controler » refait aussi les images ; sinon, celles d'un contenu inchange sont reprises."""
    verifier_cle(entree)
    fiche, fichiers = construire(entree, _SRC, None if action == "controler" else sortie)
    lieu, ecarts = sortie / entree["cle"], []
    presents = {p.name for p in lieu.iterdir()} if lieu.is_dir() else set()
    if action == "generer":
        lieu.mkdir(parents=True, exist_ok=True)
        for nom, contenu in fichiers.items():
            if nom not in presents or (lieu / nom).read_bytes() != contenu:
                (lieu / nom).write_bytes(contenu)
        for nom in presents - set(fichiers):   # restes d'une generation precedente, dans le seul dossier que ce script ecrit
            (lieu / nom).unlink()
    elif action == "controler":
        ecarts = [f"{entree['cle']}/{n}" for n, o in fichiers.items() if n not in presents or (lieu / n).read_bytes() != o]
        ecarts += [f"{entree['cle']}/{n}" for n in sorted(presents - set(fichiers))]
    return fiche, len(fichiers), sum(map(len, fichiers.values())), ecarts


def traiter(liste: list[dict[str, Any]], sources: Path, racine: Path, action: str, processus: int = 4) -> tuple[list[dict[str, Any]], int, int, list[str]]:
    from concurrent.futures import ProcessPoolExecutor, as_completed
    sortie, faits, t = racine / DOSSIER, {}, time.monotonic()
    # les plus lourds d'abord : sinon le plus gros PDF finirait seul
    poids = lambda e: -((sources / "corpus_programmes/documents" / f"{e['contenu']}.bin").stat().st_size)
    with ProcessPoolExecutor(processus, initializer=_ouvrir, initargs=(sources, racine)) as pool:
        attente = {pool.submit(_traiter, e, sortie, action): e["cle"] for e in sorted(liste, key=poids)}
        for i, f in enumerate(as_completed(attente), 1):
            faits[attente[f]] = f.result()
            if i % 50 == 0:
                print(f"... {i} / {len(liste)} documents, {time.monotonic() - t:.0f} s", flush=True)
    rendus = [faits[e["cle"]] for e in liste]
    return [r[0] for r in rendus], sum(r[1] for r in rendus) + 1, sum(r[2] for r in rendus), [x for r in rendus for x in r[3]]


def fiche_de(contenu: str, src: Sources, document_id: str | None = None, anciens: Iterable[str] = ()) -> dict[str, Any]:
    """Entree de la liste pour un contenu archive, d'apres la base et l'export (aucun fait saisi a la main). `document_id` et `anciens` :
    un document dont la derniere version n'est citee par aucune mesure, mais des versions precedentes le sont."""
    connus = [contenu, *anciens]
    s = next((s for c in connus for m in src.par_contenu.get(c, []) for v in reversed(m["versions"]) for s in v.get("sources") or []
              if s.get("content_hash") == c and document_id in (None, s["document_id"])), None)
    if not s:
        raise ValueError(f"Aucune proposition publiée ne vient du contenu {contenu[:12]}.")
    candidat = next(m["candidate_id"] for c in connus for m in src.par_contenu.get(c, []))
    connue = next((x for x in src.export.get("sources") or [] if x["id"] == s["document_id"]), {})
    return {"cle": cle_de(candidat, s["document_id"]), "candidat": candidat, "document_id": s["document_id"], "contenu": contenu,
            "url": s["source_url"].split("#", 1)[0], "titre": connue.get("titre") or s["source_title"], "date": connue.get("date") or s.get("source_date"),
            "publication": "prive", **({"anciens": list(anciens)} if anciens else {})}


def tous_les_documents(src: Sources) -> list[dict[str, Any]]:
    """Une entree par document cite : sa derniere version archivee, et a part, les versions dont un passage a disparu depuis. Dans
    l'ordre des candidats de l'export, le document le plus cite d'abord."""
    lu = lambda c: (src.corpus / "texts" / f"{c}.json").is_file() and (src.corpus / "documents" / f"{c}.bin").is_file()
    par: dict[str, dict[str, str]] = {}   # document -> contenu cite -> jour de collecte
    for contenu, mesures in src.par_contenu.items():
        for m in mesures:
            for v in m["versions"]:
                for s in v.get("sources") or []:
                    if s.get("content_hash") == contenu:
                        par.setdefault(s["document_id"], {}).setdefault(contenu, s.get("collected_at") or "")
    out = []
    for doc, cites in par.items():
        cites = {c: j for c, j in cites.items() if lu(c)}
        ordre = sorted(cites, key=lambda c: (cites[c], c), reverse=True)
        if not ordre or urlsplit(fiche_de(ordre[0], src, doc)["url"]).scheme not in ("http", "https"):
            continue   # un fichier depose a la main n'a pas d'adresse a montrer
        courant = (src.manifeste.get(doc) or {}).get("content_hash")
        principal = courant if courant and lu(courant) else ordre[0]
        entree = fiche_de(principal, src, doc, [c for c in ordre if c != principal])
        reste = [{**{k: v for k, v in entree.items() if k != "anciens"}, "cle": cle_de(entree["candidat"], doc, c), "contenu": c, "suivante": principal}
                 for c in entree.get("anciens", [])]
        out += [(entree, n) for n in [len(passages(entree, src))] if n] + [(e, n) for e in reste if (n := len(passages(e, src)))]
    rang = {c["id"]: i for i, c in enumerate(src.export["candidates"])}
    out.sort(key=lambda x: (rang.get(x[0]["candidat"], 99), bool(x[0].get("suivante")), -x[1], x[0]["cle"]))
    return [e for e, _ in out]


def rapport(fiches: list[dict[str, Any]], detail: bool = False) -> None:
    for f in fiches:
        etats = [etat(p) for p in f["propositions"]]
        dans_texte = sum(etat(p, False) == "complet" for p in f["propositions"])
        print(f"{f['cle']:<26} {f['format']:<5} {len(f['pages']):>3} p.  {len(etats):>4} propositions : {etats.count('complet')} situées, "
              f"{etats.count('partiel')} en partie, {etats.count('absent')} non situées ; {dans_texte} dans le texte ; rendu {f['rendu']['etat']}"
              + (" ; version remplacée depuis" if f["remplace"] else ""))
        for p in f["propositions"] if detail else ():
            for x in [*(x for x in p["f"] if "raison" in x), *(p.get("x") or [])]:
                print(f"    {p['id']}, p. {x['p']} : {RAISONS[x['raison']]}")


def ecrire_liste(fichier: Path, documents: list[dict[str, Any]]) -> None:
    """Un document par ligne : la liste se relit et se compare."""
    lignes = ",\n".join("  " + json.dumps(d, ensure_ascii=False) for d in documents)
    fichier.write_text(f'{{\n "format": {FORMAT},\n "documents": [\n{lignes}\n ]\n}}\n', encoding="utf-8", newline="\n")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("plan", "generer", "controler", "ressources", "ajouter"))
    parser.add_argument("contenu", nargs="*", help="Avec « ajouter » : empreintes SHA-256 des contenus")
    parser.add_argument("--tous", action="store_true", help="Avec « ajouter » : tous les documents cités, une entrée par document")
    parser.add_argument("--racine", type=Path, default=Path("."), help="Dossier où la liste et les fichiers générés sont écrits")
    parser.add_argument("--sources", type=Path, help="Dossier principal (base, export, corpus), lu seulement ; par défaut --racine")
    parser.add_argument("--processus", type=int, default=4, help="Documents traités à la fois (environ 0,7 Go de mémoire chacun)")
    parser.add_argument("--detail", action="store_true", help="Écrit chaque passage sans place, et sa raison")
    args = parser.parse_args()
    liste_fichier, sortie, sources = args.racine / LISTE, args.racine / DOSSIER, args.sources or args.racine
    lue = lire(liste_fichier) if liste_fichier.is_file() else {"format": FORMAT, "documents": []}
    if args.action == "ajouter":
        src = Sources(sources, args.racine)
        if args.tous:
            lue["documents"] = tous_les_documents(src)
        connus = {d["contenu"] for d in lue["documents"]}
        lue["documents"] += [fiche_de(c, src) for c in dict.fromkeys(args.contenu) if c not in connus]
        for e in lue["documents"]:
            verifier_cle(e)
        if len({e["cle"] for e in lue["documents"]}) != len(lue["documents"]):
            raise ValueError("Deux documents ont la même clé.")
        ecrire_liste(liste_fichier, lue["documents"])
        print(f"{len(lue['documents'])} documents dans {LISTE}, {len({e['candidat'] for e in lue['documents']})} candidats, "
              f"{sum('suivante' in e for e in lue['documents'])} anciennes versions.")
        return 0
    for e in lue["documents"]:
        verifier_cle(e)
    fiches, nombre, poids, ecarts = traiter(lue["documents"], sources, args.racine, args.action, args.processus)
    rapport(fiches, args.detail)
    if args.action == "ressources":
        for f in fiches:
            if f["manquantes"]:
                hotes = sorted({urlsplit(u).netloc for u in f["manquantes"]})
                print(f"\n{f['cle']} : {len(f['manquantes'])} fichiers à archiver, chez {', '.join(hotes)}")
                for url, nature in f["manquantes"].items():
                    print(f"    {nature:<6} {url}")
        print("\nRien n'est téléchargé : voir docs/notes/programme_augmente_droits_2027.md avant toute collecte.")
        return 0
    if args.action == "plan":
        print(f"\nPlan : {nombre} fichiers, {poids / 1e6:.1f} Mo dans {DOSSIER}/ avec « generer ».")
        return 0
    index, cles = octets(index_de(fiches)), {e["cle"] for e in lue["documents"]}
    restes = [p for p in sortie.iterdir() if p.name != INDEX and p.name not in cles] if sortie.is_dir() else []
    if args.action == "controler":
        ecarts += [p.name for p in restes] + ([] if (sortie / INDEX).is_file() and (sortie / INDEX).read_bytes() == index else [INDEX])
        print(f"\nContrôle : {nombre} fichiers refaits, {len(ecarts)} écart(s)." + "".join(f"\n  - {n}" for n in ecarts[:40]))
        return 1 if ecarts else 0
    (sortie / INDEX).write_bytes(index)   # en dernier : le serveur ne relit les documents que si l'index change
    for p in restes:   # un document retire de la liste
        for f in p.iterdir():
            f.unlink()
        p.rmdir()
    print(f"\n{nombre} fichiers écrits dans {DOSSIER}/ ({poids / 1e6:.1f} Mo).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
