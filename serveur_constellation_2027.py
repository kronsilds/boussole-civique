"""Serveur de la constellation : publie seulement la page et l'export ; recoit les sources et erreurs signalees par le public.

  python .\\serveur_constellation_2027.py                         # http://127.0.0.1:8000/
  python .\\serveur_constellation_2027.py --reseau                # aussi depuis le telephone (meme reseau)
  python .\\serveur_constellation_2027.py --sans-contributions    # lecture seule stricte
  python3 serveur_constellation_2027.py --proxy                  # en ligne, derriere le proxy HTTPS local (docs/mise_en_ligne_2027.md)

Remplace « python -m http.server », qui publiait tout le dossier (.env, journaux, base, caches). En lecture : la page
web/constellation_2027.html et donnees/donnees_interface_2027.json ; toute autre adresse repond 404.
Seules ecritures (fermees par --sans-contributions) :
- POST /api/contribution (page « Contribuer ») ajoute un lien a donnees/contributions_2027.json, a valider dans l'onglet
  Sources du tableau de bord ; aucun lien propose n'est ouvert par le serveur ;
- POST /api/signalement (fiche d'une proposition) ajoute une erreur signalee a donnees/signalements_2027.json, a traiter
  dans l'onglet Signalements du tableau de bord ;
- POST /api/recherche (recherche par le sens, fermee par --sans-recherche ou sans cle dans .env.recherche) n'ecrit que le
  cout du mois ; le texte cherche part chez OpenRouter et n'est ni journalise ni enregistre.
En lecture aussi : les pages fixes /candidats/... construites depuis l'export (pages_candidats_2027.py).
- POST /api/relecture (page /relecture, seconde lecture humaine) enregistre les reponses d'un volontaire, reconnu au lien
  personnel qu'il a recu, dans donnees/relectures/ ; GET rend ses fiches et ses reponses (relecture_site_2027.py).
- /programme/... (lire un document de campagne avec ses propositions) est ferme sauf avec --programmes, et seulement pour cette
  machine : ces documents ne sont pas a nous (programmes_site_2027.py, docs/notes/programme_augmente_2027.md).
- POST /api/mesure (mesure d'audience, fermee sauf avec --mesure) ajoute des compteurs d'une liste fermee a des totaux par
  jour, sans rien garder de l'envoi (mesure_2027.py, docs/notes/mesure_audience_2027.md).
Aucune donnee personnelle gardee (l'adresse IP ne sert qu'a limiter le debit, en memoire).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import ipaddress
import json
import logging
import re
import signal
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import contributions_2027 as CT
import mesure_2027 as MS
import pages_candidats_2027 as PC
import programmes_site_2027 as PG
import recherche_semantique_2027 as RC
import relecture_site_2027 as RS

PAGE = "/web/constellation_2027.html"
RELECTURE = "/relecture"
EXPORT = "donnees/donnees_interface_2027.json"
# Feuilles et scripts de la page (web/constellation/), liste explicite : seuls ceux-ci sont publies. L'ordre des scripts est
# celui de la page.
ANNEXES = tuple(f"web/constellation/{n}" for n in (
    "polices.css", "style.css", "visite.css", "affichages.css", "tableaux.css", "etat.js", "donnees.js", "commandes.js", "adresse-vue.js",
    "rendu.js", "scene.js", "etiquettes.js", "camera.js", "infobulle.js", "fiche.js", "tableaux.js", "choix.js", "sujets.js", "reponses.js",
    "rangees.js", "rangees_sujets.js", "voisinage.js", "affichage.js", "survol.js", "sens.js", "accueil.js", "visite.js", "aide.js", "pages.js",
    "programme_liens.js", "mesure.js", "demarrage.js"))
ANNEXES_PAGES = ("web/constellation/pages_recherche.css", "web/constellation/pages_recherche.js",  # pages /candidats/
                 "web/constellation/pages_sujet.js",  # pages des sujets precis
                 "web/constellation/programme.css", "web/constellation/programme_formes.js", "web/constellation/programme_miroir.js", "web/constellation/programme.js")  # /programme/
# Donnees de l'extension de navigateur (extension_2027.py donnees) : deux fichiers prepares sur le PC, absents par defaut. Ils sont lus par une
# extension, donc depuis une autre origine : tout le monde peut les lire, sans cookie ni identifiant.
DONNEES_EXTENSION, DOSSIER_EXTENSION = "/extension/donnees/", "donnees/extension"
TYPES_ANNEXES = {".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8"}
RESSOURCES_PRESSE = {
    "atlas-2027.csv": "text/csv; charset=utf-8",
    "atlas-2027.json": "application/json; charset=utf-8",
    "LISEZ-MOI.txt": "text/plain; charset=utf-8",
    "manifest.json": "application/json; charset=utf-8",
    **{f"{nom}{suite}": mime for nom in ("constellation", "sujet", "rangees", "rapprochements")
       for suite, mime in ((".png", "image/png"), ("-apercu.webp", "image/webp"))},  # image HD et version legere de la page
    "partage.jpg": "image/jpeg", "atlas-attente.jpg": "image/jpeg", "atlas.mp4": "video/mp4",
}
FICHIERS = {  # adresse publiee -> (chemin relatif a la racine, type)
    "/presse": ("diffusion-atlas/presse.html", "text/html; charset=utf-8"),
    **{f"/presse/{nom}": (f"diffusion-atlas/presse/{nom}", mime) for nom, mime in RESSOURCES_PRESSE.items()},
    PAGE: ("web/constellation_2027.html", "text/html; charset=utf-8"),
    "/donnees/donnees_interface_2027.json": (EXPORT, "application/json; charset=utf-8"),
    "/web/partage_2027.png": ("web/partage_2027.png", "image/png"),  # apercu des partages (Open Graph)
    RELECTURE: (RS.PAGE_SITE, "text/html; charset=utf-8"),  # 404 tant que « relecture_site_2027.py preparer » n'a pas ete lance
    "/robots.txt": ("web/robots.txt", "text/plain; charset=utf-8"),  # ecrits par le paquet (domaine de l'adresse canonique)
    "/sitemap.xml": ("web/sitemap.xml", "application/xml; charset=utf-8"),
    **{f"/{f}": (f, TYPES_ANNEXES[Path(f).suffix]) for f in ANNEXES + ANNEXES_PAGES},
}
CONTRIBUTIONS = "donnees/contributions_2027.json"
SIGNALEMENTS = "donnees/signalements_2027.json"
SOURCES = "donnees/sources_2027.json"
TAILLE_MAX = 8 * 1024
DEBIT = {"source": ((600, 5), (86400, 20)),          # (fenetre en secondes, depots au plus) par adresse
         "signalement": ((600, 10), (86400, 40)),
         "recherche": ((60, 12), (86400, 200)),
         "mesure": ((60, 60), (3600, 600))}   # adresse oubliee une heure apres son dernier envoi (voir _debit)
DELAI = 30           # secondes sans activite avant de couper une connexion
BLOC = 64 * 1024     # envoi par blocs : le delai s'applique a chaque bloc, un visiteur lent n'est pas coupe
CSP = ("default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src data:; "
       "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
CSP_PRESSE = CSP + "; media-src 'self'"  # seule page qui montre une video


def adresse_client(pair: str, transmise: str | None, proxy: bool) -> str:
    """Adresse qui sert a limiter le debit. L'en-tete X-Forwarded-For n'est cru que derriere le proxy local, et seule sa
    derniere valeur (ajoutee par ce proxy) compte ; une adresse IPv6 est ramenee a son reseau /64."""
    texte = pair
    try:
        if proxy and transmise and ipaddress.ip_address(pair).is_loopback:
            texte = transmise.rsplit(",", 1)[-1].strip()
        ip = ipaddress.ip_address(texte)
    except ValueError:
        return pair
    if ip.version == 6 and ip.ipv4_mapped is None:
        return str(ipaddress.ip_network((ip, 64), strict=False))
    return str(ip.ipv4_mapped or ip) if ip.version == 6 else str(ip)


# Recherche sur les pages /candidats/... : ajoutee a la page seulement quand le serveur sait repondre.
AJOUT_RECHERCHE = ('<link rel="stylesheet" href="/web/constellation/pages_recherche.css">'
                   '<script src="/web/constellation/pages_recherche.js" defer></script>\n</body>')
PAR_PAGE_CANDIDAT, PAR_CANDIDAT_LISTE = 40, 3  # fiches montrees : sur un candidat, puis par candidat sur la liste
# Mesure d'audience sur les pages /candidats/... (la constellation charge deja mesure.js, inerte sans la balise meta).
AJOUT_MESURE = '<script src="/web/constellation/mesure.js" defer></script>\n</body>'


def resultats_html(corpus: PC.Corpus, trouve: dict, candidat: str) -> dict:
    """Resultats de la recherche mis en forme comme les pages (meme fiche, deja echappee) : ceux d'un candidat, ou ceux de
    tous les candidats en lice, groupes, le plus proche d'abord."""
    # une reprise ou une fiche incluse rend la fiche qui la porte, une seule fois, a la place du meilleur score
    portees = [corpus.porteuse(u) for u, _ in trouve["resultats"]]
    props = list({p["id"]: p for p in portees if p and p["id"] in corpus.par_id}.values())

    def fiche(p: dict) -> str:
        return (f'<p class="theme">{PC.e(corpus.themes.get(p["t"]))}</p>'
                + PC.fiche(corpus, p).replace("<article id=", "<article data-uid=", 1))  # la page porte deja ces id

    if candidat:
        montrees = props[:PAR_PAGE_CANDIDAT]
        corps = "".join(map(fiche, montrees))
        if trouve["faible"] or trouve.get("exacts"):
            message = f"{PC.pluriel(len(props))} trouvée{'s' if len(props) > 1 else ''}"
            if len(props) > len(montrees):
                message += f" · {len(montrees)} affichées"
        elif len(props) > len(montrees):
            message = f"Les {len(montrees)} propositions les plus proches du sujet sur {len(props)}"
        else:
            message = f"{PC.pluriel(len(montrees))} proche{'s' if len(montrees) > 1 else ''} du sujet"
    else:
        groupes: dict[str, list[dict]] = {}
        for p in props:
            if p["c"] in corpus.candidats and corpus.candidats[p["c"]].get("status") != "retire":
                groupes.setdefault(p["c"], []).append(p)
        corps = "".join(
            f'<section {PC.teinte(corpus.candidats[c])}><h2>{PC.etoile()}<a href="{PC.RACINE}{PC.e(c)}">'
            f'{PC.e(corpus.candidats[c]["name"])}</a></h2>{"".join(map(fiche, liste[:PAR_CANDIDAT_LISTE]))}</section>'
            for c, liste in groupes.items())
        message = f"Résultats pour {PC.pluriel(len(groupes), 'candidat')} · {PAR_CANDIDAT_LISTE} propositions au plus par candidat"
    if not corps:
        message = "Aucune proposition assez proche de ce sujet."
    elif trouve["faible"] and len(props) > trouve.get("exacts", 0):
        message += " · Le lien avec votre recherche peut être indirect."
    return {"html": corps, "message": message}


def tranche(valeur: str | None, taille: int) -> tuple[int, int] | None:
    """Intervalle demande par l'en-tete Range (debut, fin exclue), None s'il faut tout envoyer. Une seule tranche : c'est ce que
    demandent les lecteurs video (Safari n'en lit aucune sans cela). ValueError si elle est hors du fichier."""
    m = re.fullmatch(r"bytes=(\d{0,15})-(\d{0,15})", (valeur or "").strip())
    if not m or not any(m.groups()):
        return None
    if not m[1]:  # les n derniers octets
        debut, fin = max(0, taille - int(m[2])), taille
    else:
        debut, fin = int(m[1]), min(int(m[2]) + 1, taille) if m[2] else taille
        if m[2] and int(m[2]) < debut:
            return None  # ecriture invalide : ignoree, comme le veut la norme
    if debut >= fin:
        raise ValueError
    return debut, fin


def accepte_gzip(valeur: str | None) -> bool:
    for partie in (valeur or "").lower().split(","):
        nom, _, params = partie.partition(";")
        if nom.strip() == "gzip":
            return not re.fullmatch(r"\s*q=0(\.0*)?\s*", params)
    return False


class Publication:
    """Fichiers publies gardes en memoire, bruts et compresses, relus seulement quand ils changent sur le disque."""

    def __init__(self, racine: Path):
        self.racine = racine
        self.verrou = threading.Lock()
        self.fichiers: dict[str, dict] = {}
        self.pages: dict[str, dict] = {}
        self.pages_cle: tuple | None = None
        self.corpus: PC.Corpus | None = None
        self.export_depots: dict | None = None
        self.moteur: RC.EnLigne | None = None
        self.mesure: MS.Reglage | None = None
        self.programmes: PG.Programmes | None = None
        self.dossier_extension, self.extension = racine / DOSSIER_EXTENSION, {}

    def lire(self, chemin: str) -> dict | None:
        fichier = self.racine / FICHIERS[chemin][0]
        if not fichier.is_file():
            return None
        if chemin == PAGE and (self.racine / EXPORT).is_file():
            return self.page_candidat(PAGE)
        etat = fichier.stat()
        cle = (etat.st_mtime_ns, etat.st_size)
        with self.verrou:
            entree = self.fichiers.get(chemin)
            if not entree or entree["cle"] != cle:
                brut = fichier.read_bytes()
                etag = hashlib.sha256(brut).hexdigest()[:24]
                entree = {"cle": cle, "brut": brut, "etag": etag}
                if not FICHIERS[chemin][1].startswith(("image/", "video/")):
                    entree["gzip"] = gzip.compress(brut, 6, mtime=0)
                self.fichiers[chemin] = entree
            return entree

    def page_candidat(self, chemin: str) -> dict | None:
        """Page fixe d'un candidat (ou liste, ou theme), construite en memoire a chaque nouvel export. Le chemin demande ne
        sert que de cle : aucun fichier n'est ouvert d'apres lui."""
        export, page = self.racine / EXPORT, self.racine / PAGE.lstrip("/")
        if not export.is_file():
            return None
        cherche = self.moteur is not None and self.moteur.disponible()
        if self.programmes:
            self.programmes.actualiser(None)
        modele = page.stat() if page.is_file() else None
        cle = (export.stat().st_mtime_ns, export.stat().st_size, cherche,
               (modele.st_mtime_ns, modele.st_size) if modele else None, self.programmes and self.programmes.cle_index)
        with self.verrou:
            if self.pages_cle != cle:
                source = page.read_text(encoding="utf-8") if page.is_file() else ""
                adresse = PC.adresse_canonique(source)
                data = CT.lire_json(export, {}) or {}
                dessins = PC.pictos(source)
                self.corpus = PC.Corpus(data, dessins)
                if self.programmes:   # avant les pages : elles renvoient aux documents ou la proposition est situee
                    self.programmes.actualiser(self.corpus, data)
                    self.corpus.programmes = self.programmes.places
                    self.corpus.lisibles = {PG.sans_ancre(d["url"]): c for c, d in self.programmes.documents.items()}
                accueil = MS.notice(PC.accueil(source, self.corpus, data, adresse), self.mesure is not None)
                balise = self.balise_mesure(adresse)

                def finir(t: str) -> str:
                    t = t.replace("</body>", AJOUT_RECHERCHE, 1) if cherche else t
                    return MS.ajouter_meta(t, balise).replace("</body>", AJOUT_MESURE, 1) if balise else t

                self.pages = {c: {"brut": finir(t).encode("utf-8")} for c, t in PC.pages(data, adresse, dessins, self.corpus).items()}
                self.pages[PC.CONFIDENTIALITE] = {"brut": PC.page_confidentialite(adresse).encode("utf-8")}   # sans recherche ni mesure d'audience
                self.pages[PAGE] = {"brut": (MS.ajouter_meta(accueil, balise) if balise else accueil).encode("utf-8")}
                # Partager les lignes déjà décodées avec les deux formulaires. Relire le gros JSON au
                # premier POST crée un second corpus en mémoire en plus des pages et de la recherche.
                self.export_depots = {k: data.get(k) for k in ("candidates", "sources", "proposals")}
                self.pages_cle = cle
            entree = self.pages.get(chemin)
            if entree and "etag" not in entree:  # compresse a la premiere visite
                entree.update(gzip=gzip.compress(entree["brut"], 6, mtime=0),
                              etag=hashlib.sha256(entree["brut"]).hexdigest()[:24])
            return entree

    def programme(self, chemin: str, direct: bool = False) -> tuple[bytes, str] | None:
        """Une page, une donnee ou une image de la rubrique /programme/ ; None si elle est fermee ou l'adresse inconnue."""
        if self.programmes is None:
            return None
        self.page_candidat(PC.RACINE)   # export et index a jour
        if self.corpus is None:
            return None
        if chemin.startswith(PG.DIRECT):
            return self.programmes.repondre_direct(chemin)
        page = self.programmes.page(chemin, direct)
        return (page.encode("utf-8"), "text/html; charset=utf-8") if page else self.programmes.repondre(chemin)

    def donnees_extension(self, chemin: str) -> tuple[bytes, str, str] | None:
        """Le manifeste ou le lot : seulement s'ils vont ensemble et s'ils viennent de l'export que l'Atlas montre en ce moment."""
        m = re.fullmatch(re.escape(DONNEES_EXTENSION) + r"(\d{1,2})/(manifeste\.json|lot\.json\.gz)", chemin)
        atlas = self.lire("/" + EXPORT) if m else None
        if not atlas:
            return None
        dossier = self.dossier_extension / m[1]
        try:
            cle = (atlas["etag"], *((f.stat().st_mtime_ns, f.stat().st_size) for f in (dossier / "manifeste.json", dossier / "lot.json.gz")))
            with self.verrou:
                if self.extension.get(m[1], (None,))[0] != cle:
                    brut, lot = (dossier / "manifeste.json").read_bytes(), (dossier / "lot.json.gz").read_bytes()
                    dit = json.loads(brut)
                    bon = dit["sha256"] == hashlib.sha256(lot).hexdigest() and dit["instantane"] == hashlib.sha256(atlas["brut"]).hexdigest()
                    self.extension[m[1]] = (cle, {"manifeste.json": (brut, "application/json; charset=utf-8", hashlib.sha256(brut).hexdigest()[:24]),
                                                  "lot.json.gz": (lot, "application/gzip", dit["sha256"][:24])} if bon else {})
                return self.extension[m[1]][1].get(m[2])
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def balise_mesure(self, adresse: str | None) -> str:
        """Balise qui active mesure.js, ou rien si la mesure est fermee. Hote accepte : celui de l'adresse canonique."""
        if self.mesure is None:
            return ""
        hotes = [*self.mesure.hotes, *([urlparse(adresse).hostname] if adresse and urlparse(adresse).hostname else [])]
        return MS.meta(hotes, self.mesure.automates)

    def prechauffer(self) -> None:
        for chemin in FICHIERS:
            self.lire(chemin)
        self.page_candidat(PC.RACINE)


class DebitDepasse(Exception):
    pass


class Contributions:
    """Validation et enregistrement des liens proposes et des erreurs signalees ; candidats, liens connus et
    propositions publiees lus dans l'export et les ajouts (relus seulement quand ces fichiers changent)."""

    def __init__(self, racine: Path, publication: Publication | None = None):
        self.racine = racine
        self.publication = publication
        self.verrou = threading.Lock()
        self.depots: dict[tuple[str, str], deque[float]] = {}
        self.nettoye = time.monotonic()
        self._cache: tuple[tuple, set[str], set[str], dict[str, dict]] | None = None

    def _connus(self) -> tuple[set[str], set[str], dict[str, dict]]:
        export, sources = self.racine / EXPORT, self.racine / SOURCES
        def signature(f: Path):
            try:
                st = f.stat()
            except FileNotFoundError:
                return None
            return st.st_mtime_ns, st.st_size

        cle = signature(export), signature(sources)
        if not self._cache or self._cache[0] != cle:
            data = None
            if self.publication:
                with self.publication.verrou:
                    if self.publication.pages_cle and self.publication.pages_cle[:2] == cle[0]:
                        data = self.publication.export_depots
            if data is None:  # serveur sans préchauffage ou export remplacé depuis la dernière visite
                data = CT.lire_json(export, {}) or {}
            ajouts = (CT.lire_json(sources, {}) or {}).get("ajouts") or []
            liens = {CT.normaliser_url(u) for u in [*(s.get("url") for s in data.get("sources") or []),
                                                    *(a.get("url") for a in ajouts)] if u}
            props = {r["id"]: {k: r.get(k) for k in ("title", "c", "maj", "v")} for r in data.get("proposals") or []}
            self._cache = (cle, {c["id"] for c in data.get("candidates") or []}, liens, props)
        return self._cache[1], self._cache[2], self._cache[3]

    def limiter_recherche(self, adresse: str) -> None:
        self.limiter("recherche", adresse)

    def limiter(self, genre: str, adresse: str) -> None:
        with self.verrou:
            self._debit(genre, adresse).append(time.monotonic())

    def _debit(self, genre: str, adresse: str) -> deque[float]:
        maintenant, regles = time.monotonic(), DEBIT[genre]
        file = self.depots.setdefault((genre, adresse), deque())
        while file and maintenant - file[0] > regles[-1][0]:
            file.popleft()
        for fenetre, maxi in regles:
            if sum(maintenant - t <= fenetre for t in file) >= maxi:
                raise DebitDepasse("Trop d'envois depuis cette connexion : réessayez plus tard.")
        if len(self.depots) > 10000:  # memoire bornee : on oublie les adresses inactives
            for a in [a for a, f in self.depots.items() if not f or maintenant - f[-1] > 86400]:
                del self.depots[a]
        if maintenant - self.nettoye > 600:  # toutes les 10 min : une adresse est oubliee apres la plus longue fenetre de son genre
            self.nettoye = maintenant
            for g, a in [k for k, f in self.depots.items() if k != (genre, adresse) and (not f or maintenant - f[-1] > DEBIT[k[0]][-1][0])]:
                del self.depots[(g, a)]
        return file

    def deposer(self, corps: dict, adresse: str) -> dict:
        with self.verrou:
            if corps.get("site_web"):  # champ piege, invisible pour un humain : robot, rien n'est enregistre
                return {"ok": True}
            file = self._debit("source", adresse)
            candidats, connus, _ = self._connus()
            entree = CT.valider(corps, candidats)
            e = CT.deposer(self.racine / CONTRIBUTIONS, entree, connus)
            file.append(time.monotonic())
            return {"ok": True, "id": e["id"]}

    def signaler(self, corps: dict, adresse: str) -> dict:
        with self.verrou:
            if corps.get("site_web"):
                return {"ok": True}
            file = self._debit("signalement", adresse)
            entree = CT.valider_signalement(corps, self._connus()[2])
            e = CT.deposer_signalement(self.racine / SIGNALEMENTS, entree)
            file.append(time.monotonic())
            return {"ok": True, "id": e["id"]}


def fabriquer_handler(racine: Path, contributions: bool = True, proxy: bool = False, recherche: RC.EnLigne | bool = True,
                      mesure: MS.Reglage | None = None, programmes: bool = False, archive: Path | None = None):
    moteur = RC.EnLigne(racine) if recherche is True else recherche or None
    debits = Contributions(racine)  # limite de debit de la recherche, meme quand les contributions sont fermees
    publication = Publication(racine)
    publication.moteur = moteur
    publication.mesure = mesure
    publication.programmes = PG.Programmes(racine, archive) if programmes else None
    compteur = MS.Compteur(racine, mesure.intervalle) if mesure else None
    if compteur:
        compteur.demarrer()
    depot = Contributions(racine, publication) if contributions else None
    relectures = RS.Relectures(racine) if contributions else None

    class Handler(BaseHTTPRequestHandler):
        timeout = DELAI

        def version_string(self):  # ne dit pas la version de Python
            return "Boussole"

        def log_message(self, fmt, *args):  # journal discret : aucune adresse IP n'est ecrite
            pass

        def _envoyer(self, status: int, data: bytes, type_: str, corps: bool = True, entetes: dict | None = None) -> None:
            try:
                self.send_response(status)
                self.send_header("Content-Type", type_)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-cache" if status in (200, 206, 304) else "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                for nom, valeur in (entetes or {}).items():
                    self.send_header(nom, valeur)
                self.end_headers()
                if corps:
                    vue = memoryview(data)
                    for debut in range(0, len(vue), BLOC):
                        self.wfile.write(vue[debut:debut + BLOC])
            except (ConnectionError, TimeoutError):  # visiteur parti ou bloque
                self.close_connection = True

        def _json(self, data: dict, status: int = 200) -> None:
            self._envoyer(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _servir(self, corps: bool) -> None:
            chemin = urlparse(self.path).path
            if chemin == "/index.html":
                self.send_response(301)
                self.send_header("Location", "/")
                self.send_header("Content-Length", "0")
                return self.end_headers()
            if chemin == "/":  # la page a la racine : c'est son adresse canonique, celle que les moteurs indexent
                chemin = PAGE
            if chemin == "/api/contributions" and corps:
                return self._json({"ouvertes": depot is not None, "types": list(CT.TYPES_SOURCE),
                                   "signalements": depot is not None,
                                   "recherche": moteur is not None and moteur.disponible(),
                                   **({"programmes": True} if publication.programmes else {})})
            if chemin.startswith(PG.RACINE) or chemin == PG.RACINE.rstrip("/"):
                return self._programme(chemin, corps)
            if chemin == "/api/relecture" and corps:
                return self._relecture(None)
            if chemin in (PC.RACINE.rstrip("/"), PC.THEMES.rstrip("/"), "/presse/"):
                self.send_response(301)
                self.send_header("Location", "/presse" if chemin == "/presse/" else chemin + "/")
                self.send_header("Content-Length", "0")
                return self.end_headers()
            if chemin.startswith(DONNEES_EXTENSION):
                fichier = publication.donnees_extension(chemin)
                entetes = {"Access-Control-Allow-Origin": "*", "X-Robots-Tag": "noindex", **({"ETag": f'"{fichier[2]}"'} if fichier else {})}
                if fichier and self.headers.get("If-None-Match", "").removeprefix("W/") == entetes["ETag"]:
                    self.send_response(304)
                    for nom, valeur in {**entetes, "Cache-Control": "no-cache"}.items():
                        self.send_header(nom, valeur)
                    return self.end_headers()
                return self._envoyer(200, *fichier[:2], corps, entetes) if fichier else self._envoyer(404, b"Introuvable.", "text/plain; charset=utf-8", corps, entetes)
            candidat = PC.est_page(chemin)
            entree = publication.page_candidat(chemin) if candidat else publication.lire(chemin) if chemin in FICHIERS else None
            vers = publication.corpus.redirection(chemin) if candidat and entree is None and publication.corpus else None
            if vers:   # 302 : le candidat peut reprendre une proposition sur ce theme
                self.send_response(302)
                self.send_header("Location", vers)
                self.send_header("Content-Length", "0")
                return self.end_headers()
            if entree is None:
                return self._envoyer(404, "Introuvable.".encode("utf-8"), "text/plain; charset=utf-8", corps)
            type_ = "text/html; charset=utf-8" if candidat else FICHIERS[chemin][1]
            compresse = "gzip" in entree and accepte_gzip(self.headers.get("Accept-Encoding"))
            etag = f'"{entree["etag"]}{"-gz" if compresse else ""}"'
            entetes = {"ETag": etag, "Vary": "Accept-Encoding"}
            video = type_.startswith("video/")
            if chemin.startswith("/presse/") and not type_.startswith("image/"):
                if not video:  # la video se lit dans la page ; ses liens de telechargement portent l'attribut download
                    entetes["Content-Disposition"] = f'attachment; filename="{chemin.rsplit("/", 1)[1]}"'
                entetes["X-Robots-Tag"] = "noindex"
            if video:
                entetes["Accept-Ranges"] = "bytes"
            if candidat or chemin in (PAGE, RELECTURE, "/presse"):
                entetes["Content-Security-Policy"] = CSP_PRESSE if chemin == "/presse" else CSP
            connus = [e.strip().removeprefix("W/") for e in (self.headers.get("If-None-Match") or "").split(",")]
            if etag in connus:  # export regenere a chaque run : le navigateur revalide, sans tout retelecharger
                self.send_response(304)
                for nom, valeur in entetes.items():
                    self.send_header(nom, valeur)
                self.send_header("Cache-Control", "no-cache")
                return self.end_headers()
            if video and corps and self.headers.get("If-Range", etag) == etag:
                taille = len(entree["brut"])
                try:
                    partie = tranche(self.headers.get("Range"), taille)
                except ValueError:
                    return self._envoyer(416, b"", type_, True, {"Content-Range": f"bytes */{taille}"})
                if partie:
                    entetes["Content-Range"] = f"bytes {partie[0]}-{partie[1] - 1}/{taille}"
                    return self._envoyer(206, memoryview(entree["brut"])[partie[0]:partie[1]], type_, True, entetes)
            if compresse:
                entetes["Content-Encoding"] = "gzip"
            self._envoyer(200, entree["gzip" if compresse else "brut"], type_, corps, entetes)

        def _programme(self, chemin: str, corps: bool) -> None:
            """Documents annotes : seulement pour cette machine, et seulement les adresses connues d'avance."""
            contenu = None
            if publication.programmes and PG.hote_local(self.headers.get("Host")):
                if chemin == PG.RACINE.rstrip("/"):
                    self.send_response(301)
                    self.send_header("Location", PG.RACINE)
                    self.send_header("Content-Length", "0")
                    return self.end_headers()
                if chemin.startswith(f"{PG.DIRECT}original/"):
                    return self._original(chemin, corps)
                contenu = publication.programme(chemin, "moteur=prepare" not in urlparse(self.path).query.split("&"))
            if contenu is None:
                return self._envoyer(404, "Introuvable.".encode("utf-8"), "text/plain; charset=utf-8", corps)
            brut, mime = contenu
            h = {**PG.entetes(chemin, CSP, PG.cadres_reels(self.headers.get("Host"), publication.programmes.reels)), "ETag": f'"{hashlib.sha256(brut).hexdigest()[:24]}"', "Vary": "Accept-Encoding"}
            if self.headers.get("If-None-Match") == h["ETag"]:
                return self._envoyer(304, b"", mime, False, h)
            compresse = PG.compresser(brut, mime) if accepte_gzip(self.headers.get("Accept-Encoding")) else None
            if compresse:
                h["Content-Encoding"] = "gzip"
            self._envoyer(200, compresse or brut, mime, corps, h)

        def _original(self, chemin: str, corps: bool) -> None:
            """PDF archive, lu par tranches : le lecteur ne demande que les pages qu'il montre."""
            publication.page_candidat(PC.RACINE)   # liste des documents a jour, meme si c'est la premiere demande
            trouve, mime = publication.programmes.original(chemin), "application/pdf"
            if trouve is None:
                return self._envoyer(404, "Introuvable.".encode("utf-8"), "text/plain; charset=utf-8", corps)
            fichier, empreinte = trouve
            taille = fichier.stat().st_size
            h = {**PG.entetes(chemin + ".pdf", CSP), "ETag": f'"{empreinte[:24]}"', "Accept-Ranges": "bytes"}
            if self.headers.get("If-None-Match") == h["ETag"]:
                return self._envoyer(304, b"", mime, False, h)
            try:
                partie = tranche(self.headers.get("Range"), taille) if self.headers.get("If-Range", h["ETag"]) == h["ETag"] else None
            except ValueError:
                return self._envoyer(416, b"", mime, False, {"Content-Range": f"bytes */{taille}"})
            if partie:
                h["Content-Range"] = f"bytes {partie[0]}-{partie[1] - 1}/{taille}"
            debut, fin = partie or (0, taille)
            with fichier.open("rb") as f:
                f.seek(debut)
                self._envoyer(206 if partie else 200, f.read(fin - debut), mime, corps, h)

        def _recherche(self, corps: dict) -> dict:
            """La constellation recoit des identifiants ; les pages des candidats (`pages`), des fiches en HTML."""
            if not corps.get("pages"):
                return moteur.chercher(corps.get("q"))
            publication.page_candidat(PC.RACINE)  # corpus a jour avec l'export
            corpus, candidat = publication.corpus, str(corps.get("candidat") or "")
            if corpus is None or (candidat and candidat not in corpus.candidats):
                raise ValueError("Candidat inconnu.")
            theme, sujet = str(corps.get("theme") or ""), str(corps.get("sujet") or "")
            if (theme and theme not in corpus.themes) or (sujet and sujet not in corpus.sous):
                raise ValueError("Thème ou sujet inconnu.")
            q = " ".join(str(corps.get("q") or "").split())[:200]
            if not q:
                raise ValueError("Recherche vide.")
            mots = PC.sans_accents(q).split()
            # Le thème et le sujet sont ceux de la fiche porteuse, y compris pour ses passages rattachés.
            garder, exacts = set(), []
            for uid, p in corpus.par_id.items():
                if (theme and p["t"] != theme) or (sujet and p.get("st") != sujet):
                    continue
                if candidat and p["c"] != candidat:
                    continue
                if not candidat and corpus.candidats.get(p["c"], {}).get("status") == "retire":
                    continue
                garder.add(uid)
                garder.update(r["id"] for r in corpus.rattachees.get(uid, []))
                texte = corpus.textes_recherche[uid]
                if all(mot in texte for mot in mots):
                    exacts.append([uid, 1])
            trouve = {"resultats": [], "faible": False}
            indisponible = False
            elargie = bool(garder) and len(q) >= 3 and (len(mots) > 1 or len(exacts) < 5)
            if elargie:
                try:
                    trouve = moteur.chercher(q, garder)
                except RC.Indisponible:
                    indisponible = True
            # resultats_html dedoublonne par fiche porteuse et conserve la premiere place.
            if exacts:
                trouve = {**trouve, "exacts": len(exacts), "resultats": exacts + trouve["resultats"]}
            resultat = resultats_html(corpus, trouve, candidat)
            resultat["elargie"] = elargie
            if indisponible:
                resultat["message"] += " Recherche élargie indisponible. Résultats par mots uniquement."
            return resultat

        def _relecture(self, corps: dict | None) -> None:
            """Lien personnel dans l'en-tete X-Relecture (jamais dans l'adresse) : lecture des fiches, ou enregistrement."""
            if relectures is None:
                return self._json({"erreur": "La relecture n'est pas ouverte ici."}, 404)
            if self.headers.get("X-Boussole") != "1":
                return self._json({"erreur": "Requête refusée."}, 403)
            jeton = self.headers.get("X-Relecture")
            try:
                return self._json(relectures.ouvrir(jeton) if corps is None else relectures.enregistrer(jeton, corps))
            except RS.LienInconnu as exc:
                return self._json({"erreur": str(exc), "lien": False}, 403)
            except RS.RelectureFermee as exc:
                return self._json({"erreur": str(exc)}, 410)
            except PermissionError as exc:
                if exc.errno is not None:
                    return self._json({"erreur": "Relecture momentanément indisponible."}, 503)
                return self._json({"erreur": str(exc)}, 429)

        def do_GET(self):
            self._servir(True)

        def do_HEAD(self):
            self._servir(False)

        def _mesure(self) -> None:
            """Compteurs d'audience : refuses s'ils sortent de la liste fermee ; ni l'envoi ni l'adresse ne sont gardes.
            Un navigateur qui demande a ne pas etre suivi (DNT, GPC) n'envoie rien ; s'il envoie quand meme, rien n'est compte."""
            try:
                taille = int(self.headers.get("Content-Length") or 0)
                if not 0 < taille <= MS.TAILLE_MAX:
                    raise ValueError("Envoi invalide.")
                corps = json.loads(self.rfile.read(taille))
                if self.headers.get("DNT") != "1" and self.headers.get("Sec-GPC") != "1":
                    debits.limiter("mesure", adresse_client(self.client_address[0], self.headers.get("X-Forwarded-For"), proxy))
                    compteur.ajouter(corps)
            except (ConnectionError, TimeoutError):
                self.close_connection = True
                return
            except DebitDepasse:
                return self._envoyer(429, b"", "text/plain; charset=utf-8")
            except (ValueError, UnicodeDecodeError):
                return self._envoyer(400, b"", "text/plain; charset=utf-8")
            self._envoyer(204, b"", "text/plain; charset=utf-8")

        def do_POST(self):
            chemin = urlparse(self.path).path
            ferme = {"/api/recherche": moteur is None, "/api/mesure": compteur is None}.get(chemin, depot is None)
            if chemin not in ("/api/contribution", "/api/signalement", "/api/relecture", "/api/recherche", "/api/mesure") or ferme:
                return self._json({"erreur": "Introuvable."}, 404)
            # En-tete propre a la page et corps JSON : un formulaire d'un autre site ne peut pas deposer a la place du visiteur.
            if self.headers.get("X-Boussole") != "1" or not (self.headers.get("Content-Type") or "").startswith("application/json"):
                return self._json({"erreur": "Requête refusée."}, 403)
            if chemin == "/api/mesure":
                return self._mesure()
            try:
                taille = int(self.headers.get("Content-Length") or 0)
                if not 0 < taille <= TAILLE_MAX:
                    raise ValueError("Requête vide ou trop grosse.")
                corps = json.loads(self.rfile.read(taille))
                if not isinstance(corps, dict):
                    raise ValueError("Requête invalide.")
                if chemin == "/api/relecture":
                    return self._relecture(corps)
                if chemin == "/api/recherche":
                    debits.limiter_recherche(adresse_client(self.client_address[0], self.headers.get("X-Forwarded-For"), proxy))
                    return self._json(self._recherche(corps))
                envoi = depot.deposer if chemin == "/api/contribution" else depot.signaler
                adresse = adresse_client(self.client_address[0], self.headers.get("X-Forwarded-For"), proxy)
                try:
                    resultat = envoi(corps, adresse)
                except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
                    # Pas de corps de requête, d'adresse ou de chemin local dans le diagnostic.
                    logging.error("Dépôt impossible sur %s (%s, errno=%s)", chemin, type(exc).__name__, getattr(exc, "errno", None))
                    return self._json({"erreur": "Enregistrement indisponible. Votre saisie est conservée, réessayez plus tard."}, 503)
                return self._json(resultat)
            except (ConnectionError, TimeoutError):
                self.close_connection = True
            except DebitDepasse as exc:
                return self._json({"erreur": str(exc)}, 429)
            except RuntimeError as exc:
                return self._json({"erreur": str(exc)}, 503)
            except (ValueError, KeyError) as exc:
                return self._json({"erreur": str(exc).strip("'")}, 400)

    Handler.publication = publication
    Handler.compteur = compteur
    return Handler


class Serveur(ThreadingHTTPServer):
    """File d'attente des connexions agrandie : la valeur par defaut (5) fait echouer des visiteurs lors d'un afflux."""
    request_queue_size = 128


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--racine", default=".")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reseau", action="store_true", help="Ecoute aussi sur le reseau local")
    parser.add_argument("--sans-contributions", action="store_true",
                        help="Refuse les sources proposees et les erreurs signalees (lecture seule stricte)")
    parser.add_argument("--sans-recherche", action="store_true", help="Ferme la recherche par le sens")
    parser.add_argument("--recherche-de", metavar="DOSSIER", help="Index, cle et budget de la recherche par le sens lus dans ce "
                        "dossier : pour un apercu depuis une copie de travail, qui ne les a pas")
    parser.add_argument("--proxy", action="store_true",
                        help="Derriere un proxy HTTPS sur cette machine : limite le debit par visiteur (X-Forwarded-For)")
    parser.add_argument("--mesure", action="store_true", help="Ouvre la mesure d'audience agregee (fermee par defaut ; "
                        "docs/notes/mesure_audience_2027.md) : la page compte seulement sur l'hote de son adresse canonique")
    parser.add_argument("--mesure-hote", action="append", default=[], metavar="HOTE",
                        help="Avec --mesure : autre hote ou la page compte (apercu, essai) ; ne pas utiliser en ligne")
    parser.add_argument("--mesure-automates", action="store_true",
                        help="Avec --mesure : compte aussi les navigateurs pilotes (tests seulement, jamais en ligne)")
    parser.add_argument("--programmes", action="store_true", help="Ouvre /programme/ : documents de campagne archives, avec leurs "
                        "propositions en contour. Apercu local seulement (docs/notes/programme_augmente_2027.md)")
    parser.add_argument("--programmes-direct", metavar="DOSSIER", help="Avec --programmes : ouvre aussi l'essai « en direct » (contours calcules "
                        "dans le navigateur, PDF d'origine), avec les PDF archives de ce dossier (docs/notes/programme_direct_2027.md)")
    parser.add_argument("--donnees-extension", metavar="DOSSIER", help="Donnees de l'extension de navigateur ecrites par « extension_2027.py donnees » "
                        f"(par defaut {DOSSIER_EXTENSION}, absent : rien n'est servi)")
    parser.add_argument("--programmes-reels", metavar="PORT", type=int, help="Avec --programmes-direct : montre aussi chaque page web telle que "
                        "son site la sert, avec ses scripts, par un relais sur cette machine (un port par site a partir de PORT ; relais_site_2027.py)")
    args = parser.parse_args()
    if args.programmes_reels is not None and not args.programmes_direct:
        parser.error("--programmes-reels demande --programmes-direct.")
    if args.programmes_direct and not args.programmes:
        parser.error("--programmes-direct demande --programmes.")
    if args.programmes and (args.proxy or args.reseau):
        parser.error("--programmes montre des documents dont la publication n'est pas autorisee : pas avec --proxy ni --reseau.")
    if (args.mesure_hote or args.mesure_automates) and not args.mesure:
        parser.error("--mesure-hote et --mesure-automates demandent --mesure.")
    if args.proxy and args.reseau:
        parser.error("--proxy et --reseau sont incompatibles : derriere un proxy, le serveur n'ecoute que sur 127.0.0.1.")
    racine = Path(args.racine)
    recherche = None if args.sans_recherche else RC.EnLigne(Path(args.recherche_de or racine))
    mesure = MS.Reglage(tuple(args.mesure_hote), args.mesure_automates) if args.mesure else None
    handler = fabriquer_handler(racine, not args.sans_contributions, args.proxy, recherche, mesure, args.programmes,
                                 Path(args.programmes_direct) if args.programmes_direct else None)
    if args.donnees_extension:
        handler.publication.dossier_extension = Path(args.donnees_extension)
    try:
        serveur = Serveur(("0.0.0.0" if args.reseau else "127.0.0.1", args.port), handler)
    except OSError as exc:
        print(f"Erreur serveur constellation : {exc}")
        return 2
    relais = []
    if args.programmes_reels is not None:
        import relais_site_2027 as RL   # hors du paquet : jamais en ligne
        pg = handler.publication.programmes
        pg.charger()
        try:
            pg.reels, relais = RL.ouvrir(pg.documents.values(), args.programmes_reels, args.port)
        except OSError as exc:
            print(f"Pages reelles : fermees, un port est deja pris ({exc}).", flush=True)
    handler.publication.prechauffer()
    print(f"Constellation : http://127.0.0.1:{args.port}/  (Ctrl+C pour arreter)", flush=True)
    print("Contributions : " + ("fermees." if args.sans_contributions
                                 else f"ouvertes, enregistrees dans {CONTRIBUTIONS} et {SIGNALEMENTS}."), flush=True)
    manque = "--sans-recherche" if recherche is None else recherche.manque()
    print("Recherche par le sens : " + (f"FERMEE, recherche par mots uniquement ({manque})." if manque else "ouverte."), flush=True)
    print("Mesure d'audience : " + (f"OUVERTE, totaux par jour dans {MS.FICHIER}." if mesure else "fermee (--mesure pour l'ouvrir)."), flush=True)
    if args.programmes:
        print(f"Programmes annotes : OUVERTS ici seulement, {len(handler.publication.programmes.documents)} documents dans /programme/.", flush=True)
    for serveur_reel in relais:
        print(f"  page reelle : http://127.0.0.1:{serveur_reel.server_address[1]}/ pour {serveur_reel.site}", flush=True)
    if mesure:  # systemd arrete le service par SIGTERM : ecrire d'abord les totaux en memoire
        def arreter(*_):
            raise KeyboardInterrupt
        signal.signal(signal.SIGTERM, arreter)
    if args.reseau:
        from tableau_de_bord_2027 import adresses_reseau
        for ip in adresses_reseau():
            print(f"  sur le reseau : http://{ip}:{args.port}/", flush=True)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        serveur.server_close()
        if handler.compteur:
            handler.compteur.arreter()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
