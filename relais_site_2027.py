"""Relais local : montre la page d'un candidat telle que son site la sert aujourd'hui, avec ses scripts, et les contours de l'Atlas dedans.

Essai, ferme par defaut (serveur_constellation_2027.py --programmes-reels PORT ; docs/notes/programme_direct_2027.md). Jamais dans le
paquet, jamais en ligne : plusieurs sites demandent a ne pas etre montres dans une autre page, et leurs pages sont a eux.

Un port par site, a partir de PORT, sur cette machine : la page garde ainsi ses adresses (« /programme/... »), que ses scripts lisent.
Ce que ce relais garantit, quoi que contienne la page :
- il ne parle qu'aux hotes de la liste (le site du document et ses fournisseurs de polices ou de styles, FOURNISSEURS), en https, a une
  adresse publique, en GET, sans cookie, sans rien dire de l'Atlas ; une redirection hors de la liste est refusee ;
- il ne rend, comme page, que les documents de la liste ; tout autre lien du site s'arrete la ;
- le navigateur n'a le droit de parler qu'au relais (CSP) : mesure d'audience, publicite, formulaires, videos et envois sont coupes ;
- la page est dans un bac a sable sans origine : ni l'Atlas, ni un autre serveur de cette machine, ni un cookie ne lui sont lisibles.

Les contours sont dessines dans la page par web/programme_direct/agent.js, ajoute en tete ; il ne parle qu'a la page qui le montre.
Bibliotheque standard seule. Rien n'est ecrit sur le disque : les reponses restent en memoire, une dizaine de minutes pour une page.
"""
from __future__ import annotations

import gzip
import http.client
import ipaddress
import os
import re
import socket
import ssl
import threading
import time
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Iterable
from urllib.parse import urljoin, urlsplit

ICI = Path(__file__).parent
# Ce qu'il faut pour la mise en page de chaque site, et rien de plus. Mesure d'audience, discussion, captcha : absents, donc coupes.
POLICES = ("fonts.googleapis.com", "fonts.gstatic.com")
# Absent expres : rassemblementnational.fr, derriere un controle anti-robot qu'on ne contourne pas ; ses pages se lisent dans l'archive.
FOURNISSEURS = {
    "lafrancehumaniste.fr": (*POLICES, "cdn.tailwindcss.com", "cdn.jsdelivr.net"),
    "republicains.fr": POLICES,
    "melenchon2027.fr": (*POLICES, "kit.fontawesome.com", "ka-p.fontawesome.com"),
    "attalpresident.fr": ("storage.googleapis.com", "i.ytimg.com", "pbs.twimg.com"),
    "horizonsleparti.fr": (*POLICES, "cdn.jsdelivr.net", "unpkg.com", "use.typekit.net"),
    "lcp.fr": POLICES,
    "les-ecologistes-mei.org": (*POLICES, "use.fontawesome.com", "cdnjs.cloudflare.com"),
    "lutte-ouvriere.org": ("www.lutte-ouvriere.org",),
    "nouspresident.fr": (),
    "parti-animaliste.fr": (),
    "parti-renaissance.fr": (*POLICES, "cdn.prod.website-files.com", "cdn.jsdelivr.net", "ajax.googleapis.com", "d3e54v103j8qbb.cloudfront.net"),
    "ruches.org": ("media.ruches.org",),
    "upr.fr": (),
    "www.budget2027.fr": (*POLICES, "assets.ericzemmour.fr"),
    "www.debout-la-france.fr": (*POLICES, "maxcdn.bootstrapcdn.com"),
    "www.edouardphilippe.fr": (),
    "www.lutte-ouvriere.org": (),
    "www.revolutionpermanente.fr": (),
    "www.unenouvelleenergie.fr": (),
}
# Mesure d'audience servie par le site lui-meme (PostHog, Matomo, Cloudflare) : la CSP ne la distingue pas du reste, ces adresses si.
MESURE = re.compile(r"/(?:ingest|matomo|piwik|cdn-cgi/(?:rum|beacon|zaraz)|g/collect|gtag|gtm\.js|api/csp-report)(?:[/.?]|$)", re.I)
AGENT, AILLEURS = "/__atlas/agent.js", "/__h/"
# Rendu a la place d'une page que le site n'a pas donnee : la page de lecture passe aussitot a l'archive, au lieu d'attendre.
ECHEC = b'<!doctype html><meta charset="utf-8"><title>Page indisponible</title><script>parent.postMessage({atlas:"echec"},"*")</script>'
# L'agent et ce qu'il partage avec la page de lecture, dans une seule fonction : aucun nom n'est ajoute a la page du candidat.
SCRIPTS = ("web/programme_direct/ancrage.js", "web/constellation/programme_formes.js", "web/programme_direct/contours.js", "web/programme_direct/agent.js")
STYLES = ("web/constellation/programme.css", "web/programme_direct/contours.css")
DUREE_PAGE, DUREE_FICHIER, MEMOIRE = 600, 3600, 160 * 1024 * 1024
TAILLE_MAX, DELAI, SAUTS = 15 * 1024 * 1024, 20, 4
TEXTES = re.compile(r"text/|javascript|json|xml|svg", re.I)


class Refus(Exception):
    """Demande hors de la liste : rien n'est parti."""


# --- Parler au site

class Connexion(http.client.HTTPSConnection):
    """N'ouvre qu'une adresse publique : un nom qui viserait cette machine ou le reseau de la maison est refuse."""

    def connect(self) -> None:
        for *_, lieu in socket.getaddrinfo(self.host, 443, type=socket.SOCK_STREAM):
            if not ipaddress.ip_address(lieu[0]).is_global:
                raise Refus(f"{self.host} mene a une adresse privee")
            try:
                prise = socket.create_connection(lieu[:2], self.timeout)
            except OSError as exc:
                erreur = exc
                continue
            self.sock = self._context.wrap_socket(prise, server_hostname=self.host)
            return
        raise erreur


class Amont:
    """Une demande GET en https, sans suivre les redirections. Garde quelques connexions ouvertes par hote."""

    def __init__(self) -> None:
        self.libres: dict[str, list[Connexion]] = {}
        self.verrou, self.contexte = threading.Lock(), ssl.create_default_context()

    def __call__(self, hote: str, chemin: str, entetes: dict[str, str]) -> tuple[int, dict[str, str], bytes]:
        with self.verrou:
            libres = self.libres.setdefault(hote, [])
            c = libres.pop() if libres else None
        for ancienne in (True, False) if c else (False,):
            c = c if ancienne else Connexion(hote, timeout=DELAI, context=self.contexte)
            try:
                c.request("GET", chemin, headers=entetes)
                r = c.getresponse()
                corps = r.read(TAILLE_MAX + 1)
                break
            except (http.client.HTTPException, OSError):
                c.close()
                if not ancienne:   # une connexion gardee peut avoir ete fermee par le site : une seconde chance, neuve
                    raise
        if len(corps) > TAILLE_MAX:
            c.close()
            raise Refus("fichier trop gros")
        with self.verrou:
            if not r.will_close and len(self.libres[hote]) < 6:
                self.libres[hote].append(c)
            else:
                c.close()
        return r.status, {k.lower(): v for k, v in r.getheaders()}, corps


# --- Preparer ce que le navigateur recoit

def motif(hotes: Iterable[str]) -> re.Pattern[str]:
    """Une adresse absolue vers un hote de la liste, dans du HTML, du CSS ou un script (« https:\\/\\/ » compris)."""
    return re.compile(r"(?:https?:|(?<![:\w]))(//|\\/\\/)(" + "|".join(map(re.escape, hotes)) + r")(?![\w.-])", re.I)


def adresses(texte: str, hotes: re.Pattern[str], site: str, origine: str) -> str:
    """Remplace ces adresses par celles du relais, pour que la page ne parle qu'a lui."""
    def ici(m: re.Match[str]) -> str:
        hote = m[2].lower()
        cible = origine + ("" if hote == site else AILLEURS + hote)
        return cible.replace("/", "\\/") if "\\" in m[1] else cible
    return hotes.sub(ici, texte)


# Donnees d'une page Next.js : des textes precedes de leur longueur. Y changer une adresse arreterait la page entiere.
COMPTES = re.compile(r"(<script\b[^>]*>(?:(?!</script>).)*?__next_f.*?</script>)", re.S | re.I)


def adresses_page(texte: str, hotes: re.Pattern[str], site: str, origine: str) -> str:
    return "".join(m if i % 2 else adresses(m, hotes, site, origine) for i, m in enumerate(COMPTES.split(texte)))


def preparer_page(texte: str) -> str:
    """Ajoute l'agent avant tout script de la page. Retire ce qui la bloquerait ici : sa politique de securite en balise (celle du relais,
    plus stricte, la remplace), le renvoi automatique et l'empreinte des fichiers dont les adresses viennent d'etre changees."""
    texte = re.sub(r"<meta[^>]+http-equiv\s*=\s*[\"']?(?:content-security-policy|refresh)[^>]*>", "", texte, flags=re.I)
    texte = re.sub(r"\sintegrity\s*=\s*(?:\"[^\"]*\"|'[^']*')", "", texte, flags=re.I)
    balise = f'<script src="{AGENT}"></script>'
    tete = re.search(r"<head(?:\s[^>]*)?>", texte, re.I) or re.search(r"<html(?:\s[^>]*)?>", texte, re.I) or re.match(r"\s*(?:<!doctype[^>]*>)?", texte, re.I)
    return texte[:tete.end()] + balise + texte[tete.end():]


def regles(css: str) -> list[tuple[str, str]]:
    """Regles de premier niveau d'une feuille : (selecteur ou @media, corps)."""
    css, out, i = re.sub(r"/\*.*?\*/", "", css, flags=re.S), [], 0
    while (a := css.find("{", i)) >= 0:
        n, j = 1, a + 1
        while n:
            n += {"{": 1, "}": -1}.get(css[j], 0)
            j += 1
        out.append((css[i:a].strip(), css[a + 1:j - 1]))
        i = j
    return out


CONTOUR = re.compile(r"\.pg-(?:page|calque|forme|trace|signe\b|etoile|plume|lisere)|\.ecrit|^\[data-rel")


def styles_contours(feuilles: Iterable[str]) -> str:
    """Les regles des contours, reprises des feuilles de la page de lecture : un contour est le meme sur le site et sur un PDF. Elles
    vivent dans un arbre a part de la page du candidat, ou « :root » ne designe rien : la finition choisie y est supposee."""
    def garder(rs: list[tuple[str, str]]) -> str:
        out = ""
        for s, corps in rs:
            if s.startswith("@media"):
                dedans = "" if "max-width" in s or "print" in s else garder(regles(corps))
                out += f"{s}{{{dedans}}}" if dedans else ""
                continue
            s = s.replace(":root:not([data-finition=brute]) ", "")
            if CONTOUR.search(s) and ":root" not in s and "iframe" not in s:
                out += f"{s}{{{corps}}}"
        return out
    return garder([r for f in feuilles for r in regles(f)])


def agent() -> bytes:
    lire = lambda f: (ICI / f).read_text(encoding="utf-8")
    css = styles_contours(map(lire, STYLES)).replace("\\", "\\\\").replace("`", "\\`")
    return ("(() => {\n\"use strict\";\nconst STYLES = `" + css + "`;\n" + "\n".join(lire(f).replace('"use strict";', "", 1) for f in SCRIPTS) + "\n})();\n").encode("utf-8")


# --- Le relais d'un site

class Site:
    def __init__(self, hote: str, pages: Iterable[str], chercher: Callable[..., tuple[int, dict[str, str], bytes]]):
        """`pages` : adresses des documents de ce site, les seules rendues comme pages."""
        self.hote, self.chercher = hote, chercher
        self.hotes = (hote, *FOURNISSEURS.get(hote, ()))
        self.pages = {(u.path or "/") + (f"?{u.query}" if u.query else "") for u in map(urlsplit, pages)}
        self.motif = motif(self.hotes)
        self.memoire: OrderedDict[str, tuple[float, int, str, bytes]] = OrderedDict()
        self.verrou, self.file, self.poids = threading.Lock(), threading.BoundedSemaphore(8), 0

    def viser(self, demande: str) -> str:
        """Adresse reelle d'une demande faite au relais ; Refus si l'hote n'est pas de la liste."""
        hote, chemin = self.hote, demande
        if demande.startswith(AILLEURS):
            hote, _, reste = demande[len(AILLEURS):].partition("/")
            chemin = "/" + reste
        if hote not in self.hotes or not chemin.startswith("/") or chemin.startswith("//") or not re.fullmatch(r"[!-~]{1,6000}", chemin):
            raise Refus("adresse hors de la liste")
        if MESURE.search(chemin):
            raise Refus("mesure d'audience")
        return f"https://{hote}{chemin}"

    def lire(self, url: str, entetes: dict[str, str]) -> tuple[int, str, bytes]:
        """Statut, type et contenu, tels que le site les donne, redirections suivies dans la liste seulement."""
        cle = url + "\n" + entetes.get("RSC", "")
        with self.verrou:
            garde = self.memoire.get(cle)
            if garde and garde[0] > time.monotonic():
                self.memoire.move_to_end(cle)
                return garde[1:]
        for _ in range(SAUTS):
            u = urlsplit(url)
            if u.scheme != "https" or u.hostname not in self.hotes or u.port not in (None, 443) or u.username:
                raise Refus("redirection hors de la liste")
            with self.file:
                statut, recus, corps = self.chercher(u.hostname, (u.path or "/") + (f"?{u.query}" if u.query else ""),
                                                     {**entetes, "Accept-Encoding": "gzip", "Referer": f"https://{self.hote}/"})
            if statut not in (301, 302, 303, 307, 308) or not recus.get("location"):
                break
            url = urljoin(url, recus["location"])
        else:
            raise Refus("trop de redirections")
        if recus.get("content-encoding", "").lower() == "gzip":
            corps = degonfler(corps)
        genre = recus.get("content-type") or ("text/html; charset=utf-8" if re.match(rb"\s*<(?:!doctype html|html)\b", corps, re.I) else "application/octet-stream")
        with self.verrou:
            if statut in (200, 404):
                if cle in self.memoire:
                    self.poids -= len(self.memoire.pop(cle)[3])
                self.memoire[cle] = (time.monotonic() + (DUREE_PAGE if "html" in genre else DUREE_FICHIER), statut, genre, corps)
                self.poids += len(corps)
                while self.poids > MEMOIRE:
                    self.poids -= len(self.memoire.popitem(last=False)[1][3])
        return statut, genre, corps

    def repondre(self, demande: str, entetes: dict[str, str], origine: str, script: bool) -> tuple[int, str, bytes]:
        """`script` : demande faite par un script de la page (fetch), qui peut lire du HTML sans qu'il devienne la page."""
        page = demande in self.pages
        statut, genre, corps = self.lire(self.viser(demande), entetes)
        if "html" in genre.lower() and not page and not script:
            raise Refus("cette page du site n'est pas dans la liste")
        if not TEXTES.search(genre) or "x-component" in genre:
            return statut, genre, corps
        jeu = (re.search(r"charset=[\"']?([\w-]+)", genre, re.I) or [None, "utf-8"])[1]
        try:
            texte = corps.decode(jeu, "surrogateescape")
        except LookupError:
            jeu, texte = "utf-8", corps.decode("utf-8", "surrogateescape")
        if "html" in genre.lower():
            texte = adresses_page(texte, self.motif, self.hote, origine)
            texte = preparer_page(texte) if page else texte
        else:
            texte = adresses(texte, self.motif, self.hote, origine)
        return statut, genre, texte.encode(jeu, "surrogateescape")


def degonfler(corps: bytes) -> bytes:
    """Contenu compresse, sans depasser la taille permise une fois ouvert."""
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(corps)) as f:
        clair = f.read(TAILLE_MAX + 1)
    if len(clair) > TAILLE_MAX:
        raise Refus("fichier trop gros")
    return clair


def politique(origine: str, parents: Iterable[str]) -> str:
    """Ce que la page a le droit de faire. Ses propres scripts, oui ; parler a qui que ce soit d'autre que le relais, non."""
    return (f"default-src 'none'; script-src {origine} 'unsafe-inline' 'unsafe-eval' blob:; style-src {origine} 'unsafe-inline'; "
            f"img-src {origine} data: blob:; font-src {origine} data:; media-src {origine} data: blob:; connect-src {origine} data: blob:; "
            f"worker-src {origine} blob:; base-uri {origine}; form-action 'none'; frame-src 'none'; object-src 'none'; "
            f"frame-ancestors {' '.join(parents)}; sandbox allow-scripts")


def fabriquer(site: Site, noms: Iterable[str], port_atlas: int) -> type[BaseHTTPRequestHandler]:
    """`noms` : noms sous lesquels cette machine est appelee (localhost, 127.0.0.1) ; tout autre est refuse."""
    noms = set(noms)

    class Relais(BaseHTTPRequestHandler):
        protocol_version, timeout, server_version, sys_version = "HTTP/1.1", 30, "atlas-relais", ""

        def log_message(self, *_: Any) -> None:
            pass   # aucun journal : ce qu'on lit ne regarde personne

        def dire(self, statut: int, genre: str, corps: bytes, origine: str = "", cache: str = "no-store") -> None:
            self.send_response(statut)
            compresse = TEXTES.search(genre) and len(corps) > 600 and "gzip" in self.headers.get("Accept-Encoding", "")
            if compresse:
                corps = gzip.compress(corps, 5, mtime=0)
                self.send_header("Content-Encoding", "gzip")
            nom = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            for k, v in (("Content-Type", genre), ("Content-Length", str(len(corps))), ("Cache-Control", cache), ("Vary", "Accept-Encoding, Origin"),
                         ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"), ("X-Robots-Tag", "noindex, noarchive"),
                         ("Permissions-Policy", "geolocation=(), camera=(), microphone=(), payment=(), usb=()"),
                         ("Content-Security-Policy", politique(origine, [f"http://{nom}:{port_atlas}"]) if origine else "default-src 'none'; sandbox")):
                self.send_header(k, v)
            if self.headers.get("Origin") == "null":   # la page est sans origine : ses polices et ses lectures en ont besoin
                self.send_header("Access-Control-Allow-Origin", "null")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(corps)

        def refuser(self, statut: int, mots: str) -> None:
            self.dire(statut, "text/plain; charset=utf-8", mots.encode("utf-8"))

        def servir(self) -> None:
            hote = (self.headers.get("Host") or "").lower()
            nom, _, port = hote.rpartition(":")
            if nom not in noms or port != str(self.server.server_address[1]):
                return self.refuser(403, "Accès refusé.")
            if self.headers.get("Sec-Purpose") or self.headers.get("Next-Router-Prefetch"):
                return self.refuser(503, "Pas de lecture d'avance.")   # la page seule, pas celles ou menent ses liens
            origine = f"http://{hote}"
            if self.path == AGENT:
                return self.dire(200, "text/javascript; charset=utf-8", agent(), origine)
            entetes = {k: v for k in ("User-Agent", "Accept", "Accept-Language", "RSC") if (v := self.headers.get(k))}
            try:
                statut, genre, corps = site.repondre(self.path, entetes, origine, self.headers.get("Sec-Fetch-Dest") == "empty")
            except Refus as exc:
                if self.path in site.pages:   # redirigee hors de la liste
                    return self.dire(502, "text/html; charset=utf-8", ECHEC, origine)
                return self.refuser(403, f"Refusé par le relais : {exc}.")
            except (OSError, http.client.HTTPException, EOFError):
                if self.path in site.pages:
                    return self.dire(502, "text/html; charset=utf-8", ECHEC, origine)
                return self.refuser(502, "Le site ne répond pas.")
            if self.path in site.pages and (statut != 200 or "html" not in genre.lower()):   # page retiree, ou controle anti-robot : rien n'est contourne
                return self.dire(502, "text/html; charset=utf-8", ECHEC, origine)
            self.dire(statut, genre, corps, origine, "no-store" if "html" in genre.lower() or statut != 200 else "private, max-age=1800")

        def garde(self) -> None:
            try:
                self.servir()
            except (ConnectionError, TimeoutError):
                self.close_connection = True

        def non(self) -> None:
            self.close_connection = True   # le corps envoye n'est pas lu
            self.refuser(405, "Lecture seule.")

        do_GET = do_HEAD = garde
        do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = non

    return Relais


class Serveur(ThreadingHTTPServer):
    daemon_threads, request_queue_size = True, 64
    allow_reuse_address = os.name != "nt"   # sous Windows, deux serveurs se partageraient le port sans rien dire

    def handle_error(self, *_: Any) -> None:
        pass   # une page fermee en plein chargement n'est pas une erreur


def ouvrir(documents: Iterable[dict[str, Any]], port: int, port_atlas: int, chercher: Callable[..., Any] | None = None,
           noms: Iterable[str] = ("127.0.0.1", "localhost"), adresse: str = "127.0.0.1") -> tuple[dict[str, int], list[Serveur]]:
    """Un serveur par site des documents web de la liste, a partir de `port` (0 : ports libres). Rend {cle du document : port} et les
    serveurs, deja lances. Un site sans fournisseurs declares (FOURNISSEURS) n'est pas ouvert : personne ne l'a examine."""
    sites: dict[str, list[dict[str, Any]]] = {}
    for d in documents:
        u = urlsplit(d["url"])
        if d["format"] == "html" and u.scheme == "https" and u.hostname in FOURNISSEURS and not d.get("suivante"):   # une ancienne version n'est plus en ligne
            sites.setdefault(u.hostname, []).append(d)
    amont, ports, serveurs = chercher or Amont(), {}, []
    for i, hote in enumerate(sorted(sites)):
        site = Site(hote, [d["url"] for d in sites[hote]], amont)
        serveur = Serveur((adresse, port + i if port else 0), fabriquer(site, noms, port_atlas))
        serveur.site, serveur.atlas = hote, site
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        serveurs.append(serveur)
        ports.update({d["cle"]: serveur.server_address[1] for d in sites[hote]})
    return ports, serveurs
