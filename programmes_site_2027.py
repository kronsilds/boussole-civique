"""Programmes annotes, cote site : lit ce que programmes_2027.py a genere et le joint a l'export du moment. Bibliotheque standard.

    /programme/                              les documents a lire, candidat par candidat
    /programme/<cle>                         un document, ses propositions en contour, et le miroir (web/constellation/programme.js)
    /programme/donnees/index.json            documents, et ou se trouve chaque proposition
    /programme/donnees/<cle>.json            un document : pages, places des propositions, lignes de l'export
    /programme/donnees/<cle>/<n>.json        texte collecte d'une page, charge quand elle approche de l'ecran
    /programme/images/<cle>/<n>-<l>.webp     image d'une page de PDF
    /programme/instantane/<cle>              page HTML archivee, inerte, montree dans un cadre sans script

Variante d'essai « en direct » (--programmes-direct, docs/notes/programme_direct_2027.md), fermee sans cette option :

    /programme/<cle>                         le navigateur situe lui-meme les citations ; ?moteur=prepare rend la page ordinaire
    /programme/direct/<fichier>              ses scripts et PDF.js, liste fermee, servis d'ici
    /programme/direct/citations/<cle>.json   citations et ce qui les entoure, sans aucune place preparee
    /programme/direct/instantane/<cle>       la page archivee, sans les reperes poses d'avance
    /programme/direct/original/<cle>         le PDF archive, octet pour octet, par tranches

Avec --programmes-reels en plus, une page web se montre aussi telle que son site la sert aujourd'hui, avec ses scripts : elle vient d'un
autre port de cette machine (relais_site_2027.py), jamais d'ici.

Ferme par defaut : le serveur ne l'ouvre qu'avec --programmes, sur cette machine seulement. Les documents appartiennent a leurs
auteurs ; ils ne partent ni dans le depot, ni dans le paquet (docs/notes/programme_augmente_droits_2027.md).

Aucune adresse demandee ne sert de chemin de fichier : les fichiers servis sont ceux de l'index, appris au chargement. Le serveur
n'ouvre jamais un lien, pas meme celui du document. Les positions et les reponses viennent de l'export, jamais du fichier genere :
une proposition dont la citation a change depuis perd son contour (« perimee »), et la page le dit.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import threading
from pathlib import Path
from typing import Any

import pages_candidats_2027 as PC

RACINE = "/programme/"
LISTE = "donnees/programmes_2027.json"   # versionnee : quels documents, d'ou, quelle version
DOSSIER = "donnees/programmes"           # generee, ignoree par git : contenu de tiers
INDEX, FORMAT = "index.json", 1
# Les sept premiers sont ceux de la carte, tels quels : la page en reprend les regles et les mots au lieu de les recopier.
# La fiche d'une proposition est celle de la carte, pas une copie : memes scripts et memes feuilles, dans le meme ordre
# (constellation_2027.html), sans demarrage.js, qui lance la carte, ni la mesure d'audience. Un test compare les listes.
FEUILLES = ("polices.css", "style.css", "visite.css", "affichages.css", "tableaux.css")
SCRIPTS = ("etat.js", "donnees.js", "commandes.js", "adresse-vue.js", "rendu.js", "scene.js", "etiquettes.js",
           "camera.js", "infobulle.js", "fiche.js", "tableaux.js", "choix.js", "sujets.js", "reponses.js", "rangees.js",
           "rangees_sujets.js", "voisinage.js", "affichage.js", "survol.js", "sens.js", "accueil.js", "visite.js",
           "aide.js", "pages.js", "programme_liens.js", "programme_formes.js", "programme_miroir.js", "programme.js")
DIRECT = RACINE + "direct/"
DOSSIER_DIRECT = Path(__file__).parent / "web/programme_direct"
PDFJS = "pdfjs-6.5.438"   # version officielle figee ; empreintes dans PROVENANCE.json, verifiees par un test
JS, WASM = "text/javascript; charset=utf-8", "application/wasm"
FICHIERS_DIRECT = {"ancrage.js": JS, "pdf.js": JS, "contours.js": JS, "direct.css": "text/css; charset=utf-8", "contours.css": "text/css; charset=utf-8", f"{PDFJS}/pdf.min.mjs": JS, f"{PDFJS}/pdf.worker.min.mjs": JS,
                   f"{PDFJS}/wasm/openjpeg.wasm": WASM, f"{PDFJS}/wasm/openjpeg_nowasm_fallback.js": JS, f"{PDFJS}/wasm/qcms_bg.wasm": WASM}
SCRIPTS_DIRECT, FEUILLES_DIRECT = ("ancrage.js", "pdf.js", "contours.js"), ("direct.css", "contours.css")
# Le lecteur de PDF travaille dans son propre fil : lui seul peut compiler du WebAssembly (images JPEG 2000), et il ne parle qu'a ce serveur.
CSP_LECTEUR = "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'"
PREMIERS = 8   # documents d'un candidat montres d'emblee dans la liste
AUTOUR = 90   # caracteres donnes de chaque cote d'une citation, pour departager deux passages identiques
REPERE = re.compile(r'<span data-ancre="[0-9 ]+">([^<]*)</span>')
CLE = re.compile(r"[a-z0-9-]{3,60}")
HOTES = {"localhost", "127.0.0.1", "[::1]"}
CSP_PAGE = "; frame-src 'self'"   # ajoutee a celle du site
# Un instantane n'a droit a rien : ni script, ni reseau, ni formulaire, ni cadre. « allow-same-origin » laisse la page qui le montre
# mesurer la place des phrases ; sans « allow-scripts », rien ne s'execute dedans.
CSP_INSTANTANE = ("default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:; base-uri 'none'; form-action 'none'; "
                  "frame-ancestors 'self'; sandbox allow-same-origin")
# De quoi dessiner et colorer les contours sans attendre l'export complet, que la fiche lit ensuite comme la carte.
CHAMPS = ("id", "c", "t", "st", "rp", "title", "ro", "rv")


def empreinte_citation(ligne: dict[str, Any]) -> str:
    """Ce qui fait qu'une ancre vaut encore : la citation que montre la fiche."""
    return hashlib.sha256((ligne.get("quote") or "").encode("utf-8")).hexdigest()[:16]


def sans_ancre(url: Any) -> str:
    return str(url or "").split("#", 1)[0]


def ligne_publique(p: dict[str, Any]) -> dict[str, Any]:
    return {k: p[k] for k in CHAMPS if p.get(k) is not None}


class Programmes:
    """Documents annotes d'un dossier, joints a un export. `corpus` : celui des pages fixes, deja en memoire."""

    def __init__(self, racine: Path, archive: Path | None = None):
        """`archive` : dossier principal dont le corpus contient les PDF d'origine ; None ferme la variante en direct."""
        self.archive = archive
        self.reels: dict[str, int] = {}   # document -> port du relais qui montre la page reelle (relais_site_2027.py) ; vide : ferme
        self.verifies: dict[str, tuple[int, int]] = {}
        self.dossier = racine / DOSSIER
        self.verrou = threading.Lock()
        self.documents: dict[str, dict[str, Any]] = {}
        self.fichiers: dict[str, tuple[Path, str]] = {}   # adresse -> fichier, type : la seule facon d'atteindre un fichier
        self.cle_index: tuple[int, int] | None = None
        self.joints: dict[str, bytes] = {}
        self.corpus: PC.Corpus | None = None
        self.places: dict[str, list[str]] = {}
        self.sous: dict[str, dict[str, Any]] = {}

    def charger(self) -> None:
        """Relit l'index s'il a change. Sans fichiers generes, la rubrique est vide mais le site marche."""
        index = self.dossier / INDEX
        etat = (index.stat().st_mtime_ns, index.stat().st_size) if index.is_file() else None
        if etat == self.cle_index:
            return
        documents, fichiers = {}, {}
        lu = json.loads(index.read_text(encoding="utf-8")) if etat else {"format": FORMAT, "documents": []}
        if lu.get("format") != FORMAT:
            raise ValueError(f"{DOSSIER}/{INDEX} : format inconnu, relancer « programmes_2027.py generer ».")
        for d in lu["documents"]:
            cle = d["cle"]
            if not CLE.fullmatch(cle):
                raise ValueError(f"Clé de document inattendue : {cle!r}.")
            lieu = self.dossier / cle
            documents[cle] = json.loads((lieu / "document.json").read_text(encoding="utf-8"))
            for n in range(1, len(documents[cle]["pages"]) + 1):
                fichiers[f"{RACINE}donnees/{cle}/{n}.json"] = (lieu / f"texte-{n}.json", "application/json; charset=utf-8")
            for image in lieu.glob("page-*.webp"):
                fichiers[f"{RACINE}images/{cle}/{image.name.removeprefix('page-')}"] = (image, "image/webp")
            if (lieu / "instantane.html").is_file():
                fichiers[f"{RACINE}instantane/{cle}"] = (lieu / "instantane.html", "text/html; charset=utf-8")
        self.documents, self.fichiers, self.cle_index, self.joints, self.corpus = documents, fichiers, etat, {}, None

    def actualiser(self, corpus: PC.Corpus | None, export: dict[str, Any] | None = None) -> None:
        with self.verrou:
            self.charger()
            if corpus is None or corpus is self.corpus:
                return
            self.corpus, self.joints, self.places = corpus, {}, {}
            export = export or {}
            self.sous = {s["id"]: s for s in export.get("sous_themes") or []}
            for cle, d in self.documents.items():
                for p in d["propositions"]:
                    if p["f"] and p["id"] in corpus.tous and empreinte_citation(corpus.tous[p["id"]]) == p["e"]:
                        self.places.setdefault(p["id"], []).append(cle)

    # --- Ce que lit la page

    def sujets_de(self, cle: str) -> dict[str, int]:
        """Propositions du document par sujet. Une reprise compte sous le sujet de sa fiche de reference, une seule fois."""
        vus: dict[str, set[str]] = {}
        for p in self.documents[cle]["propositions"]:
            r = self.corpus.porteuse(p["id"]) if cle in self.places.get(p["id"], ()) else None
            if r and r.get("st"):
                vus.setdefault(r["st"], set()).add(r["id"])
        return {s: len(x) for s, x in sorted(vus.items())}

    def index(self) -> dict[str, Any]:
        """Documents, propositions situees et nombre de propositions par candidat et par sujet dans tout le corpus : de quoi
        distinguer « pas dans ce document » de « dans aucun document lu »."""
        ids = {d["c"] for d in self.documents.values()}
        corpus: dict[str, dict[str, int]] = {c: {} for c in ids}
        for p in self.corpus.par_id.values():
            if p["c"] in ids and p.get("st"):
                corpus[p["c"]][p["st"]] = corpus[p["c"]].get(p["st"], 0) + 1
        return {**({"direct": True} if self.archive else {}), **({"reels": self.reels} if self.archive and self.reels else {}),
                "documents": [{**{k: d.get(k) for k in ("cle", "c", "titre", "url", "date", "format", "collecte", "remplace")},
                               "version": d["contenu"][:12], "pages": len(d["pages"]), "n": len(d["propositions"]), "sujets": self.sujets_de(cle),
                               **({"ancienne": 1} if d.get("suivante") else {})}
                              for cle, d in self.documents.items()],
                "candidats": {c: {k: self.corpus.candidats[c].get(k) for k in ("name", "last_name", "color", "color_sombre", "status")}
                              for c in sorted(ids) if c in self.corpus.candidats},
                "sujets": corpus, "propositions": self.places,
                "fiches_sujets": self.fiches_sujets({
                    x["st"] for d in self.documents.values() for p in d["propositions"]
                    for x in (self.corpus.tous.get(p["id"]), self.corpus.porteuse(p["id"])) if x and x.get("st")})}

    def citations(self, cle: str) -> dict[str, Any]:
        """Le document tel que le lit la variante en direct : chaque citation, sa page et ce qui l'entoure dans le texte collecte.
        Aucune place preparee n'y est : ni boite, ni repere, ni rang de caractere."""
        d = self.document(cle)
        segments = {}
        for n in range(1, len(d["pages"]) + 1):
            page = json.loads((self.dossier / cle / f"texte-{n}.json").read_text(encoding="utf-8"))
            debut, texte = {}, ""
            for s in page:
                debut[s["i"]] = len(texte)
                texte += s["t"] + "\n"
            segments.update({i: (texte, k) for i, k in debut.items()})
        def passage(f: dict[str, Any]) -> dict[str, Any]:
            out = {k: f[k] for k in ("p", "q", "m", "suite") if k in f}
            if f.get("i") in segments:
                texte, k = segments[f["i"]]
                out |= {"av": texte[max(0, k + f["d"] - AUTOUR):k + f["d"]], "ap": texte[k + f["f"]:k + f["f"] + AUTOUR]}
            return out
        for p in d["propositions"]:
            p["f"] = [passage(f) for f in (*p["f"], *p.pop("x", []))]
        return d

    def repondre_direct(self, chemin: str) -> tuple[bytes, str] | None:
        """Scripts, citations et page archivee nue de la variante ; None si elle est fermee ou l'adresse inconnue."""
        nom = chemin.removeprefix(DIRECT)
        if self.archive is None:
            return None
        if nom in FICHIERS_DIRECT:
            return (DOSSIER_DIRECT / nom).read_bytes(), FICHIERS_DIRECT[nom]
        genre, _, cle = nom.partition("/")
        with self.verrou:
            if genre == "citations" and cle.removesuffix(".json") in self.documents and cle.endswith(".json") and self.corpus:
                joint = self.citations(cle.removesuffix(".json"))
                return json.dumps(joint, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), "application/json; charset=utf-8"
            fichier = self.fichiers.get(f"{RACINE}instantane/{cle}") if genre == "instantane" else None
        return (REPERE.sub(r"\1", fichier[0].read_text(encoding="utf-8")).encode("utf-8"), fichier[1]) if fichier else None

    def original(self, chemin: str) -> tuple[Path, str] | None:
        """PDF archive d'un document de la liste et son empreinte. Relu en entier une fois : ses octets doivent etre ceux de l'archive."""
        cle = chemin.removeprefix(f"{DIRECT}original/")
        d = self.documents.get(cle) if self.archive and chemin.startswith(f"{DIRECT}original/") else None
        if not d or d["format"] != "pdf" or not re.fullmatch(r"[0-9a-f]{64}", d["contenu"]):
            return None
        fichier = self.archive / "corpus_programmes/documents" / f"{d['contenu']}.bin"
        if not fichier.is_file():
            return None
        etat = (fichier.stat().st_mtime_ns, fichier.stat().st_size)
        if self.verifies.get(cle) != etat:
            if hashlib.sha256(fichier.read_bytes()).hexdigest() != d["contenu"]:
                return None
            self.verifies[cle] = etat
        return fichier, d["contenu"]

    def document(self, cle: str) -> dict[str, Any]:
        d, lignes = self.documents[cle], []
        for p in d["propositions"]:
            ligne = self.corpus.tous.get(p["id"])
            if ligne is None:
                continue   # plus publiee : ni contour, ni mention
            actuelle = empreinte_citation(ligne) == p["e"]
            r = self.corpus.porteuse(p["id"])
            lignes.append({**ligne_publique(ligne), "f": p["f"] if actuelle else [], **({"x": p["x"]} if p.get("x") and actuelle else {}), **({"lu": p["lu"]} if p.get("lu") else {}),
                           **({} if actuelle else {"perimee": 1}),
                           **({"ref": ligne_publique(r)} if r and r["id"] != p["id"] else {})})
        return {**{k: d.get(k) for k in ("cle", "c", "titre", "url", "date", "format", "collecte", "remplace", "rendu", "pages", "document_id")},
                **({"ancienne": 1, "suivante": d["suivante"]} if d.get("suivante") else {}),
                "version": d["contenu"][:12], "contenu": d["contenu"], "propositions": lignes}

    def fiches_sujets(self, ids: set[str]) -> dict[str, Any]:
        return {s: {"label": x["label"], "t": x["t"], **({"q": x["q"]} if x.get("q") else {}), **({"page": 1} if s in self.corpus.sous else {})}
                for s, x in ((s, self.sous.get(s)) for s in sorted(ids)) if x}

    def repondre(self, chemin: str) -> tuple[bytes, str] | None:
        """Donnees, image ou instantane pour une adresse exacte de la liste ; None pour toute autre."""
        with self.verrou:
            if chemin in self.fichiers:
                fichier, mime = self.fichiers[chemin]
                return fichier.read_bytes(), mime
            m = re.fullmatch(re.escape(RACINE) + r"donnees/([a-z0-9-]+)\.json", chemin)
            if not m or self.corpus is None or not (m[1] == "index" or m[1] in self.documents):
                return None
            if m[1] not in self.joints:
                joint = self.index() if m[1] == "index" else self.document(m[1])
                self.joints[m[1]] = json.dumps(joint, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            return self.joints[m[1]], "application/json; charset=utf-8"

    # --- Pages

    def cle_page(self, chemin: str) -> str | None:
        m = re.fullmatch(re.escape(RACINE) + r"([a-z0-9-]+)", chemin)
        return m[1] if m and m[1] in self.documents else None

    def page(self, chemin: str, direct: bool = False) -> str | None:
        if chemin == RACINE:
            return page_liste(self)
        cle = self.cle_page(chemin)
        return page_document(self, cle, direct and self.archive is not None) if cle else None


def entetes(chemin: str, csp_site: str, cadres: str = "") -> dict[str, str]:
    """En-tetes communs a la rubrique : ni indexee, ni archivee, ni reprise par un autre site. `cadres` : relais que la page peut montrer."""
    h = {"X-Robots-Tag": "noindex, noarchive", "Cross-Origin-Resource-Policy": "same-origin"}
    if chemin.endswith("/pdf.worker.min.mjs"):
        h["Content-Security-Policy"] = CSP_LECTEUR
    elif chemin.startswith((f"{RACINE}instantane/", f"{DIRECT}instantane/")):
        h["Content-Security-Policy"] = CSP_INSTANTANE
    elif "." not in chemin.rsplit("/", 1)[-1]:
        h["Content-Security-Policy"] = csp_site + CSP_PAGE + cadres
    return h


def hote_local(hote: str | None) -> bool:
    """Un autre site qui ferait pointer son nom vers cette machine n'obtient rien."""
    return re.sub(r":\d+$", "", (hote or "").strip().lower()) in HOTES


def cadres_reels(hote: str | None, ports: dict[str, int]) -> str:
    """Relais de cette machine, sous le nom par lequel la page a ete demandee (deja verifie par hote_local)."""
    nom = re.sub(r":\d+$", "", (hote or "").strip().lower())
    return "".join(f" http://{nom}:{p}" for p in sorted(set(ports.values())))


def compresser(contenu: bytes, mime: str) -> bytes | None:
    return None if mime.startswith("image/") else gzip.compress(contenu, 6, mtime=0)


def format_mots(d: dict[str, Any]) -> str:
    return f"PDF, {len(d['pages'])} page{'s' if len(d['pages']) > 1 else ''}" if d["format"] == "pdf" else "page web"


def _gabarit(titre: str, barre: str, corps: str, dessins: dict[str, str] | None = None, direct: bool = False) -> str:
    """`dessins` (pictos des themes) : la page d'un document, dans l'habillage de la carte ; sinon, celui des pages fixes."""
    scripts, feuilles, symboles = "", '<link rel="stylesheet" href="/web/constellation/polices.css">\n', ""
    if dessins is None:
        style = PC.STYLE
    else:
        style = PC.COULEURS + PC.BANDEAU
        scripts = "".join(f'<script src="/web/constellation/{s}" defer></script>\n' for s in SCRIPTS)
        if direct:   # apres programme_formes.js, dont contours.js reprend les lignes ; avant programme.js, qui les trouve s'ils sont la
            avant, page = f'<script src="/web/constellation/{SCRIPTS[-1]}"', "".join(f'<script src="{DIRECT}{s}" defer></script>\n' for s in SCRIPTS_DIRECT)
            scripts = scripts.replace(avant, page + avant)
        feuilles = "".join(f'<link rel="stylesheet" href="/web/constellation/{f}">\n' for f in FEUILLES)
        symboles = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">'
                    + "".join(f'<symbol id="pi-{PC.e(t)}" viewBox="0 0 24 24">{d}</symbol>' for t, d in dessins.items()) + "</svg>")
    return f"""<!doctype html>
<html lang="fr"{' data-habillage="encre-papier"' if dessins is not None else ""}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, noarchive">
<title>{PC.e(titre)}</title>
{PC.THEME_TETE}
<style>{style}</style>
{feuilles}<link rel="stylesheet" href="/web/constellation/programme.css">
{"".join(f'<link rel="stylesheet" href="{DIRECT}{f}">' + chr(10) for f in FEUILLES_DIRECT) if direct else ""}{scripts}</head>
<body{' class="pg-corps"' if dessins is not None else ""}>
{symboles}{PC.bandeau(PC.RACINE)}
{f'<div class="haut"><nav class="cadre" aria-label="Fil d’Ariane">{barre}</nav></div>' if barre else ""}
{corps}
</body>
</html>
"""


def page_liste(pg: Programmes) -> str:
    corpus, par = pg.corpus, {}
    for cle, d in pg.documents.items():
        par.setdefault(d["c"], []).append((cle, d))
    lignes = ""
    for cid in (c for c in corpus.candidats if c in par):
        c = corpus.candidats[cid]
        liens = [f'<li><a href="{RACINE}{PC.e(cle)}">{PC.e(d["titre"])}</a><span class="muted">{format_mots(d)}'
                 f'{", " + PC.e(PC.date_fr(d["date"])) if PC.date_fr(d["date"]) else ""}{", version du " + PC.e(PC.date_fr((d["collecte"] or "")[:10])) if d.get("suivante") else ""}'
                 f' · {PC.pluriel(len(d["propositions"]))}</span></li>'
                 for cle, d in sorted(par[cid], key=lambda x: (bool(x[1].get("suivante")), -len(x[1]["propositions"])))]
        n, reste = len(liens), liens[PREMIERS:] if len(liens) > PREMIERS + 2 else []
        liens = liens[:n - len(reste)]
        suite = f'<details><summary>Voir les {len(reste)} autres documents</summary><ul class="docs">{"".join(reste)}</ul></details>' if reste else ""
        lignes += (f'<section {PC.teinte(c)} id="{PC.e(cid)}"><h2>{PC.etoile()}{PC.e(c["name"])} <span class="muted">{n} document{"s" if n > 1 else ""}</span></h2>'
                   f'<ul class="docs">{"".join(liens)}</ul>{suite}</section>')
    corps = ('<main><div class="tete"><h1>Lire les programmes, propositions en contour</h1><p>Le document de campagne, tel qu’il a été '
             'archivé, avec la place exacte de chaque proposition relevée par l’Atlas. Chaque page se met en regard d’une autre.</p>'
             f'<p class="muted">Aperçu local : {len(pg.documents)} document{"s" if len(pg.documents) > 1 else ""}, {len(par)} candidat{"s" if len(par) > 1 else ""}. Ces textes appartiennent à leurs auteurs.</p></div>'
             + (lignes or "<p>Aucun document généré sur cette machine.</p>") + "</main>")
    return _gabarit("Lire les programmes · Atlas des programmes 2027", PC.fil(("/", "Constellation"), (PC.RACINE, "Candidats"), (None, "Lire les programmes")), corps)


def page_document(pg: Programmes, cle: str, direct: bool = False) -> str:
    """L'ossature et, pour qui n'a pas de script, la liste des propositions du document avec leur citation."""
    d, corpus = pg.documents[cle], pg.corpus
    c = corpus.candidats.get(d["c"]) or {"name": d["c"]}
    lignes = ""
    for p in d["propositions"]:
        ligne = corpus.tous.get(p["id"])
        if ligne and p["f"]:
            page = f'<span class="muted">p. {p["f"][0]["p"]}</span>' if d["format"] == "pdf" else ""
            lignes += (f'<li id="{PC.e(p["id"])}"><b>{PC.e(ligne.get("title"))}</b> {page}' + "".join(f'<blockquote>{PC.e(f["q"])}</blockquote>' for f in p["f"]) + "</li>")
    nom = f'<span {PC.teinte(c)}>{PC.etoile()}{PC.e(c["name"])}</span>'
    fil = PC.fil(("/", "Constellation"), (PC.RACINE, "Candidats"), (f"{PC.RACINE}{PC.e(d['c'])}", nom), (None, "Programme"))
    corps = (f'<main class="pg" id="programme" data-cle="{PC.e(cle)}"><nav class="pg-fil" aria-label="Fil d’Ariane">{fil}</nav>'
             f'<div class="pg-repli"><h1>{PC.e(d["titre"])}</h1><p class="muted">{PC.e(c["name"])} · {format_mots(d)}. {PC.lien(d["url"], "Document d’origine")}. '
             f'Avec JavaScript, cette page montre le document et la place de chaque proposition.</p><ul class="passages">{lignes}</ul></div></main>')
    return _gabarit(f"{d['titre']} · {c['name']}", "", corps, corpus.pictos, direct)
